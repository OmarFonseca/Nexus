#!/usr/bin/env python3
"""
NEXUS · SessionStart — inyector del NUCLEO OPERACIONAL (operational_map) + parte de guardia

Al abrir/reanudar sesion en un repo con `.nexus/`, inyecta al contexto como se conecta
el sistema (el turno, los handlers, los comandos) y CUAN FRESCO esta ese conocimiento.
Razon de existir: un mapa desactualizado no se siente desactualizado — se razona sobre
el como si fuera cierto y se producen bugs.

Origen (hooks/PROMOTION.md, 2 violaciones registradas en `asistente-voz`):
  1. `repo_hash_at_update: '<git-head>'` sin resolver ~3 meses. Todo gate que lo comparaba
     contra un hash real era insatisfacible -> fallaba ABIERTO, sin una sola senal.
  2. El mapa declaraba 55 comandos cuando las hojas ejecutables reales eran 143, porque
     guardaba un resumen contado en vez de la enumeracion (contrato 12b).

Parte de guardia (SPEC-NEXUS-MANIFIESTO §3, F-M2): bugs abiertos, partes de exploracion
sin depositar, conocimiento en sombra sin promover, y el resultado de `nexus check`
(check_manifest.py) cuando el repo es el framework mismo. Corre AUNQUE no exista
operational_map.yaml — el framework no corre su propio pipeline sobre si mismo.

POR QUE SessionStart: el harness acepta `additionalContext` desde SessionStart (a diferencia
de PostCompact, que lo rechaza) — mismo hallazgo que usa `proyecto_sessionstart.py`.

Self-contained y fail-safe: cualquier excepcion -> exit 0 sin salida. Sin `.nexus/` ni
`nexus/skills.yaml` -> silencio. Sin PyYAML -> degrada, no calla.

Input : JSON por stdin (SessionStart): {cwd, source: startup|resume|clear|compact, ...}
Output: JSON hookSpecificOutput.additionalContext; si no aplica, nada.
"""
import glob
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone

MAX_LINEAS = 30
PLACEHOLDER_RE = re.compile(r"^\s*(<[^>]*>|TODO|PENDING|\?+)\s*$", re.IGNORECASE)
BUG_ESTADO_RE = re.compile(r"^estado:\s*(\S+)", re.MULTILINE)


_ACTOR = "map_sessionstart"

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

def find_root(cwd):
    """Repo con .nexus/ (proyecto NEXUS-activo) O nexus/skills.yaml (el framework
    mismo, que no corre su propio pipeline sobre si y por eso no tiene
    operational_map.yaml). El parte de guardia corre en cualquiera de los dos;
    la seccion de mapa operacional se gatea aparte, por si falta el mapa."""
    d = os.path.abspath(cwd or os.getcwd())
    for _ in range(25):
        if os.path.isdir(os.path.join(d, ".nexus")) or \
           os.path.isfile(os.path.join(d, "nexus", "skills.yaml")):
            return d
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
    return None


def git_head(repo):
    try:
        r = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=repo,
                           capture_output=True, text=True, timeout=5)
        return r.stdout.strip() or None
    except Exception:
        return None


def commits_desde(repo, base):
    try:
        r = subprocess.run(["git", "rev-list", "--count", f"{base}..HEAD"], cwd=repo,
                           capture_output=True, text=True, timeout=5)
        return int(r.stdout.strip())
    except Exception:
        return None


def _hooks_declarados(repo):
    """Actores declarados en los WIRING — el DENOMINADOR del enforcement.

    Se lee de la fuente DECLARATIVA, nunca del log: el log solo conoce a los que ya emitieron,
    y preguntarle "cuantos hay" es pedirle el inventario a quien solo ve lo presente. Reusa
    check_wiring en vez de reimplementar la resolucion de actor, para que B27 no pueda
    divergir entre los dos lectores. Set vacio = denominador no legible (proyecto cliente,
    donde los instaladores no viven en el repo)."""
    try:
        from check_wiring import wiring_de, dir_de_hooks, actor_de, INSTALADORES
    except Exception:
        return set()
    actores = set()
    for inst in INSTALADORES:
        try:
            if not inst.is_file():
                continue
            wiring, err = wiring_de(inst)
            if err:
                continue
            hdir = dir_de_hooks(inst)
            for _e, _m, script, _t in wiring:
                actores.add(actor_de(hdir / script, script))
        except Exception:
            continue
    return actores

def dias_desde(iso):
    try:
        s = str(iso).replace("Z", "+00:00")
        d = datetime.fromisoformat(s)
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - d).days
    except Exception:
        return None


def hash_por_regex(texto):
    m = re.search(r"^repo_hash_at_update:\s*['\"]?([^'\"\n]+)", texto, re.MULTILINE)
    return m.group(1).strip() if m else None


def seccion_mapa_operacional(repo, L, alertas):
    """Frescura + nucleo operacional. Requiere operational_map.yaml; si no existe,
    no agrega nada (el llamador decide si el resto del parte de guardia continua)."""
    mapa_path = os.path.join(repo, ".nexus", "operational_map.yaml")
    if not os.path.isfile(mapa_path):
        return

    texto = open(mapa_path, encoding="utf-8", errors="replace").read()
    head = git_head(repo)

    M = None
    try:
        import yaml
        M = yaml.safe_load(texto)
    except Exception:
        M = None

    declarado = (M or {}).get("repo_hash_at_update") if isinstance(M, dict) else None
    if not declarado:
        declarado = hash_por_regex(texto)

    # ── frescura ─────────────────────────────────────────────────────
    if declarado and PLACEHOLDER_RE.match(str(declarado)):
        alertas.append(
            f"MAPA CON PLACEHOLDER SIN RESOLVER (repo_hash_at_update: {declarado!r}). "
            "Todo gate que lo compare contra un hash real es insatisfacible y falla "
            "ABIERTO. Corre /nexus-map antes de confiar en este mapa.")
    elif declarado and head and declarado != head:
        n = commits_desde(repo, declarado)
        det = f"{n} commits atras" if n is not None else "desfasado"
        alertas.append(f"MAPA DESACTUALIZADO: se genero en {declarado}, HEAD es {head} ({det}). "
                       "Corre /nexus-sentinel para medir el drift real.")

    # ── nucleo operacional ───────────────────────────────────────────
    if not isinstance(M, dict):
        return
    # El nucleo se lee de un mapa con `commands` como mapa de familias. Medido el 2026-09-10:
    # 26 de 31 mapas de una maquina lo traen como lista, y esta seccion lanzaba y dejaba mudo
    # al hook entero. Con otra forma se queda el aviso de frescura de arriba y nada mas.
    if not isinstance(M.get("commands") or {}, dict) or not isinstance(M.get("handlers") or {}, dict)             or not isinstance(M.get("paths") or {}, dict):
        return

    cmds = ((M.get("commands") or {}).get("catalog_commands") or {})
    eps = ((M.get("commands") or {}).get("http_endpoints") or {})
    hs = ((M.get("handlers") or {}).get("response_handlers") or {})
    rec = M.get("command_reconciliation") or {}

    L.append("[NEXUS·MAPA] Nucleo operacional del proyecto (no lo re-derives leyendo codigo):")
    seq = ((M.get("paths") or {}).get("pipeline_principal") or {}).get("sequence") or []
    if seq:
        nodos = [str(s.get("node", "")).split(" (")[0] for s in seq if isinstance(s, dict)]
        L.append("  turno : " + " -> ".join(nodos[:8]))
    if hs.get("count"):
        L.append(f"  handlers: {hs['count']} por response_code — " +
                 ", ".join(hs.get("members") or [])[:150])
    if cmds.get("count"):
        bp = cmds.get("by_plugin") or {}
        resumen = " ".join(f"{k}:{v}" for k, v in list(bp.items())[:8])
        L.append(f"  comandos: {cmds['count']} hojas ejecutables"
                 f" ({cmds.get('executable', '?')} ejecutables, {cmds.get('active', '?')} activas)")
        if resumen:
            L.append(f"            {resumen}")
    if eps.get("count"):
        L.append(f"  endpoints HTTP: {eps['count']}")

    if rec.get("unaccounted") not in (None, 0):
        alertas.append(f"command_reconciliation con {rec['unaccounted']} comandos sin "
                       "contabilizar contra su fuente externa.")

    # ── contratos de ambiente (capture derivado; opcional) ───────
    env_path = os.path.join(repo, ".nexus", "captures", "environment_contracts.yaml")
    try:
        import yaml as _ye
        EC = _ye.safe_load(open(env_path, encoding="utf-8", errors="replace").read())
        ambs = (EC or {}).get("ambientes") or {}
        if ambs:
            L.append(f"  ambientes: {len(ambs)} contratos — cada uno enciende un SUBCONJUNTO "
                     "del catalogo, no los " + str(cmds.get("count", "?")) + ":")
            for nombre in sorted(ambs)[:4]:
                a = ambs[nombre] or {}
                d = a.get("distintivos") or {}
                L.append(f"    {nombre:11s} {a.get('comandos_habilitados', '?'):>3} cmds"
                         f" · {d.get('ADV_MODEL_PROFILE', '?')}"
                         f" · backend={d.get('ADV_EXTERNAL_BACKEND_TYPE', '?')}"
                         f" · subcentro={d.get('ADV_SUBCENTRO_SCOPE') or '(sin)'}")
            if len(ambs) > 4:
                L.append(f"    (+{len(ambs)-4} ambientes mas en el capture)")
            dif = (EC or {}).get("distintivos_que_difieren") or {}
            if dif:
                L.append("    difieren entre ambientes: " + ", ".join(sorted(dif))[:110])

        # Flags: con trunk unico, la flag ES la diferencia entre ambientes.
        fl = (EC or {}).get("flags") or {}
        if fl.get("canonicas"):
            difn = len(fl.get("diferencian_ambientes") or {})
            off = len(fl.get("apagadas_en_todos") or [])
            on = len(fl.get("encendidas_en_todos") or [])
            L.append(f"  flags: {fl['canonicas']} canonicas — solo {difn} diferencian "
                     f"ambientes ({off} apagadas en todos, {on} encendidas en todos)")
            dd = fl.get("diferencian_ambientes") or {}
            if dd:
                L.append("    las que separan: " + ", ".join(sorted(dd))[:140])
            if fl.get("no_canonicas_en_contrato"):
                alertas.append("Hay ADV_ENABLE_* en contratos que NO estan en "
                               f"CANONICAL_FLAGS: {fl['no_canonicas_en_contrato']}. "
                               "El codigo no las conoce — no hacen nada.")
            if fl.get("ausentes_por_ambiente"):
                alertas.append("Flags canonicas AUSENTES de algun contrato: "
                               f"{fl['ausentes_por_ambiente']} — toman su default, "
                               "no lo que el contrato deberia declarar.")
    except Exception:
        pass

    # ── que es un comando VALIDO (capture derivado; opcional) ────
    # "Valido" no es una sola cosa, y confundir dos de sus sentidos ya mato un
    # mecanismo entero en silencio. Sin esto en el arranque, cada sesion vuelve
    # a descubrirlo — o peor, no lo descubre.
    val_path = os.path.join(repo, ".nexus", "captures", "command_validity.yaml")
    try:
        import yaml as _yv
        CV = _yv.safe_load(open(val_path, encoding="utf-8", errors="replace").read())
        capas = (CV or {}).get("capas") or {}
        if capas:
            L.append("  validez de comandos — NO son sinonimos:")
            L.append("    " + " · ".join(
                f"{k}={capas[k].get('n')}" for k in
                ("universo", "plantillas", "hojas", "ejecutable", "activo")
                if k in capas))
            L.append("    exists()/as_routing_view() ven SOLO plantillas; el operador "
                     "ejecuta HOJAS. Para '¿existe?' usa id_universe().")
        cont = (CV or {}).get("contradicciones") or {}
        ciegos = cont.get("ejecutable_pero_exists_false") or []
        if ciegos:
            alertas.append(
                f"{len(ciegos)} comandos son ejecutables pero exists() dice False "
                "(es hoja, no plantilla). Varios get_*/is_* del CommandCatalog son "
                "CIEGOS a las hojas y devuelven vacio o el default: antes de usar uno "
                "para decidir, comprobalo contra una hoja real. Las variantes que si "
                "funcionan son get_smart_*.")
    except Exception:
        pass

    # ── que FORMAS de pedir acepta el ADV (autorado + derivado) ──
    tax_path = os.path.join(repo, ".nexus", "captures", "command_taxonomy.yaml")
    try:
        import yaml as _yt
        CT = _yt.safe_load(open(tax_path, encoding="utf-8", errors="replace").read())
        tipos = (CT or {}).get("tipos_operativos") or {}
        if tipos:
            multi = [k for k, v in tipos.items()
                     if isinstance(v, dict) and v.get("multi_turno")]
            L.append(f"  formas de pedir: {len(tipos)} tipos operativos + "
                     f"{len((CT.get('tipos_dispatcher') or {}))} intents del dispatcher"
                     f" — {len(multi)} son MULTI-TURNO: " + ", ".join(multi))
            L.append("    el multi-turno que pierde el hilo es el dolor #1: ver "
                     "captures/command_taxonomy.yaml (con ejemplos del architect).")
    except Exception:
        pass

    # ── que corre desplegado (capture derivado; opcional) ────────
    # El repo no es el sistema: build-once/deploy-many significa que lo desplegado
    # puede ser una imagen vieja. Leer codigo de HEAD y razonar sobre prod como si
    # fueran lo mismo es como confiar en un mapa desactualizado.
    dep_path = os.path.join(repo, ".nexus", "captures", "deployed_state.yaml")
    try:
        import yaml as _yd
        DS = _yd.safe_load(open(dep_path, encoding="utf-8", errors="replace").read())
        deps = (DS or {}).get("despliegues") or {}
        piezas, atrasados, edades = [], [], []
        for nombre in sorted(deps):
            d = deps[nombre] or {}
            ed = dias_desde(d.get("probed_at") or d.get("ultimo_intento"))
            if ed is not None:
                edades.append(ed)
            if d.get("sin_endpoint_version"):
                piezas.append(f"{nombre}=? (previo a /version)")
                atrasados.append(f"{nombre} corre una imagen ANTERIOR al endpoint "
                                 "/version — mas atras que cualquier SHA medible")
                continue
            sha = d.get("sha")
            if not sha:
                piezas.append(f"{nombre}=sin dato")
                continue
            n = commits_desde(repo, sha)
            if n is None:
                piezas.append(f"{nombre}={sha} (SHA ajeno a este repo)")
            elif n == 0:
                piezas.append(f"{nombre}={sha} (al dia)")
            else:
                piezas.append(f"{nombre}={sha} ({n} atras)")
                atrasados.append(f"{nombre} corre {sha}, {n} commits atras de HEAD")
        if piezas:
            vieja = max(edades) if edades else None
            suf = f" — registro de hace {vieja}d" if vieja is not None else ""
            L.append("  desplegado: " + " · ".join(piezas) + suf)
            if atrasados:
                alertas.append("Lo desplegado NO es HEAD: " + " ; ".join(atrasados) +
                               ". Al hablar de un bug de produccion, razona sobre el "
                               "codigo de ESE SHA, no el del working tree.")
            if vieja is not None and vieja > 14:
                alertas.append(f"El registro de despliegues tiene {vieja} dias — no "
                               "prueba que hoy siga corriendo ese SHA. Re-sondear: "
                               "python scripts/probe_deployed_state.py --probe")
    except Exception:
        pass


def seccion_parte_de_guardia(repo, L, alertas):
    """SPEC-NEXUS-MANIFIESTO §3: bugs abiertos, partes sin depositar, conocimiento en
    sombra sin promover, nexus check (si el repo es el framework), reconciliaciones
    abiertas. Corre SIEMPRE que haya repo (con o sin operational_map.yaml)."""

    # bugs abiertos del ledger local (docs/bugs/, nexus-bugs)
    try:
        bugs_glob = glob.glob(os.path.join(repo, "docs", "bugs", "BUG-*.md"))
        abiertos_bugs = []
        for bp in bugs_glob:
            txt = open(bp, encoding="utf-8", errors="replace").read(2000)
            m = BUG_ESTADO_RE.search(txt)
            estado = m.group(1) if m else "?"
            if estado not in ("cerrado",):
                abiertos_bugs.append((os.path.basename(bp), estado))
        if abiertos_bugs:
            L.append(f"  bugs abiertos: {len(abiertos_bugs)}/{len(bugs_glob)} "
                     "(" + ", ".join(f"{n}:{e}" for n, e in abiertos_bugs[:5]) + ")")
    except Exception:
        pass

    # verificacion de fichas — resultado del runner que se lanzo en background al abrir la
    # sesion ANTERIOR (.nexus/_verificacion.json). Es asincrono a proposito: la corrida completa
    # mide 26.8 min y el camino feliz 137 s, asi que en linea multiplicaria el arranque por 20.
    # Por eso el bloque SIEMPRE fecha su dato: un resultado de otro dia sigue sirviendo, pero
    # el lector tiene que saber que no es de hoy.
    try:
        vp = os.path.join(repo, ".nexus", "_verificacion.json")
        if os.path.isfile(vp):
            with open(vp, encoding="utf-8", errors="replace") as fh:
                v = json.load(fh)
            if v.get("completo"):
                res = v.get("resultados", [])
                cuenta = {}
                for r in res:
                    cuenta[r.get("clase", "?")] = cuenta.get(r.get("clase", "?"), 0) + 1
                gen = str(v.get("generado", ""))[:10]
                hoy = datetime.now(timezone.utc).date().isoformat()
                # NUNCA "muerta" ni "sana": se nombra lo observado, con su fecha
                orden = ("FALLA", "NO_VERIFICABLE", "abierto_sin_verificador", "PASA",
                         "descartado_sin_verificador")
                partes_txt = [f"{cuenta[c]} {c}" for c in orden if c in cuenta]
                for c in cuenta:
                    if c not in orden:
                        partes_txt.append(f"{cuenta[c]} {c}")
                sufijo = "" if gen == hoy else f" · resultado de {gen}"
                L.append(f"  verificacion de fichas: {' · '.join(partes_txt)}{sufijo}")
                if cuenta.get("FALLA"):
                    ids = [r["id"] for r in res if r.get("clase") == "FALLA"][:3]
                    alertas.append("verificadores en FALLA (el defecto volvio): "
                                   + ", ".join(str(i) for i in ids))
                sin_ver = [r["id"] for r in res if r.get("clase") == "abierto_sin_verificador"]
                if sin_ver:
                    L.append(f"  fichas sin verificar: {len(sin_ver)} — "
                             + ", ".join(str(i) for i in sin_ver[:4]))
                huecos = [r["id"] for r in res
                          if str(r.get("id", "")).startswith("HUECO-")
                          and r.get("clase") in ("FALLA", "abierto_sin_verificador")]
                if huecos:
                    L.append(f"  huecos abiertos: {len(huecos)} — "
                             + ", ".join(str(i) for i in huecos[:4]))
                if v.get("saltadas"):
                    L.append(f"    saltadas por clase (corre --all): {len(v['saltadas'])}")
        # su ausencia NO es un hallazgo: la primera sesion en un repo todavia no tiene dato,
        # y el hook de background pudo no haber terminado. Silencio, no aviso.
    except Exception:
        pass

    # skills: uso y solapes activos (cache _skills.json, escrito por el mismo disparo de
    # background que la verificacion). Lo que se nombra es lo OBSERVADO — "sin uso en 30d" con
    # su ultima fecha, nunca "muerta": el sensor mira una ventana movil, no una lapida, y una
    # skill puede actuar por hook, por regla de CLAUDE.md o leida como referencia sin dejar
    # atribucion (skill_metrics, seccion QUE NO MIDE).
    try:
        sp = os.path.join(repo, ".nexus", "_skills.json")
        if os.path.isfile(sp):
            with open(sp, encoding="utf-8", errors="replace") as fh:
                sk = json.load(fh)
            gen = str(sk.get("generado", ""))[:10]
            hoy = datetime.now(timezone.utc).date().isoformat()
            suf = "" if gen == hoy else f" · dato de {gen}"
            if not sk.get("evaluable", True):
                # ceros con el sensor mudo se leerian como "nadie usa las skills": el peor
                # modo de falla, porque parece un hallazgo
                L.append("  skills: NO EVALUABLE — el sensor de uso esta mudo "
                         "(attributionSkill ausente); NO leer los ceros como caida de uso")
            else:
                sr = sk.get("sin_registro", []) or []
                if sr:
                    muestra = ", ".join(
                        f"{d['skill']} (ultimo uso {d['ultimo']})" if d.get("ultimo")
                        else f"{d['skill']} (sin registro en la ventana)" for d in sr[:3])
                    L.append(f"  skills sin uso en 30d: {len(sr)} — {muestra}{suf}")
                act = [p for p in (sk.get("pares") or []) if p.get("clase") == "activo"]
                urg = [p for p in act if p.get("sin_resolver")]
                if act:
                    linea = f"  solapes activos: {len(act)} de {len(sk.get('pares') or [])} pares"
                    if urg:
                        linea += (" · sin resolucion: "
                                  + ", ".join(f"{p['a']}~{p['b']}" for p in urg[:2]))
                    L.append(linea + suf)
    except Exception:
        pass

    # iniciativas en curso: avance y REGRESIONES. Se lee el estado que dejo la ultima corrida de
    # progreso.py — el parte no ejecuta verificadores (algunos tardan), solo publica lo ultimo
    # calculado. Una regresion es lo unico que sube a `alertas`: que algo que YA funcionaba
    # dejara de funcionar es la unica clase de rojo que no puede esperar a que alguien mire.
    try:
        for ep in sorted(glob.glob(os.path.join(repo, ".nexus", "_progreso-*.json"))):
            with open(ep, encoding="utf-8", errors="replace") as fh:
                pr = json.load(fh)
            regs = pr.get("regresiones") or []
            nom = str(pr.get("plan", "")).replace("_plan-", "").replace(".md", "")
            if regs:
                ids = ", ".join(str(g.get("id")) for g in regs[:4])
                alertas.append(f"REGRESION en {nom}: {ids} estaba(n) en PASA y volvio(eron) a "
                               f"FALLA. Algo que ya funcionaba dejo de funcionar")
            else:
                est = pr.get("estados") or {}
                pend = sum(1 for v in est.values() if v in ("pendiente", "FALLA"))
                if est:
                    L.append(f"  iniciativa {nom}: {len(est) - pend}/{len(est)} checkpoints en "
                             f"verde · sin regresiones")
    except Exception:
        pass

    # partes de exploracion pendientes (efimeros que sobrevivieron a la tarea)
    try:
        partes = glob.glob(os.path.join(repo, ".nexus", "_parte-*.yaml"))
        if partes:
            L.append(f"  partes de exploracion sin depositar: {len(partes)} "
                     "(" + ", ".join(os.path.basename(p) for p in partes[:5]) + ")")
    except Exception:
        pass

    # distancia en commits del ancla de cada artefacto mayor. Un artefacto anclado
    # 74 commits atras tuvo 41% de sus citas rotas (adv, 2026-08-26): la antiguedad
    # del ancla predice la rotura, y sin esta linea solo se descubre auditando.
    try:
        anclas, verificadas = [], []
        for rel in ("flows.yaml", "operational_map.yaml", "coverage_ledger.yaml"):
            ap = os.path.join(repo, ".nexus", rel)
            if not os.path.isfile(ap):
                continue
            # el campo vive en la cabecera o al final (flows.yaml lo pone en la
            # linea 10691): se miran las dos puntas sin cargar el archivo entero
            with open(ap, encoding="utf-8", errors="replace") as fh:
                cab = fh.read(4000)
                try:
                    fh.seek(max(0, os.path.getsize(ap) - 4000))
                    cola = fh.read()
                except Exception:
                    cola = ""
            todo = cab + "\n" + cola
            m = re.search(r"^repo_hash_at_update:\s*['\"]?([0-9a-f]{7,40})['\"]?",
                          todo, re.M)
            # citas_verificadas_at es OTRO hecho: contra que commit se verificaron las
            # citas file:line. Un artefacto puede tener el ancla vieja y las citas al dia.
            v = re.search(r"^citas_verificadas_at:\s*['\"]?([0-9a-f]{7,40})['\"]?",
                          todo, re.M)
            if v:
                rv = subprocess.run(["git", "rev-list", "--count", f"{v.group(1)}..HEAD"],
                                    cwd=repo, capture_output=True, text=True, timeout=10)
                if rv.returncode == 0 and rv.stdout.strip().isdigit():
                    verificadas.append((rel, int(rv.stdout.strip())))
            if not m:
                continue
            r = subprocess.run(["git", "rev-list", "--count", f"{m.group(1)}..HEAD"],
                               cwd=repo, capture_output=True, text=True, timeout=10)
            if r.returncode == 0 and r.stdout.strip().isdigit():
                anclas.append((rel, int(r.stdout.strip())))
        if anclas:
            anclas.sort(key=lambda x: -x[1])
            L.append("  anclas de conocimiento: " +
                     " · ".join(f"{n}: {d} commits" for n, d in anclas))
            if verificadas:
                verificadas.sort(key=lambda x: -x[1])
                L.append("  citas verificadas: " +
                         " · ".join(f"{n}: hace {d} commits" if d else f"{n}: al dia"
                                    for n, d in verificadas))
            # un ancla vieja con citas al dia NO es la misma alerta: la procedencia
            # esta sana aunque el conocimiento no se haya re-derivado
            al_dia = {n for n, d in verificadas if d == 0}
            viejo = [n for n, d in anclas if d >= 50 and n not in al_dia]
            if viejo:
                alertas.append(
                    f"{', '.join(viejo)} anclado a 50+ commits de HEAD — sus citas "
                    "file:line pueden estar rotas sin que sentinel lo vea (ledger "
                    "DESALINEACION-DE-ANCLAS-ENTRE-ARTEFACTOS). Cedazo: "
                    "python nexus/tools/check_citas.py <repo>")
    except Exception:
        pass

    # conocimiento en sombra pendiente de promocion (Shadow Mode, CORE §9)
    try:
        preview = os.path.join(repo, ".nexus_preview")
        if os.path.isdir(preview):
            n = sum(len(fs) for _, _, fs in os.walk(preview))
            if n:
                L.append(f"  conocimiento en sombra sin promover: {n} archivos en "
                         ".nexus_preview/ — corre /nexus-prepare o /nexus-audit "
                         "(reviewer_pass) para promoverlo o descartarlo")
    except Exception:
        pass

    # nexus check (solo si ESTE repo es el framework NEXUS mismo, no un proyecto
    # cliente): nexus/skills.yaml es un artefacto exclusivo del propio framework.
    try:
        check_script = os.path.join(repo, "nexus", "tools", "check_manifest.py")
        manifest = os.path.join(repo, "nexus", "skills.yaml")
        if os.path.isfile(check_script) and os.path.isfile(manifest):
            r = subprocess.run([sys.executable, check_script], cwd=repo,
                               capture_output=True, text=True, timeout=15)
            ultima = (r.stdout or "").strip().splitlines()
            resumen = ultima[-1] if ultima else "sin salida"
            L.append(f"  nexus check (skills.yaml): {resumen}")
            if "ROJO" in resumen:
                alertas.append("nexus check en ROJO — ver salida completa de "
                               "python nexus/tools/check_manifest.py")
    except Exception:
        pass

    # nexus check-wiring: el veredicto del cableado entra al parte por la misma puerta que el
    # manifiesto. Sin esto, W2 podia acertar y no cambiar nada — corria solo pero su hallazgo
    # no llegaba a ningun lado. Es la propiedad "muta veredicto" de la terna del lazo cerrado.
    try:
        check_w = os.path.join(repo, "nexus", "tools", "check_wiring.py")
        if os.path.isfile(check_w):
            r = subprocess.run([sys.executable, check_w], cwd=repo,
                               capture_output=True, text=True, timeout=20)
            lineas = (r.stdout or "").strip().splitlines()
            veredicto = lineas[-1] if lineas else "sin salida"
            L.append(f"  nexus check-wiring (cableado): {veredicto}")
            if "ROJO" in veredicto:
                alertas.append("check-wiring en ROJO — hay un hook DECLARADO que no esta "
                               "cableado o quedo huerfano. Correr python hooks/install/install.py")
    except Exception:
        pass

    # propiocepcion: 1 linea con la actividad del enforcement (presupuesto declarado: <=2)
    try:
        sys.path.insert(0, os.path.join(repo, "nexus", "tools"))
        from evlog import resumen as _res, sesiones_observadas as _ses
        agg = _res(repo)
        if agg:
            fired = sum(n for (_a, _e, o), n in agg.items() if o == "fired")
            total = sum(agg.values())
            con_eventos = {a for (a, _e, _o) in agg}
            # El DENOMINADOR se lee del WIRING, nunca se cuenta del log: contarlo del log era
            # el defecto. Un hook sin cablear no emite, luego no aparece, luego era invisible
            # — el parte declaraba "N hooks" sin haber barrido los declarados, y "9 hooks"
            # que eran 12 es la misma frase que "7 guardas" que eran 8.
            declarados = _hooks_declarados(repo)
            if declarados:
                sin_ev = sorted(declarados - con_eventos)
                cobertura = f"{len(declarados) - len(sin_ev)} de {len(declarados)} declarados con eventos"
                if sin_ev:
                    faltan = ", ".join(sin_ev[:3]) + (f" y {len(sin_ev) - 3} mas" if len(sin_ev) > 3 else "")
                    cobertura += f" · SIN EVENTOS: {faltan}"
            else:
                cobertura = f"{len(con_eventos)} actores con eventos (denominador no legible)"
            L.append(f"  enforcement: {total} evaluaciones · {fired} disparos "
                     f"· {_ses(repo)} sesiones · {cobertura}")
    except Exception:
        pass

    # reconciliaciones abiertas
    st_path = os.path.join(repo, ".nexus", "_state.yaml")
    try:
        import yaml as _y
        S = _y.safe_load(open(st_path, encoding="utf-8", errors="replace").read())
        abiertas = [r for r in ((S or {}).get("reconciliation") or [])
                    if isinstance(r, dict) and r.get("status") == "open"]
        if abiertas:
            edades = [d for d in (dias_desde(r.get("opened_at")) for r in abiertas)
                      if d is not None]
            vieja = max(edades) if edades else None
            txt = f"  reconciliaciones abiertas: {len(abiertas)}"
            if vieja is not None:
                txt += f" (la mas vieja, {vieja} dias)"
            L.append(txt)
            if vieja is not None and vieja > 14:
                alertas.append(f"Hay una reconciliacion abierta hace {vieja} dias. "
                               "El conocimiento que declara stale sigue stale.")
    except Exception:
        pass



def seccion_avance(repo, L):
    """Una linea: donde va el pipeline (proyectos) o que hay atendido (repo del framework).
    Pedido tras la primera instalacion real del equipo (T-25): ver el progreso sin abrir el
    plan. Fail-safe: si el tool no esta o falla, no se imprime nada y no se rompe el arranque."""
    try:
        base = os.path.dirname(os.path.abspath(__file__))
        tools = None
        for _ in range(4):
            cand = os.path.join(base, "nexus", "tools")
            if os.path.isdir(cand):
                tools = cand
                break
            base = os.path.dirname(base)
        if not tools:
            return
        if tools not in sys.path:
            sys.path.insert(0, tools)
        es_framework = os.path.isfile(os.path.join(repo, "nexus", "MEJORAS.md")) and             os.path.isfile(os.path.join(repo, "nexus", "CORE.md"))
        if es_framework:
            import mejoras_estado
            fr = mejoras_estado.leer()
            t = mejoras_estado.resumen(fr)
            L.append(f"  mejoras: {sum(t.values())} registradas · {t.get('terminado', 0)} terminadas · "
                     f"{t.get('en curso', 0)} en curso · {t.get('pendiente', 0)} pendientes "
                     f"(python nexus/tools/mejoras_estado.py para la lista)")
        else:
            import bitacora
            av = bitacora.avance(repo)
            if av.get("ok"):
                L.append("  " + av["linea"])
    except Exception:
        return

def seccion_app(repo, L):
    """Lo que NEXUS Desktop muestra de este repo y el siguiente comando. Devuelve la linea, o None.

    POR QUE (DESIGN_desktop-guia.md, decision 3): un compañero corrio el pipeline, abrio la app y
    vio 0 proyectos, y nada en la sesion le dijo por que ni que hacer. Aqui el repo se registra si
    falta (la misma `bitacora.asegurar_registro` que corre al cerrar cada skill) y se lee del
    indice la misma lista, en el mismo orden, que la app muestra en «Para terminar».
    """
    try:
        base = os.path.dirname(os.path.abspath(__file__))
        tools = None
        for _ in range(4):
            cand = os.path.join(base, "nexus", "tools")
            if os.path.isdir(cand):
                tools = cand
                break
            base = os.path.dirname(base)
        if not tools:
            return None
        if tools not in sys.path:
            sys.path.insert(0, tools)
        import types
        import bitacora
        import indice_consulta as ic
        reg = bitacora.asegurar_registro(repo)
        pid = reg.get("project_id") or bitacora._project_id(repo)
        if not pid:
            return None
        if reg.get("accion") == "clon_no_registrado":
            msg = "NEXUS Desktop no muestra este repo: %s" % reg.get("motivo")
        elif not reg.get("ok"):
            msg = "NEXUS Desktop no puede mostrar este repo: %s" % (reg.get("motivo") or reg.get("error"))
        else:
            con, err = ic.abrir()
            if err:
                msg = "NEXUS Desktop: %s todavía no tiene índice en esta máquina; se arma al abrir la app" % pid
            else:
                try:
                    en_indice = con.execute("SELECT COUNT(*) FROM proyectos WHERE project_id = ?", (pid,)).fetchone()[0]
                    res, _ = ic.cmd_huecos(con, types.SimpleNamespace(huecos=pid))
                finally:
                    con.close()
                pend = [h for h in (res.get("huecos") or []) if h.get("bloquea") or h.get("tipo") in ic.PARA_TERMINAR]
                if not en_indice:
                    msg = "NEXUS Desktop: %s está registrado y la app lo lee al abrirse (o `app.exe --refrescar`)" % pid
                elif not pend:
                    msg = "NEXUS Desktop: %s al día, nada para terminar" % pid
                else:
                    h = pend[0]
                    msg = "NEXUS Desktop: %s · %d para terminar · siguiente: %s — %s" % (
                        pid, len(pend), h.get("comando") or "(sin comando)", (h.get("detalle") or "")[:100])
            if reg.get("accion") in ("alta", "ruta_actualizada"):
                msg = "Registrado ahora en NEXUS Desktop. " + msg
        L.append("  " + msg)
        L.append("  -> Si el usuario pregunta por el estado del proyecto o por la app, parte de esa línea.")
        return msg
    except Exception:
        return None


def main():
    try:
        raw = sys.stdin.read()
        data = json.loads(raw) if raw.strip() else {}
    except Exception:
        data = {}

    try:
        repo = find_root(data.get("cwd") or os.getcwd())
        if not repo:
            sys.exit(0)

        L = []
        alertas = []
        para_usuario = None

        # Cada seccion por su cuenta: una que falle no calla a las demas (antes, un mapa con
        # otra forma dejaba sin salida al hook en 26 de 31 repos). El fallo queda en el log.
        for nombre, correr in (
            ("avance", lambda: seccion_avance(repo, L)),
            ("app", lambda: None if os.path.isfile(os.path.join(repo, "nexus", "CORE.md")) else seccion_app(repo, L)),
            ("mapa", lambda: seccion_mapa_operacional(repo, L, alertas)),
            ("guardia", lambda: seccion_parte_de_guardia(repo, L, alertas)),
        ):
            try:
                r = correr()
                if nombre == "app":
                    para_usuario = r
            except Exception as e:
                _ev(repo, "seccion_fallo", "fired", seccion=nombre, error=type(e).__name__)

        if not L and not alertas:
            _ev(repo, "parte_de_guardia", "passed", lineas=0, alertas=0)
            sys.exit(0)     # nada que decir: no ensuciar la sesion

        if alertas:
            L.append("")
            for a in alertas:
                L.append(f"  /!\\ {a}")

        L.append("")
        L.append("  -> Parti de .nexus/ (flows.yaml, registry/, audit.yaml), no de grep. Si el mapa "
                 "esta desfasado, dilo antes de apoyarte en el. Y al hablar de comandos, aclara "
                 "SIEMPRE de que ambiente: el catalogo completo y lo que un ambiente enciende NO "
                 "son lo mismo.")

        ctx = "\n".join(L[:MAX_LINEAS])
    except Exception:
        sys.exit(0)

    # El veredicto de los checks va al DETALLE, no solo a la pantalla: un sensor que imprime
    # y no registra no deja rastro, y sin rastro no se puede reconstruir despues si aviso.
    # Es la tercera propiedad de la terna del lazo cerrado (ver framework_coupling, doctrina).
    veredictos = {}
    for ln in L:
        if "check-wiring (cableado):" in ln:
            veredictos["wiring"] = "ROJO" if "ROJO" in ln else "VERDE"
        elif "nexus check (skills.yaml):" in ln:
            veredictos["manifest"] = "ROJO" if "ROJO" in ln else "VERDE"

    _ev(repo, "parte_de_guardia", "fired" if alertas else "passed",
        lineas=ctx.count("\n") + 1, alertas=len(alertas), **veredictos)
    salida = {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": ctx}}
    # Al usuario, no solo al modelo. Que Claude Code lo muestre en SessionStart es [H]
    # (DESIGN_desktop-guia.md): la linea tambien va en el contexto por si no se ve.
    if para_usuario:
        salida["systemMessage"] = para_usuario
    print(json.dumps(salida))
    sys.exit(0)


if __name__ == "__main__":
    main()
