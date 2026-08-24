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
Frontera honesta (v2): airtight en Edit/Write/MultiEdit/NotebookEdit + Bash con destino
de escritura DETECTABLE (redireccion >/>>, tee, sed -i, dd of=, cmdlets PS). Fail-open en
escritura ofuscada no extraible (cp/mv, python -c, interpretes arbitrarios): un gate que
bloquea de mas se desactiva por frustracion.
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

_ACTOR = "proyecto_gate"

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
    """Raiz donde vive el log. Existe porque la rama mas informativa del gate era INALCANZABLE:
    find_charter devuelve (None, None) sin charter, y out_allow no registra sin root — o sea que
    'gate no armado' nunca llegaba al log y el gate era indistinguible de uno muerto."""
    d = os.path.abspath(cwd or os.getcwd())
    for _ in range(25):
        if os.path.isdir(os.path.join(d, ".nexus")):
            return d
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
    return None

# Que outcome le corresponde a cada salida. Los 4 del contrato de evlog, nunca un booleano:
# "no disparo" NO implica "no corre" (H-02), y sin esta distincion W4 no puede separar un gate
# sano cuya precondicion no se dio de uno muerto.
OUTCOME = {
    "sin_charter":      "precondition_absent",
    "fuera_de_alcance": "precondition_absent",
    "sin_file_path":    "precondition_absent",
    "stdin_ilegible":   "error",
}

def out_allow(root=None, motivo="permitido"):
    if root:
        _ev(root, "codigo_gate", OUTCOME.get(motivo, "passed"), motivo=motivo)
    sys.exit(0)

def out_deny(reason, root=None):
    if root:
        _ev(root, "codigo_gate", "fired", motivo=reason[:80])
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason}}))
    sys.exit(0)

# ── Guard de Bash (frontera honesta v2) ─────────────────────────────────────
# Extrae destinos de ESCRITURA DETECTABLES de un comando shell y deniega solo si
# apuntan a codigo de producto. NO deniega por "capacidad de escritura" (eso
# bloquearia mkdir/git add/npm/pytest); es quirurgico. Lo no extraible con
# confianza -> fail-open (cp/mv, python -c, interpretes arbitrarios).
DEVNULL = {"/dev/null", "/dev/stdout", "/dev/stderr", "/dev/zero", "nul", "nul:"}
_REDIR = re.compile(r'(?P<pre>\S)?(?P<op>>>?)\s*(?P<tok>"[^"]*"|\'[^\']*\'|[^\s;|&<>]+)')

def _unquote(t):
    t = t.strip()
    if len(t) >= 2 and t[0] in "\"'" and t[-1] == t[0]:
        t = t[1:-1]
    return t

def bash_write_targets(cmd):
    """Paths candidatos de escritura detectables. Vacio = nada extraible (fail-open)."""
    targets = []
    # 1) redirecciones > y >> (cubre tambien el destino de heredoc: cat > f <<EOF)
    for m in _REDIR.finditer(cmd):
        if (m.group("pre") or "") in ("-", "=", "<"):   # ->, =>, <> : flechas/operadores, no redireccion
            continue
        tok = _unquote(m.group("tok"))
        if tok.startswith("&"):                  # 2>&1, >&2 : duplicacion de fd, no archivo
            continue
        if tok.lower() in DEVNULL or tok.startswith("/dev/"):
            continue
        targets.append(tok)
    # 2) tee [-a] file
    for m in re.finditer(r'\btee\b\s+(?:-a\s+)?("[^"]*"|\'[^\']*\'|[^\s;|&<>]+)', cmd):
        targets.append(_unquote(m.group(1)))
    # 3) sed -i / perl -i : edita in-place -> todo token con pinta de path es objetivo
    if re.search(r'\b(?:sed|perl)\b\s+-i', cmd):
        targets += [t for t in re.findall(r'[^\s;|&<>"\']+', cmd)]
    # 4) dd of=file
    for m in re.finditer(r'\bof=("[^"]*"|\'[^\']*\'|[^\s;|&<>]+)', cmd):
        targets.append(_unquote(m.group(1)))
    # 5) PowerShell: Set-Content/Add-Content/Out-File (-Path X | -FilePath X | posicional)
    for m in re.finditer(
            r'(?:Set-Content|Add-Content|Out-File)\b\s+(?:-(?:Path|FilePath|LiteralPath)\s+)?'
            r'("[^"]*"|\'[^\']*\'|[^\s;|&<>-][^\s;|&<>]*)', cmd, re.IGNORECASE):
        targets.append(_unquote(m.group(1)))
    return targets

def _deny_for_state(state, charter, subject, root=None):
    if state == "UNREADABLE":
        out_deny(
            f"gate PROYECTO.md: el charter '{os.path.basename(charter)}' existe pero es "
            f"ILEGIBLE — no puedo verificar si esta aprobado ({subject}). Arregla PROYECTO.md "
            "(o borralo para desarmar el gate) y reintenta. Editar PROYECTO.md si esta permitido.", root)
    out_deny(
        f"gate PROYECTO.md: {subject} y PROYECTO.md esta en BORRADOR (no aprobado). "
        "Protocolo NEXUS-ciclo-de-proyecto: no se escribe codigo hasta que el charter este "
        "aprobado por el architect (linea 'Estado: APROBADO'). Opciones: (1) completar y "
        "aprobar PROYECTO.md, (2) editar docs/tests/config mientras tanto, (3) borrar "
        "PROYECTO.md si este repo no usa el protocolo.", root)

def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        out_allow(repo_log(), "stdin_ilegible")

    tool = data.get("tool_name", "")
    if tool not in GUARDED_TOOLS and tool != "Bash":
        out_allow(repo_log(data.get("cwd")), "fuera_de_alcance")

    charter, root = find_charter(data.get("cwd"))
    if not charter:
        # gate no armado (sin PROYECTO.md en el arbol). root viene None de find_charter,
        # por eso el log necesita su propia raiz.
        out_allow(repo_log(data.get("cwd")), "sin_charter")

    state = charter_state(charter)
    if state == "APPROVED":
        out_allow(root, "charter_aprobado")  # el gate no opina
    # a partir de aca: armado y NO aprobado (DRAFT o UNREADABLE)

    ti = data.get("tool_input", {}) or {}

    if tool in GUARDED_TOOLS:
        fp = ti.get("file_path") or ti.get("notebook_path") or ""
        if not fp:
            out_allow(root, "sin_file_path")
        rel = rel_of(fp, root)
        if rel is None or is_excluded(rel) or not is_product_code(rel):
            out_allow(root, "no_es_codigo_de_producto")
        _deny_for_state(state, charter, f"'{rel}' es codigo de producto", root)

    if tool == "Bash":
        cmd = ti.get("command", "") or ""
        cwd = data.get("cwd") or root
        for t in bash_write_targets(cmd):
            abs_t = t if os.path.isabs(t) else os.path.join(cwd, t)
            rel = rel_of(abs_t, root)
            if rel is None or is_excluded(rel) or not is_product_code(rel):
                continue
            _deny_for_state(state, charter,
                            f"el comando Bash escribe '{rel}' (codigo de producto)", root)
        out_allow(root, "bash_sin_destino_de_producto")

    out_allow(root, "permitido")

if __name__ == "__main__":
    main()
