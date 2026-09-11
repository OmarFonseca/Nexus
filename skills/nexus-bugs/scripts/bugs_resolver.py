#!/usr/bin/env python3
"""bugs_resolver — consulta y transición de estado sobre docs/bugs/BUG-*.md del repo actual.

El artefacto es el disco: toda lectura de estado es una lectura de archivo, en el momento.
Stdlib puro (frontmatter plano, sin pyyaml). Corre con `python` o `uv run` por igual.

Exit codes (contrato — regla y bug del resolver NUNCA comparten código):
  0  ok
  2  violación de regla (R1/R2/criterio de transición) — el archivo NO se modifica
  3  error de uso o de datos (id inexistente, argumento inválido, sin repo)
  4  error interno del resolver — nunca se presenta como violación de regla

Comandos:
  listar [--estado E] [--sin-desplegar ENV] [--sin-verificador] [--familia F]
         [--sin-descartado] [--json]
  abrir <ID> · avanzar <ID> · retroceder <ID> --motivo "..." · cerrar <ID>
  terminar <ID> --como descartado|diferido --motivo "..." · crear <ID> "titulo"
  reabrir <ID> --motivo "..." [--a <estado>]  (saca de descartado|diferido)
  corregido-historico <ID> --evidencia "..."   (un defecto registrado ya corregido)
"""
import datetime
import json
import os
import re
import subprocess
import sys

CADENA = ["reportado", "replicado", "diagnosticado", "corregido", "desplegado", "cerrado"]
TERMINALES = ["descartado", "diferido"]
ENUMS = {
    "estado": CADENA + TERMINALES,
    "severidad": ["critica", "alta", "media", "baja"],
    "origen": ["interno", "jira", "operador", "qa"],
}
REQUERIDOS = ["id", "titulo", "estado", "severidad", "origen", "componente",
              "familia", "descubierto"]
LISTAS = {"ref_fix", "fix_sha", "entornos"}
FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# Windows entrega una consola en codepage ANSI: imprimir una ficha con acentos
# reventaba con UnicodeEncodeError y se reportaba como error interno (exit 4).
for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


def repo_root():
    r = subprocess.run(["git", "rev-parse", "--show-toplevel"],
                       capture_output=True, text=True, timeout=10)
    return r.stdout.strip() if r.returncode == 0 else None


def parsear(ruta):
    """Frontmatter plano + secciones. Devuelve (bug, errores). Nunca lanza por contenido."""
    errores = []
    texto = open(ruta, encoding="utf-8", errors="replace").read()
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", texto, re.S)
    if not m:
        return None, ["sin frontmatter delimitado por ---"]
    fm, cuerpo = {}, m.group(2)
    for linea in m.group(1).splitlines():
        if not linea.strip() or linea.lstrip().startswith("#"):
            continue
        if ":" not in linea:
            errores.append("línea de frontmatter sin ':': %r" % linea[:40])
            continue
        k, v = linea.split(":", 1)
        k, v = k.strip(), v.strip()
        if v.lower() in ("null", "~", ""):
            fm[k] = None
        elif k in LISTAS:
            fm[k] = [x.strip() for x in v.split(",") if x.strip()]
        else:
            fm[k] = v
    for campo in REQUERIDOS:
        if fm.get(campo) in (None, ""):
            errores.append("campo requerido ausente o vacío: %s" % campo)
    for campo, valores in ENUMS.items():
        if fm.get(campo) is not None and fm[campo] not in valores:
            errores.append("%s: %r fuera de enum %s" % (campo, fm[campo], valores))
    for campo in ("descubierto", "actualizado"):
        if fm.get(campo) and not FECHA.match(fm[campo]):
            errores.append("%s: fecha no ISO (YYYY-MM-DD): %r" % (campo, fm[campo]))
    secciones = {}
    for sm in re.finditer(r"^## +(.+?)\s*$\n(.*?)(?=^## |\Z)", cuerpo, re.S | re.M):
        secciones[sm.group(1).strip()] = sm.group(2).strip()
    return {"fm": fm, "secciones": secciones, "ruta": ruta}, errores


def cargar(root):
    d = os.path.join(root, "docs", "bugs")
    bugs, invalidos = [], []
    if not os.path.isdir(d):
        return bugs, invalidos, d
    for nombre in sorted(os.listdir(d)):
        if not (nombre.startswith("BUG-") and nombre.endswith(".md")):
            continue
        ruta = os.path.join(d, nombre)
        try:
            bug, errs = parsear(ruta)
        except OSError as e:
            invalidos.append((nombre, ["ilegible: %s" % e]))
            continue
        if errs:
            invalidos.append((nombre, errs))     # CA-5: se reporta y se sigue
        if bug and bug["fm"].get("id"):
            bug["valido"] = not errs
            bugs.append(bug)
    return bugs, invalidos, d


# Un criterio honesto puede ser lento: si mide un sistema estocastico necesita N
# muestras, y recortarlas para caber en el timeout es colar el gate. Medido en el ADV:
# un verificador de reparto multivalor tarda 139s (~60 llamadas al LLM) y con 120s se
# reportaba como fallo. 600s deja margen sin volver el gate inutilizable.
TIMEOUT_CRITERIO = 600


def correr(cmd, root):
    """Ejecuta un criterio (reproduccion/verificador). Devuelve exit code real."""
    try:
        return subprocess.run(cmd, shell=True, cwd=root, timeout=TIMEOUT_CRITERIO,
                              capture_output=True).returncode
    except subprocess.TimeoutExpired:
        print("[nexus-bugs] el criterio supero %ds y se corto: %s"
              % (TIMEOUT_CRITERIO, cmd), file=sys.stderr)
        return 124


def _ref_existe(root, ref):
    return subprocess.run(["git", "-C", root, "rev-parse", "--verify", "--quiet", ref],
                          capture_output=True).returncode == 0


def rama_del_entorno(root, entorno):
    """La ref contra la que se mide ese entorno, y si es la propia o el trunk.

    Un repo trunk-based no tiene una rama por ambiente: la diferencia vive en el
    contrato, no en git. Ahí `origin/<entorno>` no existe y medir contra ella da
    siempre False — un entorno sin rama quedaba imposible de cerrar para siempre.
    """
    for ref in ("origin/" + entorno, entorno):
        if _ref_existe(root, ref):
            return ref, False
    for ref in ("origin/HEAD", "origin/main", "main", "origin/master", "master"):
        if _ref_existe(root, ref):
            return ref, True
    return None, False


def en_rama(root, shas, entorno):
    """Decisión A: TODOS los fix_sha ancestros de la rama del entorno.
    Esto prueba 'en rama' — no despliegue en runtime."""
    if not shas:
        return False
    ref, _ = rama_del_entorno(root, entorno)
    if ref is None:
        return False
    for sha in shas:
        r = subprocess.run(["git", "-C", root, "merge-base", "--is-ancestor", sha, ref],
                           capture_output=True)
        if r.returncode != 0:
            return False
    return True


def escribir_estado(bug, nuevo, apendice_pendiente=None):
    """Reescribe estado/actualizado (y opcionalmente Pendiente) de forma atómica."""
    ruta = bug["ruta"]
    t = open(ruta, encoding="utf-8", errors="replace").read()
    t = re.sub(r"(?m)^estado:\s*\S+", "estado: " + nuevo, t, count=1)
    hoy = datetime.date.today().isoformat()
    if re.search(r"(?m)^actualizado:", t):
        t = re.sub(r"(?m)^actualizado:.*$", "actualizado: " + hoy, t, count=1)
    else:
        t = re.sub(r"(?m)^descubierto:(.*)$", r"descubierto:\1\nactualizado: " + hoy, t, count=1)
    if apendice_pendiente:
        if re.search(r"(?m)^## Pendiente\s*$", t):
            t = re.sub(r"(?m)^(## Pendiente\s*)$", r"\1\n" + apendice_pendiente, t, count=1)
        else:
            t += "\n## Pendiente\n" + apendice_pendiente + "\n"
    tmp = ruta + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(t)
    os.replace(tmp, ruta)


def regla(msg):
    print("[nexus-bugs] RECHAZADO — " + msg, file=sys.stderr)
    return 2


def criterio_entrada(bug, destino, root):
    """Valida el criterio objetivo del estado destino (tabla 3.4). None = pasa."""
    fm, sec = bug["fm"], bug["secciones"]
    if destino == "reportado":
        if not fm.get("titulo") or not sec.get("Reporte"):
            return "reportado exige titulo y sección Reporte con contenido"
    elif destino == "replicado":
        if not fm.get("reproduccion"):
            return "replicado exige comando de reproduccion"
        if fm["reproduccion"] == HISTORICA:
            return ("la reproduccion es historica (el codigo previo al fix ya no esta): "
                    "se vuelve a corregido con `corregido-historico`")
        if correr(fm["reproduccion"], root) == 0:
            return "replicado exige que la reproduccion FALLE al ejecutarse (salió 0)"
    elif destino == "diagnosticado":
        if "[D]" not in sec.get("Causa raíz", sec.get("Causa raiz", "")):
            return "diagnosticado exige Causa raíz con al menos una afirmación [D]"
    elif destino == "corregido":
        if not fm.get("verificador"):
            return "R1: sin verificador ejecutable no hay paso a corregido"
        if correr(fm["verificador"], root) != 0:
            return "R1: el verificador debe PASAR al ejecutarse (salió != 0)"
        if (fm.get("reproduccion") and fm["reproduccion"] != HISTORICA
                and correr(fm["reproduccion"], root) != 0):
            return "corregido exige que la reproduccion YA NO falle (sigue fallando)"
    elif destino == "desplegado":
        envs = fm.get("entornos") or []
        if not any(en_rama(root, fm.get("fix_sha") or [], e) for e in envs):
            return ("desplegado exige el fix en rama de al menos un entorno "
                    "(fix_sha ausente o no es ancestro)%s" % _nota_trunk(root, envs))
    elif destino == "cerrado":
        if fm.get("familia") in (None, "sin-evaluar"):
            return "R2: no se cierra con familia sin-evaluar — declara 'aislado' o la familia"
        envs = fm.get("entornos") or []
        faltan = [e for e in envs if not en_rama(root, fm.get("fix_sha") or [], e)]
        if faltan:
            return ("cerrado exige el fix en rama de TODOS los entornos; faltan: %s%s"
                    % (", ".join(faltan), _nota_trunk(root, envs)))
    return None


# Un defecto que se registra DESPUES de corregirlo no tiene un comando que falle hoy: el
# codigo que fallaba ya no esta. Medido el 2026-09-10 en asistente-voz: cinco defectos con
# reporte medido en la VM, commits del fix y verificador que pasa quedaban en `reportado`
# porque `replicado` exige ejecutar una reproduccion que falle. Este camino exige lo que SI
# existe, y lo ejecuta: el fix en el trunk, el verificador pasando y la medicion citada.
HISTORICA = "historica"
DESDE_HISTORICO = ("reportado", "replicado", "diagnosticado")


def trunk(root):
    for ref in ("origin/HEAD", "origin/main", "main", "origin/master", "master"):
        if _ref_existe(root, ref):
            return ref
    return None


def criterio_historico(bug, root, evidencia):
    """None si el defecto puede registrarse como corregido sin reproduccion ejecutable."""
    fm, sec = bug["fm"], bug["secciones"]
    if fm.get("estado") not in DESDE_HISTORICO:
        return ("corregido-historico es para un defecto que no ha llegado a corregido "
                "(este esta en %r)" % fm.get("estado"))
    if not evidencia:
        return "corregido-historico exige --evidencia: donde quedo medida la reproduccion"
    shas = fm.get("fix_sha") or []
    if not shas:
        return "corregido-historico exige fix_sha: sin el commit del fix no hay nada que verificar"
    ref = trunk(root)
    if ref is None:
        return "corregido-historico no encontro el trunk (origin/HEAD, main o master)"
    for sha in shas:
        r = subprocess.run(["git", "-C", root, "merge-base", "--is-ancestor", sha, ref],
                           capture_output=True)
        if r.returncode != 0:
            return "el fix_sha %s no es ancestro de %s: el fix no esta en el trunk" % (sha, ref)
    if not fm.get("verificador"):
        return "R1: sin verificador ejecutable no hay paso a corregido"
    if correr(fm["verificador"], root) != 0:
        return "R1: el verificador debe PASAR al ejecutarse (salio != 0)"
    medido = sec.get("Reporte", "") + sec.get("Actual vs esperado", "")
    if "[D]" not in medido:
        return ("corregido-historico exige la reproduccion medida antes del fix: "
                "una afirmacion [D] en Reporte o en Actual vs esperado")
    if "[D]" not in sec.get("Causa raíz", sec.get("Causa raiz", "")):
        return "corregido-historico exige Causa raíz con al menos una afirmación [D]"
    return None


def escribir_historico(bug, evidencia):
    """estado corregido, reproduccion historica, evidencia_ok +1 y la nota en Descartado."""
    ruta = bug["ruta"]
    t = open(ruta, encoding="utf-8", errors="replace").read()
    hoy = datetime.date.today().isoformat()
    t = re.sub(r"(?m)^estado:\s*\S+", "estado: corregido", t, count=1)
    t = re.sub(r"(?m)^reproduccion:.*$", "reproduccion: " + HISTORICA, t, count=1)
    t = re.sub(r"(?m)^actualizado:.*$", "actualizado: " + hoy, t, count=1)
    m = re.search(r"(?m)^evidencia_ok:\s*(\d+)", t)
    if m:
        t = t[:m.start()] + "evidencia_ok: %d" % (int(m.group(1)) + 1) + t[m.end():]
    nota = ("- Reproducción histórica: %s — el resolver no la ejecutó porque el código previo "
            "al fix ya no está en el trunk; verificó el fix en rama y el verificador (%s)."
            % (evidencia, hoy))
    if re.search(r"(?m)^## Descartado\s*$", t):
        t = re.sub(r"(?m)^(## Descartado\s*)$", lambda x: x.group(1) + "\n" + nota, t, count=1)
    else:
        t += "\n## Descartado\n" + nota + "\n"
    tmp = ruta + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(t)
    os.replace(tmp, ruta)


def _nota_trunk(root, envs):
    """Deja dicho contra qué ref se midió cuando el entorno no tiene rama propia."""
    caidos = []
    for e in envs:
        ref, fallback = rama_del_entorno(root, e)
        if fallback:
            caidos.append("%s->%s" % (e, ref))
    if not caidos:
        return ""
    return ("\n   (sin rama propia, medido contra el trunk: %s — modelo trunk-based)"
            % ", ".join(caidos))


def buscar(bugs, bid):
    for b in bugs:
        if b["fm"].get("id") == bid:
            return b
    return None


def tabla(bugs, root, filtros):
    filas = []
    for b in bugs:
        fm = b["fm"]
        if filtros.get("estado") and fm.get("estado") != filtros["estado"]:
            continue
        if filtros.get("familia") and fm.get("familia") != filtros["familia"]:
            continue
        if filtros.get("sin_verificador") and fm.get("verificador"):
            continue
        if filtros.get("sin_descartado"):
            idx = CADENA.index(fm["estado"]) if fm.get("estado") in CADENA else -1
            if idx < CADENA.index("diagnosticado") or b["secciones"].get("Descartado"):
                continue
        if filtros.get("sin_desplegar"):
            env = filtros["sin_desplegar"]
            idx = CADENA.index(fm["estado"]) if fm.get("estado") in CADENA else -1
            if idx < CADENA.index("corregido"):
                continue
            if en_rama(root, fm.get("fix_sha") or [], env):
                continue
        filas.append(fm)
    return filas


def main(argv):
    args = argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    root = repo_root()
    if not root:
        print("[nexus-bugs] fuera de un repo git", file=sys.stderr)
        return 3
    cmd = args[0]
    bugs, invalidos, dirb = cargar(root)

    if cmd == "listar":
        filtros = {}
        if "--estado" in args:
            filtros["estado"] = args[args.index("--estado") + 1]
        if "--familia" in args:
            filtros["familia"] = args[args.index("--familia") + 1]
        if "--sin-desplegar" in args:
            filtros["sin_desplegar"] = args[args.index("--sin-desplegar") + 1]
        filtros["sin_verificador"] = "--sin-verificador" in args
        filtros["sin_descartado"] = "--sin-descartado" in args
        filas = tabla([b for b in bugs if b["valido"]], root, filtros)
        if "--json" in args:
            print(json.dumps({"bugs": filas, "invalidos": [
                {"archivo": a, "errores": e} for a, e in invalidos]},
                ensure_ascii=False, indent=2, default=str))
            return 0
        orden = {e: i for i, e in enumerate(CADENA + TERMINALES)}
        for estado in sorted({f["estado"] for f in filas}, key=lambda e: orden.get(e, 99)):
            print("== %s ==" % estado)
            for f in [x for x in filas if x["estado"] == estado]:
                print("  %-24s sev=%-7s fam=%-12s verif=%s" % (
                    f["id"], f.get("severidad"), f.get("familia"),
                    "sí" if f.get("verificador") else "NO"))
        if not filas:
            print("(sin bugs que cumplan el filtro)")
        for archivo, errs in invalidos:            # CA-5: al final, sin abortar
            for e in errs:
                print("[INVALIDO] %s: %s" % (archivo, e), file=sys.stderr)
        return 0

    if cmd in ("abrir", "avanzar", "retroceder", "cerrar", "terminar", "reabrir",
               "corregido-historico"):
        if len(args) < 2:
            print("[nexus-bugs] falta <ID>", file=sys.stderr)
            return 3
        bug = buscar(bugs, args[1])
        if not bug:
            print("[nexus-bugs] id inexistente: %s (en %s)" % (args[1], dirb), file=sys.stderr)
            return 3
        if cmd == "abrir":
            print(open(bug["ruta"], encoding="utf-8", errors="replace").read())
            return 0
        if not bug["valido"]:
            print("[nexus-bugs] el archivo tiene frontmatter inválido; corrígelo antes de "
                  "transicionar (ver `listar`)", file=sys.stderr)
            return 3
        actual = bug["fm"]["estado"]
        if cmd == "corregido-historico":
            evidencia = args[args.index("--evidencia") + 1] if "--evidencia" in args else None
            falla = criterio_historico(bug, root, evidencia)
            if falla:
                return regla(falla)
            escribir_historico(bug, evidencia)
            print("%s: %s -> corregido (reproduccion historica)" % (bug["fm"]["id"], actual))
            return 0
        if cmd == "avanzar":
            if actual not in CADENA or actual == "cerrado":
                return regla("no hay estado siguiente desde %r" % actual)
            destino = CADENA[CADENA.index(actual) + 1]
            if destino == "cerrado":
                return regla("a cerrado se llega con el comando `cerrar` (R2 aplica)")
            falla = criterio_entrada(bug, destino, root)
            if falla:
                return regla(falla)
            escribir_estado(bug, destino)
            print("%s: %s -> %s" % (bug["fm"]["id"], actual, destino))
            return 0
        if cmd == "cerrar":
            falla = criterio_entrada(bug, "cerrado", root)
            if falla:
                return regla(falla)
            escribir_estado(bug, "cerrado")
            print("%s: %s -> cerrado" % (bug["fm"]["id"], actual))
            return 0
        motivo = args[args.index("--motivo") + 1] if "--motivo" in args else None
        if cmd == "retroceder":
            if not motivo:
                return regla("R4: retroceder exige --motivo (se registra en Pendiente)")
            if actual not in CADENA or actual == CADENA[0]:
                return regla("no hay estado anterior desde %r" % actual)
            destino = CADENA[CADENA.index(actual) - 1]
            escribir_estado(bug, destino,
                            "- [retroceso %s→%s] %s" % (actual, destino, motivo))
            print("%s: %s -> %s" % (bug["fm"]["id"], actual, destino))
            return 0
        if cmd == "reabrir":
            if actual not in TERMINALES:
                return regla("reabrir es solo desde %s (este esta en %r)"
                             % ("|".join(TERMINALES), actual))
            if not motivo:
                return regla("reabrir exige --motivo (por que deja de ser terminal)")
            destino = args[args.index("--a") + 1] if "--a" in args else "diagnosticado"
            if destino not in CADENA:
                return regla("--a debe ser uno de: %s" % "|".join(CADENA))
            escribir_estado(bug, destino,
                            "- [reapertura %s->%s] %s" % (actual, destino, motivo))
            print("%s: %s -> %s" % (bug["fm"]["id"], actual, destino))
            return 0
        if cmd == "terminar":
            como = args[args.index("--como") + 1] if "--como" in args else None
            if como not in TERMINALES:
                print("[nexus-bugs] --como descartado|diferido", file=sys.stderr)
                return 3
            if not motivo:
                return regla("los terminales exigen --motivo (justificación en Pendiente)")
            escribir_estado(bug, como, "- [%s] %s" % (como, motivo))
            print("%s: %s -> %s" % (bug["fm"]["id"], actual, como))
            return 0

    if cmd == "crear":
        if len(args) < 3:
            print("[nexus-bugs] crear <ID> \"titulo\"", file=sys.stderr)
            return 3
        bid = args[1]
        if not re.match(r"^BUG-[A-Z0-9-]+$", bid):
            print("[nexus-bugs] id inválido (BUG-KEBAB-MAYUSCULAS): %s" % bid, file=sys.stderr)
            return 3
        os.makedirs(dirb, exist_ok=True)
        ruta = os.path.join(dirb, bid + ".md")
        if os.path.exists(ruta):
            print("[nexus-bugs] ya existe: %s" % ruta, file=sys.stderr)
            return 3
        hoy = datetime.date.today().isoformat()
        with open(ruta, "w", encoding="utf-8", newline="\n") as f:
            f.write("---\nid: %s\ntitulo: %s\nestado: reportado\nseveridad: media\n"
                    "origen: interno\nref_externa: null\ncomponente: sin-determinar\n"
                    "familia: sin-evaluar\nref_fix:\nfix_sha:\nentornos:\n"
                    "reproduccion: null\nverificador: null\nevidencia_ok: 0\n"
                    "evidencia_fallo: 0\ndescubierto: %s\nactualizado: %s\n---\n\n"
                    "## Reporte\n\n## Actual vs esperado\n\n## Causa raíz\n\n"
                    "## Descartado\n\n## Pendiente\n" % (bid, args[2], hoy, hoy))
        print("creado: %s" % ruta)
        return 0

    print("[nexus-bugs] comando desconocido: %s (ver --help)" % cmd, file=sys.stderr)
    return 3


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv))
    except SystemExit:
        raise
    except Exception as e:
        print("[nexus-bugs] ERROR INTERNO del resolver (no es violación de regla): %r" % e,
              file=sys.stderr)
        sys.exit(4)
