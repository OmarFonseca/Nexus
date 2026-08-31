#!/usr/bin/env python3
"""
NEXUS framework - check de registro linguistico (FAMILIA-REGISTRO-RIOPLATENSE)

Hermano de check_manifest.py y check_wiring.py. Verifica que la prosa generada
este en espanol mexicano neutro, sin formas voseantes.

QUE VERIFICA (y solo esto)
--------------------------
Presencia de las formas MORFOLOGICAS enumeradas en nexus/lexico_prohibido.yaml:
voseo pronominal (vos), presente voseante (querés, tenés, podés) e imperativo
voseante (decime, fijate, hacé). Match por palabra completa, Unicode-aware.

HONESTIDAD DE GARANTIA - QUE **NO** VERIFICA
--------------------------------------------
NO detecta lexico rioplatense NO-MORFOLOGICO. Ejemplos reales que este check
deja pasar en verde:

    "lo tenemos en vuelo"        (en curso)      -> neutro: "en proceso"
    "no te pises con el otro"    (superponerse)  -> neutro: "no te traslapes"
    "el alta del usuario"        (sust. de dar de alta) -> neutro: "el registro"
    "la data que labura el job"  (trabajar)      -> neutro: "que procesa"

Son palabras validas del espanol neutro cuyo caracter regional depende del
SENTIDO, no de la forma. Enumerarlas produciria falsos positivos masivos
("alta" es adjetivo comun; "vuelo" es sustantivo comun). Detectarlas exige
entender la oracion.

Por eso este check ocupa el peldano MECANICO de la escalera y el registro
no-morfologico queda declarado como NO-MECANIZABLE: es responsabilidad del
LLM que redacta, gobernada por la regla en CLAUDE.md y GUIA-SKILLS.md.

**Un verde de este check significa "sin voseo morfologico enumerado", NO
significa "registro neutro verificado".** Quien lea el verde como lo segundo
esta leyendo una garantia que el instrumento no da.

USO
---
    python check_lexico.py                 # barre el framework (~/.claude)
    python check_lexico.py <ruta>...       # barre rutas concretas (archivos o dirs)
    python check_lexico.py --repo <dir>    # barre un repo cliente (respeta su excepcion)
    python check_lexico.py --json          # salida maquinal (para el hook)

MENCION vs USO
--------------
Una linea que CITA las formas para prohibirlas ("nunca 'vos/tenes'") no es un
uso. Se exime marcandola con `lexico:mencion` en la propia linea (comentario
HTML en .md, comentario # en .yaml). Es por LINEA a proposito: eximir el
archivo entero dejaria de vigilar el resto de ese archivo.

SALIDA
------
    archivo:linea:forma          una linea por hit
    exit 0  = sin hits, o excepcion de registro declarada
    exit 1  = hay hits sin excepcion declarada
    exit 2  = no se pudo correr (lexicon ausente/ilegible) - distinto de "limpio"
"""
import sys, os, re, json, glob

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # nexus/
HOME = os.path.dirname(RAIZ)                                          # ~/.claude
LEXICON = os.path.join(RAIZ, "lexico_prohibido.yaml")

# Marcador de MENCION: una linea que cita las formas para prohibirlas o
# ejemplificarlas no es un uso. Se declara EN LA LINEA, no exentando el
# archivo entero — asi un archivo que menciona en L17 sigue vigilado en L447.
MARCADOR_MENCION = "lexico:mencion"

# Extensiones de PROSA. Deliberadamente acotado: el codigo fuente puede tener
# identificadores que coincidan y no son prosa dirigida a una persona.
# `.html` entra el 2026-08-31: la guia del equipo (nexus/docs/nexus-overview.html) es el
# artefacto que MAS gente lee, y estaba fuera del universo. Se metio voseo en ella y el
# check dio VERDE. Un detector que no cubre el texto mas leido no protege el registro:
# protege la ilusion de que esta protegido.
EXT_PROSA = (".md", ".txt", ".yaml", ".yml", ".html")

# Dirs que nunca se barren (ni son prosa nuestra, ni la queremos reescribir).
DIRS_EXCLUIDOS = {
    ".git", "node_modules", "__pycache__", "cache", "plugins", "backups",
    "_historia", "health_reports", "probe_history", "file-history", "daemon",
    "jobs", "mcp", "commands", "todos", "shell-snapshots", "statsig",
}


# ---------------------------------------------------------------- lexicon ---
def _sin_comillas(s):
    s = s.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in "\"'":
        return s[1:-1]
    return s


def cargar_lexicon(path=LEXICON):
    """Parser minimo del subset YAML que usamos (sin PyYAML: los hermanos
    check_manifest/check_wiring tampoco dependen de el, y el hook debe correr
    en cualquier maquina con Python pelado)."""
    if not os.path.isfile(path):
        return None, None, "lexicon no encontrado: %s" % path
    formas, exentos = [], []
    seccion = None
    try:
        with open(path, encoding="utf-8") as fh:
            for linea in fh:
                s = linea.rstrip("\n")
                sin_com = s.split("#", 1)[0].rstrip()
                if not sin_com.strip():
                    continue
                if sin_com.startswith("formas:"):
                    seccion = "formas"; continue
                if sin_com.startswith("exentos_por_mencion:"):
                    seccion = "exentos"; continue
                if re.match(r"^[a-z_]+:", sin_com):          # otra clave top-level
                    seccion = None; continue
                if seccion == "formas":
                    m = re.match(r"\s*-\s*forma:\s*(.+)$", sin_com)
                    if m:
                        formas.append(_sin_comillas(m.group(1)))
                elif seccion == "exentos":
                    m = re.match(r"\s*-\s*(.+)$", sin_com)
                    if m:
                        exentos.append(_sin_comillas(m.group(1)))
    except OSError as e:
        return None, None, "lexicon ilegible: %s" % e
    if not formas:
        return None, None, "lexicon sin formas declaradas"
    return formas, exentos, None


def compilar(formas):
    """Un solo regex alternado. `re` sobre str es Unicode-aware: \\b respeta los
    acentos, asi que `seguí` NO matchea dentro de `seguía` (imperfecto legitimo).
    grep -E falla justo aca por operar a nivel de bytes."""
    alt = "|".join(sorted((re.escape(f) for f in formas), key=len, reverse=True))
    return re.compile(r"(?<!\w)(" + alt + r")(?!\w)", re.IGNORECASE)


# ------------------------------------------------------------- excepcion ---
def excepcion_declarada(repo):
    """Busca `lexico: {registro: rioplatense, justificacion: ...}` en la config
    del proyecto. Devuelve la justificacion, o None."""
    candidatos = [
        os.path.join(repo, ".nexus", "familias.yaml"),
        os.path.join(repo, "docs", "nexus", "familias.yaml"),
        os.path.join(repo, ".nexus", "_state.yaml"),
    ]
    for c in candidatos:
        if not os.path.isfile(c):
            continue
        try:
            txt = open(c, encoding="utf-8").read()
        except OSError:
            continue
        if not re.search(r"^\s*lexico:", txt, re.M):
            continue
        if not re.search(r"registro:\s*[\"']?rioplatense", txt):
            continue
        mj = re.search(r"justificacion:\s*[\"']?([^\n\"']+)", txt)
        just = mj.group(1).strip() if mj else "(sin justificacion escrita)"
        return "%s :: %s" % (os.path.relpath(c, repo), just)
    return None


# ---------------------------------------------------------------- barrido ---
def es_exento(rel, exentos):
    rel = rel.replace("\\", "/")
    for e in exentos:
        e = e.replace("\\", "/").rstrip("/")
        if rel == e or rel.startswith(e + "/"):
            return True
    return False


def _trackeados(base):
    """Archivos de prosa que git trackea. Es el alcance CORRECTO por defecto:
    'lo que se publica' ya esta definido por INV-004, no hay que re-decidirlo
    aca. Sin esto el barrido incluye cache del CLI, transcripts de sesion y
    archivos archivados - ruido que no es prosa del framework."""
    import subprocess
    try:
        r = subprocess.run(["git", "-C", base, "ls-files", "-z"],
                           capture_output=True, timeout=30)
        if r.returncode != 0:
            return None
        rels = [x for x in r.stdout.decode("utf-8", "replace").split("\0") if x]
        return [os.path.join(base, x) for x in rels if x.endswith(EXT_PROSA)]
    except Exception:
        return None


def archivos(rutas, usar_git=False):
    for ruta in rutas:
        if os.path.isfile(ruta):
            yield ruta
            continue
        if usar_git:
            tr = _trackeados(ruta)
            if tr is not None:
                for f in tr:
                    yield f
                continue
        for dirpath, dirnames, filenames in os.walk(ruta):
            dirnames[:] = [d for d in dirnames if d not in DIRS_EXCLUIDOS]
            for f in filenames:
                if f.endswith(EXT_PROSA):
                    yield os.path.join(dirpath, f)


def barrer(rutas, base, patron, exentos, usar_git=False):
    hits = []
    for path in archivos(rutas, usar_git=usar_git):
        rel = os.path.relpath(path, base)
        if es_exento(rel, exentos):
            continue
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                for n, linea in enumerate(fh, 1):
                    if MARCADOR_MENCION in linea:
                        continue
                    for m in patron.finditer(linea):
                        hits.append((rel.replace("\\", "/"), n, m.group(1)))
        except OSError:
            continue
    return hits


# ------------------------------------------------------------------- main ---
def main(argv):
    salida_json = "--json" in argv
    argv = [a for a in argv if a != "--json"]

    repo = None
    if "--repo" in argv:
        i = argv.index("--repo")
        repo = os.path.abspath(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]

    formas, exentos, err = cargar_lexicon()
    if err:
        # exit 2: NO se pudo verificar. Distinto de "verificado y limpio".
        if salida_json:
            print(json.dumps({"estado": "error", "detalle": err}))
        else:
            sys.stderr.write("[check_lexico] ERROR: %s\n" % err)
        return 2

    dup = {f for f in formas if formas.count(f) > 1}
    if dup and not salida_json:
        sys.stderr.write("[check_lexico] aviso: formas duplicadas en el lexicon: %s\n"
                         % ", ".join(sorted(dup)))

    base = repo or (argv[0] if argv else HOME)
    if os.path.isfile(base):
        base = os.path.dirname(base)

    if repo:
        just = excepcion_declarada(repo)
        if just:
            msg = "excepcion de registro DECLARADA -> %s" % just
            if salida_json:
                print(json.dumps({"estado": "exento", "detalle": msg, "hits": []}))
            else:
                print("[check_lexico] %s" % msg)
                print("resultado: VERDE (bajo excepcion declarada, no por ausencia de hits)")
            return 0

    rutas = argv if argv else [repo or HOME]
    # Sin rutas explicitas, el alcance por defecto es lo TRACKEADO (INV-004).
    usar_git = not argv
    patron = compilar(formas)
    hits = barrer(rutas, base, patron, exentos, usar_git=usar_git)

    if salida_json:
        print(json.dumps({
            "estado": "hits" if hits else "limpio",
            "total": len(hits),
            "hits": [{"archivo": a, "linea": n, "forma": f} for a, n, f in hits],
        }, ensure_ascii=False))
        return 1 if hits else 0

    for a, n, f in hits:
        print("%s:%d:%s" % (a, n, f))

    if hits:
        print()
        print("  %d forma(s) voseante(s) en prosa - FAMILIA-REGISTRO-RIOPLATENSE." % len(hits))
        print("  Registro objetivo: espanol mexicano neutro. Equivalencias en")
        print("  nexus/lexico_prohibido.yaml. Si este proyecto ES rioplatense por")
        print("  decision del architect, declaralo (no lo silencies):")
        print("      lexico: {registro: rioplatense, justificacion: \"...\"}")
        print("resultado: ROJO")
        return 1

    print("[check_lexico] %d formas vigiladas - sin voseo morfologico en prosa" % len(formas))
    print("  NO verifica lexico no-morfologico ('en vuelo', 'pisarse', 'alta'):")
    print("  no-mecanizable por diseno, queda del lado del LLM (ver docstring).")
    print("resultado: VERDE (con alcance declarado)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
