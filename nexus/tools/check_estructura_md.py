#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_estructura_md.py - los .md que lee una persona abren con lo accionable.

POR QUE EXISTE
  Medido el 2026-09-08 sobre asistente-voz: los 15 DESIGN del repo tenian sus preguntas
  entre el 84% y el 95% del documento. El architect leyo uno entero sin encontrarlas.
  No era ese diseno: era la plantilla, que ordenaba por como se razona y no por lo que el
  lector necesita primero. La convencion sin verificador se abandona -- ya paso con el
  charter (PROYECTO.md), instanciado en 1 de 9 proyectos.

QUE VERIFICA
  Solo los artefactos que lee una PERSONA (design, bug, handoff). Los que consume una
  maquina (flows.yaml y companía) no son .md y no entran.

TRES RESULTADOS, NO DOS
  OK      cumple la convencion.
  FALLA   dice ser del formato nuevo (tiene front-matter) y esta mal armado.
  viejo   es anterior a la convencion. NO es una falla: es deuda, y se cuenta aparte.
          Fallar sobre 15 documentos historicos convierte el check en ruido que alguien
          apaga, y un check apagado no verifica nada.

Exit: 0 si no hay FALLA (aunque haya deuda) - 1 si hay al menos una.

Uso:
  python nexus/tools/check_estructura_md.py
  python nexus/tools/check_estructura_md.py --repo <path>
  python nexus/tools/check_estructura_md.py --json
"""
import argparse
import glob
import json
import os
import re
import sys

# Campos que todo artefacto legible declara. `severidad` es el nombre unico: `prioridad`
# y `criticidad` son sinonimos que se venian usando mezclados y no se aceptan.
# Medido sobre los 27 BUG de asistente-voz, que son el artefacto mejor estructurado del
# ecosistema: los cuatro campos estan en los 27. El minimo comun se extrajo de lo que ya
# funcionaba, no se invento. `tipo` NO es obligatorio: se infiere del nombre del archivo,
# y pedirlo habria marcado FALLA a los 27 documentos que ya hacian bien las cosas.
COMUNES = ("id", "titulo", "estado")
CON_SEVERIDAD = ("design", "bug")
SINONIMOS_PROHIBIDOS = ("prioridad", "criticidad")

# La maquina de estados es de cada tipo, no comun. El bug tiene la suya desde antes que
# esta convencion existiera (nexus-bugs) y no se le pisa.
ESTADOS = {
    "design": ("borrador", "espera-decision", "aprobado", "cerrado"),
    "bug": ("reportado", "replicado", "diagnosticado", "corregido", "desplegado",
            "cerrado", "descartado"),
    "handoff": ("abierto", "cerrado"),
}

# Por tipo: los H2 que tienen que estar, y en que orden relativo.
TAPA = {
    # `## Reproducción` desde 2026-09-09 (CORE §2.10, clausula 4): un diseño sin el sintoma
    # corrido de punta a punta no tiene sobre que diagnosticar. Presencia y posicion.
    "design": ["## Decisiones", "## Hallazgos", "## Reproducción"],
    "bug": [],
    "handoff": [],
}

RE_FM = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.S)
RE_H2 = re.compile(r"^## .*$", re.M)
RE_UNA_LINEA = re.compile(r"^>\s*\*\*En una l[ií]nea\.?\*\*", re.M)


def _campos(fm):
    """Parser deliberadamente tonto: `clave: valor` de primer nivel. No se usa yaml
    porque este check corre en pre-commit y no puede depender de PyYAML."""
    d = {}
    for linea in fm.splitlines():
        if linea[:1] in (" ", "\t", "#", "-") or ":" not in linea:
            continue
        k, v = linea.split(":", 1)
        d[k.strip()] = v.strip()
    return d


def revisar(path, tipo_esperado):
    txt = open(path, encoding="utf-8", errors="replace").read()
    m = RE_FM.match(txt)
    if not m:
        return "viejo", ["sin front-matter"]
    campos = _campos(m.group(1))
    fallas = []
    for c in COMUNES:
        if not campos.get(c):
            fallas.append("falta `%s` en el front-matter" % c)
    if tipo_esperado in CON_SEVERIDAD and not campos.get("severidad"):
        fallas.append("falta `severidad`")
    for s in SINONIMOS_PROHIBIDOS:
        if s in campos:
            fallas.append("usa `%s`: el nombre unico es `severidad`" % s)
    est = campos.get("estado")
    validos = ESTADOS.get(tipo_esperado, ())
    if est and validos and est not in validos:
        fallas.append("estado `%s` no es de un %s (%s)" % (est, tipo_esperado, ", ".join(validos)))
    if campos.get("tipo") and campos["tipo"] != tipo_esperado:
        fallas.append("tipo `%s` pero el artefacto es %s" % (campos["tipo"], tipo_esperado))

    cuerpo = txt[m.end():]
    if tipo_esperado == "design":
        if not RE_UNA_LINEA.search(cuerpo):
            fallas.append("sin la linea de resumen (> **En una linea.**)")
        h2 = RE_H2.findall(cuerpo)
        for i, req in enumerate(TAPA["design"]):
            hay = [n for n, h in enumerate(h2) if h.startswith(req)]
            if not hay:
                fallas.append("falta `%s`" % req)
            elif hay[0] != i:
                fallas.append("`%s` no esta en la posicion %d (esta en la %d): lo accionable "
                              "va primero" % (req, i + 1, hay[0] + 1))
    return ("FALLA" if fallas else "OK"), fallas


def escanear(repo):
    objetivos = []
    for patron, tipo in ((".nexus/designs/DESIGN-*.md", "design"),
                         ("docs/bugs/BUG-*.md", "bug"),
                         (".nexus/_handoff.md", "handoff")):
        for ruta in sorted(glob.glob(os.path.join(repo, patron))):
            objetivos.append((ruta, tipo))
    filas = []
    for ruta, tipo in objetivos:
        try:
            estado, fallas = revisar(ruta, tipo)
        except Exception as e:              # nunca tumbar un pre-commit por un archivo raro
            estado, fallas = "viejo", ["ilegible: %s" % type(e).__name__]
        filas.append({"archivo": os.path.relpath(ruta, repo).replace("\\", "/"),
                      "tipo": tipo, "estado": estado, "fallas": fallas})
    return filas


def main():
    ap = argparse.ArgumentParser(description="Estructura de los .md que lee una persona.")
    ap.add_argument("--repo", default=os.getcwd())
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    filas = escanear(a.repo)
    malas = [f for f in filas if f["estado"] == "FALLA"]
    deuda = [f for f in filas if f["estado"] == "viejo"]
    ok = len(filas) - len(malas) - len(deuda)

    if a.json:
        print(json.dumps({"ok": ok, "falla": len(malas), "deuda": len(deuda),
                          "filas": filas}, ensure_ascii=False, indent=1))
        return 1 if malas else 0

    print("[estructura .md] %d OK - %d FALLA - %d en formato viejo (deuda, no falla)"
          % (ok, len(malas), len(deuda)))
    for f in malas:
        print("  FALLA  %s" % f["archivo"])
        for x in f["fallas"]:
            print("         - %s" % x)
    if deuda and not malas:
        print("  deuda: %s%s" % (", ".join(d["archivo"] for d in deuda[:3]),
                                 " y %d mas" % (len(deuda) - 3) if len(deuda) > 3 else ""))
    return 1 if malas else 0


if __name__ == "__main__":
    sys.exit(main())
