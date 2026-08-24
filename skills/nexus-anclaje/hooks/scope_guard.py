#!/usr/bin/env python3
"""
nexus-anclaje · PreToolUse scope-guard  (pieza 1 — ENFORCE)

Lee <repo>/.nexus/_task_contract.json y DENIEGA tool calls que escapan el scope
de la tarea activa. Frontera honesta (§2.6):
  - Edit/Write/MultiEdit/NotebookEdit  -> airtight: compara tool_input.file_path
    contra scope_in/scope_out.
  - Bash                               -> enforced para señales de escritura
    DETECTABLES (sed -i, >, tee, cp/mv/rm, git checkout/restore, open('w'), ...);
    best-effort para ofuscación arbitraria (un hook no parsea shell completo).
    Política para tarea scoped: forzar que toda edición pase por Edit/Write.

Fail-OPEN cuando no hay contrato activo (no interferir fuera de tarea scoped).
Fail-CLOSED dentro de tarea scoped para escrituras detectables.

Input : JSON por stdin (PreToolUse): {tool_name, tool_input, cwd, ...}
Output: exit 0 sin salida = no opinar (defer a permisos normales);
        exit 0 + JSON permissionDecision:"deny" = bloquear.
"""
import sys, json, os, fnmatch, re

_ACTOR = "scope_guard"
# Las 4 puertas de intencion (nexus/GUIA-PUERTAS.md). Enum cerrado: una quinta puerta seria
# senal de que el proposito de la tarea no esta bien acotado, no de que falte una categoria.
PUERTAS_VALIDAS = ("roto", "construir", "entender", "revisar")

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

def out_allow(root=None, motivo="in_scope"):
    # sin salida -> el guard no abre puertas, solo agrega bloqueos (defer)
    if root:
        _ev(root, "edit_gate", "precondition_absent" if motivo == "sin_contrato" else "passed",
            motivo=motivo)
    sys.exit(0)

def out_deny(reason, root=None):
    if root:
        _ev(root, "edit_gate", "fired", motivo=reason[:80])
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason}}))
    sys.exit(0)

def load_contract(cwd):
    d = os.path.abspath(cwd or os.getcwd())
    for _ in range(25):
        p = os.path.join(d, ".nexus", "_task_contract.json")
        if os.path.isfile(p):
            try:
                with open(p, encoding="utf-8") as f:
                    return json.load(f), d
            except Exception:
                # contrato presente pero ilegible: NO fail-open silencioso (F5 #22)
                return "CORRUPT", d
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
    return None, None

def rel_of(path, root):
    if not os.path.isabs(path):
        path = os.path.join(root, path)
    try:
        r = os.path.relpath(os.path.normpath(path), root)
    except ValueError:
        r = path
    return r.replace("\\", "/")

def matches(rel, globs):
    for g in globs:
        g = g.replace("\\", "/")
        if fnmatch.fnmatch(rel, g) or fnmatch.fnmatch(rel, g.rstrip("/") + "/*"):
            return True
    return False

# señales de ESCRITURA de archivos en un comando Bash (deny dentro de tarea scoped)
WRITE_SIG = re.compile(
    r"((?:^|[\s\d])>>?\s*\S|\btee\b|\bsed\b\s+-i|\bperl\b\s+-i|\bcp\b|\bmv\b|\brm\b|\bmkdir\b|"
    r"\btouch\b|\bdd\b|\bchmod\b|\bchown\b|\btruncate\b|"
    r"\bgit\s+(checkout|restore|reset|clean|add|commit|rm|mv|apply|stash)\b|"
    r"open\([^)]*['\"][wax]|\.write\(|\.writelines\(|Set-Content|Out-File|Add-Content)"
)

def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        out_allow()
    contract, root = load_contract(data.get("cwd"))
    if contract == "CORRUPT":
        ti0 = data.get("tool_input", {}) or {}
        fp0 = (ti0.get("file_path") or ti0.get("notebook_path") or "").replace("\\", "/")
        if data.get("tool_name") in ("Edit", "Write", "MultiEdit") and fp0.endswith("_task_contract.json"):
            out_allow()  # permitir reparar el contrato
        out_deny("scope-guard: .nexus/_task_contract.json esta CORRUPTO (JSON invalido) - "
                 "no puedo evaluar el scope. Arregla el contrato (o desactivalo con "
                 "\"active\": false) y reintenta.")
    # `puerta` fuera del enum: el typo muere donde nace. El schema del contrato vivia solo en
    # prosa (SKILL.md) y NADIE lo validaba — scope_guard miraba sintaxis (CORRUPT) y nunca
    # contenido, asi que `"puerta": "rotoo"` parseaba bien y dejaba a parte_bug_guard MUDO,
    # con su silencio indistinguible del de un guard sano. Se valida solo si el campo esta
    # PRESENTE: los contratos anteriores a 2026-08-24 no lo tienen y siguen siendo validos.
    if isinstance(contract, dict) and contract.get("puerta") is not None:
        p = str(contract.get("puerta")).strip().lower()
        if p not in PUERTAS_VALIDAS:
            ti0 = data.get("tool_input", {}) or {}
            fp0 = (ti0.get("file_path") or ti0.get("notebook_path") or "").replace("\\", "/")
            if (data.get("tool_name") in ("Edit", "Write", "MultiEdit")
                    and fp0.endswith("_task_contract.json")):
                out_allow()          # misma escotilla que CORRUPT: dejar reparar el contrato
            out_deny("scope-guard: `puerta` invalida en .nexus/_task_contract.json: %r. "
                     "Valores aceptados: %s (ver nexus/GUIA-PUERTAS.md). Un valor fuera del "
                     "enum deja mudos a los guards que lo leen, y un guard mudo parece sano."
                     % (contract.get("puerta"), " | ".join(PUERTAS_VALIDAS)), root)

    if not contract or not contract.get("active"):
        out_allow(root, "sin_contrato")  # sin tarea scoped activa -> el guard no opina

    tool = data.get("tool_name", "")
    ti = data.get("tool_input", {}) or {}
    scope_in = contract.get("scope_in") or []
    scope_out = contract.get("scope_out") or []
    task = contract.get("task", "?")

    if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        fp = ti.get("file_path") or ti.get("notebook_path") or ""
        if not fp:
            out_allow()
        rel = rel_of(fp, root)
        if scope_out and matches(rel, scope_out):
            out_deny(f"scope-guard: '{rel}' está en scope_out del contrato. "
                     f"Tarea: {task}. Pedí expansión de scope (con confirmación) o usá otro archivo.")
        if scope_in and not matches(rel, scope_in):
            out_deny(f"scope-guard: '{rel}' fuera de scope_in {scope_in}. "
                     f"Tarea: {task}. Si de verdad hace falta, expandí scope con confirmación del architect.")
        out_allow()

    if tool == "Bash":
        if contract.get("bash_write_policy", "block_in_scoped") != "block_in_scoped":
            out_allow()
        cmd = ti.get("command", "") or ""
        if WRITE_SIG.search(cmd):
            out_deny("scope-guard: Bash con capacidad de escritura de archivos bloqueado en tarea "
                     "scoped — toda edición debe pasar por Edit/Write (que el guard sí acota). "
                     f"Tarea: {task}. Escotilla: pedí al architect expandir scope o poner "
                     f"bash_write_policy:off. cmd: {cmd[:90]}")
        out_allow()  # Bash de solo-ejecución/lectura (tests, build, git status, grep): permitido

    out_allow()

if __name__ == "__main__":
    main()
