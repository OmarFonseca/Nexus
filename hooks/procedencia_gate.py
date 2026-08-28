#!/usr/bin/env python3
"""
NEXUS framework - gate de PROCEDENCIA de afirmaciones (pieza 1, track exploracion)

Spec: nexus/DESIGN_procedencia-de-afirmaciones.md
Deteccion: nexus/tools/check_procedencia.py. Este hook solo decide QUE HACER.

QUE ATACA
---------
    "Declaran inventarios completos sin barrerlos."
    7 guardas que eran 8 · 5 escritores que eran 13 · 3 fuentes que eran 9.

El agente no miente sobre lo que vio: afirma sobre lo que no busco. La regla
anti-teatro ya lo prohibe en prosa, y la prosa se cumple ~70% (hooks/PROMOTION.md).
Este gate la vuelve mecanica sobre el parte de exploracion.

POLITICA
--------
  parte con afirmacion sin procedencia -> BLOQUEA (exit 2)

Sin asimetria nuevo/preexistente, a diferencia de lexico_guard: un parte se escribe
entero en la tarea que lo crea. No hay legacy que respetar.

FAIL-SAFE
---------
Si el check no puede correr -avisa y deja pasar. Nunca rompe el trabajo por un
problema del instrumento: un guard caido no debe volverse un guard que bloquea.
Ese caso se registra como outcome=error, NO como passed - la diferencia importa
para la propiocepcion.

Input : JSON por stdin (PostToolUse): {tool_name, tool_input, cwd, ...}
Output: exit 2 + stderr = bloquea · exit 0 + JSON = avisa · exit 0 = pasa
"""
import sys, json, os, subprocess, re

_ACTOR = "procedencia_gate"
EDIT_TOOLS = ("Write", "Edit", "MultiEdit")
RE_PARTE = re.compile(r"_parte-[^/\\]*\.ya?ml$", re.IGNORECASE)


def _raiz_framework():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _ev(root, event, outcome, **detail):
    """Evento al log del framework. Fail-safe: si evlog falta, no-op."""
    try:
        tools = os.path.join(_raiz_framework(), "nexus", "tools")
        if tools not in sys.path:
            sys.path.insert(0, tools)
        from evlog import log
        return log(root, actor=_ACTOR, event=event, outcome=outcome,
                   detail=detail or None)
    except Exception:
        return False


def _repo_de(path):
    try:
        r = subprocess.run(["git", "-C", os.path.dirname(path) or ".",
                            "rev-parse", "--show-toplevel"],
                           capture_output=True, timeout=10)
        if r.returncode == 0:
            return r.stdout.decode("utf-8", "replace").strip()
    except Exception:
        pass
    return None


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)

    if data.get("tool_name") not in EDIT_TOOLS:
        sys.exit(0)

    ti = data.get("tool_input") or {}
    path = ti.get("file_path") or ""
    if not path or not RE_PARTE.search(path.replace("\\", "/")):
        sys.exit(0)
    if not os.path.isfile(path):
        sys.exit(0)

    repo = _repo_de(path) or data.get("cwd") or os.getcwd()
    check = os.path.join(_raiz_framework(), "nexus", "tools", "check_procedencia.py")

    if not os.path.isfile(check):
        _ev(repo, "procedencia_check", "precondition_absent", motivo="check ausente")
        sys.exit(0)

    try:
        r = subprocess.run([sys.executable, check, "--json", path],
                           capture_output=True, timeout=30)
        payload = json.loads(r.stdout.decode("utf-8", "replace") or "{}")
    except Exception as e:
        _ev(repo, "procedencia_check", "error", motivo=str(e)[:200])
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext":
                "[procedencia_gate] no se pudo verificar la procedencia (%s). "
                "La edicion sigue; las afirmaciones quedan sin verificar."
                % str(e)[:120]}}))
        sys.exit(0)

    estado = payload.get("estado")

    if estado == "error":
        # El parte no parsea, o falta PyYAML. NO es "limpio" - es no-verificable.
        _ev(repo, "procedencia_check", "error",
            motivo=(payload.get("detalle") or "")[:200])
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext":
                "[procedencia_gate] no verificable: %s"
                % (payload.get("detalle") or "")[:160]}}))
        sys.exit(0)

    fallas = payload.get("fallas") or []
    if not fallas:
        _ev(repo, "procedencia_check", "passed", archivo=os.path.basename(path))
        sys.exit(0)

    _ev(repo, "procedencia_check", "fired", archivo=os.path.basename(path),
        politica="bloquea", n=len(fallas))
    sys.stderr.write(
        "[procedencia_gate] BLOQUEADO - %d afirmacion(es) sin procedencia en %s\n"
        % (len(fallas), os.path.basename(path)))
    for f in fallas[:8]:
        sys.stderr.write("  - %s\n" % f)
    sys.stderr.write(
        "\n  Una afirmacion de CUANTOS / TODOS / NINGUNO exige el comando que la\n"
        "  produjo y su salida. El testimonio localiza; solo el barrido delimita.\n"
        "  Formato en nexus/DESIGN_procedencia-de-afirmaciones.md\n")
    sys.exit(2)


if __name__ == "__main__":
    main()
