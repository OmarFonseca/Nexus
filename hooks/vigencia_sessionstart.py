#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""vigencia_sessionstart.py — al arrancar, decir cuanto se movio el repo desde que NEXUS lo analizo,
de quien, y que flujos y tablas quedaron en duda; y pedir que se corra sentinel.

POR QUE (DESIGN_entrega-equipo.md §3, decision del architect 2026-09-06): "NEXUS debe detectar
automaticamente cuando hay commits del mismo usuario o push de otro usuario, ejecutar sentinel
informando al usuario con la informacion de cambios, y mencionar que es importante mantener NEXUS
al dia". Sentinel clasifica y necesita al modelo; lo que se automatiza es la deteccion y el aviso,
que son mecanicos y gratis. Con git hace `git fetch` (5 s, best-effort) para ver lo de otros; sin
git compara el arbol contra los content_hash del inventario (git es opcional, CORE §13-HE).

QUE HACE
  Si el cwd (o un padre) tiene `.nexus/` con ancla: calcula `nexus/tools/vigencia.py` y, si el
  conocimiento no esta al dia, inyecta el aviso como contexto y deja `.nexus/_vigencia.json` para
  que `knowledge_first.py` lo repita en una linea por prompt. Al dia -> borra el marcador y calla.

QUE NO HACE
  No corre sentinel ni re-extrae. No bloquea el arranque: tope de 12 s en total, y cualquier
  excepcion -> exit 0 sin salida.

Input : JSON por stdin (SessionStart): {cwd, source, ...}
Output: JSON hookSpecificOutput.additionalContext si hay aviso; si no, nada.
"""
import json
import os
import subprocess
import sys

_ACTOR = "vigencia_sessionstart"
TIMEOUT_S = 12
PRESUPUESTO_CHARS = 900
MARCADOR = "_vigencia.json"


def _ev(root, event, outcome, **detail):
    try:
        base = os.path.dirname(os.path.abspath(__file__))
        for _ in range(5):
            cand = os.path.join(base, "nexus", "tools")
            if os.path.isdir(cand):
                if cand not in sys.path:
                    sys.path.insert(0, cand)
                from evlog import log
                return log(root, actor=_ACTOR, event=event, outcome=outcome, detail=detail or None)
            base = os.path.dirname(base)
    except Exception:
        pass
    return False


def raiz_framework():
    return os.environ.get("NEXUS_CLAUDE_DIR") or os.path.join(os.path.expanduser("~"), ".claude")


def find_nexus(cwd):
    d = os.path.abspath(cwd or os.getcwd())
    for _ in range(25):
        if os.path.isdir(os.path.join(d, ".nexus")):
            return d
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
    return None


def medir(repo):
    tool = os.path.join(raiz_framework(), "nexus", "tools", "vigencia.py")
    if not os.path.isfile(tool):
        return None
    p = subprocess.run([sys.executable, tool, repo, "--json"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=TIMEOUT_S)
    return json.loads(p.stdout)


def texto_de(v):
    sys.path.insert(0, os.path.join(raiz_framework(), "nexus", "tools"))
    import vigencia as vg
    return vg.texto(v)


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    cwd = data.get("cwd") or os.getcwd()
    try:
        repo = find_nexus(cwd)
        if not repo:
            sys.exit(0)
        # En el clon del framework no hay vigencia que medir: lo que importa al architect son las
        # solicitudes de perfil que los repos de esta maquina dejaron (DESIGN_entrega-equipo.md §1.2).
        if os.path.isfile(os.path.join(repo, "nexus", "CORE.md")):
            try:
                sys.path.insert(0, os.path.join(repo, "nexus", "tools"))
                import solicitud as so
                linea = so.resumen()
            except Exception:
                linea = None
            if linea:
                print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": linea}}))
            sys.exit(0)
        marcador = os.path.join(repo, ".nexus", MARCADOR)
        v = medir(repo)
        if not v or not v.get("ok"):
            _ev(repo, "vigencia", "precondition_absent", motivo=(v or {}).get("motivo", "sin medida"))
            sys.exit(0)
        if v.get("al_dia"):
            if os.path.isfile(marcador):
                os.remove(marcador)
            _ev(repo, "vigencia", "passed", motivo="al_dia")
            sys.exit(0)
        ctx = texto_de(v)
        if len(ctx) > PRESUPUESTO_CHARS:
            ctx = ctx[:PRESUPUESTO_CHARS]
        resumen = {"total": v.get("total"), "vcs": v.get("vcs"), "archivos": len(v.get("archivos") or []),
                   "commits": v.get("commits"), "afectados": v.get("afectados"),
                   "linea": ctx.splitlines()[0][:200]}
        with open(marcador, "w", encoding="utf-8") as f:
            json.dump(resumen, f, ensure_ascii=False)
        _ev(repo, "vigencia", "fired", total=v.get("total"), vcs=v.get("vcs"),
            archivos=len(v.get("archivos") or []))
    except Exception:
        sys.exit(0)
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": ctx}}))
    sys.exit(0)


if __name__ == "__main__":
    main()
