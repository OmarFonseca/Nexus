#!/usr/bin/env python3
"""
nexus-anclaje · PostToolUse tracker  (pieza 1 — ENFORCE)

Mantiene `archivos_tocados` en <repo>/.nexus/_task_contract.json de forma
determinística — lo actualiza el HARNESS tras cada Edit/Write, no el modelo
(que se quedaría stale: justo el rot que combatimos).

Input : JSON por stdin (PostToolUse): {tool_name, tool_input, cwd, ...}
Output: ninguno (no inyecta contexto). Atomic write del contrato.
Matcher recomendado en settings.json: "Edit|Write|MultiEdit|NotebookEdit".
"""
import sys, json, os, tempfile

EDIT_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")

_ACTOR = "track_touched"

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

def repo_log(cwd=None):
    """Raiz donde vive el log, para poder registrar TAMBIEN las salidas tempranas — que ocurren
    antes de localizar el contrato y por lo tanto antes de conocer su root."""
    d = os.path.abspath(cwd or os.getcwd())
    for _ in range(25):
        if os.path.isdir(os.path.join(d, ".nexus")):
            return d
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
    return None

def _salir(root, outcome, motivo):
    """Toda salida pasa por aca. Antes el hook definia _ev y NUNCA lo llamaba: 0 eventos en
    el log, y W4 lo daba por instrumentado porque busca el string 'evlog' en el archivo.
    Instrumentacion presente y muerta es indistinguible de un hook muerto."""
    if root:
        _ev(root, "contrato_touched", outcome, motivo=motivo)
    sys.exit(0)

def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        _salir(repo_log(), "error", "stdin_ilegible")
    if data.get("tool_name") not in EDIT_TOOLS:
        _salir(repo_log(data.get("cwd")), "precondition_absent", "no_es_edicion")
    ti = data.get("tool_input", {}) or {}
    fp = ti.get("file_path") or ti.get("notebook_path")
    if not fp:
        _salir(repo_log(data.get("cwd")), "precondition_absent", "sin_file_path")

    # localizar el contrato hacia arriba desde cwd
    d = os.path.abspath(data.get("cwd") or os.getcwd())
    cpath = None
    for _ in range(25):
        cand = os.path.join(d, ".nexus", "_task_contract.json")
        if os.path.isfile(cand):
            cpath = cand
            root = d
            break
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
    if not cpath:
        _salir(repo_log(data.get("cwd")), "precondition_absent", "sin_contrato")

    try:
        with open(cpath, encoding="utf-8") as f:
            contract = json.load(f)
    except Exception:
        _salir(root, "error", "contrato_no_parsea")
    if not contract.get("active"):
        # H-02 literal: el hook corre y sale porque su precondicion esta apagada. Sin este
        # evento, "contrato inactivo" y "hook muerto" se leen igual desde el log.
        _salir(root, "precondition_absent", "contrato_inactivo")

    rel = os.path.relpath(os.path.normpath(
        fp if os.path.isabs(fp) else os.path.join(root, fp)), root).replace("\\", "/")
    touched = contract.get("archivos_tocados") or []
    if rel not in touched:
        touched.append(rel)
        contract["archivos_tocados"] = touched
        # atomic write
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(cpath), suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(contract, f, ensure_ascii=False, indent=2)
            os.replace(tmp, cpath)
        except Exception:
            try:
                os.unlink(tmp)
            except Exception:
                pass
            _salir(root, "error", "escritura_fallida")
        _salir(root, "fired", "archivo_agregado")
    _salir(root, "passed", "archivo_ya_registrado")

if __name__ == "__main__":
    main()
