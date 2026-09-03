#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_indice.py — verificador de la fila B54: el esquema del indice vive en tres copias.

POR QUE: `nexus/indice.contract.md` declara el esquema, `nexus/tools/indice_consulta.py` lo
consulta, y el indexador de NEXUS Desktop lo escribe. Son tres copias de la misma verdad y
ningun gate las cruzaba. El modo de fallo es silencioso: se agrega una columna al indexador, el
contrato queda viejo, y una consulta devuelve vacio sin que nadie sepa por que.

QUE VERIFICA
  1. La version de esquema coincide entre el contrato y `indice_consulta.py`.
  2. Toda tabla que el contrato declara aparece en el DDL del fixture de pruebas (que es lo que
     el indexador debe reproducir).
  3. Si hay un indice presente en la maquina, su `meta.schema_version` coincide.

HONESTIDAD DE GARANTIA (CORE 2.6)
  NO verifica el indexador de la app: vive en otro repo (Rust) y este check no lo compila. Si
  alguien agrega una columna alli y no toca el contrato, esto pasa en verde. Lo unico que lo
  atrapa es la fila B54 leida por quien construye, y el banco `bench_indice.py` de la app.
  NO verifica que las columnas coincidan una por una: compara nombres de tabla, no su forma.

USO
  python nexus/tools/check_indice.py
"""
import os
import re
import sqlite3
import sys

RAIZ = os.environ.get("NEXUS_CLAUDE_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
CONTRATO = os.path.join(RAIZ, "nexus", "indice.contract.md")
TOOL = os.path.join(RAIZ, "nexus", "tools", "indice_consulta.py")
FIXTURE = os.path.join(RAIZ, "nexus", "tools", "tests", "fixture_indice.py")
INDICE = os.path.join(RAIZ, "nexus", ".indice", "indice.sqlite")


def leer(ruta):
    if not os.path.isfile(ruta):
        return None
    return open(ruta, encoding="utf-8", errors="replace").read()


def main():
    print("nexus check-indice - esquema del indice de maquina (B54)")
    problemas = []

    contrato = leer(CONTRATO)
    tool = leer(TOOL)
    fixture = leer(FIXTURE)
    for nombre, texto, ruta in (("contrato", contrato, CONTRATO), ("tool", tool, TOOL),
                                ("fixture", fixture, FIXTURE)):
        if texto is None:
            problemas.append("[ROTO] falta %s: %s" % (nombre, ruta))
    if problemas:
        for p in problemas:
            print("  " + p)
        print("resultado: ROJO")
        return 1

    # 1. version declarada en los dos lugares
    m_con = re.search(r"^schema_version:\s*(\d+)", contrato, re.M)
    m_tool = re.search(r"^SCHEMA_ESPERADO\s*=\s*(\d+)", tool, re.M)
    m_fix = re.search(r"^SCHEMA\s*=\s*(\d+)", fixture, re.M)
    v_con = int(m_con.group(1)) if m_con else None
    v_tool = int(m_tool.group(1)) if m_tool else None
    v_fix = int(m_fix.group(1)) if m_fix else None
    print("  version de esquema: contrato=%s tool=%s fixture=%s" % (v_con, v_tool, v_fix))
    if None in (v_con, v_tool, v_fix):
        problemas.append("[FALTA] alguna version no se pudo leer")
    elif not (v_con == v_tool == v_fix):
        problemas.append("[DESFASE] las tres versiones deben coincidir")

    # 2. las tablas del contrato existen en el DDL del fixture
    tablas_con = set(re.findall(r"CREATE (?:VIRTUAL )?TABLE (\w+)", contrato))
    tablas_fix = set(re.findall(r"CREATE (?:VIRTUAL )?TABLE (\w+)", fixture))
    faltan = sorted(tablas_con - tablas_fix)
    sobran = sorted(tablas_fix - tablas_con)
    print("  tablas: %d en el contrato | %d en el fixture" % (len(tablas_con), len(tablas_fix)))
    for t in faltan:
        problemas.append("[FALTA] la tabla '%s' esta en el contrato y no en el fixture" % t)
    for t in sobran:
        problemas.append("[SOBRA] la tabla '%s' esta en el fixture y no en el contrato" % t)

    # 3. el indice presente, si lo hay
    if os.path.isfile(INDICE):
        try:
            con = sqlite3.connect("file:%s?mode=ro" % INDICE, uri=True)
            fila = con.execute("SELECT valor FROM meta WHERE clave='schema_version'").fetchone()
            con.close()
            v_disco = int(fila[0]) if fila else None
            print("  indice en esta maquina: schema_version=%s" % v_disco)
            if v_disco != v_con:
                problemas.append("[DESFASE] el indice en disco declara %s y el contrato %s: "
                                 "reindexar con la app" % (v_disco, v_con))
        except sqlite3.Error as e:
            problemas.append("[ROTO] el indice en disco no se pudo leer: %s" % str(e)[:120])
    else:
        print("  indice en esta maquina: no existe todavia (lo escribe NEXUS Desktop)")

    for p in problemas:
        print("  " + p)
    print()
    print("  [NO VERIFICA] el indexador de la app (otro repo, en Rust): si agrega una columna y "
          "no toca el contrato, esto pasa en verde. Eso lo cubre B54 + bench_indice.py")
    print("resultado: %s" % ("ROJO" if problemas else "VERDE"))
    return 1 if problemas else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
