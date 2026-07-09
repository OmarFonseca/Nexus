#!/usr/bin/env python3
"""
NEXUS · PreToolUse — gate PROYECTO.md  (enforcement del nivel PROYECTO, CORE ciclo §6.3)

Bloquea Write/Edit de CODIGO DE PRODUCTO cuando el repo tiene un PROYECTO.md que NO
esta aprobado (BORRADOR / placeholder / ilegible). Implementa el gate "no se escribe
codigo de producto hasta que PROYECTO.md este aprobado por Omar".

ARMING = opt-in por presencia del charter:
  - PROYECTO.md AUSENTE en el arbol -> gate INERTE (allow). No molesta a ningun repo
    que no adopto el protocolo. (Deliberado: arming por ".nexus presente" bloquearia el
    propio framework repo, que tiene .nexus pero no PROYECTO.md.)
  - PROYECTO.md presente + Estado != APROBADO -> DENY sobre codigo de producto.
  - PROYECTO.md presente + Estado APROBADO -> allow.

Bias de diseno: falso-positivo (bloquear algo legitimo) es el peor fallo -> el usuario
desactiva el gate por frustracion. Ante duda -> ALLOW. Se bloquea SOLO fuente de codigo
inequivoca; docs, tests, config, .nexus/, el propio charter y el framework: siempre allow.

Input : JSON por stdin: {tool_name, tool_input, cwd, ...}
Output: exit 0 sin salida = no opinar (defer). exit 0 + JSON deny = bloquear.
Frontera honesta (v1): airtight en Edit/Write/MultiEdit/NotebookEdit. Bash con `>` a
producto NO lo cubre este gate (lo cubre scope_guard cuando hay contrato de tarea activo).
"""
import sys, json, os, re

GUARDED_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")

# Extensiones de CODIGO DE PRODUCTO (lista de inclusion — se bloquea solo esto)
CODE_EXT = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".mjs", ".cjs", ".go", ".rs", ".java",
    ".rb", ".php", ".c", ".cc", ".cpp", ".cxx", ".h", ".hpp", ".hh", ".cs",
    ".kt", ".kts", ".swift", ".scala", ".m", ".mm", ".vue", ".svelte", ".dart",
    ".ex", ".exs", ".clj", ".erl", ".lua", ".r", ".jl",
}
# Config/serializacion que NO es logica de producto -> excluir aunque tenga codigo alrededor
CONFIG_EXT = {
    ".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf", ".lock",
    ".env", ".properties", ".xml",
}
DOC_EXT = {".md", ".mdx", ".txt", ".rst", ".adoc"}

# Marcadores de path que SIEMPRE se permiten (dueno propio o no-producto)
def is_excluded(rel):
    r = rel.lower()
    base = os.path.basename(r)
    # charter y artefactos de la jerarquia (deben poder editarse para arreglarse)
    if base in ("proyecto.md", "open_questions.md", "claude.md"):
        return True
    if base.startswith("plan-") or base.startswith("_plan-"):
        return True
    # arboles no-producto
    parts = r.split("/")
    for seg in parts:
        if seg in (".nexus", ".nexus_preview", ".git", ".github", "node_modules",
                   ".claude", "hooks", "skills", "__pycache__", "__tests__",
                   "test", "tests", "spec", "specs", ".venv", "venv", "dist", "build"):
            return True
    # tests por nombre de archivo
    if (base.startswith("test_") or base.endswith("_test.py") or ".test." in base
            or ".spec." in base or base.endswith("_spec.rb")):
        return True
    # dotfiles de config
    if base.startswith("."):
        return True
    return False

def is_product_code(rel):
    if is_excluded(rel):
        return False
    ext = os.path.splitext(rel)[1].lower()
    if ext in DOC_EXT or ext in CONFIG_EXT:
        return False
    return ext in CODE_EXT  # ambiguo/sin-ext -> False (fail-open)

def find_charter(cwd):
    """Sube desde cwd buscando PROYECTO.md. Devuelve (path_charter, root) o (None, None)."""
    d = os.path.abspath(cwd or os.getcwd())
    for _ in range(25):
        p = os.path.join(d, "PROYECTO.md")
        if os.path.isfile(p):
            return p, d
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
    return None, None

# Estado APROBADO: linea 'Estado:' con APROBADO/APPROVED y sin el placeholder literal.
APPROVED_RE = re.compile(r"estado\s*:\s*.*\b(aprobado|approved)\b", re.IGNORECASE)
PLACEHOLDER_RE = re.compile(r"\[\s*borrador\s*\|\s*aprobado\s*\]|\[\s*borrador\s*\|\s*approved\s*\]",
                            re.IGNORECASE)

def charter_state(charter_path):
    """'APPROVED' | 'DRAFT' | 'UNREADABLE'."""
    try:
        with open(charter_path, encoding="utf-8") as f:
            head = f.read(4000)
    except Exception:
        return "UNREADABLE"
    # buscar la primera linea con 'Estado:'
    for line in head.splitlines():
        if re.search(r"estado\s*:", line, re.IGNORECASE):
            if PLACEHOLDER_RE.search(line):
                return "DRAFT"  # template sin llenar
            if APPROVED_RE.search(line):
                return "APPROVED"
            return "DRAFT"
    return "DRAFT"  # sin linea Estado -> tratar como borrador

def rel_of(path, root):
    if not os.path.isabs(path):
        path = os.path.join(root, path)
    try:
        r = os.path.relpath(os.path.normpath(path), root)
    except ValueError:
        return None  # otro drive/volumen -> fuera del root
    r = r.replace("\\", "/")
    if r.startswith("../"):
        return None  # fuera del root gobernado
    return r

def out_allow():
    sys.exit(0)

def out_deny(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason}}))
    sys.exit(0)

def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        out_allow()

    tool = data.get("tool_name", "")
    if tool not in GUARDED_TOOLS:
        out_allow()

    ti = data.get("tool_input", {}) or {}
    fp = ti.get("file_path") or ti.get("notebook_path") or ""
    if not fp:
        out_allow()

    charter, root = find_charter(data.get("cwd"))
    if not charter:
        out_allow()  # gate no armado en este repo

    rel = rel_of(fp, root)
    if rel is None:
        out_allow()  # archivo fuera del repo gobernado

    # permitir SIEMPRE editar el propio charter y artefactos de gobernanza
    if is_excluded(rel):
        out_allow()

    if not is_product_code(rel):
        out_allow()

    state = charter_state(charter)
    if state == "APPROVED":
        out_allow()

    if state == "UNREADABLE":
        out_deny(
            f"gate PROYECTO.md: el charter '{os.path.basename(charter)}' existe pero es "
            "ILEGIBLE — no puedo verificar si esta aprobado. Arregla PROYECTO.md (o borralo "
            "para desarmar el gate) y reintenta. Editar PROYECTO.md si esta permitido.")

    # DRAFT
    out_deny(
        f"gate PROYECTO.md: '{rel}' es codigo de producto y PROYECTO.md esta en BORRADOR "
        "(no aprobado). Protocolo NEXUS-ciclo-de-proyecto: no se escribe codigo hasta que "
        "el charter este aprobado por el architect (linea 'Estado: APROBADO'). "
        "Opciones: (1) completar y aprobar PROYECTO.md, (2) editar docs/tests/config "
        "mientras tanto, (3) borrar PROYECTO.md si este repo no usa el protocolo.")

if __name__ == "__main__":
    main()
