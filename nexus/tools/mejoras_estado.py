#!/usr/bin/env python3
"""mejoras_estado.py — que esta atendido y que no, leido de MEJORAS.md.

POR QUE (2026-09-02): el architect pidio "una lista de lo que ya esta atendido y que no, para
no perderlo de vista, y que eso mismo lo haga NEXUS". El registro ya existe y es unico
(MEJORAS.md, regla B41): lo que faltaba era una VISTA que no exigiera abrir el archivo. Este
tool la produce y el arranque de sesion en el repo del framework la imprime.

QUE HACE
  Lee cada fila `| ID | Mejora | Estado | ... |` de MEJORAS.md, clasifica el estado por su
  texto (terminado / en curso / pendiente / descartado / observado) y agrupa por frente.

QUE NO HACE
  No juzga si "terminado" es verdad: eso lo decide la regla del archivo (una mejora pasa a
  terminado SOLO con una corrida que la mida). Un estado escrito a mano es una afirmacion de
  quien lo escribio; este tool la cuenta, no la verifica.

USO
  python nexus/tools/mejoras_estado.py            # resumen por frente + pendientes
  python nexus/tools/mejoras_estado.py --linea    # una linea, para el arranque de sesion
  python nexus/tools/mejoras_estado.py --json
"""
import argparse
import json
import os
import re
import sys

RUTA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "MEJORAS.md")
FILA = re.compile(r"^\|\s*\**([A-Z]+\d*-\d+)\**\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|", re.M)


def clasificar(estado):
    e = estado.lower()
    if "descart" in e:
        return "descartado"
    if "terminad" in e or "cerrad" in e or "resuelt" in e:
        return "terminado"
    if "en curso" in e or "en progreso" in e:
        return "en curso"
    if "observad" in e:
        return "observado"
    return "pendiente"


def leer():
    txt = open(RUTA, encoding="utf-8", errors="replace").read()
    frentes, actual = {}, "sin frente"
    for linea in txt.splitlines():
        m = re.match(r"^## (.+)$", linea)
        if m:
            actual = m.group(1).strip()
            continue
        f = FILA.match(linea)
        if f:
            mejora = re.sub(r"\*\*", "", f.group(2)).strip()
            frentes.setdefault(actual, []).append({
                "id": f.group(1), "mejora": mejora[:90], "estado": clasificar(f.group(3)),
                "estado_texto": re.sub(r"\*\*", "", f.group(3)).strip()[:40]})
    return frentes


def resumen(frentes):
    tot = {}
    for filas in frentes.values():
        for r in filas:
            tot[r["estado"]] = tot.get(r["estado"], 0) + 1
    return tot


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--linea", action="store_true")
    a = ap.parse_args()
    if not os.path.isfile(RUTA):
        print("sin MEJORAS.md", file=sys.stderr)
        return 1
    frentes = leer()
    tot = resumen(frentes)
    if a.json:
        print(json.dumps({"frentes": frentes, "total": tot}, ensure_ascii=False, indent=2))
        return 0
    n = sum(tot.values())
    linea = (f"mejoras: {n} registradas · {tot.get('terminado', 0)} terminadas · "
             f"{tot.get('en curso', 0)} en curso · {tot.get('pendiente', 0)} pendientes · "
             f"{tot.get('observado', 0)} observadas · {tot.get('descartado', 0)} descartadas")
    if a.linea:
        print(linea)
        return 0
    print(linea)
    for frente, filas in frentes.items():
        t = resumen({frente: filas})
        print(f"\n{frente}  ({t.get('terminado', 0)}/{len(filas)} terminadas)")
        for r in filas:
            marca = {"terminado": "[x]", "en curso": "[>]", "observado": "[o]", "descartado": "[~]"}.get(r["estado"], "[ ]")
            print(f"  {marca} {r['id']:<6} {r['mejora']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
