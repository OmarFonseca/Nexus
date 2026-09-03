#!/usr/bin/env python3
"""bitacora.py — persiste lo que el pipeline dice y calcula cuanto lleva.

POR QUE EXISTE (T-25, pedido tras la primera instalacion real del equipo, 2026-09-02)
  Cada skill rinde su Tarjeta en la terminal y nada la guardaba: lo que NEXUS observo sobre el
  repo a mitad del analisis se perdia con el scroll. Y el avance del pipeline solo se veia
  abriendo el plan. Berenice lo dijo: no se puede estar atento a todo el flujo, y ver el
  progreso descansa.

DOS COSAS, Y SOLO ESAS
  append   anexa una Tarjeta (o cualquier observacion) a <repo>/.nexus/bitacora.md, con
           fecha, skill, outcome y run_id. Es CONOCIMIENTO del proyecto: se versiona y viaja
           con el repo (regla del .gitignore de NEXUS). Un `.nexus/_bitacora` con guion bajo
           seria estado de sesion y se ignoraria: por eso no lleva guion bajo.
  avance   lee <repo>/.nexus/_state.yaml#pipeline y devuelve "etapa N de 6 · nn%", calculado
           de los `status` que las skills ya escriben. No se escribe ningun porcentaje a mano
           (misma doctrina que progreso.py): si el estado no lo dice, no suma.

QUE NO HACE
  No juzga si una Tarjeta esta bien. No decide que es "hecho": lo lee del estado. No borra
  nada de la bitacora: es un registro que solo crece, y si algun dia estorba se rota, no se
  edita.

USO
  python nexus/tools/bitacora.py avance [--repo <ruta>] [--json]
  python nexus/tools/bitacora.py append --skill nexus-map --outcome done --run-id map-... \\
                                        [--texto "<la Tarjeta>" | --archivo <ruta> | - (stdin)]
"""
import argparse
import datetime
import json
import os
import re
import sys

ETAPAS = ["inventory", "discover", "map", "extract", "audit", "registry"]
# El nombre que ve una persona. Los nombres de skill NO cambian: esto es la capa de lectura,
# y la usan el parte de la corrida, el atlas y NEXUS Desktop. Fijados por el architect el
# 2026-09-02 (D10) tras la primera prueba con alguien del equipo, que no podia decir en que
# paso iba el pipeline. Si se agrega una etapa, va aca tambien (fila B56 del manifiesto).
NOMBRES = {"inventory": "Inventario", "discover": "Identidad", "map": "Mapa",
           "extract": "Flujos", "audit": "Auditoría", "registry": "Registro"}
HECHO = {"done", "approved", "promoted", "review_pending", "done_corrupted"}


def _repo(ruta=None):
    r = os.path.abspath(ruta or os.getcwd())
    while True:
        if os.path.isdir(os.path.join(r, ".nexus")):
            return r
        p = os.path.dirname(r)
        if p == r:
            return os.path.abspath(ruta or os.getcwd())
        r = p


def _leer_state(repo):
    ruta = os.path.join(repo, ".nexus", "_state.yaml")
    if not os.path.isfile(ruta):
        return None
    try:
        import yaml
        return yaml.safe_load(open(ruta, encoding="utf-8")) or {}
    except Exception:
        # sin PyYAML: lectura minima de `pipeline:` por regex, suficiente para los status
        txt = open(ruta, encoding="utf-8", errors="replace").read()
        pipeline = {}
        for et in ETAPAS:
            m = re.search(rf"^\s{{2}}{et}:\s*\n((?:\s{{4,}}.*\n?)+)", txt, re.M)
            if m:
                st = re.search(r"^\s+status:\s*([\w-]+)", m.group(1), re.M)
                pipeline[et] = {"status": st.group(1) if st else None}
        return {"pipeline": pipeline}


def avance(repo=None):
    repo = _repo(repo)
    st = _leer_state(repo)
    if not st:
        return {"ok": False, "repo": repo, "motivo": "sin .nexus/_state.yaml: el pipeline no ha corrido"}
    pipeline = st.get("pipeline") or {}
    etapas = []
    hechas = 0
    for et in ETAPAS:
        e = pipeline.get(et) or {}
        status = e.get("status") if isinstance(e, dict) else None
        ok = status in HECHO
        hechas += 1 if ok else 0
        etapas.append({"etapa": et, "nombre": NOMBRES.get(et, et),
                       "status": status or "pendiente", "hecha": ok})
    # "actual" = la primera no hecha; si todas estan hechas, la ultima
    actual = next((i + 1 for i, e in enumerate(etapas) if not e["hecha"]), len(ETAPAS))
    pct = round(100 * hechas / len(ETAPAS))
    nombre_actual = etapas[actual - 1]["nombre"] if 0 < actual <= len(etapas) else "?"
    linea = f"pipeline: {nombre_actual}, etapa {actual} de {len(ETAPAS)} · {pct}% · " + " ".join(
        ("[x]" if e["hecha"] else "[ ]") + e["nombre"] for e in etapas)
    return {"ok": True, "repo": repo, "hechas": hechas, "total": len(ETAPAS), "actual": actual,
            "porcentaje": pct, "etapas": etapas, "linea": linea}


def append(repo, skill, outcome, run_id, texto):
    repo = _repo(repo)
    d = os.path.join(repo, ".nexus")
    if not os.path.isdir(d):
        return {"ok": False, "motivo": f"no hay .nexus/ en {repo}"}
    ruta = os.path.join(d, "bitacora.md")
    nuevo = not os.path.isfile(ruta)
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    av = avance(repo)
    bloque = [
        "",
        f"## {ts} · {skill} · {outcome}" + (f" · {run_id}" if run_id else ""),
        "",
        (av["linea"] if av.get("ok") else ""),
        "",
        "```",
        (texto or "").rstrip(),
        "```",
        "",
    ]
    with open(ruta, "a", encoding="utf-8", errors="replace") as f:
        if nuevo:
            f.write("# Bitácora de NEXUS en este proyecto\n\n"
                    "Cada entrada es la Tarjeta que una skill rindió al terminar, con el avance del pipeline en\n"
                    "ese momento. Solo crece. Es conocimiento del proyecto y se versiona.\n")
        f.write("\n".join(bloque))
    return {"ok": True, "archivo": ruta, "nuevo": nuevo, "avance": av.get("linea")}


def main():
    ap = argparse.ArgumentParser(description="Bitácora y avance del pipeline de NEXUS")
    ap.add_argument("accion", choices=["avance", "append"])
    ap.add_argument("--repo")
    ap.add_argument("--skill")
    ap.add_argument("--outcome", default="done")
    ap.add_argument("--run-id", default="")
    ap.add_argument("--texto")
    ap.add_argument("--archivo")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if a.accion == "avance":
        r = avance(a.repo)
        print(json.dumps(r, ensure_ascii=False, indent=2) if a.json else (r.get("linea") or r.get("motivo")))
        return 0 if r.get("ok") else 1

    if not a.skill:
        print("append: falta --skill", file=sys.stderr)
        return 2
    texto = a.texto
    if a.archivo and a.archivo != "-":
        texto = open(a.archivo, encoding="utf-8", errors="replace").read()
    elif a.archivo == "-" or (texto is None and not sys.stdin.isatty()):
        # Bytes, no texto: la consola de Windows entrega la Tarjeta (con sus bordes) en cp1252
        # con sustitutos, y escribirlos como utf-8 revienta. Medido al probar el primer append.
        texto = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    r = append(a.repo, a.skill, a.outcome, a.run_id, texto or "")
    print(json.dumps(r, ensure_ascii=False) if a.json else
          (f"[bitacora] {r['archivo']} · {r.get('avance') or ''}" if r.get("ok") else f"[bitacora] {r.get('motivo')}"))
    return 0 if r.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
