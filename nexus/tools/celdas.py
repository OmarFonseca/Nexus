#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""celdas.py — el texto de un notebook como lo ve NEXUS: sus celdas de codigo, una tras otra,
con un marcador por celda para citar `archivo:celda N:linea`.

POR QUE (DESIGN_entrega-equipo.md §1.1, perfil `notebooks`, 2026-09-06): un .ipynb es JSON y las
reglas de los perfiles (regex sobre texto) no lo leen: las comillas van escapadas y el codigo
esta partido en listas de strings. Medido sobre delta-examples: 87 notebooks con 156 spark.sql,
128 lecturas y 164 escrituras que INVENTORY y MAP no veian. Con esta herramienta, `.ipynb` entra a
`scan_extensions` de `sql` y `python-pyspark` y sus reglas aplican sin cambiar ninguna.

QUE HACE
  .ipynb  -> celdas cell_type == code, en orden; markdown y raw se omiten.
  .py de Databricks (`# Databricks notebook source`) -> bloques separados por `# COMMAND ----------`.
  Cualquier otro archivo -> su texto tal cual, como una sola celda.
  Cada celda va precedida de `# === celda N ===`. Las magics (%sql, %run, !pip) se conservan:
  son senales de los perfiles.

QUE NO HACE
  No ejecuta nada ni lee outputs. No resuelve %run (eso es una arista para MAP).

USO
  python nexus/tools/celdas.py <ruta> [--json]     # --json: [{"n": 1, "linea": 3, "source": "..."}]
  exit 0 ok · 2 archivo ilegible o JSON roto
"""
import io
import json
import os
import re
import sys

MARCADOR = "# === celda %d ==="
SEPARADOR_DBX = re.compile(r"^# COMMAND -{6,}\s*$", re.M)
CABECERA_DBX = "# Databricks notebook source"


def celdas(ruta):
    """Lista de (n, source) de las celdas de codigo; ValueError si el notebook no se puede leer."""
    texto = io.open(ruta, encoding="utf-8", errors="replace").read()
    if ruta.lower().endswith(".ipynb"):
        try:
            nb = json.loads(texto)
        except ValueError as e:
            raise ValueError("JSON roto: %s" % e)
        out = []
        for c in nb.get("cells") or []:
            if c.get("cell_type") != "code":
                continue
            src = c.get("source") or ""
            if isinstance(src, list):
                src = "".join(src)
            out.append(src)
        return list(enumerate(out, 1))
    if texto.startswith(CABECERA_DBX):
        bloques = [b.strip("\n") for b in SEPARADOR_DBX.split(texto)]
        bloques[0] = bloques[0][len(CABECERA_DBX):].strip("\n")
        return list(enumerate([b for b in bloques if b.strip()], 1))
    return [(1, texto)]


def texto(ruta):
    """El notebook como un solo texto con marcadores; las lineas dentro de cada celda se cuentan
    desde 1 despues de su marcador."""
    partes = []
    for n, src in celdas(ruta):
        partes.append(MARCADOR % n)
        partes.append(src if src.endswith("\n") else src + "\n")
    return "\n".join(partes)


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    ruta = argv[0]
    if not os.path.isfile(ruta):
        print("no existe: %s" % ruta, file=sys.stderr)
        return 2
    try:
        cs = celdas(ruta)
    except ValueError as e:
        print("%s: %s" % (ruta, e), file=sys.stderr)
        return 2
    if "--json" in argv:
        print(json.dumps([{"n": n, "source": s} for n, s in cs], ensure_ascii=False, indent=1))
    else:
        sys.stdout.write(texto(ruta))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
