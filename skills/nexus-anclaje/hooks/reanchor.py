#!/usr/bin/env python3
"""
nexus-anclaje · re-anclaje intra-turno  (pieza 4 — combate el rot DURANTE corridas largas)

UserPromptSubmit refresca el contrato por-turno; pero en una corrida autónoma larga (muchas
tools sin que el usuario intervenga) está mudo. Este hook re-inyecta el contrato MÍNIMO, pero
CONDICIONALMENTE (re-inyectar incondicional cada lote infla tokens y se vuelve parte del rot):
dispara sólo cuando, desde el último anclaje, pasaron >= THRESHOLD tools O el lote tocó un
archivo. Mantiene su propio contador persistente (estado del hook, separado del contrato).

Evento: PostToolUse (1x/tool), MEDIDO disparando (2026-08-18: el contador subio +1 por
tool call con contrato activo). Antes se cableaba a PostToolBatch; su comportamiento real
nunca se establecio (segun la doc existe, pero solo dispararia con N>=2 tools en paralelo).
Se prefiere PostToolUse por evidencia directa de que corre. El contador se adapta a
cualquiera de los dos; THRESHOLD=8 acota la frecuencia.

OJO al diagnosticar este hook: sale temprano si el contrato NO esta activo (linea ~72), asi
que un contador congelado NO prueba que el evento no dispare — prueba que no hubo tarea
anclada. Distinguir exige activar un contrato y medir (H-02: esa confusion produjo un
diagnostico erroneo de "enforcement fantasma").
Input : JSON por stdin. Output: additionalContext (payload mínimo) cuando dispara, o nada.
"""
import sys, json, os, tempfile

EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
THRESHOLD = 8  # tools desde el último anclaje (default tuneable — Q2)

def _evlog():
    """Escritor de eventos del framework (PROPIOCEPCION). Fail-safe: si no esta, no-op."""
    try:
        base = os.path.dirname(os.path.abspath(__file__))
        for _ in range(5):
            cand = os.path.join(base, "nexus", "tools")
            if os.path.isdir(cand):
                if cand not in sys.path:
                    sys.path.insert(0, cand)
                from evlog import log
                return log
            base = os.path.dirname(base)
    except Exception:
        pass
    return lambda *a, **k: False

def find_root(cwd):
    d = os.path.abspath(cwd or os.getcwd())
    for _ in range(25):
        if os.path.isfile(os.path.join(d, ".nexus", "_task_contract.json")):
            return d
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
    return None

def tool_names(data):
    """Robusto al schema incierto de PostToolBatch: busca varias formas."""
    out = []
    for key in ("tool_names", "tools", "tool_uses", "batch", "calls"):
        v = data.get(key)
        if isinstance(v, list):
            for it in v:
                if isinstance(it, str):
                    out.append(it)
                elif isinstance(it, dict):
                    out.append(it.get("tool_name") or it.get("name") or "")
    if not out and data.get("tool_name"):
        out.append(data["tool_name"])
    return [x for x in out if x]

def load(path, default):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return default

def atomic_dump(path, obj):
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(obj, f)
        os.replace(tmp, path)
    except Exception:
        try: os.unlink(tmp)
        except Exception: pass

def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    root = find_root(data.get("cwd"))
    if not root:
        sys.exit(0)
    ev = _evlog()
    c = load(os.path.join(root, ".nexus", "_task_contract.json"), {})
    if not c.get("active"):
        # H-02: ESTA es la rama que hacia parecer muerto al hook. Se registra explicitamente
        # para que "no disparo" nunca vuelva a confundirse con "no corre".
        ev(root, actor="reanchor", event="reanchor_tick", outcome="precondition_absent",
           detail={"motivo": "contrato de tarea inactivo"})
        sys.exit(0)

    names = tool_names(data)
    n = len(names) or 1
    # F5 #23: el trigger por "toco un archivo" hacia la reinyeccion efectivamente
    # incondicional en sesiones de edicion (cada lote edita) - contra el proposito
    # declarado de este hook. Queda SOLO el contador.
    cpath = os.path.join(root, ".nexus", "_anchor_counter.json")
    count = int(load(cpath, {}).get("count", 0)) + n

    if count >= THRESHOLD:
        ctx = (
            "[nexus-anclaje · re-anclaje intra-turno] No derives — seguís en esta tarea:\n"
            f"- TAREA: {c.get('task','?')}\n"
            f"- CRITERIO: {c.get('criterio','?')}\n"
            f"- SCOPE IN (solo esto): {c.get('scope_in', [])}  ·  NO tocar: {c.get('scope_out', [])}\n"
            "- Si esto ya no es lo que estás haciendo, PARÁ y re-anclá (no sigas a la deriva)."
        )
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": data.get("hook_event_name", "PostToolBatch"),
            "additionalContext": ctx}}))
        count = 0  # reset tras anclar
        ev(root, actor="reanchor", event="reanchor_tick", outcome="fired",
           detail={"threshold": THRESHOLD, "tools_en_lote": n})
    else:
        ev(root, actor="reanchor", event="reanchor_tick", outcome="passed",
           detail={"count": count, "threshold": THRESHOLD})
    atomic_dump(cpath, {"count": count})
    sys.exit(0)

if __name__ == "__main__":
    main()
