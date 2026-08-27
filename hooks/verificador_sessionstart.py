#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verificador_sessionstart.py — dispara la verificacion de fichas SIN bloquear el arranque.

POR QUE EN BACKGROUND Y NO EN LINEA
  Medido el 2026-08-27 sobre las 27 fichas de asistente-voz: la corrida completa tarda 26.8 min
  y el camino feliz (los 18 unitarios) 137 s. SessionStart entero pesa hoy ~6.2 s. Ejecutar en
  linea multiplicaria por 20 el arranque de CADA sesion, y un guard que molesta se desactiva —
  desactivado da 0% de enforcement contra el 70% que da la prosa (hooks/PROMOTION.md, paso 1).

QUE HACE
  Lanza el runner DESPRENDIDO (solo clase `unitario`) y sale de inmediato. El resultado lo
  recoge el parte de guardia de la sesion SIGUIENTE, leyendo `.nexus/_verificacion.json`.
  Es asincronia declarada: al abrir ves el resultado de la sesion anterior, con su fecha.

  Un numero fresco que cuesta 137 s de arranque vale menos que uno de ayer que no cuesta nada.

POR QUE `--no-reabrir` AQUI
  Reabrir una ficha es escribir en el repo. Un proceso desprendido que corre sin que nadie lo
  mire no deberia modificar archivos por su cuenta: el arranque de una sesion no es el momento
  de que aparezcan cambios en `git status` que el architect no pidio. El background solo MIDE;
  reabrir es del runner invocado a mano.

Fail-safe: cualquier excepcion sale con 0 y sin salida. Un hook que rompe el arranque por medir
es peor que no medir.
"""
import json
import os
import subprocess
import sys

REPO_FRAMEWORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNNER = os.path.join(REPO_FRAMEWORK, "nexus", "tools", "verificador_runner.py")
CRUCE = os.path.join(REPO_FRAMEWORK, "nexus", "tools", "cruce_solapes.py")


def main():
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except Exception:
        payload = {}
    cwd = payload.get("cwd") or os.getcwd()

    try:
        sys.path.insert(0, os.path.join(REPO_FRAMEWORK, "nexus", "tools"))
        from evlog import log
    except Exception:
        def log(*a, **k):
            return False

    # precondicion: que haya algo que verificar en ESTE repo (C1: por repo, nunca cross-repo)
    if not os.path.isdir(os.path.join(cwd, "docs", "bugs")) and \
       not os.path.isdir(os.path.join(REPO_FRAMEWORK, "docs", "bugs")):
        log(REPO_FRAMEWORK, actor="verificador_sessionstart", event="verificacion_bg",
            outcome="precondition_absent", detail={"motivo": "sin docs/bugs"})
        return 0

    # DOS caches, un solo disparo: la verificacion de fichas y el cruce de skills. El cruce lee
    # los transcripts (~20 s) y por eso tampoco puede correr en linea en el arranque.
    salida = os.path.join(cwd, ".nexus", "_verificacion.json")
    cmd = [sys.executable, RUNNER, "--repo", cwd, "--no-reabrir", "--salida", salida]
    cmd_skills = [sys.executable, CRUCE, "--salida", os.path.join(cwd, ".nexus", "_skills.json")]
    kw = {}
    if os.name == "nt":
        # DETACHED_PROCESS: el hijo sobrevive al hook y no hereda la consola de la sesion
        kw["creationflags"] = 0x00000008 | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    else:
        kw["start_new_session"] = True
    try:
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         stdin=subprocess.DEVNULL, cwd=cwd, **kw)
        subprocess.Popen(cmd_skills, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         stdin=subprocess.DEVNULL, cwd=REPO_FRAMEWORK, **kw)
        log(REPO_FRAMEWORK, actor="verificador_sessionstart", event="verificacion_bg",
            outcome="fired", detail={"repo": os.path.basename(cwd)})
    except Exception as e:
        log(REPO_FRAMEWORK, actor="verificador_sessionstart", event="verificacion_bg",
            outcome="error", detail={"err": type(e).__name__})
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)          # jamas romper el arranque
