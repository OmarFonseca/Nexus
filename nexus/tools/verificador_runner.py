#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verificador_runner.py — corre los `verificador:` que las fichas de nexus-bugs ya declaran.

POR QUE EXISTE
  El 2026-08-27 se midio por primera vez: 27 fichas en asistente-voz, TODAS con un campo
  `verificador` que es un comando ejecutable, y **nadie lo habia corrido nunca**. El registro
  declaraba como verificado lo que solo estaba declarado. Esta pieza cierra ese lazo: para bugs
  y para huecos por igual (SPEC-CONTROL-DE-SKILLS-v2 §4a, §9).

LAS TRES CLASES, Y POR QUE LA TERCERA ES LA QUE IMPORTA
  PASA            exit 0 — el defecto no se reproduce.
  FALLA           exit != 0 tras ejecutarse de verdad — el defecto volvio. REABRE la ficha.
  NO_VERIFICABLE  no se pudo ejecutar: precondicion ausente, timeout, entorno faltante.

  NO_VERIFICABLE **no es PASA y no es FALLA**, y no es un caso raro: en el baseline fue el 22%
  del registro (5 de 23), y justo los bugs mas dificiles — baterias contra el LLM real y repros
  que necesitan entorno. Un runner que lo colapse en verde certifica como sano un cuarto del
  registro; si lo colapsa en rojo, reabre fichas sanas y se desactiva por ruido.

PRECONDICIONES ANTES QUE TIMEOUT (§9 C2)
  El timeout es red de seguridad, no mecanismo: cuando el timeout es lo que te frena, ya pagaste
  el tiempo entero. En el baseline, los 5 que no verificaron nada se llevaron el 91.5% de los
  1,611 s. Una precondicion de 5 s ("¿existe .env?", "¿responde el servicio?") corta eso antes.

EL TIMEOUT TIENE QUE MATAR EL ARBOL
  `subprocess.run(shell=True, timeout=N)` **no acota el tiempo real**: mata el shell y se queda
  esperando a que cierren los pipes de los hijos. Medido: 5 casos declararon `TIMEOUT 45s` y
  tardaron entre 281 y 315 segundos. Aca se mata el arbol explicitamente —`taskkill /F /T` en
  Windows, `killpg` en POSIX— y recien despues se cosecha la salida.

QUE NO HACE
  No aplica fixes, no toca git, no reescribe codigo. Lo unico que escribe es el front-matter de
  una ficha LOCAL que reabre. Nunca escribe en fichas de otro repo (§9 C1): el resultado de un
  hueco de NEXUS verificado desde un proyecto va al export, porque esa ficha vive en el clon de
  NEXUS de otra persona y ensuciarle el `git status` de un repo que solo consume es maleducado
  ademas de incorrecto.

Uso:
  python nexus/tools/verificador_runner.py                 # clase unitario, del cwd
  python nexus/tools/verificador_runner.py --all           # incluye bateria y repro_con_entorno
  python nexus/tools/verificador_runner.py --json
  python nexus/tools/verificador_runner.py --dry-run       # lista que correria, sin ejecutar
Exit: 0 sin FALLA · 1 alguna FALLA (ficha reabierta) · 2 error de entorno.
"""
import argparse
import json
import os
import re
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone

HOME_NEXUS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # ~/.claude/nexus
HOME = os.path.dirname(HOME_NEXUS)                                            # ~/.claude
TIMEOUT_PRECONDICION = 5
TIMEOUT_DEFECTO = 45
CLASES = ("unitario", "bateria", "repro_con_entorno")

# rc != 0 por entorno no es "el bug volvio": es que no se pudo verificar
SENAL_ENTORNO = ("no such file", "not found", "no module named", "error: failed", "usage:",
                 "cannot find", "connection", "no tests ran", "error while loading", "errno")


def _fm(texto):
    """Devuelve (dict_frontmatter, texto_frontmatter, cuerpo). Sin PyYAML: regex por campo, para
    no depender de que el YAML del front-matter sea estricto ni reescribirlo al guardar."""
    if not texto.startswith("---"):
        return {}, "", texto
    partes = texto.split("---", 2)
    if len(partes) < 3:
        return {}, "", texto
    fm_txt, cuerpo = partes[1], partes[2]
    d = {}
    for m in re.finditer(r"^([a-z_]+):[ \t]*(.*)$", fm_txt, re.M):
        d[m.group(1)] = m.group(2).strip()
    return d, fm_txt, cuerpo


def leer_fichas(repo):
    """Fichas del repo actual + huecos de NEXUS con ambito: proyecto (§9 C1).

    `origen` decide si el runner puede ESCRIBIR el resultado: 'local' si, 'nexus_remoto' no."""
    out = []
    for base, origen in ((repo, "local"), (HOME, "nexus_remoto")):
        d = os.path.join(base, "docs", "bugs")
        if not os.path.isdir(d):
            continue
        if origen == "nexus_remoto" and os.path.abspath(base) == os.path.abspath(repo):
            continue                       # cwd ES ~/.claude: ya se leyeron como locales
        for f in sorted(os.listdir(d)):
            if not f.endswith(".md"):
                continue
            p = os.path.join(d, f)
            try:
                txt = open(p, encoding="utf-8", errors="replace").read()
            except Exception:
                continue
            fm, _, _ = _fm(txt)
            if origen == "nexus_remoto" and fm.get("ambito") != "proyecto":
                continue                   # ambito framework: solo se verifica en ~/.claude
            fm["_path"], fm["_origen"] = p, origen
            fm.setdefault("id", f[:-3])
            out.append(fm)
    return out


def _matar_arbol(p):
    """Mata el proceso Y sus hijos. Sin esto el timeout no acota nada (ver docstring)."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)],
                           capture_output=True, timeout=15)
        else:
            os.killpg(os.getpgid(p.pid), signal.SIGKILL)
    except Exception:
        try:
            p.kill()
        except Exception:
            pass


def ejecutar(cmd, cwd, timeout):
    """(rc, salida, segundos, expiro). rc None = no completo."""
    t0 = time.time()
    kw = {}
    if os.name == "nt":
        kw["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    else:
        kw["start_new_session"] = True     # grupo propio, para killpg
    try:
        p = subprocess.Popen(cmd, cwd=cwd, shell=True, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                             text=True, errors="replace", **kw)
    except Exception as e:
        return None, f"no se pudo lanzar: {e}", round(time.time() - t0, 1), False
    try:
        out, _ = p.communicate(timeout=timeout)
        return p.returncode, out or "", round(time.time() - t0, 1), False
    except subprocess.TimeoutExpired:
        _matar_arbol(p)                     # PRIMERO matar, DESPUES cosechar
        try:
            out, _ = p.communicate(timeout=10)
        except Exception:
            out = ""
        return None, (out or "") + f"\n[timeout {timeout}s — arbol terminado]", \
            round(time.time() - t0, 1), True


def evaluar(ficha, repo, dry=False):
    """Corre una ficha y devuelve su resultado. No escribe nada."""
    r = {"id": ficha.get("id"), "estado": ficha.get("estado", ""), "origen": ficha["_origen"],
         "path": ficha["_path"], "clase_verificador": ficha.get("verificador_clase", "unitario"),
         "seg": 0.0, "rc": None, "salida": "", "razon": ""}
    v = ficha.get("verificador", "")
    if not v or v == "null":
        # §9 C4: sin verificador NO es lo mismo en un bug descartado que en algo abierto
        cerrados = ("descartado", "cerrado")
        r["clase"] = ("descartado_sin_verificador" if r["estado"] in cerrados
                      else "abierto_sin_verificador")
        r["razon"] = ("bug cerrado o descartado: no necesita verificador"
                      if r["estado"] in cerrados
                      else f"ficha en estado '{r['estado']}' sin comando de verificacion")
        return r
    r["cmd"] = v
    if dry:
        r["clase"] = "DRY_RUN"
        return r

    # precondiciones primero (§9 C2): baratas, y su fallo evita pagar el timeout entero
    for pre in _precondiciones(ficha):
        rc, out, seg, _ = ejecutar(pre["cmd"], repo, TIMEOUT_PRECONDICION)
        r["seg"] += seg
        if rc != 0:
            r["clase"] = "NO_VERIFICABLE"
            r["razon"] = f"precondicion no satisfecha: {pre.get('razon') or pre['cmd']}"
            r["salida"] = out[-300:]
            return r                        # el verificador NO se ejecuta

    rc, out, seg, expiro = ejecutar(v, repo, TIMEOUT_DEFECTO)
    r["seg"] += seg
    r["rc"], r["salida"] = rc, out[-500:]
    if expiro:
        r["clase"], r["razon"] = "NO_VERIFICABLE", f"timeout de {TIMEOUT_DEFECTO}s"
    elif rc == 0 and not out.strip():
        # Falso PASA verificado en Windows (2026-08-27): `python <archivo_inexistente>` bajo
        # shell=True devuelve rc 0 con stdout Y stderr vacios — el comando no corrio y el
        # runner lo leeria como "el defecto no se reproduce". Un verificador real siempre
        # imprime algo (pytest -q imprime el resumen). Ante la duda, NO_VERIFICABLE: es la
        # unica de las tres clases que no afirma nada.
        r["clase"] = "NO_VERIFICABLE"
        r["razon"] = "exit 0 sin ninguna salida: el comando probablemente no se ejecuto"
    elif rc == 0:
        r["clase"] = "PASA"
    elif any(k in out.lower() for k in SENAL_ENTORNO):
        r["clase"], r["razon"] = "NO_VERIFICABLE", "el comando no pudo ejecutarse (entorno)"
    else:
        r["clase"] = "FALLA"
    return r


def _precondiciones(ficha):
    """Lista de {cmd, razon}. El front-matter se lee con regex plana, asi que las precondiciones
    se releen del archivo con un parse acotado a su bloque."""
    try:
        txt = open(ficha["_path"], encoding="utf-8", errors="replace").read()
        # El bloque termina en la siguiente clave O en el cierre del front-matter: si solo se
        # busca la clave siguiente, una ficha cuyo ultimo campo son las precondiciones no
        # matchea y sus guardas se pierden en silencio.
        m = re.search(r"^precondiciones:[ \t]*$(.*?)(?=^[a-z_]+:|^---)", txt, re.M | re.S)
        if not m:
            return []
        # Dos regex simples y explicitas por campo. Una sola regex con grupo opcional
        # no-codicioso matchea la cadena vacia y devuelve precondiciones fantasma que el
        # runner ignora en silencio: la ficha declara una guarda y no se aplica ninguna.
        def _campo(linea, nombre):
            # `(?:[^"\\]|\\.)*` — admite comillas ESCAPADAS dentro del valor. Con `[^"]+` el
            # valor se cortaba en el primer \" y una precondicion como
            #   cmd: "python -c \"import yaml\""
            # quedaba en `python -c \` : un comando roto que falla SIEMPRE. La ficha parecia
            # tener guarda, la guarda parecia funcionar (cortaba rapido) y en realidad no medea
            # nada — el falso verde exacto que las precondiciones vienen a evitar.
            for pat in (rf'{nombre}:\s*"((?:[^"\\]|\\.)*)"', rf"{nombre}:\s*'((?:[^'\\]|\\.)*)'",
                        rf"{nombre}:\s*([^,}}\n]+)"):
                mm = re.search(pat, linea)
                if mm and mm.group(1).strip():
                    return mm.group(1).strip().replace('\\"', '"').replace("\\'", "'")
            return ""
        out = []
        for linea in m.group(1).splitlines():
            if "cmd:" not in linea:
                continue
            cmd = _campo(linea, "cmd")
            if cmd:
                out.append({"cmd": cmd, "razon": _campo(linea, "razon")})
        return out
    except Exception:
        return []


def avanzar_ventana(res):
    """Un hueco `verificado` cierra cuando su verificador siguio en PASA durante N sesiones.

    Se cuenta con `evlog.sesiones_observadas(desde=<fecha del verificado>)`, que existe justo
    para esto: distinguir "todavia no ocurrio" de "no pasa". El `desde` no es opcional — sin el,
    un hueco verificado hoy heredaria toda la observacion de sesiones que no vivio y cerraria de
    inmediato (la leccion W4-VENTANA-GLOBAL).

    Solo avanza con el verificador en PASA. Un FALLA no decrementa: reabre, que es otra cosa."""
    if res["clase"] != "PASA" or res["origen"] != "local" or res["estado"] != "verificado":
        return None
    try:
        txt = open(res["path"], encoding="utf-8", errors="replace").read()
        _, fm_txt, cuerpo = _fm(txt)
        m = re.search(r"^ventana_cierre:\s*\{sesiones_requeridas:\s*(\d+),\s*observadas:\s*(\d+)\}",
                      fm_txt, re.M)
        if not m:
            return None
        req = int(m.group(1))
        desde = None
        d = re.search(r"^\s*fecha:\s*\"?(\d{4}-\d{2}-\d{2})", fm_txt[fm_txt.find("verificado_en:"):], re.M) \
            if "verificado_en:" in fm_txt else None
        if d:
            desde = d.group(1)
        sys.path.insert(0, os.path.join(HOME_NEXUS, "tools"))
        from evlog import sesiones_observadas
        obs = sesiones_observadas(HOME, desde=desde)
        nuevo_fm = re.sub(r"^ventana_cierre:.*$",
                          f"ventana_cierre: {{sesiones_requeridas: {req}, observadas: {obs}}}",
                          fm_txt, count=1, flags=re.M)
        cerro = obs >= req
        if cerro:
            nuevo_fm = re.sub(r"^estado:\s*verificado\s*$", "estado: cerrado",
                              nuevo_fm, count=1, flags=re.M)
            nuevo_fm += (f"cerrado:\n  fecha: {datetime.now(timezone.utc).date().isoformat()}\n"
                         f"  por: ventana_de_observacion\n"
                         f"  detalle: \"{obs}/{req} sesiones con el verificador en PASA desde "
                         f"{desde or 'el inicio'}\"\n")
        if nuevo_fm != fm_txt:
            open(res["path"], "w", encoding="utf-8").write("---" + nuevo_fm + "---" + cuerpo)
        return {"id": res["id"], "observadas": obs, "requeridas": req, "cerro": cerro}
    except Exception:
        return None


def reabrir(res):
    """FALLA -> reabre la ficha LOCAL. Toca SOLO el front-matter; el cuerpo queda intacto."""
    if res["origen"] != "local":
        return False                        # §9 C1: nunca escribir en el clon de otro repo
    if res["estado"] not in ("cerrado", "descartado", "verificado", "desplegado"):
        return False                        # ya estaba abierto: no hay nada que reabrir
    try:
        txt = open(res["path"], encoding="utf-8", errors="replace").read()
        _, fm_txt, cuerpo = _fm(txt)
        if not fm_txt:
            return False
        hoy = datetime.now(timezone.utc).date().isoformat()
        salida = res["salida"][-400:].replace("\\", "\\\\").replace('"', "'").replace("\n", " ")
        nuevo = re.sub(r"^estado:.*$", "estado: reabierto", fm_txt, count=1, flags=re.M)
        if "estado:" not in nuevo:
            nuevo += "\nestado: reabierto"
        nuevo += (f'\nreapertura: {{fecha: "{hoy}", rc: {res["rc"]}, '
                  f'por: verificador_runner, salida: "{salida}"}}\n')
        open(res["path"], "w", encoding="utf-8").write("---" + nuevo + "---" + cuerpo)
        return True
    except Exception:
        return False


def autotest():
    """Corre el banco de aceptacion contra los fixtures versionados. Existe para que
    "el runner funciona" sea un COMANDO y no una afirmacion: sin esto, el checkpoint del plan
    solo puede decir 'confia en mi'."""
    import shutil
    import tempfile
    base = os.path.join(HOME_NEXUS, "tools", "fixtures", "verificador")
    if not os.path.isdir(base):
        print("[autotest] faltan los fixtures en nexus/tools/fixtures/verificador/")
        return 2
    global TIMEOUT_DEFECTO
    previo, TIMEOUT_DEFECTO = TIMEOUT_DEFECTO, 5
    fallos = []

    def ok(c, m):
        print(("  OK    " if c else "  *FALLA* ") + m)
        if not c:
            fallos.append(m)

    with tempfile.TemporaryDirectory() as tmp:
        repo = os.path.join(tmp, "banco")
        shutil.copytree(base, repo)
        res = {f["id"]: evaluar(f, repo) for f in leer_fichas(repo)}
        T, P, F = res["BUG-TIMEOUT"], res["BUG-PRECONDICION"], res["BUG-FALLA"]
        ok(T["clase"] == "NO_VERIFICABLE", f"timeout -> NO_VERIFICABLE ({T['clase']})")
        ok(T["seg"] < 20, f"el timeout acota: {T['seg']}s, no 300")
        ok(P["clase"] == "NO_VERIFICABLE" and "entorno" in P["razon"],
           "precondicion fallida -> NO_VERIFICABLE con razon")
        ok("NO DEBI" not in (P.get("salida") or ""), "con precondicion fallida NO se ejecuta")
        ok(res["BUG-PASA"]["clase"] == "PASA", "verificador sano -> PASA")
        ok(F["clase"] == "FALLA", "verificador que falla -> FALLA")
        ok(res["BUG-DESCARTADO-SIN-VERIF"]["clase"] == "descartado_sin_verificador",
           "descartado sin verificador -> correcto")
        ok(res["BUG-ABIERTO-SIN-VERIF"]["clase"] == "abierto_sin_verificador",
           "abierto sin verificador -> aviso")
        antes = open(F["path"], encoding="utf-8").read()
        reabrir(F)
        despues = open(F["path"], encoding="utf-8").read()
        ok("estado: reabierto" in despues and "reapertura:" in despues, "FALLA reabre la ficha")
        ok(antes.split("---", 2)[2] == despues.split("---", 2)[2],
           "el cuerpo de la ficha queda intacto")
    TIMEOUT_DEFECTO = previo
    print(f"[autotest] {'OK' if not fallos else str(len(fallos)) + ' FALLAS'}")
    return 1 if fallos else 0


def main():
    ap = argparse.ArgumentParser(description="Corre los verificadores declarados en docs/bugs/.")
    ap.add_argument("--autotest", action="store_true",
                    help="corre el banco de aceptacion contra los fixtures versionados")
    ap.add_argument("--all", action="store_true",
                    help="incluye clases bateria y repro_con_entorno (default: solo unitario)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="lista sin ejecutar")
    ap.add_argument("--repo", default=os.getcwd())
    ap.add_argument("--salida", help="escribe el resultado JSON a este path, ATOMICAMENTE")
    ap.add_argument("--no-reabrir", action="store_true", help="no escribe fichas (solo reporta)")
    a = ap.parse_args()

    if a.autotest:
        return autotest()

    repo = os.path.abspath(a.repo)
    fichas = leer_fichas(repo)
    if not fichas:
        print(f"[runner] sin fichas en {os.path.join(repo, 'docs', 'bugs')} — nada que verificar")
        return 0

    res, saltadas = [], []
    for f in fichas:
        clase = f.get("verificador_clase", "unitario")
        if not a.all and clase != "unitario" and f.get("verificador") not in (None, "", "null"):
            saltadas.append((f.get("id"), clase))
            continue
        res.append(evaluar(f, repo, dry=a.dry_run))

    reabiertas, ventanas = [], []
    if not a.dry_run and not a.no_reabrir:
        for r in res:
            if r["clase"] == "FALLA" and reabrir(r):
                reabiertas.append(r["id"])
    if not a.dry_run:
        for r in res:
            v = avanzar_ventana(r)
            if v:
                ventanas.append(v)

    payload = {"repo": repo, "generado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "completo": True, "solo_unitario": not a.all,
               "resultados": res, "saltadas": saltadas, "reabiertas": reabiertas,
               "ventanas": ventanas}

    if a.salida:
        # Escritura ATOMICA: tmp + replace. Si el proceso muere a la mitad, el archivo final
        # conserva la corrida anterior intacta en vez de quedar truncado — un JSON a medias que
        # el parte de guardia leyera como resultado completo seria peor que no tener ninguno.
        try:
            os.makedirs(os.path.dirname(os.path.abspath(a.salida)), exist_ok=True)
            tmp = a.salida + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, ensure_ascii=False, indent=1)
            os.replace(tmp, a.salida)
        except Exception as e:
            print(f"[runner] no se pudo escribir {a.salida}: {e}")

    if a.json:
        print(json.dumps(payload, ensure_ascii=False, indent=1))
        return 1 if any(r["clase"] == "FALLA" for r in res) else 0

    cuenta = {}
    for r in res:
        cuenta[r["clase"]] = cuenta.get(r["clase"], 0) + 1
    print(f"\n[runner] {os.path.basename(repo)} · {len(res)} fichas evaluadas"
          f"{' (dry-run)' if a.dry_run else ''}")
    for r in sorted(res, key=lambda x: x["clase"]):
        marca = "*" if r["origen"] == "nexus_remoto" else " "
        extra = f" — {r['razon']}" if r["razon"] else ""
        print(f"  {marca}{r['clase']:28} {r['seg']:6.1f}s  {str(r['id'])[:44]}{extra}")
    print(f"\n  resumen: {cuenta}")
    if saltadas:
        print(f"  saltadas por clase (usa --all): {len(saltadas)} -> "
              f"{', '.join(f'{i} [{c}]' for i, c in saltadas[:6])}")
    if reabiertas:
        print(f"  *** REABIERTAS: {', '.join(reabiertas)}")
    for v in ventanas:
        print(f"  ventana {v['id']}: {v['observadas']}/{v['requeridas']} sesiones"
              + ("  *** CERRADO" if v["cerro"] else ""))
    if any(r["origen"] == "nexus_remoto" for r in res):
        print("  (*) hueco de NEXUS: su resultado NO se escribe en la ficha; va al export (C1)")
    print(f"  tiempo total: {sum(r['seg'] for r in res):.1f}s")
    return 1 if cuenta.get("FALLA") else 0


if __name__ == "__main__":
    sys.exit(main())
