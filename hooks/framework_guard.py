#!/usr/bin/env python3
"""
NEXUS - PreToolUse - guard de framework_authority (CORE 3)

QUE PROBLEMA RESUELVE. CORE 3 declara `framework_authority: architect explicito` sobre
`~/.claude/nexus/*` y `~/.claude/skills/nexus-*/`. Esa autoridad estaba escrita y no la hacia
cumplir nada: el unico guard de escritura, scope_guard, solo actua dentro de un contrato de
tarea y mide rutas relativas al proyecto. Resultado medido: desde una sesion de cualquier
proyecto se podia escribir en el framework, y el default del modelo ante un hueco es ofrecerse
a taparlo ("te agrego el perfil de stack que falta"). Eso no se corrige quitando texto de las
skills - no esta escrito en ninguna, es emergente. Se corrige contradiciendolo en el momento
exacto en que ocurre, que es lo que hace este hook.

El mensaje de denegacion NO es un regano: es la instruccion de que hacer en su lugar. Un guard
que solo bloquea deja al modelo sin salida y lo empuja a rodearlo.

UNIVERSO QUE CUBRE (doctrina del framework: todo detector declara lo que ve y lo que no)
  CUBRE   Edit / Write / MultiEdit / NotebookEdit con destino bajo las rutas del framework.
          Bash con destino de escritura EXTRAIBLE, reusando el detector ya probado de
          proyecto_gate (redirecciones, tee, sed -i, dd of=, cmdlets de PowerShell).
  NO CUBRE Escritura ofuscada en Bash (cp, mv, python -c, interpretes arbitrarios). Es
          fail-open deliberado: un guard que bloquea de mas se desactiva por frustracion, y
          un guard desactivado enforza 0%.
  NO CUBRE Al usuario editando el framework con su editor. Eso no pasa por un tool call.
          Esa capa es el manifiesto de integridad (engine.py verify) y las politicas
          administradas, no este hook.

ARMING. Inerte cuando la sesion corre DENTRO del repo del framework: sin eso bloquearia el
trabajo legitimo sobre NEXUS, incluido el de este propio archivo. La frontera es el cwd, no una
lista de rutas permitidas, porque la lista se desactualiza y el cwd no.

Input : JSON por stdin {tool_name, tool_input, cwd, ...}
Output: exit 0 sin salida = no opinar. exit 0 + JSON deny = bloquear.
"""
import json
import os
import sys
from pathlib import Path

_ACTOR = "framework_guard"
GUARDED_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
CLAUDE_DIR = Path.home() / ".claude"

# Lo que gobierna framework_authority (CORE 3). skills/ se filtra por prefijo `nexus`:
# una skill del equipo que no sea de NEXUS no la gobierna esta autoridad.
SUBDIRS = ("nexus", "hooks", "skills")

MENSAJE = (
    "framework-guard: '{rel}' pertenece al framework NEXUS, no a este proyecto.\n"
    "\n"
    "Un hueco del framework (familia sin perfil, skill que falta, regla que no cubre el caso) "
    "no se corrige aqui: se REPORTA con su evidencia y se SOLICITA.\n"
    "\n"
    "  1. Termina lo que estabas haciendo en este proyecto.\n"
    "  2. Corre /nexus-solicitar para registrar el hueco con el contexto ya medido.\n"
    "\n"
    "No propongas el cambio ni lo disenes: el framework lo mantiene el architect y viaja por "
    "su propio canal (CORE 3, framework_authority)."
)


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


def _bash_targets(cmd):
    """Reusa el extractor de proyecto_gate: mismo problema, ya resuelto y ya probado."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from proyecto_gate import bash_write_targets
        return bash_write_targets(cmd)
    except Exception:
        return []


def ruta_de_framework(destino, cwd):
    """Devuelve la ruta relativa al framework si el destino cae bajo su autoridad, o None."""
    try:
        p = Path(destino)
        if not p.is_absolute():
            p = Path(cwd or ".") / p
        p = Path(os.path.normpath(str(p)))
        rel = p.relative_to(CLAUDE_DIR)          # ValueError si esta fuera
    except Exception:
        return None
    partes = rel.parts
    if not partes or partes[0] not in SUBDIRS:
        return None
    if partes[0] == "skills":
        # Solo las skills de NEXUS. Una skill propia del equipo no la gobierna esta autoridad.
        if len(partes) < 2 or not partes[1].startswith("nexus"):
            return None
    return rel.as_posix()


def dentro_del_framework(cwd):
    """La sesion trabaja sobre el framework mismo: el guard queda inerte."""
    try:
        Path(os.path.normpath(os.path.abspath(cwd or "."))).relative_to(CLAUDE_DIR)
        return True
    except Exception:
        return False


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)                              # entrada ilegible -> no opinar

    cwd = data.get("cwd") or os.getcwd()
    if dentro_del_framework(cwd):
        sys.exit(0)

    tool = data.get("tool_name", "")
    ti = data.get("tool_input") or {}

    destinos = []
    if tool in GUARDED_TOOLS:
        d = ti.get("file_path") or ti.get("notebook_path")
        if d:
            destinos.append(d)
    elif tool == "Bash":
        destinos = _bash_targets(ti.get("command", "") or "")
    if not destinos:
        sys.exit(0)

    for d in destinos:
        rel = ruta_de_framework(d, cwd)
        if rel:
            _ev(cwd, "deny", "blocked", path=rel, tool=tool)
            print(json.dumps({"hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": MENSAJE.format(rel=rel)}}))
            sys.exit(0)
    sys.exit(0)


if __name__ == "__main__":
    main()
