#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""app_instalada.py — que version de NEXUS Desktop hay en esta maquina, y si alcanza la minima
que el framework exige (`nexus/requisitos.yaml#app_min`).

POR QUE (DESIGN_entrega-equipo.md §4, medido el 2026-09-05): la app instalada era la 0.1.0, sin la
guarda ni el esquema nuevos; `nexus-prepare` la invocaba para indexar, ella se negaba en silencio
(T-31) y la Regla 0 quedaba generica sin que nadie dijera por que. Un framework que depende de la
app tiene que decir que version necesita, y comprobarla ANTES de correr.

COMO SABE LA VERSION
  1. `app.exe --version` (la app la imprime desde su Cargo.toml). El ejecutable se busca en
     NEXUS_APP_EXE, luego en `C:/Program Files/NEXUS Desktop/app.exe` (instalacion por MSI).
  2. Si no hay ejecutable: `meta.app_version` del indice de maquina (lo escribe la ultima app que
     indexo). Es una lectura vieja y se dice.

uso:
  python app_instalada.py            -> JSON {instalada, minima, cumple, fuente}
  python app_instalada.py --exigir   -> codigo 1 y mensaje si no cumple (lo usa prepare P.1b)
"""
import argparse
import json
import os
import sqlite3
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTAS_APP = [os.path.join(os.environ.get("ProgramFiles", "C:/Program Files"), "NEXUS Desktop", "app.exe"),
             os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "NEXUS Desktop", "app.exe")]


def _tupla(v):
    return tuple(int(x) for x in str(v).lstrip("v").split(".") if x.isdigit())


def requisitos(raiz=None):
    ruta = os.path.join(raiz or RAIZ, "requisitos.yaml")
    try:
        import yaml
        return yaml.safe_load(open(ruta, encoding="utf-8")) or {}
    except Exception:
        return {}


def ruta_app():
    r = os.environ.get("NEXUS_APP_EXE")
    if r and os.path.isfile(r):
        return r
    for c in RUTAS_APP:
        if os.path.isfile(c):
            return c
    return None


def version_instalada(raiz=None):
    """(version, fuente). Primero la app; si no hay, la ultima que dejo el indice."""
    exe = ruta_app()
    if exe:
        cmd = [sys.executable, exe] if exe.lower().endswith(".py") else [exe]
        try:
            p = subprocess.run(cmd + ["--version"], capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=15)
            d = json.loads(p.stdout.strip() or "{}")
            if d.get("version"):
                return str(d["version"]), "app.exe --version"
        except Exception:
            pass
    ruta = os.path.join(raiz or RAIZ, ".indice", "indice.sqlite")
    if os.path.isfile(ruta):
        try:
            con = sqlite3.connect("file:%s?mode=ro" % ruta.replace("\\", "/"), uri=True)
            fila = con.execute("SELECT valor FROM meta WHERE clave = 'app_version'").fetchone()
            con.close()
            if fila and fila[0]:
                return str(fila[0]), "indice (ultima app que indexo)"
        except Exception:
            pass
    return None, "sin app ni indice"


def estado(raiz=None):
    req = requisitos(raiz)
    minima = str(req.get("app_min") or "0.0.0")
    inst, fuente = version_instalada(raiz)
    cumple = bool(inst) and _tupla(inst) >= _tupla(minima)
    return {"instalada": inst, "minima": minima, "cumple": cumple, "fuente": fuente,
            "mensaje": None if cumple else (
                "NEXUS Desktop %s instalada y el framework exige %s: actualiza la app (banda de "
                "Actualizaciones, o el MSI del feed del equipo) antes de correr el pipeline" % (inst or "no encontrada", minima))}


def main():
    ap = argparse.ArgumentParser(description="version de NEXUS Desktop instalada vs la minima exigida")
    ap.add_argument("--exigir", action="store_true", help="codigo 1 si no cumple")
    a = ap.parse_args()
    e = estado()
    print(json.dumps(e, ensure_ascii=False, indent=1))
    return 0 if (e["cumple"] or not a.exigir) else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
