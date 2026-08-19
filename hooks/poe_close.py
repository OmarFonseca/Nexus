#!/usr/bin/env python3
"""SessionEnd — cierre del POE (NEXUS-poe.md §C).

Apaga los contratos de tarea activos y avisa si el handoff quedo mas viejo que el ultimo
commit. Fail-safe: cualquier excepcion sale 0 y en silencio; este hook nunca entorpece
el cierre de una sesion.
"""
import json
import os
import subprocess
import sys


def repo_root(cwd):
    try:
        r = subprocess.run(["git", "-C", cwd, "rev-parse", "--show-toplevel"],
                           capture_output=True, text=True, timeout=10)
        return r.stdout.strip() if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def apagar_contratos(nexus_dir):
    apagados = []
    for nombre in os.listdir(nexus_dir):
        if not (nombre.startswith("_task_contract") and nombre.endswith(".json")):
            continue
        ruta = os.path.join(nexus_dir, nombre)
        try:
            with open(ruta, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            continue
        if data.get("active") is not True:
            continue
        data["active"] = False
        tmp = ruta + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, ruta)          # atomico: nunca deja el contrato a medio escribir
        apagados.append(nombre)
    return apagados


def handoff_viejo(repo, nexus_dir):
    handoff = os.path.join(nexus_dir, "_handoff.md")
    if not os.path.isfile(handoff):
        return "no existe .nexus/_handoff.md"
    try:
        r = subprocess.run(["git", "-C", repo, "log", "-1", "--format=%ct"],
                           capture_output=True, text=True, timeout=10)
        if r.returncode != 0 or not r.stdout.strip():
            return None
        if os.path.getmtime(handoff) < int(r.stdout.strip()):
            return ".nexus/_handoff.md es mas viejo que el ultimo commit"
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    return None


_ACTOR = "poe_close"

def _ev(root, event, outcome, **detail):
    """Evento al log del framework (track PROPIOCEPCION). Fail-safe: si falta, no-op."""
    try:
        base = os.path.dirname(os.path.abspath(__file__))
        for _ in range(5):
            cand = os.path.join(base, "nexus", "tools")
            if os.path.isdir(cand):
                if cand not in sys.path:
                    sys.path.insert(0, cand)
                from evlog import log
                return log(root, actor=_ACTOR, event=event, outcome=outcome,
                           detail=detail or None)
            base = os.path.dirname(base)
    except Exception:
        pass
    return False

def main():
    try:
        raw = sys.stdin.read()
    except Exception:
        return 0
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except ValueError:
        payload = {}

    cwd = payload.get("cwd") or os.getcwd()
    repo = repo_root(cwd)
    if not repo:
        return 0
    _ev(repo, "cierre_de_sesion", "fired")
    nexus_dir = os.path.join(repo, ".nexus")
    if not os.path.isdir(nexus_dir):
        return 0

    avisos = []
    apagados = apagar_contratos(nexus_dir)
    if apagados:
        avisos.append("contratos apagados: %s" % ", ".join(apagados))
    viejo = handoff_viejo(repo, nexus_dir)
    if viejo:
        avisos.append("%s — el cierre del POE pide actualizarlo (NEXUS-poe C.2)" % viejo)

    if avisos:
        print("[NEXUS cierre] " + " | ".join(avisos))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
