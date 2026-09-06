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
# Enum de la politica de Bash. `off` es la unica desactivacion legitima; todo lo demas se
# rechaza. Antes se comparaba por NEGACION contra "block_in_scoped", asi que la rama insegura
# era el default de cualquier valor no previsto — un typo apagaba el bloqueo en silencio.
POLITICAS_BASH = ("block_in_scoped", "off")

def norm(v):
    """Normaliza como ya lo hacia `puerta`. Existia la asimetria de que un campo del contrato
    normalizaba y el otro no: 'BLOCK_IN_SCOPED' apagaba el bloqueo por ser distinto byte a byte."""
    return str(v).strip().lower()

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

# Outcome por motivo. Enum CERRADO de evlog: fired|passed|precondition_absent|error
# (evlog.log degrada a `error` cualquier valor fuera de el, en silencio).
# Un BYPASS es `fired`: el guard ACTUO — reconocio un contrato inutilizable y abrio una
# escotilla. No es `passed` (lo esconderia entre las ediciones sanas), no es
# `precondition_absent` (el contrato existe, esta roto) y no es `error` (el hook evaluo
# bien). Y tiene que caer en el conteo de disparos: un bypass invisible del guard que
# protege el ciclo `roto` es peor que un bloqueo invisible.
OUTCOME = {
    "sin_contrato":             "precondition_absent",
    "bypass_contrato_corrupto": "fired",
    "bypass_dominio_invalido":  "fired",
}

def out_allow(root=None, motivo="in_scope"):
    # sin salida -> el guard no abre puertas, solo agrega bloqueos (defer)
    if root:
        _ev(root, "edit_gate", OUTCOME.get(motivo, "passed"), motivo=motivo)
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

def abs_of(path, root):
    """El absoluto normalizado con `/`. Un archivo FUERA del repo queda `../../x` en relativo y
    ningun glob absoluto del contrato (`C:/Proyectos/.../**`) lo alcanza: medido el 2026-09-06,
    dos Write a rutas listadas en scope_in fueron negados y la sesion rodeo por Bash, que es
    justo lo que el guard no acota (DESIGN_correcciones-pipeline-nuevo.md fase AC)."""
    if not os.path.isabs(path):
        path = os.path.join(root, path)
    return os.path.normpath(os.path.abspath(path)).replace("\\", "/")

def _glob_abs(g):
    return os.path.isabs(g) or re.match(r"^[A-Za-z]:/", g) is not None

def matches(rel, globs, absoluto=None):
    """Los globs relativos se prueban contra el relativo; los absolutos, contra el absoluto.
    Sin distinguir mayusculas en la letra de unidad ni en la ruta: Windows no las distingue."""
    for g in globs:
        g = g.replace("\\", "/")
        if _glob_abs(g):
            if absoluto is None:
                continue
            a, gg = absoluto.lower(), g.lower()
            if fnmatch.fnmatchcase(a, gg) or fnmatch.fnmatchcase(a, gg.rstrip("/") + "/*"):
                return True
            continue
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
        # UNICA salida sin registrar, y es estructural: sin stdin no hay `cwd`, asi que no
        # hay root desde donde resolver el log. El gemelo (proyecto_gate) lo cubre con un
        # repo_log() que cae al cwd del proceso; aca no existe ese helper y agregarlo esta
        # fuera del alcance quirurgico autorizado. Declarado, no olvidado.
        out_allow()
    contract, root = load_contract(data.get("cwd"))
    if contract == "CORRUPT":
        ti0 = data.get("tool_input", {}) or {}
        fp0 = (ti0.get("file_path") or ti0.get("notebook_path") or "").replace("\\", "/")
        if data.get("tool_name") in ("Edit", "Write", "MultiEdit") and fp0.endswith("_task_contract.json"):
            out_allow(root, "bypass_contrato_corrupto")  # permitir reparar el contrato
        out_deny("scope-guard: .nexus/_task_contract.json esta CORRUPTO (JSON invalido) - "
                 "no puedo evaluar el scope. Arregla el contrato (o desactivalo con "
                 "\"active\": false) y reintenta.", root)
    # Dominio de los campos del contrato: el typo muere donde nace. El schema vivia solo en
    # prosa (SKILL.md) y NADIE lo validaba — este guard miraba sintaxis (CORRUPT) y nunca
    # contenido. Los tres campos con dominio restringido fallaban distinto y todos hacia el
    # lado inseguro (familia CAMPO-DE-DOMINIO-RESTRINGIDO-SIN-VALIDAR):
    #   puerta            -> typo dejaba MUDO al guard que lo lee
    #   bash_write_policy -> typo, mayusculas o cadena vacia APAGABAN el bloqueo de Bash
    #   active            -> "false" (string) es truthy: 6 lectores lo creian encendido
    # Se validan solo si estan PRESENTES: los contratos previos no los tienen y siguen validos.
    if isinstance(contract, dict):
        malos = []
        if contract.get("puerta") is not None:
            if norm(contract.get("puerta")) not in PUERTAS_VALIDAS:
                malos.append(("puerta", contract.get("puerta"), PUERTAS_VALIDAS))
        if contract.get("bash_write_policy") is not None:
            if norm(contract.get("bash_write_policy")) not in POLITICAS_BASH:
                malos.append(("bash_write_policy", contract.get("bash_write_policy"), POLITICAS_BASH))
        if "active" in contract and not isinstance(contract.get("active"), bool):
            malos.append(("active", contract.get("active"), ("true", "false")))
        if malos:
            ti0 = data.get("tool_input", {}) or {}
            fp0 = (ti0.get("file_path") or ti0.get("notebook_path") or "").replace("\\", "/")
            if (data.get("tool_name") in ("Edit", "Write", "MultiEdit")
                    and fp0.endswith("_task_contract.json")):
                out_allow(root, "bypass_dominio_invalido")   # misma escotilla que CORRUPT
            det = " · ".join("`%s`: %r (acepta: %s)" % (k, v, " | ".join(map(str, ok)))
                             for k, v, ok in malos)
            out_deny("scope-guard: contrato con valor(es) fuera de dominio — %s. "
                     "Un valor no previsto no falla: cae en la rama por defecto, que en estos "
                     "campos es la INSEGURA, y el guard sigue reportandose sano." % det, root)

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
            out_allow(root)
        rel = rel_of(fp, root)
        absoluto = abs_of(fp, root)
        if scope_out and matches(rel, scope_out, absoluto):
            out_deny(f"scope-guard: '{rel}' está en scope_out del contrato. "
                     f"Tarea: {task}. Pedí expansión de scope (con confirmación) o usá otro archivo.",
                     root)
        if scope_in and not matches(rel, scope_in, absoluto):
            out_deny(f"scope-guard: '{rel}' fuera de scope_in {scope_in}. "
                     f"Tarea: {task}. Si de verdad hace falta, expandí scope con confirmación del architect.",
                     root)
        out_allow(root)

    if tool == "Bash":
        # Comparacion POSITIVA contra la desactivacion. Antes era `!= "block_in_scoped"`, o sea
        # que apagarse era el default de todo lo que no coincidiera exactamente; ahora hay que
        # pedir `off` para apagarlo. El enum de arriba ya garantiza que no llegue otra cosa —
        # esto es la segunda linea de defensa, no un duplicado: si alguien agrega una politica
        # nueva al enum y olvida esta rama, el guard sigue bloqueando en vez de abrirse.
        if norm(contract.get("bash_write_policy", "block_in_scoped")) == "off":
            out_allow(root)
        cmd = ti.get("command", "") or ""
        if WRITE_SIG.search(cmd):
            out_deny("scope-guard: Bash con capacidad de escritura de archivos bloqueado en tarea "
                     "scoped — toda edición debe pasar por Edit/Write (que el guard sí acota). "
                     f"Tarea: {task}. Escotilla: pedí al architect expandir scope o poner "
                     f"bash_write_policy:off. cmd: {cmd[:90]}", root)
        out_allow(root)  # Bash de solo-ejecución/lectura (tests, build, git status, grep): permitido

    out_allow(root)

if __name__ == "__main__":
    main()
