#!/usr/bin/env python3
"""Enumera lo que YA cubre el setup global, para alimentar la condicion (c) de la FASE 1.

Inventariar lo que existe es mecanico. Comparar una candidata contra esto y decidir si
la duplica o solo la roza es juicio, y se queda en el SKILL.md.

Uso:   python cobertura_global.py [--claude-dir RUTA]
Salida: JSON por stdout.  Exit: 0 aunque falten archivos (su ausencia es un dato).
"""
import json
import os
import re
import sys

REGLA = re.compile(r"^#\s*REGLA:\s*(.+?)\s*$", re.M)


def claude_dir(argv):
    if "--claude-dir" in argv:
        try:
            return argv[argv.index("--claude-dir") + 1]
        except IndexError:
            pass
    return os.path.expanduser("~/.claude")


def reglas_globales(base):
    ruta = os.path.join(base, "CLAUDE.md")
    if not os.path.isfile(ruta):
        return None
    try:
        texto = open(ruta, encoding="utf-8", errors="replace").read()
    except OSError:
        return None
    # Solo el titulo: el cuerpo lo lee el modelo si necesita decidir un caso limite.
    return [m.split("—")[0].strip() for m in REGLA.findall(texto)]


def skills_globales(base):
    d = os.path.join(base, "skills")
    if not os.path.isdir(d):
        return []
    nombres = []
    for n in sorted(os.listdir(d)):
        if os.path.isfile(os.path.join(d, n, "SKILL.md")):
            nombres.append(n)
    return nombres


def main():
    base = claude_dir(sys.argv)
    reglas = reglas_globales(base)
    print(json.dumps({
        "claude_dir": os.path.abspath(base),
        "claude_md_existe": reglas is not None,
        "reglas_globales": reglas or [],
        "skills_globales": skills_globales(base),
        "recordatorio": "una candidata que duplica cualquiera de estas se DESCARTA (FASE 3). "
                        "Si solo necesita datos del repo, eso es un references/, no una skill.",
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
