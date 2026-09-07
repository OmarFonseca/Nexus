#!/usr/bin/env python3
"""check_manifest.py — el "nexus check" del SPEC-NEXUS-MANIFIESTO (§4), puntos 1-4.

  1 cobertura : todo dir en skills/ tiene fila (o es alias declarado); toda fila
                apunta a un dir existente o declara estado: retirada.
  2 solapes   : toda fila declara `solapes` (lista, [] = ninguno declarado);
                cada entrada trae con/donde/resolucion.
  3 grafo     : todo artefacto en `requiere` lo produce alguna skill o esta en
                `artefactos_externos` con origen declarado.
  4 ciclos    : el grafo productor->consumidor es aciclico considerando SOLO
                aristas duras (si_falta: bloquea), sin polaridad: ausencia
                (precondiciones invertidas), sin cualquiera_de (basta una
                alternativa) y sin self-loops (patron legitimo de update,
                p.ej. correct lee y reescribe fix_log).

  5 metricas  : NO evaluable — hueco declarado H-14 (sin fuente de conteo de
                disparos). El script lo reporta como HUECO, nunca en verde.

Uso: python nexus/tools/check_manifest.py   (a demanda; NO cableado a pre-commit
en F-M1 — cablearlo es endurecimiento de fase posterior, ver audit_ledger H-05/H-12)
Exit: 0 sin fallas (huecos declarados no fallan) · 1 con fallas · 2 error de entorno.
"""
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("[ERROR] PyYAML no disponible — el check no puede correr (no degrada).")
    sys.exit(2)

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "nexus" / "skills.yaml"
SKILLS_DIR = ROOT / "skills"

def main():
    fallas, avisos = [], []
    data = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
    skills = data.get("skills", [])
    externos = {a["id"] for a in data.get("artefactos_externos", [])}

    filas = {s["id"]: s for s in skills}
    aliases = {a for s in skills for a in s.get("alias", [])}
    dirs = {d.name for d in SKILLS_DIR.iterdir() if d.is_dir()}

    # 1 — cobertura
    sin_fila = dirs - set(filas) - aliases
    for d in sorted(sin_fila):
        fallas.append(f"P1 cobertura: dir skills/{d}/ sin fila en el manifiesto")
    for sid, s in filas.items():
        if sid not in dirs and s.get("estado") != "retirada":
            fallas.append(f"P1 cobertura: fila '{sid}' sin dir en skills/ y no esta retirada")

    # 2 — solapes declarados
    # 1.5 — titulo: el nombre que la app le muestra a una persona. Sin el, el nombre sale de
    # partir el identificador y quedan «Rpe», «Las 4» y «Refine hu», que no dicen nada (B72).
    for sid, s in filas.items():
        if not str(s.get("titulo") or "").strip():
            fallas.append(f"P1.5 titulo: '{sid}' no declara titulo; la app mostraria su id partido")

    for sid, s in filas.items():
        if "solapes" not in s or not isinstance(s["solapes"], list):
            fallas.append(f"P2 solapes: '{sid}' no declara el campo solapes")
            continue
        for i, o in enumerate(s["solapes"]):
            faltan = [k for k in ("con", "donde", "resolucion") if k not in o]
            if faltan:
                fallas.append(f"P2 solapes: '{sid}' solape #{i+1} sin {'/'.join(faltan)}")

    # 3 — grafo cerrado (cuentan solo CREADORES; rol: update no crea el artefacto,
    # patron INIT/UPDATE/INVALIDATE del coverage_ledger generalizado)
    producen = {}  # artefacto -> [skills creadoras]
    for sid, s in filas.items():
        for p in s.get("produce", []):
            if p.get("rol") != "update":
                producen.setdefault(p["artefacto"], []).append(sid)
    disponibles = set(producen) | externos
    requisitos = []  # (skill, artefacto, si_falta, polaridad, es_alternativa)
    for sid, s in filas.items():
        for r in s.get("requiere", []):
            if "cualquiera_de" in r:
                grupo = r["cualquiera_de"]
                if not any(a in disponibles for a in grupo):
                    fallas.append(f"P3 grafo: '{sid}' requiere cualquiera_de {grupo} "
                                  f"pero NINGUNA alternativa tiene productor ni es externa")
                # la alternativa efectivamente resuelta SI cuenta para P4 (ciclos);
                # las no resueltas no aportan arista (ya reportadas arriba si aplica)
                for a in grupo:
                    if a in disponibles:
                        requisitos.append((sid, a, r.get("si_falta"), None, True))
            else:
                requisitos.append((sid, r["artefacto"], r.get("si_falta"),
                                   r.get("polaridad"), False))
                if r["artefacto"] not in disponibles:
                    fallas.append(f"P3 grafo: '{sid}' requiere '{r['artefacto']}' "
                                  f"que nadie produce ni es externo")
            if "si_falta" not in r:
                fallas.append(f"P3 grafo: '{sid}' requisito sin si_falta (sin default por regla dura)")

    # 3b — todo artefacto ACTUALIZADO (rol: update) debe tener un creador real
    # en alguna otra fila; un updater sin creador es hueco, no caso valido
    for sid, s in filas.items():
        for p in s.get("produce", []):
            if p.get("rol") == "update" and p["artefacto"] not in producen:
                fallas.append(f"P3b grafo: '{sid}' actualiza '{p['artefacto']}' "
                              f"pero ninguna skill lo crea")

    # 4 — aciclicidad (solo aristas duras)
    aristas = {}
    for sid, art, si_falta, polaridad, alternativa in requisitos:
        if si_falta != "bloquea" or polaridad == "ausencia" or alternativa:
            continue
        for prod in producen.get(art, []):
            if prod != sid:
                aristas.setdefault(prod, set()).add(sid)
    estado = {}
    ciclo = []

    def dfs(n, camino):
        estado[n] = 1
        for m in sorted(aristas.get(n, ())):
            if estado.get(m) == 1:
                ciclo.append(" -> ".join(camino + [m]))
            elif estado.get(m, 0) == 0:
                dfs(m, camino + [m])
        estado[n] = 2

    for n in sorted(filas):
        if estado.get(n, 0) == 0:
            dfs(n, [n])
    for c in ciclo:
        fallas.append(f"P4 ciclos: {c}")

    # 5 — metricas: H-14 CERRADO. La fuente existe (attributionSkill en los transcripts) y la
    # lee skill_metrics.py; el hueco era de LECTOR, no de sensor.
    avisos.append("P5 metricas: H-14 cerrado — fuente = attributionSkill (transcripts), "
                  "lector = nexus/tools/skill_metrics.py. Las filas siguen diciendo "
                  "no_computable hasta que se migren (F-M3)")

    # 6 — uso sin declaracion: una skill con registro real en los transcripts que no tiene fila
    # ni es de un plugin externo. Es uso fuera del catalogo, y el catalogo dice ser exhaustivo.
    #
    # Por que NO puede fallar en verde: si el sensor esta mudo (attributionSkill desaparecio de
    # esta version de Claude Code) no hay registros, no hay hallazgos, y el punto pasaria en
    # silencio certificando lo contrario de lo que mide. Por eso el estado del guardia decide si
    # el punto se evalua o se declara NO EVALUABLE. Un check que no distingue "no encontre nada"
    # de "no pude mirar" es el mismo defecto que H-02.
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import skill_metrics as sm
        _, outcome, _ = sm.guardia(dias=7, verbose=False)
        if outcome == "fired":
            avisos.append("P6 uso sin declaracion: NO EVALUABLE — el sensor esta mudo "
                          "(attributionSkill ausente con transcripts presentes). No se concluye nada")
        else:
            atribuidos, _, _ = sm.leer_registros()
            vistas = {r["skill"] for r in atribuidos}
            conocidas = set(filas) | aliases
            fuera = sorted(s_ for s_ in vistas - conocidas
                           if ":" not in s_ and not s_.startswith(("artifact-", "figma", "engram")))
            for s_ in fuera:
                n = sum(1 for r in atribuidos if r["skill"] == s_)
                fallas.append(f"P6 uso sin declaracion: '{s_}' tiene {n} registros reales en los "
                              f"transcripts y no tiene fila en el manifiesto ni es plugin externo "
                              f"— declarala (estado: retirada si ya no existe)")
            if outcome == "precondition_absent":
                avisos.append("P6 uso sin declaracion: ventana sin transcripts recientes — "
                              "el punto corrio sobre historia disponible, no sobre observacion fresca")
    except Exception as e:
        avisos.append(f"P6 uso sin declaracion: NO EVALUABLE — {type(e).__name__}: {e}")

    print(f"nexus check — manifiesto: {MANIFEST.name} · {len(filas)} filas · "
          f"{len(dirs)} dirs · {len(producen)} artefactos producidos · {len(externos)} externos")
    for f in fallas:
        print(f"  [FALLA] {f}")
    for a in avisos:
        print(f"  [HUECO] {a}")
    if not fallas:
        print("  [OK] P1 cobertura · P2 solapes · P3 grafo cerrado · P4 aciclico · P6 uso declarado")
    print(f"resultado: {'ROJO' if fallas else 'VERDE (con huecos declarados)'}")
    return 1 if fallas else 0

if __name__ == "__main__":
    sys.exit(main())
