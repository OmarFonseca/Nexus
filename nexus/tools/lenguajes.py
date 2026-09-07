#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""De que lenguajes esta hecho un proyecto, con una formula y no con un juicio.

`language_distribution` de `inventory.yaml` lo redactaba el modelo en cada corrida, y salia
distinto en cada proyecto: microdemo por nombre de lenguaje, eshop por extension
(`cs: .55, cshtml: .10`), react_rw `{other: 1.0}` teniendo 38 archivos JavaScript, jaffle
`{sql: .14, other: .86}` porque contaba los PNG de la documentacion. Esta herramienta lo
calcula de `nexus/lenguajes.yaml`, que es la misma tabla que lee la app para dibujar la ficha
del proyecto.

HONESTIDAD DE GARANTIA
  Clasifica por EXTENSION y por nombre de archivo. No abre los archivos, asi que no distingue
  un `.h` de C de uno de C++, ni ve el lenguaje real de un `.txt`. Lo que no esta en la tabla
  cae en `otro` y se reporta aparte: el hueco se ve, no se tapa.
  El porcentaje mide CUANTOS ARCHIVOS, no cuantas lineas ni cuanto pesa. Un repo con 300 YAML
  de despliegue y 30 modulos Python dice python 100 % porque el YAML no entra al calculo (es
  familia `config`); eso es a proposito: la pregunta que responde es "de que esta hecho esto",
  no "donde esta el volumen".
"""
import argparse
import json
import os
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("falta pyyaml", file=sys.stderr)
    raise

TABLA = Path(__file__).resolve().parent.parent / "lenguajes.yaml"


def cargar(ruta=None):
    with open(ruta or TABLA, encoding="utf-8") as fh:
        t = yaml.safe_load(fh)
    return (t.get("extensiones") or {}, t.get("nombres") or {},
            set(t.get("familias_que_cuentan") or ["codigo", "front", "datos"]))


def clasificar(path, extensiones, nombres):
    """(lenguaje, familia) de un archivo. (None, None) si no esta en la tabla."""
    base = os.path.basename(str(path).replace("\\", "/")).lower()
    if not base:
        return None, None
    # Nombre exacto primero: `Dockerfile` no tiene extension, y `.gitignore` es todo extension.
    for clave in (base, base.lstrip(".")):
        if clave in nombres:
            e = nombres[clave]
            return e.get("lenguaje"), e.get("familia")
    raiz = base.split(".")[0]
    if raiz in nombres:
        e = nombres[raiz]
        return e.get("lenguaje"), e.get("familia")
    if "." not in base.lstrip("."):
        return None, None
    ext = base.rsplit(".", 1)[-1]
    e = extensiones.get(ext)
    if e is None and base.startswith("."):
        e = extensiones.get(base.lstrip("."))
    if e is None:
        return None, None
    return e.get("lenguaje"), e.get("familia")


def distribucion(paths, tabla=None):
    """{lenguaje: fraccion} sobre las familias que cuentan, redondeado a 4 decimales.

    Devuelve tambien que quedo afuera, para que INVENTORY lo reporte en vez de esconderlo.
    """
    extensiones, nombres, cuentan = cargar(tabla)
    conteo, sin_clasificar = {}, {}
    for p in paths:
        lenguaje, familia = clasificar(p, extensiones, nombres)
        if familia in cuentan:
            conteo[lenguaje or "otro"] = conteo.get(lenguaje or "otro", 0) + 1
        elif familia is None:
            base = os.path.basename(str(p).replace("\\", "/")).lower()
            ext = base.rsplit(".", 1)[-1] if "." in base[1:] else "(sin extension)"
            sin_clasificar[ext] = sin_clasificar.get(ext, 0) + 1
    total = sum(conteo.values())
    dist = {k: round(v / total, 4) for k, v in
            sorted(conteo.items(), key=lambda kv: (-kv[1], kv[0]))} if total else {}
    return {"language_distribution": dist, "archivos_contados": total,
            "sin_clasificar": dict(sorted(sin_clasificar.items(), key=lambda kv: -kv[1]))}


def de_inventario(ruta):
    with open(ruta, encoding="utf-8") as fh:
        inv = yaml.safe_load(fh)
    return [f.get("path", "") if isinstance(f, dict) else str(f)
            for f in (inv.get("files") or [])]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--inventario", help="ruta a un .nexus/inventory.yaml")
    ap.add_argument("--paths", nargs="*", help="rutas sueltas, para probar la clasificacion")
    ap.add_argument("--json", action="store_true", help="salida JSON en vez del bloque YAML")
    a = ap.parse_args()

    if a.inventario:
        paths = de_inventario(a.inventario)
    elif a.paths:
        paths = a.paths
    else:
        ap.error("pasa --inventario o --paths")

    r = distribucion(paths)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return 0
    print("language_distribution:")
    for k, v in r["language_distribution"].items():
        print("  %s: %s" % (k, v))
    if r["sin_clasificar"]:
        print("# fuera de la tabla (van a detection_effectiveness.unclassified.by_extension):")
        print("#   " + ", ".join("%s x%d" % kv for kv in list(r["sin_clasificar"].items())[:12]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
