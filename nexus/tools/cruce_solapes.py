#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cruce_solapes.py — cruza los solapes DECLARADOS con el uso REAL. Read-only.

QUE RESPONDE
  `skills.yaml` declara pares de solape y su resolucion; `skill_metrics.py` sabe que skills se
  usaron. Ninguno de los dos, por si solo, dice lo unico que importa para priorizar:

    ACTIVO   las DOS partes se usaron en la ventana -> deuda real, dos piezas vivas haciendo
             lo mismo, y cuando una se corrija la otra queda vieja en silencio.
    TEORICO  una de las dos no tiene registro -> no hay conflicto operativo hoy.

  Es el corte que la auditoria del 2026-08-26 hizo a mano una vez; aca es un comando.

POR QUE NO ESCRIBE UN ARTEFACTO PROPIO
  Un YAML de solapes generado envejeceria en silencio: al dia siguiente declara activo un par que
  ya no lo es, y nadie lo nota porque el archivo se ve igual de prolijo. El calculo es barato
  sobre datos que ya existen, asi que se hace al momento. `--salida` existe SOLO para el cache
  que el parte de guardia consume en la sesion siguiente (el parte no puede pagar los ~20 s de
  leer los transcripts en cada arranque), y ese cache lleva su fecha.

EL SENSOR PUEDE ESTAR MUDO
  Si `attributionSkill` desaparece, `skill_metrics` da CEROS y todos los pares pareceran teoricos
  — un "no hay deuda" que en realidad es "no pude mirar". Por eso se propaga el estado del
  guardia: con `sensor: fired` la clasificacion se declara NO EVALUABLE y no se emite ningun
  veredicto.

Uso:
  python nexus/tools/cruce_solapes.py                 # tabla
  python nexus/tools/cruce_solapes.py --solo-activos
  python nexus/tools/cruce_solapes.py --json
  python nexus/tools/cruce_solapes.py --salida .nexus/_skills.json   # cache atomico
Exit: 0 ok · 2 no se pudo (sin PyYAML o sin manifiesto).
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))


def cruzar(desde=None, hasta=None, _uso=None):
    """-> dict con sensor, pares clasificados y skills sin registro.
    `_uso` ({skill: sesiones}) reemplaza la lectura de transcripts: es para el autotest, que
    prueba la clasificacion y no el historial de la maquina donde corre."""
    import yaml
    import skill_metrics as sm

    if _uso is not None:
        outcome, sesiones, ultimo = "inyectado", dict(_uso), {}
    else:
        _, outcome, _ = sm.guardia(dias=7, verbose=False)
        atribuidos, _, _ = sm.leer_registros(desde, hasta)
        m = sm.agregar(atribuidos)
        sesiones = {k: len(v["sesiones"]) for k, v in m.items()}
        ultimo = {k: (v["ultimo"].date().isoformat() if v["ultimo"] else None) for k, v in m.items()}

    data = yaml.safe_load(open(os.path.join(ROOT, "skills.yaml"), encoding="utf-8"))
    filas = {s["id"]: s for s in data.get("skills", [])}

    vistos, pares = set(), []
    for sid, s in filas.items():
        for o in s.get("solapes", []) or []:
            otro = o.get("con")
            if not otro:
                continue
            clave = tuple(sorted((sid, otro)))       # A~B y B~A son el MISMO solape
            if clave in vistos:
                continue
            vistos.add(clave)
            a, b = clave
            ua, ub = sesiones.get(a, 0), sesiones.get(b, 0)
            res = str(o.get("resolucion", ""))
            sin_resolver = any(k in res.lower() for k in ("pendiente", "diferid", "re-audit"))
            pares.append({
                "a": a, "b": b, "sesiones_a": ua, "sesiones_b": ub,
                "clase": "activo" if (ua and ub) else "teorico",
                "sin_resolver": sin_resolver,
                "resolucion": res[:90],
                "donde": str(o.get("donde", ""))[:70],
            })

    activas = {s["id"] for s in data.get("skills", []) if s.get("estado") == "activa"}
    sin_registro = sorted(({"skill": k, "ultimo": ultimo.get(k)} for k in activas
                           if not sesiones.get(k)), key=lambda d: d["skill"])
    pares.sort(key=lambda p: (p["clase"] != "activo", not p["sin_resolver"],
                              -(p["sesiones_a"] + p["sesiones_b"])))
    return {"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "sensor": outcome, "pares": pares, "sin_registro": sin_registro,
            "evaluable": outcome != "fired"}


def autotest():
    """Tres pruebas: que un par con uso en AMBAS partes sea activo y con uso en UNA sea teorico
    (uso inyectado: la version anterior exigia que el par fuera activo en el historial de la
    maquina del autor, y fallaba en cualquier otra), y que quitar un par del manifiesto se
    refleje sin tocar nada mas — lo que distingue un cruce calculado de un artefacto que envejece."""
    import shutil
    import tempfile
    fallos = []
    A, B = "nexus-create-skills", "nexus-create-agents"

    def ok(c, m):
        print(("  OK    " if c else "  *FALLA* ") + m)
        if not c:
            fallos.append(m)

    def par_de(res):
        return next((p for p in res["pares"] if {p["a"], p["b"]} == {A, B}), None)

    r = cruzar(_uso={A: 3, B: 2})
    par = par_de(r)
    ok(par is not None, "el par create-skills ~ create-agents aparece")
    if par:
        ok(par["clase"] == "activo", f"uso en ambas partes -> ACTIVO (dio '{par['clase']}')")
        ok(par["sin_resolver"], "marcado sin resolucion declarada (DIFERIDA al re-audit)")
    solo_a = par_de(cruzar(_uso={A: 3}))
    ok(solo_a is not None and solo_a["clase"] == "teorico",
       f"uso en una sola parte -> TEORICO (dio '{solo_a and solo_a['clase']}')")
    antes = len(r["pares"])

    # quitar ese par del manifiesto y ver si el cruce lo refleja, sin tocar nada mas
    man = os.path.join(ROOT, "skills.yaml")
    with tempfile.TemporaryDirectory() as tmp:
        bak = os.path.join(tmp, "skills.yaml")
        shutil.copy(man, bak)
        try:
            txt = open(man, encoding="utf-8").read()
            recortado = "\n".join(l for l in txt.splitlines()
                                  if not ("{con: nexus-create-agents," in l
                                          or "{con: nexus-create-skills," in l))
            open(man, "w", encoding="utf-8", newline="").write(recortado + "\n")
            r2 = cruzar(_uso={})
            sigue = par_de(r2) is not None
            ok(not sigue, "al quitar el par del manifiesto, desaparece del cruce")
            ok(len(r2["pares"]) == antes - 1,
               f"queda exactamente un par menos ({antes} -> {len(r2['pares'])})")
        finally:
            shutil.copy(bak, man)
    r3 = cruzar(_uso={})
    ok(len(r3["pares"]) == antes, f"restaurado el manifiesto, vuelven los {antes} pares")
    print(f"[cruce autotest] {'OK' if not fallos else str(len(fallos)) + ' FALLAS'}")
    return 1 if fallos else 0


def main():
    if "--autotest" in sys.argv:
        return autotest()
    ap = argparse.ArgumentParser(description="Cruza solapes declarados con uso real.")
    ap.add_argument("--solo-activos", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--salida", help="escribe el cache JSON atomicamente")
    ap.add_argument("--desde")
    ap.add_argument("--hasta")
    a = ap.parse_args()

    def f(x):
        return datetime.fromisoformat(x).replace(tzinfo=timezone.utc) if x else None
    try:
        r = cruzar(f(a.desde), f(a.hasta))
    except ImportError as e:
        print(f"[cruce] no se pudo: {e}")
        return 2
    except Exception as e:
        print(f"[cruce] no se pudo: {type(e).__name__}: {e}")
        return 2

    if a.salida:
        try:
            destino = os.path.dirname(os.path.abspath(a.salida))
            # `--salida .nexus/_skills.json` es relativa al cwd: corrido desde otro lado,
            # sembraba un `.nexus/` donde no habia repo. Medido el 2026-08-31: aparecio uno
            # dentro del directorio de memoria de Claude Code. NEXUS no escribe fuera de un
            # repo git; antes de crear el directorio, se exige que su padre lo sea.
            if os.path.basename(destino) == ".nexus" and not os.path.isdir(destino):
                padre = os.path.dirname(destino)
                if not os.path.isdir(os.path.join(padre, ".git")):
                    print("[cruce] me niego a crear %s: %s no es la raiz de un repo git. "
                          "Corre esto desde la raiz, o pasa una ruta absoluta." % (destino, padre))
                    return 2
            os.makedirs(destino, exist_ok=True)
            tmp = a.salida + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(r, fh, ensure_ascii=False, indent=1)
            os.replace(tmp, a.salida)       # atomico: un cache a medias es peor que ninguno
        except Exception as e:
            print(f"[cruce] no se pudo escribir {a.salida}: {e}")

    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return 0

    if not r["evaluable"]:
        print("[cruce] NO EVALUABLE — el sensor esta mudo (attributionSkill ausente). "
              "Sin uso real, TODO par pareceria teorico: eso no es 'no hay deuda', es 'no pude mirar'")
        return 0

    act = [p for p in r["pares"] if p["clase"] == "activo"]
    print(f"\nSOLAPES: {len(r['pares'])} pares unicos declarados · {len(act)} activos "
          f"(ambas partes con uso) · {len(r['pares']) - len(act)} teoricos\n")
    for p in r["pares"]:
        if a.solo_activos and p["clase"] != "activo":
            continue
        marca = "!" if (p["clase"] == "activo" and p["sin_resolver"]) else " "
        print(f" {marca}{p['clase']:8} {p['a']:22}~ {p['b']:22} "
              f"{p['sesiones_a']:3}/{p['sesiones_b']:<3} {p['resolucion'][:52]}")
    urgentes = [p for p in act if p["sin_resolver"]]
    if urgentes:
        print(f"\n  (!) {len(urgentes)} activo(s) SIN resolucion declarada: "
              + ", ".join(f"{p['a']}~{p['b']}" for p in urgentes))
    if r["sin_registro"]:
        print(f"\n  skills activas sin registro en la ventana: {len(r['sin_registro'])} — "
              + ", ".join(d["skill"] for d in r["sin_registro"][:6]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
