#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""barrido_artefactos.py — recorre los proyectos del registry y dice que artefactos de `.nexus/`
NO se pueden leer o traen la codificacion rota. Fase G de DESIGN_conocimiento-consultable.md.

POR QUE (MEJORAS T-28): al indexar la maquina el 2026-09-02 aparecieron 3 artefactos que no
parsean y 6 con mojibake («exfiltraciÃ³n»), escritos asi por una skill y descubiertos solo
porque el indexador los nombro. La regla de validar al escribir ya existe (fase Q); esto la
aplica hacia atras, a lo que se escribio antes de la regla, y la deja como barrido repetible.

QUE HACE
  - Por cada `project.repo_root` del registry, cada `.nexus/*.yaml` (sin respaldos `*.pre_*`,
    `*.bak`) pasa por `validar_artefacto.validar` (parse estricto: claves repetidas incluidas).
  - Detecta mojibake: secuencias UTF-8 leidas como Latin-1/Windows-1252 (`Ã©`, `Ã³`, `â€`).
  - `--reparar-mojibake` reescribe SOLO esos textos (encode cp1252 -> decode utf-8, por
    secuencia minima, la misma reparacion que hace el indexador al leer), con copia previa en
    %LOCALAPPDATA%/Temp/claude_barrido/<project_id>/. Los que no parsean NO se tocan: cada uno
    exige una decision (que copia de la clave repetida vale, que tipo era el campo).

LO QUE NO VERIFICA: el contenido. Un artefacto legible y sin mojibake puede seguir equivocado.

uso: python barrido_artefactos.py [--reparar-mojibake] [--solo <project_id>]
salida: tabla por proyecto + JSON al final; codigo 0 si todo legible y sin mojibake, 1 si no.
"""
import argparse
import glob
import io
import json
import os
import re
import shutil
import sys

import yaml

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import validar_artefacto  # noqa: E402

RAIZ = os.path.dirname(AQUI)
REGISTRY = os.path.join(RAIZ, "registry_of_projects.yaml")
RESPALDO = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Temp", "claude_barrido")
# Ã seguido de un byte de continuacion (Ã© Ã³ Ã± Ã¡...), o el prefijo â€ de comillas/guiones
# tipograficos: son las huellas de UTF-8 decodificado como Latin-1 o cp1252.
SEG = ("[\u0080-\u00bf\u20ac\u201a\u0192\u201e\u2026\u2020\u2021\u02c6\u2030\u0160\u2039\u0152"
       "\u017d\u2018\u2019\u201c\u201d\u2022\u2013\u2014\u02dc\u2122\u0161\u203a\u0153\u017e\u0178]")
# El segundo y tercer byte de una secuencia UTF-8, vistos como cp1252: los U+0080-U+00BF y los
# 27 signos que cp1252 pone en 0x80-0x9F (dagger, permil, comillas, guiones, S/Z con caron...).
# Sin estos ultimos, una flecha (E2 86 92 -> "a-circunflejo dagger comilla") no se reconocia.
MOJIBAKE = re.compile("\u00c3" + SEG + "|\u00e2" + SEG + SEG + "|\u00c2" + SEG)


def reparar_texto(texto):
    """Repara por secuencia minima: cada tramo que parezca mojibake se re-decodifica solo."""
    def arreglo(m):
        tramo = m.group(0)
        for cod in ("cp1252", "latin-1"):
            try:
                return tramo.encode(cod).decode("utf-8")
            except (UnicodeEncodeError, UnicodeDecodeError):
                continue
        return tramo
    # Tramos: una racha de caracteres en el rango sospechoso mas la letra que les sigue.
    return re.sub("(?:\u00c3" + SEG + "|\u00e2" + SEG + SEG + "|\u00c2" + SEG + ")+", arreglo, texto)


# Los artefactos que el indice LEE: a estos se les exige el encabezado (schema_version,
# artifact_type). Al resto (fix_log, command_contracts, validation...) solo se le exige parsear:
# una clave repetida rompe a cualquier lector, tenga o no encabezado.
NUCLEO = {"inventory.yaml", "project.yaml", "architecture.yaml", "project_profile.yaml",
          "operational_map.yaml", "flows.yaml", "audit.yaml", "_state.yaml", "coverage_ledger.yaml"}


def artefactos(repo):
    carpeta = os.path.join(repo, ".nexus")
    if not os.path.isdir(carpeta):
        return []
    # Recursivo: `registry/*.yaml` y otros subdirectorios tambien son artefactos que el indice lee.
    return sorted(r for r in glob.glob(os.path.join(carpeta, "**", "*.yaml"), recursive=True)
                  if not re.search(r"\.(pre_?\w*|bak|orig|premojibake|prepromo)$", r)
                  and not re.search(r"(premojibake|_pre_|\.bak)", os.path.basename(r))
                  and not re.search(r"backup|respaldo", os.path.relpath(r, carpeta), re.I)
                  and not os.path.basename(r).startswith(("_parte-", "_plan-", "_handoff")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reparar-mojibake", action="store_true")
    ap.add_argument("--solo", default=None)
    ap.add_argument("--estricto", action="store_true",
                    help="un artefacto del nucleo sin encabezado tambien cuenta como problema")
    a = ap.parse_args()
    reg = yaml.safe_load(io.open(REGISTRY, encoding="utf-8")) or {}
    informe, problemas = [], 0
    print("nexus barrido-artefactos - legibilidad y codificacion de .nexus/ en la maquina (T-28)")
    for p in reg.get("projects", []):
        pid, repo = p.get("project_id"), p.get("repo_root")
        if a.solo and pid != a.solo:
            continue
        if not repo:
            informe.append({"project_id": pid, "estado": "sin_repo_root"}); problemas += 1
            print("  %-20s SIN repo_root en el registry" % pid); continue
        if not os.path.isdir(os.path.join(repo, ".nexus")):
            informe.append({"project_id": pid, "estado": "sin_nexus", "repo_root": repo})
            print("  %-20s sin .nexus/ (%s)" % (pid, repo)); continue
        ilegibles, mojibake, reparados, sin_encabezado = [], [], [], []
        for ruta in artefactos(repo):
            nombre = os.path.relpath(ruta, os.path.join(repo, ".nexus")).replace("\\", "/")
            r = validar_artefacto.validar(ruta)
            if not r.get("ok") and "claves obligatorias" in (r.get("error") or ""):
                # Parsea pero no trae schema_version/artifact_type: es un artefacto ANTERIOR al
                # encabezado (forma previa a 1.20), no uno roto. Medido el 2026-09-06: 12 de 21
                # "ilegibles" de la maquina eran esto, en 5 proyectos, y el rojo tapaba a los 9
                # que si estaban rotos. Se listan aparte y solo cuentan como problema con --estricto.
                if nombre in NUCLEO:
                    sin_encabezado.append({"archivo": nombre, "claves": r.get("claves")})
            elif not r.get("ok"):
                ilegibles.append({"archivo": nombre, "linea": r.get("linea"),
                                  "error": (r.get("detalle") or r.get("error") or "")[:160]})
            texto = io.open(ruta, encoding="utf-8", errors="replace").read()
            n = len(MOJIBAKE.findall(texto))
            if n:
                mojibake.append({"archivo": nombre, "tramos": n})
                if a.reparar_mojibake:
                    destino = os.path.join(RESPALDO, pid, nombre)
                    os.makedirs(os.path.dirname(destino), exist_ok=True)   # `registry/x.yaml` trae subdirectorio
                    shutil.copy2(ruta, destino)
                    nuevo = reparar_texto(texto)
                    io.open(ruta, "w", encoding="utf-8", newline="\n").write(nuevo)
                    reparados.append({"archivo": nombre, "quedan": len(MOJIBAKE.findall(nuevo))})
        cuenta_enc = len(sin_encabezado) if a.estricto else 0
        estado = "ok" if not ilegibles and not mojibake and not cuenta_enc else "con_problemas"
        if estado == "ok" and sin_encabezado:
            estado = "ok_sin_encabezado"
        problemas += len(ilegibles) + (0 if a.reparar_mojibake else len(mojibake)) + cuenta_enc
        informe.append({"project_id": pid, "estado": estado, "ilegibles": ilegibles,
                        "mojibake": mojibake, "reparados": reparados, "sin_encabezado": sin_encabezado})
        print("  %-20s %-17s ilegibles %d  mojibake %d  sin_encabezado %d%s" % (
            pid, estado, len(ilegibles), len(mojibake), len(sin_encabezado),
            ("  reparados %d" % len(reparados)) if reparados else ""))
        for i in ilegibles:
            print("      x %s:%s  %s" % (i["archivo"], i["linea"], i["error"]))
        for s in sin_encabezado:
            print("      - %s: sin %s (anterior al encabezado; %s)" % (
                s["archivo"], "/".join(s["claves"] or []), "cuenta" if a.estricto else "no cuenta sin --estricto"))
        for m in mojibake:
            print("      ~ %s: %d tramos" % (m["archivo"], m["tramos"]))
    print("  [NO VERIFICA] el contenido: legible no es correcto. Los ilegibles se arreglan a mano,")
    print("  cada uno con su decision; el respaldo del mojibake queda en %s" % RESPALDO)
    print("  Un artefacto sin encabezado (anterior a la 1.20) parsea y se lista aparte: cuenta solo con --estricto.")
    print("resultado: %s" % ("VERDE" if problemas == 0 else "ROJO"))
    print(json.dumps({"proyectos": informe}, ensure_ascii=False)[:4000])
    return 0 if problemas == 0 else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
