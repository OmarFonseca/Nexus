#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Barrido mecanico de patrones de seguridad sobre el codigo de un repo.

Es la capa 1 de P4 (`nexus/DESIGN_ciclo-vivo-y-equipo.md`): reglas por lenguaje en
`nexus/security_rules/<lenguaje>.yaml`, aplicadas con el mismo motor que los perfiles de stack
(`reglas.py`: `re` sobre el archivo entero, cita `archivo:linea`). Cuesta cero tokens y corre en
INVENTORY y en el hook al escribir.

HONESTIDAD DE GARANTIA
  NO es un analisis de seguridad y no reemplaza a uno.
  - No sigue el flujo del dato: no sabe si la variable que entra a `execute()` viene de una
    peticion o es una constante del propio archivo. Por eso una consulta armada con texto
    aparece SIEMPRE, sea o no alcanzable desde afuera.
  - No entiende el contexto: un `eval` en un script de un solo uso pesa lo mismo que uno en un
    endpoint publico.
  - No cubre lo que no tiene forma sintactica: permisos mal puestos, logica de autorizacion
    invertida, secretos en un archivo de configuracion que nadie declaro.
  Lo que devuelve es una PISTA con `archivo:linea` y grado INFERIDA. Confirmarla o descartarla
  es trabajo de quien lee el codigo, o de la Fase 8 de `nexus-code-review`.

  El complemento honesto de esto es la capa 2 (`nexus-security`), que razona sobre el mapa: que
  punto de entrada llega a que tabla sin pasar por un validador. Eso este archivo no lo puede
  contestar.

USO
  python nexus/tools/seguridad.py <repo> [--lenguaje python] [--severidad alta] [--json]
  python nexus/tools/seguridad.py --archivo <ruta>      # un archivo suelto (el hook al escribir)
"""
import argparse
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import reglas as motor  # noqa: E402

try:
    import yaml
except ImportError:
    print("falta pyyaml", file=sys.stderr)
    raise

REGLAS = os.path.join(os.path.dirname(AQUI), "security_rules")

# Que reglas aplican a que extensiones. Una extension sin entrada no se barre: es preferible no
# mirar a mirar con las reglas de otro lenguaje y producir ruido.
EXTENSIONES = {
    "python": (".py", ".pyi"),
}

ORDEN = {"alta": 0, "media": 1, "baja": 2}


def cargar(lenguaje):
    ruta = os.path.join(REGLAS, "%s.yaml" % lenguaje)
    if not os.path.isfile(ruta):
        return []
    with open(ruta, encoding="utf-8") as fh:
        d = yaml.safe_load(fh) or {}
    return d.get("security_rules") or []


def lenguajes_disponibles():
    if not os.path.isdir(REGLAS):
        return []
    return sorted(f[:-5] for f in os.listdir(REGLAS) if f.endswith(".yaml"))


def compilar(reglas):
    """[(regla, patron compilado)]. Un patron invalido se reporta, no se ignora."""
    out, malos = [], []
    for r in reglas:
        try:
            out.append((r, re.compile(r["pattern"], re.M)))
        except re.error as e:
            malos.append({"rule_id": r["rule_id"], "error": str(e)})
    return out, malos


def barrer_texto(texto, compiladas, ruta="<texto>"):
    """Los aciertos de un solo contenido, con su linea. Mismo motor que `reglas.py`: `re` con
    `re.M` sobre el archivo entero, para que un patron que cruza renglon acierte."""
    out = []
    for r, rx in compiladas:
        for m in rx.finditer(texto):
            _, linea = motor.cita(texto, m.start(), False)
            out.append({
                "rule_id": r["rule_id"], "file": ruta, "line": linea,
                "severity": r.get("severity", "media"), "familia": r.get("familia"),
                "que": r.get("que"), "porque": r.get("porque"), "accion": r.get("accion"),
            })
    return out


def barrer(repo, lenguaje=None, severidad=None):
    hallazgos, archivos_vistos, patrones_malos = [], 0, []
    for leng in ([lenguaje] if lenguaje else lenguajes_disponibles()):
        compiladas, malos = compilar(cargar(leng))
        if not compiladas:
            continue
        exts = EXTENSIONES.get(leng)
        if not exts:
            continue
        for rel, ruta in motor.archivos(repo, set(exts)):
            archivos_vistos += 1
            try:
                with open(ruta, encoding="utf-8", errors="replace") as fh:
                    texto = fh.read()
            except OSError:
                continue
            hallazgos.extend(barrer_texto(texto, compiladas, rel))
        patrones_malos.extend(malos)
    if severidad:
        tope = ORDEN.get(severidad, 2)
        hallazgos = [h for h in hallazgos if ORDEN.get(h["severity"], 2) <= tope]
    hallazgos.sort(key=lambda h: (ORDEN.get(h["severity"], 9), h["file"], h["line"]))
    return {"hallazgos": hallazgos, "archivos": archivos_vistos,
            "patrones_invalidos": patrones_malos,
            "por_severidad": {s: sum(1 for h in hallazgos if h["severity"] == s)
                              for s in ("alta", "media", "baja")}}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("repo", nargs="?", help="raiz del repositorio")
    ap.add_argument("--archivo", help="un solo archivo, para el hook al escribir")
    ap.add_argument("--lenguaje", help="solo este lenguaje (default: todos los que haya)")
    ap.add_argument("--severidad", choices=("alta", "media", "baja"),
                    help="solo esta severidad o peor")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if a.archivo:
        ext = os.path.splitext(a.archivo)[1].lower()
        leng = next((l for l, es in EXTENSIONES.items() if ext in es), None)
        if not leng:
            return 0 if not a.json else salida({"hallazgos": [], "nota": "extension sin reglas"})
        with open(a.archivo, encoding="utf-8", errors="replace") as fh:
            texto = fh.read()
        compiladas, _ = compilar(cargar(leng))
        r = {"hallazgos": barrer_texto(texto, compiladas, a.archivo), "archivos": 1}
        if a.severidad:
            tope = ORDEN.get(a.severidad, 2)
            r["hallazgos"] = [h for h in r["hallazgos"] if ORDEN.get(h["severity"], 2) <= tope]
    elif a.repo:
        r = barrer(a.repo, a.lenguaje, a.severidad)
    else:
        ap.error("pasa un repo o --archivo")

    if a.json:
        return salida(r)
    if not r["hallazgos"]:
        print("[seguridad] sin aciertos en %d archivos" % r.get("archivos", 0))
        return 0
    print("[seguridad] %d formas que conviene mirar en %d archivos" % (len(r["hallazgos"]), r.get("archivos", 0)))
    for h in r["hallazgos"]:
        print("  %-6s %s:%s  %s" % (h["severity"], h["file"], h["line"], h["que"]))
        print("         %s  ->  %s" % (h["rule_id"], h["accion"]))
    print("\n  [NO VERIFICA] si el dato viene de afuera: son formas sintacticas, no un analisis.")
    print("  Cada linea es una pista para confirmar, con grado INFERIDA.")
    return 0


def salida(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
