#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""consulta_gate.py — primero el indice, despues el codigo, nunca al reves.

POR QUE (DESIGN_entrega-equipo.md §2, decision del architect 2026-09-06): "NEXUS si debe contestar
lo que sea del repo una vez que se corre el pipeline". El indice responde donde esta, quien lo usa,
que se rompe, que sabemos de la tabla, que riesgos hay, que se decidio; el POR QUE se lee en el
codigo que el indice senala. Lo que se garantiza es el ORDEN. Como prosa (Regla 0, hook de
arranque, recordatorio por prompt) se obedecia 3 de 6 veces (medido, spring_petclinic). Un
candado es lo unico que garantiza algo.

DOS EVENTOS, UN SCRIPT
  PreToolUse Grep|Glob : en un repo INDEXADO, el primer barrido del turno se NIEGA si en ese turno
                         no hubo ninguna llamada a `indice_consulta.py`. El mensaje trae los
                         comandos de la Regla 0 ya armados (`regla_cero.py`): se copian y se sigue.
                         Despues de una consulta, el resto del turno es libre.
  PostToolUse Bash     : si el comando fue una consulta al indice, lo anota en el turno.
  El turno lo abre `knowledge_first.py` (UserPromptSubmit) escribiendo `.nexus/_turno.json`.

ESCOTILLAS (declaradas, no escondidas)
  - modo `avisar` en `.nexus/_state.yaml#consulta_primero` (default `deny`): no bloquea, registra.
  - el prompt trae «sin indice»/«sin índice»: knowledge_first marca el turno libre.
  - la consulta devolvio `n: 0` o `huecos`: cuenta como consulta (no se exige insistir).
  - `Read` no se gatea: abrir el archivo que el indice cito es lo correcto.
  - proyecto no indexado o indice ilegible: el guard no opina (nada que consultar).
Fail-OPEN ante cualquier excepcion: un candado roto no puede dejar a nadie sin trabajar.
"""
import json
import os
import sqlite3
import subprocess
import sys

_ACTOR = "consulta_gate"
MARCADOR = "_turno.json"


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


def project_id(repo):
    base = os.path.basename(repo.rstrip("\\/")).lower()
    return "".join(c if (c.isalnum() or c == "_") else "_" for c in base)


def indexado(pid):
    ruta = os.path.join(raiz_framework(), "nexus", ".indice", "indice.sqlite")
    if not os.path.isfile(ruta):
        return False
    try:
        con = sqlite3.connect("file:%s?mode=ro" % ruta.replace("\\", "/"), uri=True)
        fila = con.execute("SELECT legible FROM proyectos WHERE project_id = ?", (pid,)).fetchone()
        con.close()
        return bool(fila and fila[0] == 1)
    except Exception:
        return False


def modo(repo):
    """`deny` (default) o `avisar`, leido del texto de _state.yaml sin parsear YAML entero."""
    try:
        with open(os.path.join(repo, ".nexus", "_state.yaml"), encoding="utf-8", errors="replace") as f:
            for l in f:
                if l.startswith("consulta_primero:"):
                    v = l.split(":", 1)[1].strip().strip("'\"").lower()
                    return "avisar" if v == "avisar" else "deny"
    except OSError:
        pass
    return "deny"


def leer_turno(repo):
    try:
        with open(os.path.join(repo, ".nexus", MARCADOR), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def escribir_turno(repo, t):
    try:
        with open(os.path.join(repo, ".nexus", MARCADOR), "w", encoding="utf-8") as f:
            json.dump(t, f)
    except OSError:
        pass


def comandos(pid):
    """Los comandos de la Regla 0 armados para este proyecto. El script es el del framework donde
    vive este hook (una sola fuente, B62); el indice que consulta sale de NEXUS_CLAUDE_DIR."""
    fallback = "python ~/.claude/nexus/tools/indice_consulta.py --buscar \"terminos sueltos\""
    aqui = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    script = os.path.join(aqui, "nexus", "tools", "regla_cero.py")
    if not os.path.isfile(script):
        script = os.path.join(raiz_framework(), "nexus", "tools", "regla_cero.py")
    try:
        p = subprocess.run([sys.executable, script, pid, "--formato", "comandos"], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=8)
        return p.stdout.strip() or fallback
    except Exception:
        return fallback


def dentro_del_repo(ruta, repo):
    if not ruta:
        return True   # sin path, Grep/Glob barren el cwd, que esta dentro
    try:
        a = os.path.abspath(ruta).replace("\\", "/").lower()
        return a.startswith(os.path.abspath(repo).replace("\\", "/").lower())
    except Exception:
        return True


def out_deny(reason):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                             "permissionDecisionReason": reason}}, ensure_ascii=False))
    sys.exit(0)


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    try:
        evento = data.get("hook_event_name") or ""
        tool = data.get("tool_name") or ""
        ti = data.get("tool_input") or {}
        repo = find_nexus(data.get("cwd"))
        if not repo:
            sys.exit(0)
        if evento == "PostToolUse" or tool == "Bash":
            cmd = ti.get("command") or ""
            if "indice_consulta.py" in cmd:
                t = leer_turno(repo)
                t["consultas"] = int(t.get("consultas") or 0) + 1
                escribir_turno(repo, t)
                _ev(repo, "consulta_gate", "passed", motivo="consulta_registrada")
            sys.exit(0)
        if tool not in ("Grep", "Glob"):
            sys.exit(0)
        pid = project_id(repo)
        if not indexado(pid):
            _ev(repo, "consulta_gate", "precondition_absent", motivo="no_indexado", project_id=pid)
            sys.exit(0)
        if not dentro_del_repo(ti.get("path"), repo):
            sys.exit(0)
        t = leer_turno(repo)
        if t.get("libre") or int(t.get("consultas") or 0) > 0:
            sys.exit(0)
        if modo(repo) == "avisar":
            _ev(repo, "consulta_gate", "fired", motivo="avisar_sin_consulta", tool=tool)
            sys.exit(0)
        t["negadas"] = int(t.get("negadas") or 0) + 1
        escribir_turno(repo, t)
        _ev(repo, "consulta_gate", "fired", motivo="deny_sin_consulta", tool=tool, negadas=t["negadas"])
        out_deny("consulta-primero: este repo tiene su conocimiento indexado y en este turno no lo "
                 "consultaste. Primero el indice, despues el codigo (Regla 0). Copia uno de estos y "
                 "sigue; si el indice no tiene lo que buscas (n: 0 o huecos), el %s queda libre:\n%s\n"
                 "Escotilla: escribe «sin indice» en tu mensaje si de verdad no aplica."
                 % (tool, comandos(pid)))
    except SystemExit:
        raise
    except Exception:
        sys.exit(0)


if __name__ == "__main__":
    main()
