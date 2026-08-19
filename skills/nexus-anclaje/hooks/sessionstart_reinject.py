#!/usr/bin/env python3
"""
nexus-anclaje · SessionStart reinject  (pieza 2 — re-anclaje tras compactar/reanudar)

TRAS un /compact (o al reanudar una sesión), re-inyecta el contrato MÍNIMO (tarea +
criterio + scope + archivos tocados + puntero al handoff) para que el modelo no derive
justo después del resumen.

POR QUÉ SessionStart y NO PostCompact (hallazgo empírico 2026-06-08, [E]):
el harness RECHAZA additionalContext emitido desde PostCompact — su validador de schema
sólo acepta hookSpecificOutput.hookEventName ∈ {PreToolUse, UserPromptSubmit, PostToolUse,
PostToolBatch, Stop, SubagentStop}. PostCompact NO está en esa lista. SessionStart SÍ
inyecta additionalContext (verificado en vivo: el hook SessionStart:compact de engram
entró limpio tras el mismo /compact). Por eso el reinject vive acá, con matcher compact|resume.

HONESTIDAD (§2.6): la garantía ROBUSTA de preservación sigue siendo el handoff EN DISCO
(`.nexus/_handoff.md`, escrito por PreCompact). Este reinject es el refuerzo inmediato.

Input : JSON por stdin (SessionStart): {cwd, source: startup|resume|clear|compact, ...}
Output: JSON con additionalContext (payload mínimo) si hay contrato activo; si no, nada.
"""
import sys, json, os

_ACTOR = "sessionstart_reinject"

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
            return p
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
    return None

def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    cpath = find_contract(data.get("cwd"))
    if not cpath:
        sys.exit(0)
    try:
        c = json.load(open(cpath, encoding="utf-8"))
    except Exception:
        sys.exit(0)
    if not c.get("active"):
        _ev(os.path.dirname(os.path.dirname(cpath)), "reinyeccion_contrato",
            "precondition_absent", motivo="contrato inactivo")
        sys.exit(0)

    touched = c.get("archivos_tocados") or []
    # F5 #20 (anti-drift): si una skill NEXUS estaba corriendo, sus gates/fases no
    # sobreviven al resumen - avisar que hay que releer su SKILL.md.
    running_note = ""
    sp = os.path.join(os.path.dirname(cpath), "_state.yaml")
    try:
        if os.path.isfile(sp) and "status: running" in open(sp, encoding="utf-8").read():
            running_note = ("\n- AVISO: _state.yaml#pipeline tiene una skill con status: running - "
                            "relee su SKILL.md antes de continuar (los gates no sobreviven al resumen).")
    except Exception:
        pass
    ctx = (
        "[nexus-anclaje · re-anclaje tras compactar/reanudar] Seguís en esta tarea — no derives:\n"
        f"- TAREA: {c.get('task','?')}\n"
        f"- CRITERIO DE ÉXITO: {c.get('criterio','?')}\n"
        f"- SCOPE IN (solo esto): {c.get('scope_in', [])}\n"
        f"- SCOPE OUT (no tocar): {c.get('scope_out', [])}\n"
        f"- ARCHIVOS YA TOCADOS: {touched}\n"
        "- Estado/decisiones completos en .nexus/_handoff.md (releélo si te falta contexto).\n"
        "- Recordá: el código manda (M2), grados [E]/[I]/[H], garantía honesta §2.6."
        + running_note
    )
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "SessionStart",
        "additionalContext": ctx}}))
    sys.exit(0)

if __name__ == "__main__":
    main()
