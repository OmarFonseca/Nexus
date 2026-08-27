#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""skill_metrics.py — lector de USO REAL de skills. Read-only, retroactivo.

QUE MIDE Y DE DONDE
  Fuente: los transcripts de Claude Code (~/.claude/projects/*/*.jsonl). Cada registro
  `assistant` producido bajo una skill trae `attributionSkill`, mas `timestamp`, `cwd`,
  `sessionId`, `version` y `message.usage`. De ahi salen episodios, sesiones, proyectos y
  tokens por skill SIN instrumentar nada y SOBRE EL PASADO.

  Esto cierra H-14 (`metricas.disparos: no_computable` en las 33 filas de skills.yaml). El
  hueco era de LECTOR, no de sensor: `token_audit.py` ya leia esta fuente para otra pregunta
  (donde se van los tokens) y nadie la habia mirado para frecuencia de uso.

UNIDADES — que cuenta cada numero, y por que hay dos
  `sesiones`  UNIDAD PRIMARIA. Sesiones distintas (`sessionId`) en las que la skill produjo al
              menos un registro. No depende de ningun umbral, no la afecta que dos skills se
              alternen, y es la que se puede interpretar sin notas al pie: "esta skill participo
              en 16 sesiones".
  `episodios` UNIDAD SECUNDARIA, sensible a un umbral. Tramo maximal de registros de la skill
              dentro de una sesion, cortado cuando OTRA skill toma el turno o cuando pasan mas
              de GAP_EPISODIO_MIN minutos. Una skill que cede el turno y vuelve cuenta dos.

  La misma skill sobre los mismos datos da numeros muy distintos segun como se defina el corte
  (medido sobre `nexus-anclaje`, 1,130 registros, 16 sesiones):
      534  cambios de atribucion en el orden del archivo, sin agrupar por sesion  <- INFLADO
       30  tramos con corte por gap de 30 min, ignorando quien tomo el turno en medio
       16  una vez por sesion
  El 534 fue la primera cifra que se reporto de esta fuente y era el metodo ingenuo: contaba cada
  reentrada por alternancia y ademas reiniciaba el conteo en cada archivo. **Ninguna de las tres
  es "la verdadera": son preguntas distintas.** Por eso la unidad primaria es `sesiones` y
  `episodios` se publica siempre junto a su definicion, nunca solo.

ALIAS — `nexus` es alias de `nexus-entrypoint` (declarado en skills.yaml). Los registros del
  alias se SUMAN a su fila canonica; contarlos aparte partiria en dos la skill mas usada del
  framework y haria parecer dormida a la que mas corre.

QUE **NO** MIDE — leer antes de concluir nada de un cero
  Una skill puede actuar sin dejar un solo registro atribuido. Al menos cuatro vias:
    (1) HOOK        — el enforcement corre en un proceso aparte; deja rastro en evlog, no aca.
    (2) CLAUDE.md   — una regla en prosa gobierna sin activar skill alguna.
    (3) REFERENCIA  — una skill leida como documento (su doctrina se aplica) no se activa.
    (4) SUBAGENTE   — un agente con contexto propio puede no propagar la atribucion.
  Por eso `episodios: 0` NO significa "muerta". Significa "no la vi por esta via", y la
  distincion es exactamente la leccion H-02: ausencia de disparos no es evidencia de mecanismo
  muerto. El reporte dice `sin_registro`, nunca `muerta`.

FRAGILIDAD DECLARADA (el guardia de §guardia)
  `attributionSkill` es formato INTERNO de Claude Code, no contrato publico. Puede desaparecer
  o renombrarse en cualquier version sin aviso. Si eso pasa, este lector no da error: da CEROS,
  y unos ceros silenciosos se leen como "las skills dejaron de usarse" — el peor modo de falla
  posible, porque parece un hallazgo. El guardia existe para convertir esa falla silenciosa en
  una ruidosa. Se corre solo en cada invocacion; `--guardia` lo corre aislado para un gate.

Uso:
  python nexus/tools/skill_metrics.py                      # reporte global
  python nexus/tools/skill_metrics.py --hasta 2026-08-26   # backtest: ventana cerrada al pasado
  python nexus/tools/skill_metrics.py --desde 2026-08-01 --umbral 3
  python nexus/tools/skill_metrics.py --guardia --dias 7   # solo el guardia de fragilidad
  python nexus/tools/skill_metrics.py --json               # salida procesable
Exit: 0 ok · 1 el guardia fallo (campo ausente con transcripts presentes) · 2 error de entorno.
"""
import argparse
import collections
import glob
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))          # ~/.claude/nexus
HOME = os.path.dirname(ROOT)                                                 # ~/.claude
GAP_EPISODIO_MIN = 30      # corte entre episodios de la misma skill en la misma sesion


def _ts(reg):
    """timestamp ISO -> datetime aware. None si no parsea (registro inutil para ventanas)."""
    t = reg.get("timestamp")
    if not t:
        return None
    try:
        return datetime.fromisoformat(str(t).replace("Z", "+00:00"))
    except Exception:
        return None


def mapa_alias():
    """alias -> id canonico, leido del manifiesto. Sin PyYAML, devuelve {} y se cuenta crudo."""
    try:
        import yaml
        d = yaml.safe_load(open(os.path.join(ROOT, "skills.yaml"), encoding="utf-8"))
        return {a: s["id"] for s in d.get("skills", []) for a in s.get("alias", [])}
    except Exception:
        return {}


def leer_registros(desde=None, hasta=None):
    """Recorre los transcripts y devuelve (atribuidos, total_en_ventana, versiones_en_ventana).

    `atribuidos` son solo los registros con attributionSkill; `total_en_ventana` cuenta TODOS
    los registros de la ventana — la diferencia es lo que permite al guardia distinguir
    'no hay transcripts' de 'hay transcripts y el campo ya no viene'."""
    atribuidos, total, versiones = [], 0, collections.Counter()
    alias = mapa_alias()
    for f in glob.glob(os.path.join(HOME, "projects", "*", "*.jsonl")):
        try:
            fh = open(f, encoding="utf-8")
        except Exception:
            continue
        with fh:
            for linea in fh:
                try:
                    d = json.loads(linea)
                except Exception:
                    continue                      # una linea corrupta no invalida el archivo
                ts = _ts(d)
                if ts is None:
                    continue
                if desde and ts < desde:
                    continue
                if hasta and ts >= hasta:
                    continue
                total += 1
                if d.get("version"):
                    versiones[d["version"]] += 1
                skill = d.get("attributionSkill")
                if skill:
                    atribuidos.append({
                        "skill": alias.get(skill, skill),
                        "ts": ts,
                        "sesion": d.get("sessionId"),
                        "cwd": d.get("cwd") or "",
                        "version": d.get("version"),
                        "usage": ((d.get("message") or {}).get("usage") or {}),
                        "sidechain": bool(d.get("isSidechain")),
                    })
    return atribuidos, total, versiones


def agregar(atribuidos):
    """Agrupa registros en EPISODIOS y acumula por skill.

    Episodio = registros contiguos de la misma skill, misma sesion, con gap < GAP_EPISODIO_MIN.
    Sesgo declarado: una skill interrumpida y retomada mas tarde cuenta como dos episodios. Es
    aritmetica, no instrumentacion; se declara en el reporte para que nadie lea el numero como
    'veces que el architect la invoco'."""
    porsesion = collections.defaultdict(list)
    for r in atribuidos:
        porsesion[r["sesion"]].append(r)

    m = collections.defaultdict(lambda: {
        "episodios": 0, "registros": 0, "sesiones": set(), "proyectos": collections.Counter(),
        "versiones": set(), "tokens_out": 0, "tokens_in": 0, "cache_read": 0,
        "primero": None, "ultimo": None, "sidechain": 0,
    })
    for _, regs in porsesion.items():
        regs.sort(key=lambda r: r["ts"])
        prev_skill, prev_ts = None, None
        for r in regs:
            s = m[r["skill"]]
            nuevo = (r["skill"] != prev_skill or prev_ts is None or
                     (r["ts"] - prev_ts) > timedelta(minutes=GAP_EPISODIO_MIN))
            if nuevo:
                s["episodios"] += 1
            s["registros"] += 1
            s["sesiones"].add(r["sesion"])
            if r["cwd"]:
                s["proyectos"][os.path.basename(r["cwd"].rstrip("\\/"))] += 1
            if r["version"]:
                s["versiones"].add(r["version"])
            if r["sidechain"]:
                s["sidechain"] += 1
            u = r["usage"]
            s["tokens_out"] += int(u.get("output_tokens", 0) or 0)
            s["tokens_in"] += int(u.get("input_tokens", 0) or 0)
            s["cache_read"] += int(u.get("cache_read_input_tokens", 0) or 0)
            if s["primero"] is None or r["ts"] < s["primero"]:
                s["primero"] = r["ts"]
            if s["ultimo"] is None or r["ts"] > s["ultimo"]:
                s["ultimo"] = r["ts"]
            prev_skill, prev_ts = r["skill"], r["ts"]
    return m


def carga_estatica(skill):
    """Tokens que la skill CARGA en contexto al activarse: SKILL.md + references/.
    Aproximacion declarada: 4 chars/token. Es el costo del pedido ('tokens de contexto que
    carga'), y NO se suma con los tokens de corrida: son magnitudes distintas."""
    d = os.path.join(HOME, "skills", skill)
    if not os.path.isdir(d):
        return None
    chars = 0
    for base, _, files in os.walk(d):
        for f in files:
            if f.endswith((".md", ".yaml", ".yml", ".txt")):
                try:
                    chars += os.path.getsize(os.path.join(base, f))
                except Exception:
                    pass
    return chars // 4


def guardia(dias=7, verbose=True):
    """Falla RUIDOSAMENTE si el sensor murio. Devuelve (codigo, outcome, mensaje).

    Tres estados, y la distincion entre los dos primeros es la leccion H-02:
      precondition_absent : no hay transcripts en la ventana -> no se concluye NADA.
      fired               : hay transcripts y NINGUNO trae attributionSkill -> el campo se fue.
      passed              : el sensor responde.
    Un guardia que confundiera los dos primeros acusaria al sensor cada vez que el architect
    se toma una semana sin trabajar."""
    corte = datetime.now(timezone.utc) - timedelta(days=dias)
    atribuidos, total, versiones = leer_registros(desde=corte)
    vers = ", ".join(f"{v} ({n})" for v, n in versiones.most_common(3)) or "desconocida"
    if total == 0:
        msg = (f"[GUARDIA] precondition_absent: 0 registros en {dias} dias. "
               f"Sin transcripts no se puede concluir nada sobre el sensor (H-02).")
        cod, out = 0, "precondition_absent"
    elif not atribuidos:
        msg = (f"[GUARDIA] *** FALLA *** {total} registros en {dias} dias y NINGUNO trae "
               f"'attributionSkill'. El campo es formato interno de Claude Code y pudo "
               f"desaparecer o renombrarse. Version(es) en la ventana: {vers}. "
               f"NO leer los ceros de este lector como caida de uso: el sensor esta mudo.")
        cod, out = 1, "fired"
    else:
        msg = (f"[GUARDIA] passed: {len(atribuidos)} de {total} registros con "
               f"'attributionSkill' en {dias} dias. Version(es): {vers}.")
        cod, out = 0, "passed"
    try:
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        from evlog import log
        log(HOME, actor="skill_metrics", event="sensor_attribution", outcome=out,
            detail={"dias": dias, "registros": total, "atribuidos": len(atribuidos)})
    except Exception:
        pass                                   # el instrumento jamas rompe lo instrumentado
    if verbose:
        print(msg)
    return cod, out, msg


def machine_id():
    """Hash corto y estable de la maquina. NO anonimiza — el archivo llega por PR desde una
    cuenta con nombre y correo, y el commit lo firma. Lo unico que hace es evitar que dos
    personas colisionen en el mismo archivo y no publicar el hostname en claro. Llamarlo
    anonimizacion seria falsa garantia (CORE §2.6)."""
    import hashlib
    import platform
    semilla = f"{platform.node()}|{os.path.expanduser('~')}"
    return hashlib.sha256(semilla.encode("utf-8")).hexdigest()[:6]


def exportar(dias=30, destino=None):
    """Agregado minimo del SPEC v2 §8.2. Conteos, nunca contenido.

    Lo que NO viaja, y es deliberado: nombres de proyecto, rutas, ramas, `cwd`, contenido de
    artefactos, y jamas un transcript. `proyectos` es un CONTEO. Se pierde poder analitico
    —no se podra decir "esta skill rinde en repos Django y no en FastAPI" con datos ajenos— a
    cambio de que exportar no sea una decision de privacidad cada vez.

    `sensor` va PRIMERO a proposito (§8.1): con el sensor mudo, todo el bloque `skills` son
    ceros que se leerian como "alla nadie usa las skills". Un export con `sensor: fired` se
    descarta entero — no aporta ceros, aporta nada."""
    from datetime import timedelta
    # Se normaliza a medianoche: el campo `ventana.desde` que se publica es una FECHA, y si el
    # filtro corriera desde la hora exacta, el receptor no podria reproducir el conteo con el
    # dato que recibe. Un agregado que no se puede recomputar desde lo que declara es un numero
    # sin procedencia.
    desde = (datetime.now(timezone.utc) - timedelta(days=dias)).replace(
        hour=0, minute=0, second=0, microsecond=0)
    _, outcome, _ = guardia(dias=7, verbose=False)
    atribuidos, _, versiones = leer_registros(desde=desde)
    m = agregar(atribuidos)

    core = "desconocida"
    try:
        txt = open(os.path.join(ROOT, "CORE.md"), encoding="utf-8").read(4000)
        core = re.search(r"^version:\s*(\d+\.\d+\.\d+)", txt, re.M).group(1)
    except Exception:
        pass

    # Misma regla que el reporte: el alias NO lleva fila propia (sus registros ya se sumaron a
    # su canonica). Dos salidas del mismo tool que cuentan distinto son dos verdades.
    alias = mapa_alias()
    filas = []
    for skill in sorted(d for d in os.listdir(os.path.join(HOME, "skills"))
                        if os.path.isdir(os.path.join(HOME, "skills", d)) and d not in alias):
        s = m.get(skill)
        filas.append({"id": skill,
                      "sesiones": len(s["sesiones"]) if s else 0,
                      "episodios": s["episodios"] if s else 0,
                      "proyectos": len(s["proyectos"]) if s else 0,     # CONTEO, no lista
                      "ultimo": s["ultimo"].date().isoformat() if s and s["ultimo"] else None})

    huecos = []
    for f in sorted(glob.glob(os.path.join(HOME, "docs", "bugs", "HUECO-*.md"))):
        try:
            fm = open(f, encoding="utf-8", errors="replace").read().split("---", 2)[1]
        except Exception:
            continue
        g = lambda k: (re.search(rf"^{k}:\s*(.+)$", fm, re.M).group(1).strip()
                       if re.search(rf"^{k}:\s*(.+)$", fm, re.M) else None)
        huecos.append({"id": g("id") or os.path.basename(f)[:-3],
                       "clase": g("clase"), "estado": g("estado")})

    payload = {
        "machine_id": machine_id(),
        "generado": datetime.now(timezone.utc).date().isoformat(),
        "sensor": outcome,
        "nexus_core_version": core,
        "claude_code_version": (versiones.most_common(1)[0][0] if versiones else "desconocida"),
        "ventana": {"desde": desde.date().isoformat(), "dias": dias},
        "skills": filas,
        "huecos": huecos,
    }
    destino = destino or os.path.join(ROOT, "telemetria", f"{payload['machine_id']}.yaml")
    try:
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        tmp = destino + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            try:
                import yaml
                yaml.safe_dump(payload, fh, allow_unicode=True, sort_keys=False, width=100)
            except ImportError:
                json.dump(payload, fh, ensure_ascii=False, indent=1)   # JSON es YAML valido
        os.replace(tmp, destino)
    except Exception as e:
        print(f"[export] no se pudo escribir {destino}: {e}")
        return None, payload
    return destino, payload


def _push_export(destino, machine):
    """`--push`: rama propia, nunca main, nunca --force, y ABORTA si hay cambios ajenos sin
    commitear. Un tool que empuja por su cuenta puede llevarse trabajo a medias de quien lo
    corre — la salvaguarda no es opcional (§9.5)."""
    rama = f"telemetria/{machine}"
    rel = os.path.relpath(destino, HOME).replace("\\", "/")
    try:
        sucio = subprocess.run(["git", "status", "--porcelain"], cwd=HOME,
                               capture_output=True, text=True, timeout=60).stdout.splitlines()
        ajenos = [l for l in sucio if l[3:].strip() != rel]
        if ajenos:
            print(f"[export] --push ABORTADO: hay {len(ajenos)} cambio(s) sin commitear ajenos "
                  f"al export. Commitealos o guardalos antes; este tool no empuja trabajo "
                  f"a medias de nadie.")
            for l in ajenos[:5]:
                print(f"          {l}")
            return 1
        for cmd in (["git", "checkout", "-B", rama],
                    ["git", "add", rel],
                    ["git", "commit", "-m", f"telemetria: agregado de {machine}"],
                    ["git", "push", "-u", "origin", rama]):
            r = subprocess.run(cmd, cwd=HOME, capture_output=True, text=True, timeout=180)
            if r.returncode != 0:
                print(f"[export] fallo `{' '.join(cmd[:2])}`: "
                      f"{(r.stderr or r.stdout).strip().splitlines()[-1][:120]}")
                return 1
        print(f"[export] empujado a la rama {rama}")
        return 0
    except Exception as e:
        print(f"[export] --push no se pudo: {type(e).__name__}: {e}")
        return 1


def main():
    ap = argparse.ArgumentParser(description="Uso real de skills desde los transcripts.")
    ap.add_argument("--export", action="store_true", help="escribe el agregado minimo (§8.2)")
    ap.add_argument("--push", action="store_true",
                    help="con --export: empuja a la rama telemetria/<machine_id>")
    ap.add_argument("--salida", help="con --export: ruta del archivo")
    ap.add_argument("--desde", help="fecha ISO inclusive (YYYY-MM-DD)")
    ap.add_argument("--hasta", help="fecha ISO exclusiva (YYYY-MM-DD) — para backtest")
    ap.add_argument("--umbral", type=int, default=1,
                    help="SESIONES por debajo de las cuales se marca sin_registro (default 1)")
    ap.add_argument("--dias", type=int, default=7, help="ventana del guardia (default 7)")
    ap.add_argument("--guardia", action="store_true", help="solo el guardia de fragilidad")
    ap.add_argument("--json", action="store_true", help="salida procesable")
    a = ap.parse_args()

    if a.export:
        destino, payload = exportar(dias=a.dias if a.dias != 7 else 30, destino=a.salida)
        if destino is None:
            return 2
        n = sum(1 for f in payload["skills"] if f["sesiones"])
        print(f"[export] {os.path.relpath(destino, HOME)} · sensor={payload['sensor']} · "
              f"{n}/{len(payload['skills'])} skills con uso · {len(payload['huecos'])} huecos")
        if payload["sensor"] == "fired":
            print("[export] AVISO: el sensor esta mudo — este export NO aporta ceros, aporta nada")
        return _push_export(destino, payload["machine_id"]) if a.push else 0

    if a.guardia:
        cod, _, _ = guardia(a.dias)
        sys.exit(cod)

    def f(s):
        return datetime.fromisoformat(s).replace(tzinfo=timezone.utc) if s else None
    try:
        desde, hasta = f(a.desde), f(a.hasta)
    except Exception:
        print("[ERROR] fecha invalida; formato YYYY-MM-DD")
        sys.exit(2)

    cod_g, out_g, msg_g = guardia(a.dias, verbose=not a.json)
    atribuidos, total, _ = leer_registros(desde, hasta)
    m = agregar(atribuidos)

    alias = mapa_alias()
    dirs = sorted(d for d in os.listdir(os.path.join(HOME, "skills"))
                  if os.path.isdir(os.path.join(HOME, "skills", d)) and d not in alias)
    filas = []
    for skill in dirs:
        s = m.get(skill)
        filas.append({
            "skill": skill,
            "episodios": s["episodios"] if s else 0,
            "registros": s["registros"] if s else 0,
            "sesiones": len(s["sesiones"]) if s else 0,
            "proyectos": dict(s["proyectos"].most_common()) if s else {},
            "tokens_corrida": (s["tokens_in"] + s["tokens_out"]) if s else 0,
            "cache_read": s["cache_read"] if s else 0,
            "carga_estatica_tokens": carga_estatica(skill),
            "ultimo": s["ultimo"].date().isoformat() if s and s["ultimo"] else None,
            "estado_sensor": "sin_registro" if (not s or len(s["sesiones"]) < a.umbral) else "con_uso",
        })
    huerfanas = sorted(set(m) - set(dirs))     # atribuciones a skills que ya no estan en disco

    if a.json:
        print(json.dumps({
            "ventana": {"desde": a.desde, "hasta": a.hasta, "umbral": a.umbral},
            "guardia": {"outcome": out_g, "mensaje": msg_g},
            "registros_en_ventana": total,
            "skills": filas,
            "atribuciones_huerfanas": {h: m[h]["episodios"] for h in huerfanas},
            "limite": ("episodios: 0 significa 'no visto por esta via'. Una skill puede actuar "
                       "via hook, CLAUDE.md, lectura como referencia o subagente sin dejar "
                       "atribucion. NO leer como 'muerta'."),
        }, ensure_ascii=False, indent=2))
        sys.exit(cod_g)

    v = f"{a.desde or 'inicio'} .. {a.hasta or 'hoy'}"
    print(f"\nUSO REAL DE SKILLS — ventana {v} · {total:,} registros · umbral {a.umbral}\n")
    print("unidad primaria = SESIONES · episodios es secundaria (corte por alternancia o gap "
          f"de {GAP_EPISODIO_MIN} min)")
    print(f"{'skill':26}{'ses':>5}{'epis':>6}{'proy':>6}{'carga':>8}{'ultimo':>12}  estado")
    for x in sorted(filas, key=lambda r: (-r["sesiones"], -r["episodios"])):
        c = x["carga_estatica_tokens"]
        print(f"{x['skill']:26}{x['sesiones']:5d}{x['episodios']:6d}{len(x['proyectos']):6d}"
              f"{(c if c is not None else 0):8,d}{(x['ultimo'] or '-'):>12}  {x['estado_sensor']}")
    sin = [x["skill"] for x in filas if x["estado_sensor"] == "sin_registro"]
    print(f"\nsin_registro ({len(sin)}): {', '.join(sin) or 'ninguna'}")
    if huerfanas:
        ext = [h for h in huerfanas if ":" in h or h.startswith(("artifact-", "figma", "engram"))]
        fw = [h for h in huerfanas if h not in ext]
        if ext:
            print(f"skills de plugins externos (fuera del manifiesto, correcto): {len(ext)}")
        if fw:
            print(f"*** atribuciones a skills del framework SIN dir ni fila: {', '.join(fw)} — "
                  f"borradas sin conservar su fila (el manifiesto es append-only)")
    print("\nLIMITE: 'sin_registro' = no visto por esta via, NO 'muerta'. Una skill puede actuar")
    print("por hook, por regla de CLAUDE.md, leida como referencia o dentro de un subagente.")
    sys.exit(cod_g)


if __name__ == "__main__":
    # sys.exit(main()) y no main() a secas: sin esto, TODA ruta que termina con `return` sale
    # con 0 y un fallo real se reporta como exito. Lo destapo la prueba de --push, que abortaba
    # correctamente e igual devolvia rc 0 — un verificador que dependiera de ese codigo habria
    # dado PASA sobre un push abortado.
    sys.exit(main())
