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


# ─────────────────────────── salida legible en cualquier consola ───────────────────────────
# El archivo esta en UTF-8 impecable y aun asi la linea salia con "?" en la consola real: el
# problema no es el CONTENIDO sino el CANAL. En Windows `sys.stdout.encoding` es cp1252, y al
# imprimir U+00B7 el interprete lo reemplaza. `check-encoding.py` no podia atraparlo porque
# valida archivos versionados (BOM, mojibake, UTF-8 invalido) — no la codificacion de stdout,
# que es una propiedad del entorno de quien lo ejecuta y cambia de maquina en maquina.
#
# Dos pasos: pedir UTF-8, y si el canal igual no puede con el caracter, degradar a ASCII. Un
# separador bonito no vale un reporte ilegible en la maquina de otro.
def _preparar_salida(forzar_ascii=None):
    """Decide separador segun lo que el DESTINO puede mostrar, no segun lo que Python acepte.

    Reconfigurar a UTF-8 a ciegas no alcanza: `sys.stdout.reconfigure` casi nunca falla, asi que
    los bytes salen igual y una consola de Windows en codepage 850 o 1252 los pinta como mojibake.
    Hay que preguntarle a la consola. Tres casos:
      - stdout redirigido (pipe/archivo): UTF-8 sin dudar, el destino es un archivo o el parte.
      - consola Windows: se consulta GetConsoleOutputCP(); solo 65001 (UTF-8) admite los acentos.
      - POSIX: basta con que el encoding declarado sepa codificarlos."""
    if forzar_ascii is not None:
        return "|" if forzar_ascii else "·"
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    try:
        if not sys.stdout.isatty():
            return "·"
        if os.name == "nt":
            import ctypes
            return "·" if ctypes.windll.kernel32.GetConsoleOutputCP() == 65001 else "|"
        "·—áéíóúñ".encode(getattr(sys.stdout, "encoding", None) or "ascii")
        return "·"
    except Exception:
        return "|"


SEP = _preparar_salida()
ASCII = SEP == "|"


def legible(s):
    """Translitera solo si el canal no soporta el caracter. No toca el contenido del plan en
    disco: lo que se degrada es la impresion, no el dato."""
    if not ASCII:
        return s
    tabla = str.maketrans("áéíóúÁÉÍÓÚñÑü·—", "aeiouAEIOUnNu|-")
    return s.translate(tabla).encode("ascii", "replace").decode("ascii")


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
    # Los CUATRO renglones de la pieza (c) del SPEC v2. El de skills admite dos formas: con
    # datos, o `NO EVALUABLE` cuando el sensor esta mudo — exigir solo la primera convertiria
    # un sensor caido en "bloque ausente", que es un diagnostico distinto y falso.
    renglones = (("skills sin uso", ("skills sin uso en 30d", "skills: NO EVALUABLE")),
                 ("solapes activos", ("solapes activos",)),
                 ("fichas sin verificar", ("fichas sin verificar", "verificacion de fichas")),
                 ("huecos abiertos", ("huecos abiertos",)))
    falta = [nombre for nombre, claves in renglones if not any(k in t for k in claves)]
    print("el parte responde los 4 renglones de la pieza (c)" if not falta
          else f"falta(n) el renglon de: {', '.join(falta)}")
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
    return legible(f"{r['iniciativa']} {SEP} {a['id']} {a['nombre']} {a['pct']:.0f}% {SEP} "
               f"global {r['global']:.0f}% {SEP} bloqueos {len(r['bloqueos'])} {SEP} "
               f"scope changes {len(r['scope_changes'])} {SEP} DoD {r['dod_ok']}/{len(r['dod'])} "
               f"{SEP} manuales {r['manuales']}/{r['total_cp']}")


def autotest():
    """Corre el calculador contra un plan-fixture con un checkpoint por estado. Existe para que
    'el calculador clasifica bien' sea un comando, y sobre todo para cubrir **FALLA**: romper un
    verificador del plan real apuntandolo a un archivo inexistente produce NO_VERIFICABLE, no
    FALLA, asi que ese lado quedaba sin probar."""
    fx = os.path.join(ROOT, "tools", "fixtures", "progreso", "plan-banco.md")
    plan, err = leer_plan(fx)
    if plan is None:
        print(f"[autotest] no se pudo leer el fixture: {err}")
        return 2
    r = calcular(plan, HOME)
    est = {d["id"]: d["estado"] for s in r["stages"] for d in s["checkpoints"]}
    fallos = []

    def ok(c, m):
        print(("  OK    " if c else "  *FALLA* ") + m)
        if not c:
            fallos.append(m)

    ok(est.get("S0.1") == "PASA", f"S0.1 PASA ({est.get('S0.1')})")
    ok(est.get("S0.2") == "FALLA", f"S0.2 FALLA — corre y devuelve rc!=0 ({est.get('S0.2')})")
    ok(est.get("S0.3") == "NO_VERIFICABLE", f"S0.3 NO_VERIFICABLE ({est.get('S0.3')})")
    ok(est.get("S0.4") == "NO_VERIFICABLE", f"S0.4 rc 0 sin salida -> NO_VERIFICABLE ({est.get('S0.4')})")
    ok(est.get("S0.5") == "pendiente", f"S0.5 pendiente ({est.get('S0.5')})")
    ok(est.get("S1.1") == "manual", f"S1.1 manual con evidencia ({est.get('S1.1')})")
    s0 = next(s for s in r["stages"] if s["id"] == "S0")
    s1 = next(s for s in r["stages"] if s["id"] == "S1")
    ok(s0["pct"] == 20, f"S0 = 20% (solo S0.1 suma) — dio {s0['pct']}")
    ok(s1["pct"] == 99, f"S1 topea en 99% por ser todo manual — dio {s1['pct']}")
    ok(any("sin evidencia [D]" in a for a in r["avisos"]), "avisa 'sin evidencia [D]'")
    ok(round(r["global"]) == 52, f"global = 52% — dio {round(r['global'])}")
    ok(any("SC-02" in a for a in r["avisos"]), "avisa el absorbido sin checkpoint (SC-02)")
    ok(not any("SC-01" in a for a in r["avisos"]), "NO avisa el absorbido que si declara checkpoint")
    ok(r["dod_ok"] == 1 and len(r["dod"]) == 2, f"DoD 1/2 — dio {r['dod_ok']}/{len(r['dod'])}")
    print(f"[autotest] {'OK' if not fallos else str(len(fallos)) + ' FALLAS'}")
    return 1 if fallos else 0


def main():
    if "--autotest" in sys.argv:
        return autotest()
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
        pre = "" if s["entrada_ok"] else f"entrada no cumplida {SEP} "
        print(legible(f"  {s['id']} {s['nombre']:16} {s['pct']:5.0f}%  {pre}") + legible(f" {SEP} ".join(cps)))
    if r["scope_changes"]:
        print(legible("  scope changes: " + f" {SEP} ".join(f"{c['id']} {c.get('decision')}"
                                                        for c in r["scope_changes"])))
    if r["dod"]:
        print(legible("  DoD: " + f" {SEP} ".join(f"{d['id']} {d['estado']}" for d in r["dod"])))
    for av in r["avisos"]:
        print(legible(f"  aviso: {av}"))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(f"plan: no legible ({type(e).__name__})")
        sys.exit(2)
