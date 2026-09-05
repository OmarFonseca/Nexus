#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_routing.py — verificador de la fila B58: el routing hacia el indice vive en tres copias.

QUE COMPRUEBA
  Que las tres copias de la misma instruccion existan y sigan siendo una REGLA operable:
    1. `hooks/indice_sessionstart.py`  — el arranque de cualquier sesion
    2. `skills/nexus-prepare/SKILL.md` — la Regla 0 del template de CLAUDE.md, que viaja con el repo
    3. `nexus/CORE.md` §24.1           — la fila canonica de la tabla de routing
  Y que el TEXTO de la regla (1 y 2) salga de una sola funcion, `nexus/tools/regla_cero.py`
  (B62, 2026-09-05): el hook y la plantilla la llaman, ninguno la escribe por su cuenta.

POR QUE ESTE CHECK Y NO OTRO (medido el 2026-09-04, EVAL_promesa-de-nexus.md §9.2):
  una version del hook que solo DESCRIBIA la via ("consultalo antes de barrer con grep") disparo
  correctamente y la sesion la ignoro por completo: 24 llamadas, cero consultas. La que funciono
  es una REGLA con disparador ("tu PRIMERA accion es...") y el comando YA ARMADO. Por eso este
  check no se conforma con que las tres copias mencionen el indice: exige la forma imperativa y
  exige que el comando no quede con un placeholder sin sustituir. Un placeholder sin sustituir es
  el modo de fallo silencioso: la instruccion se ve bien y no se puede ejecutar.

LO QUE NO VERIFICA (honestidad de garantia, CORE §2.6)
  - No verifica que la sesion OBEDEZCA. Eso solo lo dice una corrida medida (banco_promesa.py).
  - No compara los tres textos palabra por palabra: no tienen por que ser iguales, tienen que
    decir lo mismo. Que digan lo mismo es juicio de quien revisa.
  - No verifica el cableado en `settings.json`: ese archivo no se versiona.

USO
  python nexus/tools/check_routing.py
"""
import io
import os
import re
import sys

# tools -> nexus -> ~/.claude. Un dirname de menos aca fue el defecto que la
# primera corrida de este mismo check destapo (todo en ROJO por rutas inexistentes).
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

HOOK = os.path.join(RAIZ, "hooks", "indice_sessionstart.py")
PREPARE = os.path.join(RAIZ, "skills", "nexus-prepare", "SKILL.md")
CORE = os.path.join(RAIZ, "nexus", "CORE.md")
CONTRATO = os.path.join(RAIZ, "nexus", "indice.contract.md")
REGLA_CERO = os.path.join(RAIZ, "nexus", "tools", "regla_cero.py")

# Marcas de que el texto es una REGLA y no una descripcion.
IMPERATIVO = re.compile(r"PRIMERA\s+acci[oó]n", re.IGNORECASE)


def leer(ruta):
    try:
        return io.open(ruta, encoding="utf-8").read()
    except OSError:
        return None


def main():
    print("nexus check-routing - el routing hacia el indice (B58)")
    fallos, avisos = [], []

    hook = leer(HOOK)
    regla = leer(REGLA_CERO)
    if regla is None:
        fallos.append("falta %s: la Regla 0 tiene UNA fuente desde el 2026-09-05 y es esta "
                      "(VER-react_rw-003: con dos copias se corrigio una y la otra siguio mal)" % REGLA_CERO)
    if hook is None:
        fallos.append("falta %s: sin el, ninguna sesion se entera del indice al arrancar" % HOOK)
    else:
        if "regla_cero" not in hook:
            fallos.append("el hook no llama a regla_cero.py: arma la Regla 0 por su cuenta y vuelven "
                          "a existir dos copias")
        # El texto vive en regla_cero.py; lo que se exige del texto se exige alli.
        fuente = regla or ""
        if "indice_consulta.py" not in fuente:
            fallos.append("regla_cero.py no nombra indice_consulta.py")
        if not IMPERATIVO.search(fuente):
            fallos.append("la Regla 0 describe la via en vez de mandarla: falta 'tu PRIMERA accion'. "
                          "Una version descriptiva se midio el 2026-09-04 y la sesion la ignoro")
        # El comando tiene que salir con el project_id puesto, no con un hueco.
        if "%s" not in fuente and "{pid}" not in fuente and ".format(" not in fuente:
            fallos.append("regla_cero.py no sustituye el project_id en los comandos: un placeholder "
                          "sin sustituir hace la instruccion no ejecutable")

    prep = leer(PREPARE)
    if prep is None:
        fallos.append("falta %s" % PREPARE)
    else:
        # El ENCABEZADO, no la mencion. La primera version buscaba el texto "Regla 0" en
        # cualquier parte, y al falsarla quedo VERDE con la seccion borrada: la frase seguia
        # viva en la lista de sustituciones. Un check que acepta una mencion cualquiera no
        # comprueba que la regla exista, solo que alguien la nombro.
        if not re.search(r"^###\s+Regla 0\s", prep, re.MULTILINE):
            fallos.append("el template de CLAUDE.md de nexus-prepare no tiene la seccion "
                          "'### Regla 0': el routing no viajaria con el repo")
        elif "indice_consulta.py" not in prep:
            fallos.append("la Regla 0 no nombra indice_consulta.py")
        if "{REGLA_0_COMANDOS}" not in prep:
            fallos.append("la plantilla de CLAUDE.md de prepare no usa {REGLA_0_COMANDOS}: escribe los "
                          "comandos a mano y es una segunda copia de la Regla 0 (VER-react_rw-003)")
        elif re.search(r"^python ~/.claude/nexus/tools/indice_consulta.py --(impacto|tabla|usos)", prep, re.M):
            fallos.append("la plantilla de prepare trae comandos de consulta escritos a mano ademas de "
                          "{REGLA_0_COMANDOS}: dos fuentes")
        if "{PROJECT_ID}" in prep and "`{PROJECT_ID}`" not in prep:
            avisos.append("{PROJECT_ID} aparece sin declararse en la lista de sustituciones")
        # Comprobacion POSITIVA a proposito. La primera version buscaba la AUSENCIA de la frase
        # vieja ("solo al llegar a READY") y se marcaba a si misma: esa frase sigue en el texto
        # que EXPLICA por que cambio. Un check que no distingue la norma de su historia es un
        # falso positivo garantizado; pedir la afirmacion nueva no tiene ese problema.
        if "desde que INVENTORY promueve" not in prep:
            fallos.append("el contrato de prepare no declara que el bloque de CLAUDE.md se escribe "
                          "desde que INVENTORY promueve: si vuelve a esperar READY, ningun proyecto "
                          "real lo alcanza y nadie consulta el conocimiento (EVAL §7.6)")

    core = leer(CORE)
    if core is None:
        fallos.append("falta %s" % CORE)
    else:
        # La FRASE NORMATIVA de la fila, no el nombre del tool. Al falsarlo se vio que buscar
        # "indice_consulta.py" en todo CORE queda VERDE aunque la fila de routing desaparezca:
        # el nombre aparece en otras secciones. Lo que define la fila es el orden que manda.
        fila = [l for l in core.splitlines() if "ANTES de Grep" in l]
        if not fila:
            fallos.append("CORE §24.1 no tiene la fila del indice con su orden explicito "
                          "('ANTES de Grep'): es la fuente canonica que las otras dos copias citan")
        elif not any("indice_consulta.py" in l for l in fila):
            # En LA FILA, no en todo el archivo: CORE nombra el tool en otras secciones, asi que
            # buscarlo global daba VERDE con la fila mutilada (falsacion F3b, 2026-09-04).
            fallos.append("la fila de routing de CORE §24.1 manda consultar antes que Grep pero "
                          "no dice con que: le falta indice_consulta.py")

    contrato = leer(CONTRATO)
    if contrato is None:
        avisos.append("falta %s" % CONTRATO)
    elif "indice_sessionstart" not in contrato:
        avisos.append("el contrato del indice no declara al hook como consumidor (§6)")

    for f in fallos:
        print("  [FALLA] %s" % f)
    for a in avisos:
        print("  [AVISO] %s" % a)
    print("  [NO VERIFICA] que la sesion OBEDEZCA la regla: eso solo lo dice una corrida medida "
          "(banco_promesa.py). Ni que las tres copias digan lo MISMO: eso es juicio de quien revisa")
    print("resultado: %s" % ("ROJO" if fallos else "VERDE"))
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
