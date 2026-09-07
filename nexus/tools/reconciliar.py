#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Resuelve un `.nexus/` con conflicto de git sin perder lo que la otra rama sabia.

POR QUE (P2 de `nexus/DESIGN_ciclo-vivo-y-equipo.md`, medido el 2026-09-07)
  El conocimiento se versiona a proposito (NEXUS-INV-004) y sus artefactos son archivos unicos
  de miles de lineas. Dos personas extrayendo flujos distintos en ramas distintas producen un
  conflicto DENTRO de `flows.yaml`, y el archivo deja de parsear: el proyecto entero queda
  ilegible para la app y para toda skill. Se probo con dos clones reales y pasa exactamente eso.

  La convencion de CORE §12.6 (producir conocimiento en la rama principal) lo previene. Esta
  herramienta es para cuando ya ocurrio.

QUE HACE
  Por cada artefacto en conflicto: se queda con la version de la rama principal, guarda la otra
  en `.nexus/_conflicto/<fecha>/` y lista lo que esa version tenia y la principal no. NO fusiona
  campo a campo: un merge automatico de conocimiento produciria un artefacto que nadie escribio
  y en el que nadie puede confiar.

QUE NO HACE
  - No decide por el architect: sin `--aplicar` solo muestra lo que haria.
  - No corre SENTINEL. Lo recomienda: es quien tiene autoridad para marcar `stale` lo que la
    rama apartada sabia y la principal no.
  - No toca git: no hace commit, no resuelve el conflicto en el indice de git. Deja los archivos
    listos para que el architect revise y commitee.

USO
  python nexus/tools/reconciliar.py <repo>              # muestra
  python nexus/tools/reconciliar.py <repo> --aplicar    # escribe
"""
import argparse
import datetime
import os
import re
import shutil
import sys

MARCA_INICIO = re.compile(r"^<{7} .*$", re.M)
MARCA_MEDIO = re.compile(r"^={7}$", re.M)
MARCA_FIN = re.compile(r"^>{7} .*$", re.M)
BLOQUE = re.compile(r"^<{7} [^\n]*\n(.*?)^={7}\n(.*?)^>{7} [^\n]*\n", re.M | re.S)


def con_conflicto(nexus):
    """[(ruta, texto)] de los artefactos que tienen marcas de conflicto."""
    out = []
    for root, dirs, files in os.walk(nexus):
        dirs[:] = [d for d in dirs if d != "_conflicto"]
        for f in files:
            if not f.endswith((".yaml", ".yml", ".json", ".md")):
                continue
            ruta = os.path.join(root, f)
            try:
                with open(ruta, encoding="utf-8", errors="replace") as fh:
                    texto = fh.read()
            except OSError:
                continue
            if MARCA_INICIO.search(texto) and MARCA_FIN.search(texto):
                out.append((ruta, texto))
    return out


def separar(texto):
    """(version principal, version de la otra rama). Se queda con un lado entero de cada bloque."""
    principal = BLOQUE.sub(lambda m: m.group(1), texto)
    otra = BLOQUE.sub(lambda m: m.group(2), texto)
    return principal, otra


def lineas_solo_en_la_otra(principal, otra):
    """Lo que la rama apartada tenia y la principal no. Sirve para saber que se perdio."""
    de_principal = set(l.strip() for l in principal.splitlines() if l.strip())
    return [l.strip() for l in otra.splitlines()
            if l.strip() and l.strip() not in de_principal]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("repo")
    ap.add_argument("--aplicar", action="store_true", help="escribir; sin esto solo muestra")
    a = ap.parse_args()

    nexus = os.path.join(a.repo, ".nexus")
    if not os.path.isdir(nexus):
        print("[reconciliar] este repo no tiene .nexus/")
        return 1

    conflictos = con_conflicto(nexus)
    if not conflictos:
        print("[reconciliar] sin conflictos en .nexus/")
        return 0

    sello = datetime.datetime.now().strftime("%Y-%m-%dT%H-%M")
    destino = os.path.join(nexus, "_conflicto", sello)
    print("[reconciliar] %d artefacto%s con conflicto de git" % (
        len(conflictos), "" if len(conflictos) == 1 else "s"))
    perdidas_totales = 0
    for ruta, texto in conflictos:
        principal, otra = separar(texto)
        perdidas = lineas_solo_en_la_otra(principal, otra)
        perdidas_totales += len(perdidas)
        rel = os.path.relpath(ruta, nexus).replace("\\", "/")
        print("\n  %s" % rel)
        print("    se conserva la version de la rama principal")
        if perdidas:
            print("    la otra rama tenia %d linea%s que la principal no:" % (
                len(perdidas), "" if len(perdidas) == 1 else "s"))
            for l in perdidas[:5]:
                print("      %s" % l[:96])
            if len(perdidas) > 5:
                print("      (y %d mas)" % (len(perdidas) - 5))
        else:
            print("    la otra rama no aportaba nada que la principal no tenga")

        if a.aplicar:
            os.makedirs(os.path.dirname(os.path.join(destino, rel)), exist_ok=True)
            with open(os.path.join(destino, rel), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(otra)
            with open(ruta, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(principal)

    print()
    if a.aplicar:
        print("  aplicado. La version apartada quedo en .nexus/_conflicto/%s/" % sello)
        print("  SIGUIENTE: corre /nexus-sentinel para que lo que la otra rama sabia y esta no,")
        print("  quede marcado como `stale` en vez de perderse en silencio. Despues revisa el")
        print("  diff y commitea: esta herramienta no toca git.")
    else:
        print("  esto es lo que HARIA. Con --aplicar lo escribe.")
    if perdidas_totales:
        print("  Se apartan %d lineas de conocimiento: revisalas antes de dar por cerrado." % perdidas_totales)
    return 0


if __name__ == "__main__":
    sys.exit(main())
