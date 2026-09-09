#!/usr/bin/env python3
"""
nexus-anclaje · PreCompact dump  (pieza 2 — ENFORCE de preservación)

ANTES de compactar, vuelca el estado EFÍMERO de la tarea al handoff en disco —
la red de seguridad robusta (sobrevive al resumen lossy y a /clear). Los
invariantes DURABLES del framework NO se copian: ya re-entran vía CLAUDE.md;
el handoff sólo apunta a la fuente única (anti-duplicación / Knowledge-First).

Input : JSON por stdin (PreCompact): {cwd, trigger?, ...}
Output: ninguno (acción de archivo). Escribe <repo>/.nexus/_handoff.md atomic.
"""
import sys, json, os, tempfile, datetime

_ACTOR = "precompact_dump"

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

def find_contract(cwd):
    d = os.path.abspath(cwd or os.getcwd())
    for _ in range(25):
        p = os.path.join(d, ".nexus", "_task_contract.json")
        if os.path.isfile(p):
            return p, d
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
    return None, None

def _status_calculado(root):
    """El rollup de progreso.py, o None si no se pudo.

    El placeholder que esto reemplaza sobrevivio 22 dias sin llenarse en un repo real
    (asistente-voz, medido 2026-09-08): un campo de texto libre que nadie completa deja
    el estado de sesion vacio y nadie lo nota. El rollup no se olvida de escribirse.
    Fail-safe: ante cualquier problema devuelve None y el handoff queda como antes.
    """
    try:
        tools = os.path.join(os.path.expanduser("~"), ".claude", "nexus", "tools")
        if tools not in sys.path:
            sys.path.insert(0, tools)
        import progreso
        r = progreso.rollup_sesion(root)
        if not r.get("planes"):
            return None
        return "_%s_" % progreso.linea_sesion(r)
    except Exception:
        return None


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    cpath, root = find_contract(data.get("cwd"))
    if not cpath:
        sys.exit(0)
    try:
        c = json.load(open(cpath, encoding="utf-8"))
    except Exception:
        sys.exit(0)
    if not c.get("active"):
        _ev(root, "volcado_handoff", "precondition_absent", motivo="contrato inactivo")
        sys.exit(0)

    trig = data.get("trigger") or data.get("custom_instructions") or "auto"
    ts = datetime.datetime.now().isoformat(timespec="seconds")
    touched = c.get("archivos_tocados") or []
    # El titulo se recorta: `task` puede ser un volcado de 20 lineas y hasta 2026-09-08 se
    # copiaba entero al H1, dejando un documento cuyo titulo era el documento. El texto
    # completo no se pierde: vive en `## Contrato de tarea`, que es su lugar.
    tarea = " ".join(str(c.get("task", "(sin tarea)")).split())
    titulo = tarea if len(tarea) <= 72 else tarea[:69].rsplit(" ", 1)[0] + "..."
    body = []
    body.append("---")
    body.append("id: handoff-" + os.path.basename(root))
    body.append("titulo: " + titulo)
    body.append("tipo: handoff")
    body.append("estado: abierto")
    body.append("actualizado: " + str(ts)[:10])
    body.append("---")
    body.append("")
    body.append("# Handoff - " + titulo)
    body.append(f"_auto-generado por nexus-anclaje (PreCompact) · {ts} · trigger: {trig}_\n")
    body.append("## Contrato de tarea (vigente)")
    body.append(f"- **Tarea:** {c.get('task','?')}")
    body.append(f"- **Criterio de éxito:** {c.get('criterio','?')}")
    body.append(f"- **Scope IN:** {c.get('scope_in', [])}")
    body.append(f"- **Scope OUT:** {c.get('scope_out', [])}\n")
    body.append("## Archivos tocados (enforced por PostToolUse)")
    body.extend([f"- `{f}`" for f in touched] or ["- (ninguno aún)"])
    body.append("")
    body.append("## Invariantes a preservar — fuente única (NO copiados aquí)")
    body.append("Releer `CLAUDE.md` / `.nexus/_state.yaml` (re-entran solos vía CLAUDE.md). "
                "Mínimos: grados `[E]/[I]/[H]` · *el código manda* (M2) · garantía honesta §2.6 · "
                "Knowledge-First · `scope_limits`/`blast_radius` del trabajo activo.\n")
    body.append("## Estado / próximos pasos")
    body.append(_status_calculado(root) or
                c.get("estado", "(la skill/el modelo completa esto al re-anclar)"))
    text = "\n".join(body) + "\n"

    hpath = os.path.join(root, ".nexus", "_handoff.md")
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(hpath), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, hpath)
    except Exception:
        try:
            os.unlink(tmp)
        except Exception:
            pass
    sys.exit(0)

if __name__ == "__main__":
    main()
