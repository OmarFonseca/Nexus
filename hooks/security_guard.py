#!/usr/bin/env python3
"""
NEXUS framework - aviso de seguridad al escribir codigo (P4 capa 1)

Corre despues de cada Write/Edit sobre codigo de un proyecto y aplica las reglas mecanicas de
`nexus/security_rules/<lenguaje>.yaml` SOLO al archivo tocado, con `nexus/tools/seguridad.py`.

POLITICA: AVISA, NUNCA BLOQUEA
------------------------------
Decision del architect (DESIGN_ciclo-vivo-y-equipo.md P4, 2026-09-07). El motivo no es
timidez: estas reglas no siguen el flujo del dato, asi que no pueden distinguir un `eval` sobre
entrada de red de uno sobre una constante del propio archivo. Un guard que bloquea con esa
precision se desactiva en una semana y entonces no queda ni el aviso. Quien escribe decide.

QUE AVISA
  Solo severidad `alta`. Las medias y bajas se ven en el inventario cuando corra INVENTORY:
  interrumpir por un MD5 mientras alguien escribe es ruido.

QUE NO HACE
  - No lee el proyecto entero: un solo archivo, el que se acaba de tocar.
  - No escribe nada. No toca `.nexus/`.
  - No corre sobre el propio framework ni sobre `solo_temporal/`: ahi el codigo de ejemplo con
    `eval` a proposito es normal, y avisar seria ruido garantizado.

FAIL-SAFE
  Cualquier problema del instrumento (falta la herramienta, un patron roto, python raro) sale
  con exit 0 y sin aviso. Un guard que se cae no debe estorbar el trabajo.

Input : JSON por stdin (PostToolUse): {tool_name, tool_input, cwd, ...}
Output: exit 0 siempre. Con aciertos, JSON con additionalContext.
"""
import json
import os
import subprocess
import sys

EXTENSIONES = (".py", ".pyi")
# Donde no se avisa: el propio framework (sus reglas y tests contienen los patrones a proposito)
# y el taller temporal de cada proyecto.
EXCLUIDOS = ("solo_temporal/", "/.nexus/", "/security_rules/", "/tests/", "test_")


def raiz_framework():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)

    entrada = data.get("tool_input") or {}
    ruta = entrada.get("file_path") or entrada.get("notebook_path") or ""
    if not ruta or not ruta.lower().endswith(EXTENSIONES):
        sys.exit(0)

    normal = ruta.replace("\\", "/")
    if any(x in normal for x in EXCLUIDOS) or os.path.basename(normal).startswith("test_"):
        sys.exit(0)
    # El clon del framework escribe reglas y pruebas que contienen los patrones a proposito.
    if normal.startswith(raiz_framework().replace("\\", "/")):
        sys.exit(0)
    if not os.path.isfile(ruta):
        sys.exit(0)

    herramienta = os.path.join(raiz_framework(), "nexus", "tools", "seguridad.py")
    if not os.path.isfile(herramienta):
        sys.exit(0)

    try:
        p = subprocess.run(
            [sys.executable, herramienta, "--archivo", ruta, "--severidad", "alta", "--json"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10)
        r = json.loads(p.stdout or "{}")
    except Exception:
        sys.exit(0)

    hallazgos = r.get("hallazgos") or []
    if not hallazgos:
        sys.exit(0)

    lineas = ["[NEXUS seguridad] %d forma%s que conviene mirar en %s:" % (
        len(hallazgos), "" if len(hallazgos) == 1 else "s", os.path.basename(ruta))]
    for h in hallazgos[:3]:
        lineas.append("  linea %s — %s" % (h.get("line"), h.get("que")))
        lineas.append("    %s" % h.get("accion"))
    if len(hallazgos) > 3:
        lineas.append("  (y %d mas)" % (len(hallazgos) - 3))
    lineas.append("  Son formas sintacticas, no un analisis: confirma si el dato viene de afuera.")

    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PostToolUse",
        "additionalContext": "\n".join(lineas),
    }}))
    sys.exit(0)


if __name__ == "__main__":
    main()
