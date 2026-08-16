#!/usr/bin/env python3
"""commit-msg — forma del mensaje (CLAUDE.md, REGLA: MENSAJES DE COMMIT).

Solo lo mecanizable sin juicio: asunto <=72 caracteres y sin viñetas en el cuerpo.
El imperativo (inobservable en español) y la partición del diff quedan en prosa a
propósito — ver la nota obligatoria de hooks/PROMOTION.md.

BLOQUEA con exit 1 (no advierte). Fail-open (exit 0) solo ante error interno.
"""
import sys

TOPE = 72
VINETAS = ("- ", "* ", "• ")
SCISSORS = "# ------------------------ >8 ------------------------"
AUTOGENERADOS = ("Merge ", "Revert ", "fixup! ", "squash! ")


def main():
    if len(sys.argv) < 2:
        return 0
    try:
        raw = open(sys.argv[1], encoding="utf-8", errors="replace").read()
    except OSError:
        return 0

    lineas = []
    for ln in raw.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if ln.startswith(SCISSORS):
            break
        if ln.startswith("#"):
            continue
        lineas.append(ln)
    while lineas and not lineas[0].strip():
        lineas.pop(0)
    if not lineas:
        return 0

    asunto = lineas[0].rstrip()
    if asunto.startswith(AUTOGENERADOS):
        return 0

    fallas = []
    if len(asunto) > TOPE:
        fallas.append("asunto de %d caracteres — tope %d" % (len(asunto), TOPE))
    for i, ln in enumerate(lineas[1:], 2):
        s = ln.lstrip()
        if s.startswith(VINETAS):
            fallas.append("viñeta en el cuerpo (línea %d): %r" % (i, ln.strip()[:50]))
            break

    if fallas:
        print("[commit-msg] RECHAZADO — REGLA: MENSAJES DE COMMIT (CLAUDE.md):", file=sys.stderr)
        for f in fallas:
            print("    " + f, file=sys.stderr)
        print("  Cuerpo en prosa plana; si el cuerpo enumera, eran varios commits.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
