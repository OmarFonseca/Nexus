# -*- coding: utf-8 -*-
"""check_ledger.py — verificador de la fila B63: la operacion UPDATE del coverage_ledger se hace
con `nexus/tools/ledger.py`, y las tres skills que la ejecutan lo nombran.

POR QUE (medido el 2026-09-06, EVAL_pipeline-repo-nuevo.md VER-spring_petclinic-001): con el
contrato diciendo "UPDATE del ledger" y ninguna herramienta nombrada, una corrida escribio siete
scripts ad hoc. Que la herramienta exista no alcanza: si una skill deja de nombrarla, el modelo
vuelve a escribir la suya. Esto cruza las cuatro puntas: la herramienta, el contrato, las tres
skills, y el lote de EXTRACT que prepare invoca.

LO QUE NO VERIFICA (CORE §2.6): que la skill la INVOQUE en una corrida real; eso solo lo dice
correr la skill (la falsacion de la fase AB es esa corrida).

uso: python check_ledger.py   ->  0 si verde, 1 si rojo
"""
import io
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLAUDE = os.path.dirname(RAIZ)


def leer(*partes):
    ruta = os.path.join(*partes)
    return io.open(ruta, encoding="utf-8").read() if os.path.isfile(ruta) else None


def main():
    problemas = []
    if leer(RAIZ, "tools", "ledger.py") is None:
        problemas.append("falta nexus/tools/ledger.py (B63)")
    contrato = leer(RAIZ, "coverage_ledger.contract.md") or ""
    if "ledger.py update" not in contrato:
        problemas.append("coverage_ledger.contract.md §6 no nombra `ledger.py update` como la forma de UPDATE (B63)")
    for skill in ("nexus-discover", "nexus-map", "nexus-extract"):
        texto = leer(CLAUDE, "skills", skill, "SKILL.md") or ""
        if not re.search(r"tools/ledger\.py update .*--skill %s" % skill, texto):
            problemas.append("%s no invoca `ledger.py update ... --skill %s`: volvera a escribir su propio script (B63)" % (skill, skill))
    extract = leer(CLAUDE, "skills", "nexus-extract", "SKILL.md") or ""
    if "flow_names" not in extract or "--lote" not in extract:
        problemas.append("nexus-extract no declara `flow_names`/`--lote`: la parte fija se paga por flujo (B63)")
    prepare = leer(CLAUDE, "skills", "nexus-prepare", "SKILL.md") or ""
    if "/nexus-extract --lote" not in prepare:
        problemas.append("nexus-prepare M6 no encadena los k flujos con `/nexus-extract --lote` (B63)")

    print("nexus check-ledger - UPDATE del coverage_ledger como herramienta (B63)")
    print("  [NO VERIFICA] que la skill la invoque en una corrida real: eso lo dice correr la skill")
    for p in problemas:
        print("  [FALTA] %s" % p)
    print("resultado: %s" % ("ROJO" if problemas else "VERDE"))
    return 1 if problemas else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
