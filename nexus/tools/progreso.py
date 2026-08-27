#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""progreso.py — calcula el avance de una iniciativa EJECUTANDO sus verificadores.

POR QUE NO SE ESCRIBE UN PORCENTAJE A MANO
  Un plan con "S3: 50%" escrito por quien lo ejecuta mide el optimismo de esa persona, no el
  estado del trabajo. Aca ningun porcentaje vive en el archivo: el plan declara CHECKPOINTS con
  su verificador, y el numero sale de correrlos. Si un checkpoint no tiene comando, no suma:
  `pendiente` vale 0 aunque el trabajo "este casi".

TRES ESTADOS QUE NO SE COLAPSAN
  PASA            el comando corrio y devolvio 0 con salida.
  NO_VERIFICABLE  el comando EXISTE pero no pudo correr (timeout, precondicion, entorno).
  pendiente       el comando NO EXISTE todavia.
  Los dos ultimos suman 0 y se muestran distinto: confundirlos borra la diferencia entre "no
  pude medirlo" y "todavia no hay nada que medir", que es justo lo que hay que saber.

MANUAL CON EVIDENCIA
  Un checkpoint `manual` suma solo si trae `evidencia` con fecha, quien y artefacto. Sin eso no
  suma: "lo aprobo el architect" sin fecha ni artefacto es una afirmacion, no un hecho. La linea
  de salida publica cuantos puntos vienen de evidencia manual — es la proporcion de `[I]` sobre
  `[D]` del avance, y conviene que se vea.

Reutiliza `verificador_runner.ejecutar()`: mismo timeout, mismo kill del arbol, misma regla de
"rc 0 sin salida es NO_VERIFICABLE".

Uso:
  python nexus/tools/progreso.py                 # una linea, para el parte de guardia
  python nexus/tools/progreso.py --detalle
  python nexus/tools/progreso.py --json
  python nexus/tools/progreso.py --plan <path>
Exit: 0 siempre que el plan se pueda leer · 2 si no.
"""
import argparse
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # ~/.claude/nexus
HOME = os.path.dirname(ROOT)                                            # ~/.claude
PLAN_DEFECTO = os.path.join(HOME, ".nexus", "_plan-control-de-skills.md")
sys.path.insert(0, os.path.join(ROOT, "tools"))


# ─────────────────────────── checks auxiliares invocables ───────────────────────────
# Viven aca y no como `python -c "..."` dentro del YAML: un one-liner con comillas anidadas
# dentro de un front-matter es exactamente el defecto que ya costo caro una vez (el parser
# cortaba en la comilla escapada y el comando quedaba roto, fallando siempre).

def _c_huecos_con_verificador():
    n = 0
    for f in glob.glob(os.path.join(HOME, "docs", "bugs", "HUECO-*.md")):
        txt = open(f, encoding="utf-8", errors="replace").read()
        if re.search(r"^verificador:\s*(?!null\s*$)\S", txt, re.M):
            n += 1
    print(f"huecos con verificador ejecutable: {n}")
    return 0 if n else 1


def _c_telemetria():
    g = glob.glob(os.path.join(ROOT, "telemetria", "*.yaml"))
    print(f"archivos de telemetria: {len(g)}")
    return 0 if g else 1


def _c_inv004():
    fs = ["nexus/framework_invariants.yaml", "nexus/CORE.md", "CLAUDE.md",
          "skills/nexus-inventory/SKILL.md", "skills/nexus-health/SKILL.md"]
    n = 0
    for f in fs:
        try:
            if "_verificacion.json" in open(os.path.join(HOME, f), encoding="utf-8").read():
                n += 1
        except Exception:
            pass
    print(f"INV-004 sincronizado en {n}/{len(fs)} archivos del framework")
    return 0 if n == len(fs) else 1


def _c_inv004_proyectos():
    fs = [r"C:\Proyectos_MOFV\asistente-voz\.gitignore",
          r"C:\Proyectos_MOFV\Agentes-bigdata\agents-template\.gitignore"]
    n = 0
    for f in fs:
        try:
            if "_verificacion.json" in open(f, encoding="utf-8").read():
                n += 1
        except Exception:
            pass
    print(f"proyectos migrados con el 8.o item: {n}/{len(fs)}")
    return 0 if n == len(fs) else 1


def _c_parte():
    """D1: el parte responde solo, sin que nadie corra nada. Hoy exige DOS bloques: el de
    verificacion (ya existe) y el de skills (S3.5, todavia no)."""
    import subprocess
    payload = json.dumps({"cwd": HOME, "hook_event_name": "SessionStart", "source": "startup"})
    try:
        r = subprocess.run([sys.executable, os.path.join(HOME, "hooks", "nexus_map_sessionstart.py")],
                           input=payload, capture_output=True, text=True, timeout=180)
        t = r.stdout or ""
    except Exception as e:
        print(f"no se pudo correr el parte: {e}")
        return 1
    falta = [b for b, k in (("verificacion", "verificacion de fichas"),
                            ("skills", "skills sin registro")) if k not in t]
    print("el parte responde ambos bloques" if not falta else f"falta el bloque de: {', '.join(falta)}")
    return 0 if not falta else 1


AUX = {"--contar-huecos-con-verificador": _c_huecos_con_verificador,
       "--hay-telemetria": _c_telemetria,
       "--check-inv004": _c_inv004,
       "--check-inv004-proyectos": _c_inv004_proyectos,
       "--check-parte": _c_parte}


# ─────────────────────────── lectura del plan ───────────────────────────

def leer_plan(path):
    """(datos, None) o (None, motivo). Nunca lanza: quien lo llama es el parte de guardia y un
    plan ilegible no puede tumbar el arranque de la sesion."""
    try:
        import yaml
    except ImportError:
        return None, "PyYAML no disponible"
    if not os.path.isfile(path):
        return None, "no existe"
    try:
        txt = open(path, encoding="utf-8", errors="replace").read()
        if not txt.startswith("---"):
            return None, "sin front-matter"
        fm = txt.split("---", 2)[1]
        d = yaml.safe_load(fm)
        if not isinstance(d, dict) or "stages" not in d:
            return None, "front-matter sin stages"
        return d, None
    except Exception as e:
        return None, f"{type(e).__name__}"


def evaluar_checkpoint(cp, cwd):
    """-> (estado, suma_peso). Estados: PASA · FALLA · NO_VERIFICABLE · pendiente ·
    manual · manual-sin-evidencia."""
    v = cp.get("verificador")
    if v in (None, "pendiente"):
        return "pendiente", 0
    if v == "manual":
        ev = cp.get("evidencia")
        if isinstance(ev, dict) and ev.get("fecha") and ev.get("quien") and ev.get("artefacto"):
            return "manual", cp.get("peso", 0)
        return "manual-sin-evidencia", 0
    from verificador_runner import ejecutar, SENAL_ENTORNO, TIMEOUT_DEFECTO
    rc, out, _seg, expiro = ejecutar(str(v), cwd, TIMEOUT_DEFECTO)
    if expiro:
        return "NO_VERIFICABLE", 0
    if rc == 0 and not (out or "").strip():
        return "NO_VERIFICABLE", 0            # misma regla que el runner: 0 sin salida no afirma
    if rc == 0:
        return "PASA", cp.get("peso", 0)
    if any(k in (out or "").lower() for k in SENAL_ENTORNO):
        return "NO_VERIFICABLE", 0
    return "FALLA", 0


def calcular(plan, cwd):
    stages, avisos = [], []
    for st in plan.get("stages", []):
        cps = st.get("checkpoints", []) or []
        detalle, suma = [], 0
        for cp in cps:
            estado, pts = evaluar_checkpoint(cp, cwd)
            suma += pts
            detalle.append({"id": cp.get("id"), "nombre": cp.get("nombre"), "estado": estado,
                            "peso": cp.get("peso", 0), "bloqueado_por": cp.get("bloqueado_por")})
        pct = min(100, suma)
        # Un stage no puede declararse terminado sin un solo hecho [D]: si todo su avance viene
        # de evidencia manual, queda en 99 y lo dice. "Lo aprobamos" no es "funciona".
        hay_pasa = any(d["estado"] == "PASA" for d in detalle)
        if pct >= 100 and not hay_pasa:
            pct, tope = 99, True
            avisos.append(f"{st['id']}: sin evidencia [D] — todo su avance es manual")
        stages.append({"id": st.get("id"), "nombre": st.get("nombre"), "peso": st.get("peso", 0),
                       "entrada": st.get("entrada"), "pct": pct, "checkpoints": detalle})

    # entrada no cumplida: NO se oculta el stage, se muestra con aviso (un stage empezado antes
    # de tiempo es informacion, y esconderlo es lo que hace que los planes mientan)
    por_id = {s["id"]: s for s in stages}
    for i, s in enumerate(stages):
        ent = s.get("entrada") or ""
        m = re.search(r"\b(S\d)\b", str(ent))
        prev = por_id.get(m.group(1)) if m else (stages[i - 1] if i else None)
        s["entrada_ok"] = True if prev is None else prev["pct"] >= 100
        if not s["entrada_ok"] and s["pct"] > 0:
            avisos.append(f"{s['id']}: iniciado sin entrada ({ent})")

    global_pct = sum(s["peso"] * s["pct"] / 100.0 for s in stages)
    actual = next((s for s in stages if s["pct"] < 100), stages[-1] if stages else None)

    bloqueos = [(d["id"], d["bloqueado_por"]) for s in stages for d in s["checkpoints"]
                if d.get("bloqueado_por")]
    todos = [d for s in stages for d in s["checkpoints"]]
    manuales = sum(1 for d in todos if d["estado"] == "manual")

    # Un scope change absorbido declara EN QUE CHECKPOINT entro. Antes esto se adivinaba
    # buscando el texto del destino dentro del stage: dos falsos positivos de dos, porque el
    # checkpoint que cubre un cambio casi nunca lo nombra igual. Un vinculo declarado se verifica;
    # una coincidencia de palabras, no.
    scs = plan.get("scope_changes", []) or []
    ids_cp = {d["id"] for s in stages for d in s["checkpoints"]}
    for sc in scs:
        dec = str(sc.get("decision", ""))
        if not dec.startswith("absorbido:"):
            continue
        sid, cp = dec.split(":", 1)[1], sc.get("checkpoint")
        if sid not in por_id:
            avisos.append(f"{sc['id']}: absorbido en {sid}, que no existe")
        elif not cp:
            avisos.append(f"{sc['id']}: absorbido en {sid} sin declarar checkpoint")
        elif cp not in ids_cp:
            avisos.append(f"{sc['id']}: declara checkpoint {cp}, que no existe")

    dod = []
    for d in plan.get("dod", []) or []:
        estado, _ = evaluar_checkpoint(d, cwd)
        dod.append({"id": d.get("id"), "estado": estado, "criterio": d.get("criterio")})
    dod_ok = sum(1 for d in dod if d["estado"] in ("PASA", "manual"))

    return {"iniciativa": plan.get("iniciativa", "?"), "stages": stages, "global": global_pct,
            "actual": actual, "bloqueos": bloqueos, "scope_changes": scs, "dod": dod,
            "dod_ok": dod_ok, "manuales": manuales, "total_cp": len(todos), "avisos": avisos}


def linea(r):
    a = r["actual"]
    return (f"{r['iniciativa']} · {a['id']} {a['nombre']} {a['pct']:.0f}% · "
            f"global {r['global']:.0f}% · bloqueos {len(r['bloqueos'])} · "
            f"scope changes {len(r['scope_changes'])} · DoD {r['dod_ok']}/{len(r['dod'])} · "
            f"manuales {r['manuales']}/{r['total_cp']}")


def main():
    for flag, fn in AUX.items():
        if flag in sys.argv:
            return fn()
    ap = argparse.ArgumentParser(description="Calcula el avance ejecutando los verificadores.")
    ap.add_argument("--plan", default=PLAN_DEFECTO)
    ap.add_argument("--detalle", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    plan, err = leer_plan(a.plan)
    if plan is None:
        print(f"plan: no legible ({err})")
        return 0                      # nunca romper a quien lo invoca
    r = calcular(plan, HOME)

    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1, default=str))
        return 0
    print(linea(r))
    if not a.detalle:
        return 0
    print()
    for s in r["stages"]:
        cps = []
        for d in s["checkpoints"]:
            t = f"{d['id']} {d['estado']}"
            if d.get("bloqueado_por"):
                t = f"{d['id']} BLOQUEADO: {d['bloqueado_por'][:44]}"
            cps.append(t)
        pre = "" if s["entrada_ok"] else "entrada no cumplida · "
        print(f"  {s['id']} {s['nombre']:16} {s['pct']:5.0f}%  {pre}" + " · ".join(cps))
    if r["scope_changes"]:
        print("  scope changes: " + " · ".join(f"{c['id']} {c.get('decision')}"
                                               for c in r["scope_changes"]))
    if r["dod"]:
        print("  DoD: " + " · ".join(f"{d['id']} {d['estado']}" for d in r["dod"]))
    for av in r["avisos"]:
        print(f"  aviso: {av}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(f"plan: no legible ({type(e).__name__})")
        sys.exit(2)
