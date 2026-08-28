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
    """Pasa solo con telemetria de OTRA maquina. El propio export no cuenta: el criterio es que
    alguien mas haya instalado NEXUS y exportado, y contar el archivo propio lo daria por
    cumplido en el momento exacto en que uno corre `--export`. Falso verde detectado al
    exportar por primera vez: S5.4 salto a PASA con un solo archivo, el mio."""
    g = glob.glob(os.path.join(ROOT, "telemetria", "*.yaml"))
    try:
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        from skill_metrics import machine_id
        propio = machine_id()
    except Exception:
        propio = None
    ajenos = [f for f in g if propio not in os.path.basename(f)] if propio else g
    print(f"telemetria: {len(g)} archivo(s), {len(ajenos)} de otra maquina"
          + (f" (propio: {propio})" if propio else ""))
    return 0 if ajenos else 1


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


def _proyectos_registrados():
    """Los proyectos que el registry conoce. El framework ya sabe cuales son y donde viven: una
    lista fija adentro del check media la maquina de quien lo escribio, no el invariante."""
    try:
        import yaml
        d = yaml.safe_load(open(os.path.join(ROOT, "registry_of_projects.yaml"), encoding="utf-8"))
        return [p for p in (d.get("projects") or []) if isinstance(p, dict)]
    except Exception:
        return []


def _c_inv004_proyectos():
    todos = _proyectos_registrados()
    roots = [str(p["repo_root"]) for p in todos if p.get("repo_root")]
    aqui = [r for r in roots if os.path.isfile(os.path.join(r, ".gitignore"))]
    if not aqui:
        # "no puedo ver tus proyectos" no es "tus proyectos no migraron": sin esta rama, otra
        # maquina leia FALLA sobre un invariante que el check nunca llego a mirar.
        print(f"no evaluable: {len(roots)} proyecto(s) en el registry, ninguno alcanzable aqui")
        return 2
    n = 0
    for r in aqui:
        try:
            if "_verificacion.json" in open(os.path.join(r, ".gitignore"), encoding="utf-8").read():
                n += 1
        except Exception:
            pass
    # todo detector declara el universo que cubre y el que no: un proyecto sin repo_root salia
    # del conteo sin dejar rastro, y el denominador parecia el registry entero.
    omitidos = [f"{len(roots) - len(aqui)} no estan en esta maquina" if len(aqui) < len(roots) else "",
                f"{len(todos) - len(roots)} sin repo_root" if len(roots) < len(todos) else ""]
    detalle = ", ".join(x for x in omitidos if x)
    print(f"proyectos migrados con el 8.o item: {n}/{len(aqui)}"
          + (f" (de {len(todos)} en el registry: {detalle})" if detalle else ""))
    return 0 if n == len(aqui) else 1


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


def _c_frescura():
    """--frescura <glob> [--dias N] [--contra-core]

    ¿El ultimo artefacto de una skill sigue vigente? Dos preguntas distintas y ambas importan:
      - ANTIGUEDAD: cuantos dias hace que se produjo.
      - VERSION: contra que `nexus_core_version` se produjo, comparado con el CORE de hoy.

    Un artefacto de hace dos semanas y tres versiones no esta "mal estampado" — esta VIEJO, y la
    diferencia importa: nadie corrio la skill. Es la misma forma del aviso de mapa viejo que el
    parte ya emite, generalizada a cualquier skill que deje historico fechado (health, sentinel,
    audit, code-review, testing).
    """
    args = sys.argv
    try:
        patron = args[args.index("--frescura") + 1]
    except (ValueError, IndexError):
        print("uso: --frescura <glob> [--dias N] [--contra-core]")
        return 1
    dias_max = 14
    if "--dias" in args:
        try:
            dias_max = int(args[args.index("--dias") + 1])
        except (ValueError, IndexError):
            pass
    archivos = sorted(glob.glob(os.path.join(HOME, patron)), key=os.path.getmtime)
    if not archivos:
        print(f"sin artefactos para {patron}: la skill nunca produjo, o su salida cambio de ruta")
        return 1
    ultimo = archivos[-1]
    import datetime as _dt
    edad = (_dt.datetime.now() - _dt.datetime.fromtimestamp(os.path.getmtime(ultimo))).days
    problemas = []
    if edad > dias_max:
        problemas.append(f"{edad} dias sin correr (umbral {dias_max})")
    if "--contra-core" in args:
        try:
            txt = open(ultimo, encoding="utf-8", errors="replace").read(4000)
            m = re.search(r"nexus_core_version:\s*[\"']?(\d+\.\d+\.\d+)", txt)
            core = re.search(r"^version:\s*(\d+\.\d+\.\d+)",
                             open(os.path.join(ROOT, "CORE.md"), encoding="utf-8").read(4000), re.M)
            if m and core and m.group(1) != core.group(1):
                problemas.append(f"se produjo contra CORE {m.group(1)}, hoy es {core.group(1)}")
        except Exception as e:
            problemas.append(f"no se pudo comparar la version: {type(e).__name__}")
    nom = os.path.basename(ultimo)
    if problemas:
        print(f"{nom}: " + " · ".join(problemas))
        return 1
    print(f"{nom}: al dia ({edad} dias, {len(archivos)} artefactos)")
    return 0


def _c_charters():
    """Cuantos proyectos del registry tienen PROYECTO.md. Falla mientras sea 1 de 9 — el hueco
    esta presente y el verificador lo dice. Pasa cuando el ratio mejore o el registry cambie."""
    try:
        import yaml
        d = yaml.safe_load(open(os.path.join(ROOT, "registry_of_projects.yaml"), encoding="utf-8"))
        proys = d.get("projects") or []
    except Exception as e:
        print(f"registry ilegible: {type(e).__name__}")
        return 1
    raices = [p.get("repo_root") or p.get("repo_path") for p in proys if isinstance(p, dict)]
    con = [r for r in raices if r and os.path.isfile(os.path.join(r, "PROYECTO.md"))]
    try:
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        from evlog import resumen
        pg = sum(n for (a, _e, o), n in resumen(HOME).items()
                 if a == "proyecto_gate" and o == "precondition_absent")
    except Exception:
        pg = -1
    print(f"charters: {len(con)}/{len(raices)} proyectos · proyecto_gate: "
          f"{pg} precondition_absent")
    return 0 if len(con) > 1 else 1


def _c_charter_sin_uso():
    """Falla mientras nexus-charter siga sin registro en la ventana. Si el sensor esta mudo,
    NO afirma nada: un cero sin sensor no es un hallazgo."""
    try:
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import skill_metrics as sm
        _, outcome, _ = sm.guardia(dias=7, verbose=False)
        if outcome == "fired":
            print("NO EVALUABLE: el sensor esta mudo")
            return 1
        atribuidos, _, _ = sm.leer_registros()
        m = sm.agregar(atribuidos)
        s = m.get("nexus-charter")
        n = len(s["sesiones"]) if s else 0
        print(f"nexus-charter: {n} sesiones en la ventana")
        return 0 if n else 1
    except Exception as e:
        print(f"no se pudo medir: {type(e).__name__}")
        return 1


def _patron_proyectos():
    """Nombres que el export no debe contener: los ids del registry y cada tramo de sus repo_root.
    Con la lista fija, una fuga de los proyectos de OTRA persona pasaba como "sin fugas"."""
    nombres = set()
    for p in _proyectos_registrados():
        if p.get("project_id"):
            nombres.add(str(p["project_id"]))
        for tramo in re.split(r"[\\/]+", str(p.get("repo_root") or "").strip("\\/")):
            if tramo and ":" not in tramo:
                nombres.add(tramo)
    # sin nombres, una alternacion vacia matchea la cadena vacia y TODO export seria fuga
    return "|".join(re.escape(n) for n in sorted(nombres)) if nombres else r"(?!)"


def _c_export_sin_fugas():
    """La direccion que importa del export no es que el comando corra: es que NO FILTRE. Se busca
    en el archivo lo que el SPEC §8.2 prohibe — rutas, hostname, usuario, nombres de proyecto,
    ramas, cwd, transcripts. Un export que se escribe bien y filtra un path es peor que ninguno."""
    import re as _re
    g = glob.glob(os.path.join(ROOT, "telemetria", "*.yaml"))
    if not g:
        print("sin export: corre --export primero")
        return 1
    crudo = open(g[-1], encoding="utf-8", errors="replace").read()
    prohibido = {
        "ruta absoluta": r"[A-Za-z]:[\/]",
        "usuario": _re.escape(os.path.basename(os.path.expanduser("~"))),
        "nombre de proyecto": _patron_proyectos(),
        "cwd/rama/transcript": r"cwd|gitBranch|\.jsonl",
    }
    fugas = [n for n, pat in prohibido.items() if _re.search(pat, crudo, _re.I)]
    print(f"{os.path.basename(g[-1])}: " + ("sin fugas" if not fugas else f"FUGA -> {fugas}"))
    return 0 if not fugas else 1


def _c_hueco_cerrado():
    """S4.3: un hueco recorrio la vuelta ENTERA y cerro por ventana cumplida. Falla mientras
    ninguno haya llegado — que es lo correcto: la ventana la cierra el calendario, no un comando."""
    import re as _re
    cerrados, en_ventana = [], []
    for f in glob.glob(os.path.join(HOME, "docs", "bugs", "HUECO-*.md")):
        t = open(f, encoding="utf-8", errors="replace").read()
        if _re.search(r"^estado:\s*cerrado", t, _re.M):
            cerrados.append(os.path.basename(f)[:-3])
        m = _re.search(r"observadas:\s*(\d+)\}", t)
        r = _re.search(r"sesiones_requeridas:\s*(\d+)", t)
        if m and r and not cerrados[-1:] == [os.path.basename(f)[:-3]]:
            en_ventana.append(f"{os.path.basename(f)[:-3]} {m.group(1)}/{r.group(1)}")
    print(f"huecos cerrados: {len(cerrados)}" + (f" -> {cerrados}" if cerrados else "")
          + (f" · en ventana: {', '.join(en_ventana)}" if en_ventana else ""))
    return 0 if cerrados else 1


AUX = {"--hueco-cerrado": _c_hueco_cerrado,
       "--export-sin-fugas": _c_export_sin_fugas,
       "--frescura": _c_frescura,
       "--contar-charters": _c_charters,
       "--charter-sin-uso": _c_charter_sin_uso,
       "--contar-huecos-con-verificador": _c_huecos_con_verificador,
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


# ─────────────────────────── L7: el lazo de regresión ───────────────────────────
# Sin esto, "fallo la validacion" es una linea roja que alguien tiene que ver. El patron se copia
# del runner con las fichas: cuando un verificador que estaba en PASA vuelve a FALLA, el estado
# se REABRE solo y el parte lo grita. La diferencia entre un tablero y un lazo es exactamente
# esta: el tablero muestra el rojo de hoy; el lazo sabe que ayer estaba verde.

def _ruta_estado(plan_path):
    return os.path.join(os.path.dirname(os.path.abspath(plan_path)),
                        "_progreso-" + os.path.basename(plan_path).replace(".md", ".json"))


def detectar_regresiones(r, plan_path):
    """Compara con la ultima corrida y devuelve las regresiones. Persiste el estado nuevo.

    Solo cuenta como regresion PASA -> FALLA. `pendiente` o `NO_VERIFICABLE` NO son regresion:
    el primero es trabajo que aun no existe y el segundo es que no se pudo mirar — llamar
    regresion a cualquiera de los dos llenaria el parte de rojos que no significan nada, y un
    tablero que grita siempre deja de leerse."""
    actual = {}
    for s in r["stages"]:
        for d in s["checkpoints"]:
            actual[d["id"]] = d["estado"]
    for d in r["dod"]:
        actual[d["id"]] = d["estado"]

    ruta = _ruta_estado(plan_path)
    previo = {}
    try:
        with open(ruta, encoding="utf-8") as fh:
            previo = (json.load(fh) or {}).get("estados", {})
    except Exception:
        previo = {}

    regresiones = [{"id": k, "antes": previo[k], "ahora": v}
                   for k, v in actual.items()
                   if previo.get(k) == "PASA" and v == "FALLA"]
    try:
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        tmp = ruta + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"plan": os.path.basename(plan_path), "estados": actual,
                       "regresiones": regresiones}, fh, ensure_ascii=False, indent=1)
        os.replace(tmp, ruta)
    except Exception:
        pass
    return regresiones


def anotar_regresion(plan_path, regresiones):
    """Reabre el estado EN el plan: agrega `regresion:` al front-matter del checkpoint afectado.
    Igual que el runner con las fichas, toca solo la declaracion, nunca la narrativa."""
    if not regresiones:
        return False
    try:
        txt = open(plan_path, encoding="utf-8", errors="replace").read()
        partes = txt.split("---", 2)
        if len(partes) < 3:
            return False
        fm, cuerpo = partes[1], partes[2]
        hoy = __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc).date().isoformat()
        for g in regresiones:
            pat = re.compile(rf"^(      - id: {re.escape(g['id'])}\n)", re.M)
            if not pat.search(fm) or f"regresion: {{fecha: {hoy}, id: {g['id']}" in fm:
                continue
            # Sin comillas: en un rf-string el `\"` queda LITERAL y la fecha salia como
            # '\"2026-08-27\"' dentro del YAML. Parseaba —por eso no reventó nada— pero el
            # valor quedaba con las comillas adentro. Una fecha ISO no necesita comillas.
            fm = pat.sub(rf"\1        regresion: {{fecha: {hoy}, "
                         rf"id: {g['id']}, antes: PASA, ahora: FALLA}}\n", fm, count=1)
        open(plan_path, "w", encoding="utf-8", newline="").write("---" + fm + "---" + cuerpo)
        return True
    except Exception:
        return False


def linea(r):
    a = r["actual"]
    pre = f"*** REGRESION ({len(r.get('regresiones') or [])}) {SEP} " if r.get("regresiones") else ""
    return legible(pre + f"{r['iniciativa']} {SEP} {a['id']} {a['nombre']} {a['pct']:.0f}% {SEP} "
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


def autotest_regresion():
    """Provoca una regresion REAL sobre un plan fixture y comprueba el lazo entero.

    No basta con leer que el codigo compara PASA contra FALLA: hay que romper algo que hoy
    funciona y ver el ciclo completo — detectar, anotar en el plan, y limpiar al restaurar."""
    import shutil
    import tempfile
    fallos = []

    def ok(c, m):
        print(("  OK    " if c else "  *FALLA* ") + m)
        if not c:
            fallos.append(m)

    tmp = tempfile.mkdtemp()
    try:
        testigo = os.path.join(tmp, "testigo.txt")
        open(testigo, "w", encoding="utf-8").write("presente\n")
        cierre = "-" * 3
        plan = os.path.join(tmp, "_plan-fixture.md")
        cuerpo = (f"---\niniciativa: fixture-regresion\nobjetivo: \"probar el lazo\"\n"
                  f"fuera_de_alcance:\n  - que: \"nada\"\n    por_que: \"es un fixture\"\n"
                  f"stages:\n  - id: S0\n    nombre: X\n    peso: 100\n    entrada: null\n"
                  f"    salida: \"y\"\n    checkpoints:\n      - id: S0.1\n"
                  f"        nombre: \"el testigo existe\"\n        peso: 100\n"
                  f"        verificador: 'grep -q presente \"{testigo}\" && echo OK'\n"
                  f"dod:\n  - id: D1\n    criterio: \"z\"\n    verificador: pendiente\n"
                  f"{cierre}\nnarrativa\n")
        open(plan, "w", encoding="utf-8").write(cuerpo)

        p1, _ = leer_plan(plan)
        r1 = calcular(p1, HOME)
        g1 = detectar_regresiones(r1, plan)
        ok(r1["stages"][0]["checkpoints"][0]["estado"] == "PASA", "base: S0.1 en PASA")
        ok(not g1, "base: sin regresiones")

        open(testigo, "w", encoding="utf-8").write("roto\n")       # la regresion REAL
        p2, _ = leer_plan(plan)
        r2 = calcular(p2, HOME)
        g2 = detectar_regresiones(r2, plan)
        ok(r2["stages"][0]["checkpoints"][0]["estado"] == "FALLA", "tras romper: S0.1 en FALLA")
        ok(len(g2) == 1 and g2[0]["id"] == "S0.1", f"detecta la regresion ({g2})")
        ok(anotar_regresion(plan, g2), "anota la regresion en el plan")
        txt = open(plan, encoding="utf-8").read()
        ok("regresion:" in txt.split(cierre)[1], "la anotacion va en el front-matter")
        ok(txt.endswith("narrativa\n"), "la narrativa queda intacta")

        open(testigo, "w", encoding="utf-8").write("presente\n")   # restaurar
        p3, _ = leer_plan(plan)
        r3 = calcular(p3, HOME)
        g3 = detectar_regresiones(r3, plan)
        ok(not g3, "restaurado: la regresion desaparece")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"[regresion autotest] {'OK' if not fallos else str(len(fallos)) + ' FALLAS'}")
    return 1 if fallos else 0


def main():
    if "--autotest-regresion" in sys.argv:
        return autotest_regresion()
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
    r["regresiones"] = detectar_regresiones(r, a.plan)
    if r["regresiones"]:
        anotar_regresion(a.plan, r["regresiones"])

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
    for g in r.get("regresiones") or []:
        print(legible(f"  *** REGRESION: {g['id']} estaba PASA y volvio a FALLA"))
    for av in r["avisos"]:
        print(legible(f"  aviso: {av}"))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(f"plan: no legible ({type(e).__name__})")
        sys.exit(2)
