#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""regla_cero.py — la UNICA fuente de la Regla 0 («una pregunta sobre este repo se CONSULTA,
no se barre»), para el hook de arranque y para el CLAUDE.md que prepare escribe en el repo.

POR QUE UNA SOLA FUENTE (medido el 2026-09-05, EVAL_verificacion-correcciones.md
VER-react_rw-003): la regla vivia en dos lugares — `hooks/indice_sessionstart.py` y la plantilla
de `skills/nexus-prepare/SKILL.md`. Se corrigio el hook para que ofrezca `--usos` cuando hay
simbolos y `DATA:` solo cuando hay datos, y la plantilla siguio ofreciendo tablas a un frontend
sin una sola tabla. Dos copias sincronizadas a mano se desincronizan; una funcion que las dos
llaman, no.

QUE DECIDE: los comandos se eligen por lo que el proyecto TIENE en el indice. Ofrecer
`--tabla` a un repo con cero unidades de datos, o no ofrecer `--usos` a uno lleno de codigo,
es lo que dejo 15 preguntas del banco en Grep (EVAL_cobertura-universal.md C2): una regla que
recomienda la herramienta equivocada no se obedece, se ignora.

USO
  python regla_cero.py <project_id>                      # formato hook (texto para la sesion)
  python regla_cero.py <project_id> --formato comandos   # solo el bloque de comandos (CLAUDE.md)
  python regla_cero.py <project_id> --formato claude_md  # la seccion «### Regla 0» completa
Respeta NEXUS_CLAUDE_DIR. Si el indice no existe o el proyecto no esta, devuelve la version
generica (sin ejemplos por tipo) y lo dice: nunca inventa lo que el indice no tiene.
"""
import argparse
import os
import sqlite3
import sys

TOOL = "python ~/.claude/nexus/tools/indice_consulta.py"


def raiz_framework():
    return os.environ.get("NEXUS_CLAUDE_DIR") or os.path.join(os.path.expanduser("~"), ".claude")


def que_tiene(pid, raiz=None):
    """(indexado, n_datos, n_simbolos) del proyecto, leidos directo del indice. Si el indice no
    se puede leer, (False, 0, 0): la regla queda con lo generico."""
    ruta = os.path.join(raiz or raiz_framework(), "nexus", ".indice", "indice.sqlite")
    if not os.path.isfile(ruta):
        return False, 0, 0
    try:
        con = sqlite3.connect("file:%s?mode=ro" % ruta.replace("?", "%3f").replace("\\", "/"), uri=True)
        try:
            hay = con.execute("SELECT 1 FROM proyectos WHERE project_id = ?", (pid,)).fetchone() is not None
            n_d = con.execute("SELECT COUNT(*) FROM datos WHERE project_id = ?", (pid,)).fetchone()[0]
            n_s = con.execute("SELECT COUNT(*) FROM simbolos WHERE project_id = ?", (pid,)).fetchone()[0]
            return hay, n_d, n_s
        finally:
            con.close()
    except Exception:
        return False, 0, 0


def disparadores(n_datos):
    """Los tipos de pregunta que activan la regla."""
    return (["que se rompe si cambio X / quien usa X / de que depende X",
             "donde esta X / en que archivo se define o se carga X"]
            + (["que sabemos de la tabla X / que reglas tiene"] if n_datos else [])
            + ["que NO sabemos todavia de este proyecto"])


def comandos(pid, n_datos, n_simbolos):
    """Los comandos, ya armados con el proyecto, en el orden en que conviene probarlos."""
    out = []
    if n_datos:
        out += ['%s --impacto %s "DATA:esquema.tabla"' % (TOOL, pid),
                '%s --tabla   %s "DATA:esquema.tabla"' % (TOOL, pid)]
    if n_simbolos:
        out += ["%s --usos    %s NombreDeLaFuncion" % (TOOL, pid),
                "%s --simbolo %s NombreDeLaClase" % (TOOL, pid)]
    out += ['%s --buscar  "terminos sueltos"' % TOOL,
            "%s --huecos  %s" % (TOOL, pid)]
    return out


def texto_hook(pid, adelante=None, n_datos=0, n_simbolos=0):
    """El texto que el hook inyecta al arrancar. Imperativo y con el comando armado a proposito:
    una version que solo DESCRIBIA la via se midio el 2026-09-04 y la sesion la ignoro (24
    llamadas, cero consultas)."""
    lineas = ["[NEXUS] Este repo tiene su conocimiento INDEXADO y consultable. REGLA para esta sesion:",
              "",
              "Si la pregunta es de alguno de estos tipos, tu PRIMERA accion es consultar el indice,",
              "antes de Grep/Glob/Read:"]
    lineas += ["  - " + d for d in disparadores(n_datos)]
    lineas += ["", "Comandos (copialos tal cual, ya llevan el proyecto):"]
    lineas += ["  " + c for c in comandos(pid, n_datos, n_simbolos)]
    lineas += ["",
               "Devuelven JSON con archivo:linea en cientos de tokens, donde barrer el repo cuesta",
               "decenas de miles. Son PISTAS con ancla, no evidencia: verificalas en el codigo antes de",
               "afirmar. Si el indice no responde lo que necesitas, ahi si usa Grep, y no antes."]
    if adelante:
        lineas.append("AVISO: el indice va %s commits atras del repo; lo que cite puede haberse movido." % adelante)
    return "\n".join(lineas)


def bloque_comandos(pid, indexado, n_datos, n_simbolos):
    """Lo que va dentro del fence de la seccion Regla 0 del CLAUDE.md."""
    cmds = comandos(pid, n_datos, n_simbolos)
    if not indexado:
        cmds.insert(0, "# el proyecto aun no esta indexado: `app.exe --indexar <repo_root>` habilita el resto")
    return "\n".join(cmds)


def seccion_claude_md(pid, indexado, n_datos, n_simbolos):
    tipos = " · ".join(disparadores(n_datos))
    return "\n".join([
        "### Regla 0 — Una pregunta sobre este repo se CONSULTA, no se barre",
        "",
        "Si la pregunta es *%s*, tu **primera acción** es consultar el" % tipos,
        "conocimiento ya derivado, antes de Grep, Glob o Read:",
        "",
        "```",
        bloque_comandos(pid, indexado, n_datos, n_simbolos),
        "```",
        "",
        "Devuelven JSON con `archivo:línea` en cientos de tokens, donde barrer el repo cuesta decenas de",
        "miles. Son **pistas con ancla, no evidencia**: verifícalas en el código antes de afirmar. Si el",
        "índice no responde lo que necesitas, ahí sí Grep, y no antes.",
    ])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project_id")
    ap.add_argument("--formato", choices=["hook", "comandos", "claude_md"], default="hook")
    a = ap.parse_args()
    indexado, n_d, n_s = que_tiene(a.project_id)
    if a.formato == "hook":
        print(texto_hook(a.project_id, None, n_d, n_s))
    elif a.formato == "comandos":
        print(bloque_comandos(a.project_id, indexado, n_d, n_s))
    else:
        print(seccion_claude_md(a.project_id, indexado, n_d, n_s))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
