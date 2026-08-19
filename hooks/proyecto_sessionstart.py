#!/usr/bin/env python3
"""
NEXUS · SessionStart — inyector del charter PROYECTO.md (item 2 de la cadena §6)

Al abrir/reanudar una sesion, si el repo tiene PROYECTO.md, inyecta su P6 (fase actual +
siguiente paso) y su Estado al contexto — para que "donde quedamos" este presente desde el
arranque, sin tener que leerlo a mano. Es el paso A.3 del POE (NEXUS-poe.md) automatizado.

POR QUE SessionStart (hallazgo empirico anclaje, [E]): el harness inyecta additionalContext
desde SessionStart (schema lo acepta), a diferencia de PostCompact que lo rechaza.

Self-contained y fail-safe: cualquier excepcion -> exit 0 sin salida (nunca entorpece el
arranque de sesion). Si no hay PROYECTO.md -> silencio.

Input : JSON por stdin (SessionStart): {cwd, source: startup|resume|clear|compact, ...}
Output: JSON hookSpecificOutput.additionalContext si hay charter; si no, nada.
"""
import sys, json, os, re

_ACTOR = "proyecto_sessionstart"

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

def find_charter(cwd):
    d = os.path.abspath(cwd or os.getcwd())
    for _ in range(25):
        p = os.path.join(d, "PROYECTO.md")
        if os.path.isfile(p):
            return p
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
    return None

APPROVED_RE = re.compile(r"estado\s*:\s*.*\b(aprobado|approved)\b", re.IGNORECASE)
PLACEHOLDER_RE = re.compile(r"\[\s*borrador\s*\|\s*(?:aprobado|approved)\s*\]", re.IGNORECASE)

def parse_estado(text):
    for line in text.splitlines():
        if re.search(r"estado\s*:", line, re.IGNORECASE):
            if PLACEHOLDER_RE.search(line):
                return "BORRADOR"
            if APPROVED_RE.search(line):
                return "APROBADO"
            return "BORRADOR"
    return "BORRADOR"

def parse_nombre(text):
    m = re.search(r"^#\s*PROYECTO\s*:\s*(.+)$", text, re.MULTILINE | re.IGNORECASE)
    if not m:
        return "(sin nombre)"
    # cortar en el primer separador ' · '
    return m.group(1).split(" · ")[0].strip()

def extract_section(text, header_prefix):
    """Devuelve el cuerpo de la seccion cuyo encabezado empieza con header_prefix
    (p.ej. '## P6'), hasta el siguiente encabezado de nivel '## '."""
    lines = text.splitlines()
    out = []
    grabbing = False
    for line in lines:
        if grabbing:
            if re.match(r"^##\s", line):
                break
            out.append(line)
        elif re.match(r"^##\s", line) and header_prefix.lower() in line.lower():
            grabbing = True
    body = "\n".join(out).strip()
    return body

def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    try:
        charter = find_charter(data.get("cwd"))
        if not charter:
            _ev(data.get("cwd") or os.getcwd(), "charter_sessionstart",
                "precondition_absent", motivo="sin PROYECTO.md en el arbol")
            sys.exit(0)
        text = open(charter, encoding="utf-8").read()
    except Exception:
        sys.exit(0)

    try:
        nombre = parse_nombre(text)
        estado = parse_estado(text)
        p6 = extract_section(text, "## P6")
        oqs = extract_section(text, "## OQs")
        if len(p6) > 1200:
            p6 = p6[:1200] + " […]"

        lineas = [f"[NEXUS·PROYECTO] {nombre} — Estado: {estado}"]
        if estado != "APROBADO":
            lineas.append("  (gate de código ACTIVO: no se escribe código de producto hasta 'Estado: APROBADO')")
        lineas.append("")
        lineas.append("P6 · Plan vigente (dónde estamos / qué sigue):")
        lineas.append(p6 if p6 else "  (P6 sin completar en el charter)")
        if oqs:
            n = len([l for l in oqs.splitlines() if l.strip() and not l.strip().startswith("#")])
            lineas.append(f"\nOQs abiertas: {n} (ver PROYECTO.md § OQs abiertas)")
        lineas.append("\n→ Leé PROYECTO.md antes de diseñar o codear (POE §A.3). Respondé "
                      "'¿cómo vamos?' / '¿qué sigue?' desde P6, no de memoria.")
        ctx = "\n".join(lineas)
    except Exception:
        sys.exit(0)

    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "SessionStart",
        "additionalContext": ctx}}))
    sys.exit(0)

if __name__ == "__main__":
    main()
