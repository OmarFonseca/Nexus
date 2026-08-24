#!/usr/bin/env python3
"""
NEXUS framework - check de PROCEDENCIA de afirmaciones (pieza 1 del track exploracion)

Spec: nexus/DESIGN_procedencia-de-afirmaciones.md
Hermano de check_lexico.py, check_manifest.py y check_wiring.py.

QUE VERIFICA
------------
En un parte de exploracion (`_parte-*.yaml`), toda afirmacion de CARDINALIDAD,
ENUMERACION, COMPLETITUD o AUSENCIA debe traer el comando que la produjo y su salida.
El gate comprueba que el valor declarado PROVENGA de la salida capturada.

    guardas:
      n: 8
      procedencia:
        comando: "rg -c 'def guard_' src/"
        salida: |
          src/a.py:3
          src/b.py:5
          8 matches

HONESTIDAD DE GARANTIA - QUE **NO** VERIFICA
--------------------------------------------
Verifica PROCEDENCIA, no VERDAD. Concretamente NO comprueba:

  - que el comando sea el correcto para la pregunta (un `rg` sobre el directorio
    equivocado produce ausencia verdadera de un universo irrelevante);
  - que la salida sea real y no fabricada (un agente decidido a mentir puede
    escribirla a mano);
  - que el barrido haya sido exhaustivo.

**Un verde significa "la afirmacion viene de una salida capturada", NO significa
"la afirmacion es correcta".** Eleva el costo de afirmar sin contar de CERO a
DELIBERADO. No lo vuelve imposible.

NO re-ejecuta el comando por diseno: re-ejecutar abre falsos bloqueos por entorno,
red o estado, y un gate que bloquea por su propio entorno deja de creerse.

LA CLASE DE AUSENCIA
--------------------
"No hay otros X" / "0 coincidencias" es la que mas ha mentido, porque afirmar
ausencia no exige mostrar nada. Exige ademas `salida_vacia_declarada: true` y
`exit_code`, que es lo unico que separa "corrio y no encontro" de "no corrio".

USO
---
    python check_procedencia.py <parte.yaml>...   # verifica partes concretos
    python check_procedencia.py --repo <dir>      # todos los _parte-*.yaml del repo
    python check_procedencia.py --json ...        # salida maquinal (para el hook)

SALIDA
------
    exit 0  = todas las afirmaciones tienen procedencia valida (o no hay partes)
    exit 1  = hay afirmaciones sin procedencia, o sin correspondencia
    exit 2  = no se pudo verificar - distinto de "limpio"
"""
import sys, os, re, json, glob

# Claves cuyo valor es un JUICIO, no una medicion. Nunca exigen procedencia.
CLAVES_EXENTAS = {
    "decision", "justificacion", "justificación", "riesgo_percibido", "motivo",
    "hipotesis", "hipótesis", "testimonio", "nota", "notas", "observacion",
    "observación", "conclusion", "conclusión", "principio", "leccion", "lección",
}

# Marca de hipotesis: por definicion aun no tiene evidencia (CORE §2.3 HVP).
RE_HIPOTESIS = re.compile(r"\[H\]")

# Afirmacion de ausencia en prosa.
RE_AUSENCIA_PROSA = re.compile(
    r"(?<!\w)(no hay (otros|otras|mas|más)|ninguno|ninguna|sin otros|sin otras|"
    r"0 coincidencias|cero coincidencias)(?!\w)", re.IGNORECASE)

# Exit codes que significan "corrio y no encontro" (rg=1, grep=1, find=0).
EXIT_SIN_HALLAZGOS = {0, 1}


def cargar_yaml(path):
    """PyYAML si esta; si no, se declara que no se pudo verificar (exit 2).
    Un parser casero sobre partes reales daria falsos veredictos, y un gate que
    se equivoca es peor que uno ausente."""
    try:
        import yaml
    except ImportError:
        return None, "PyYAML no disponible - no se puede verificar con garantia"
    try:
        with open(path, encoding="utf-8") as fh:
            return yaml.safe_load(fh), None
    except Exception as e:
        return None, "%s no parsea: %s" % (os.path.basename(path), str(e)[:120])


def _tokens(texto):
    return set(re.findall(r"[\w.\-/\\]+", str(texto)))


def clase_de(clave, valor):
    """Devuelve la clase de afirmacion, o None si no exige procedencia."""
    if str(clave).lower() in CLAVES_EXENTAS:
        return None
    if isinstance(valor, bool):
        return "completitud" if valor else None
    if isinstance(valor, int) and not isinstance(valor, bool):
        return "ausencia" if valor == 0 else "cardinalidad"
    if isinstance(valor, list) and valor and all(
            isinstance(x, (str, int, float)) for x in valor):
        return "enumeracion"
    if isinstance(valor, str):
        if RE_HIPOTESIS.search(valor):
            return None
        if RE_AUSENCIA_PROSA.search(valor):
            return "ausencia"
    return None


def verificar_bloque(ruta, clave, valor, clase, proc):
    """Devuelve lista de fallas (str). Vacia = pasa."""
    f = []
    if not isinstance(proc, dict):
        return ["%s: afirmacion de %s sin bloque `procedencia`" % (clave, clase)]

    comando = (proc.get("comando") or "").strip()
    tiene_salida = "salida" in proc
    salida = proc.get("salida")
    salida = "" if salida is None else str(salida)

    if not comando:
        f.append("%s: `procedencia.comando` ausente o vacio" % clave)
    if not tiene_salida:
        f.append("%s: `procedencia.salida` ausente" % clave)

    if clase == "ausencia":
        if proc.get("salida_vacia_declarada") is not True:
            f.append("%s: afirmacion de AUSENCIA sin `salida_vacia_declarada: true` "
                     "- una salida vacia sin marca no se distingue de un campo sin llenar"
                     % clave)
        ec = proc.get("exit_code")
        if ec is None:
            f.append("%s: afirmacion de AUSENCIA sin `exit_code` - es lo unico que "
                     "separa 'corrio y no encontro' de 'no corrio'" % clave)
        elif isinstance(ec, int) and ec not in EXIT_SIN_HALLAZGOS:
            f.append("%s: `exit_code: %s` indica ERROR del comando, pero se declara "
                     "ausencia. Un comando que fallo no prueba que no haya nada" % (clave, ec))
        return f

    if not salida.strip():
        f.append("%s: `salida` vacia con afirmacion no-vacia (%s)" % (clave, clase))
        return f

    toks = _tokens(salida)
    if clase == "cardinalidad":
        if str(valor) not in toks:
            f.append("%s: el valor declarado (%s) NO aparece en la salida capturada"
                     % (clave, valor))
    elif clase == "enumeracion":
        faltan = [str(x) for x in valor if str(x) not in toks and str(x) not in salida]
        if faltan:
            f.append("%s: %d de %d elementos declarados no aparecen en la salida: %s"
                     % (clave, len(faltan), len(valor), ", ".join(faltan[:4])))
    return f


def recorrer(nodo, ruta, fallas, avisos, contexto=""):
    """Recorre el YAML buscando afirmaciones. Un dict que contiene `procedencia`
    se trata como afirmacion-con-bloque; si no, se inspecciona clave por clave."""
    if isinstance(nodo, dict):
        if "procedencia" in nodo:
            proc = nodo.get("procedencia")
            # el valor afirmado: `n` si existe, si no la primera clave no-procedencia
            if "n" in nodo:
                clave, valor = contexto or "n", nodo["n"]
            else:
                otros = [(k, v) for k, v in nodo.items() if k != "procedencia"]
                if not otros:
                    fallas.append("%s: bloque `procedencia` sin afirmacion que sostener"
                                  % (contexto or "?"))
                    return
                clave, valor = otros[0]
                clave = contexto or clave
            clase = clase_de(clave, valor)
            if clase is None:
                clase = "cardinalidad" if isinstance(valor, int) else "enumeracion"
            fallas.extend(verificar_bloque(ruta, clave, valor, clase, proc))
            return
        for k, v in nodo.items():
            if isinstance(v, (dict, list)):
                # una lista de escalares ES una enumeracion afirmada: se evalua ANTES
                # de recursar, o se pierde por caer en la rama de recorrido.
                clase_lista = clase_de(k, v)
                if clase_lista == "enumeracion":
                    fallas.append("%s: afirmacion de enumeracion (%d elementos) sin "
                                  "bloque `procedencia`" % (k, len(v)))
                    continue
                recorrer(v, ruta, fallas, avisos, contexto=str(k))
                continue
            clase = clase_de(k, v)
            if clase:
                fallas.append("%s: afirmacion de %s (`%s: %s`) sin bloque `procedencia`"
                              % (k, clase, k, v))
    elif isinstance(nodo, list):
        for x in nodo:
            if isinstance(x, (dict, list)):
                recorrer(x, ruta, fallas, avisos, contexto=contexto)


def partes_de(repo):
    return sorted(glob.glob(os.path.join(repo, ".nexus", "_parte-*.yaml")))


def main(argv):
    salida_json = "--json" in argv
    argv = [a for a in argv if a != "--json"]
    repo = None
    if "--repo" in argv:
        i = argv.index("--repo")
        repo = os.path.abspath(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]

    rutas = argv if argv else partes_de(repo or os.getcwd())
    if not rutas:
        if salida_json:
            print(json.dumps({"estado": "sin_partes", "fallas": []}))
        else:
            print("[check_procedencia] no hay _parte-*.yaml - nada que verificar")
        return 0

    todas, avisos = [], []
    for r in rutas:
        datos, err = cargar_yaml(r)
        if err:
            if salida_json:
                print(json.dumps({"estado": "error", "detalle": err}))
            else:
                sys.stderr.write("[check_procedencia] ERROR: %s\n" % err)
            return 2
        f = []
        recorrer(datos, r, f, avisos)
        for x in f:
            todas.append("%s: %s" % (os.path.basename(r), x))

    if salida_json:
        print(json.dumps({"estado": "fallas" if todas else "limpio",
                          "total": len(todas), "fallas": todas,
                          "avisos": avisos}, ensure_ascii=False))
        return 1 if todas else 0

    for x in todas:
        print(x)
    if todas:
        print()
        print("  %d afirmacion(es) sin procedencia verificable." % len(todas))
        print("  Una afirmacion de cuantos/todos/ninguno exige el comando que la produjo")
        print("  y su salida. Spec: nexus/DESIGN_procedencia-de-afirmaciones.md")
        print("resultado: ROJO")
        return 1

    print("[check_procedencia] %d parte(s) - toda afirmacion trae procedencia" % len(rutas))
    print("  NO verifica que el comando sea el correcto ni que la salida sea real:")
    print("  mide procedencia, no honestidad (ver docstring).")
    print("resultado: VERDE (con alcance declarado)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
