#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Repara el `?`-lossy en SKILL.md: `?` (arrow) -> `→`, y dentro del bloque
'¿CÓMO SÉ QUE ESTÁ BIEN?' de la Tarjeta -> `✓`. Solo toca `?` con espacio
antes y después (los signos de pregunta `¿...?` quedan intactos: no llevan
espacio antes del `?`)."""
import re, sys

# `?` rodeado de espacios (lookaround preserva el espaciado/alineación de cajas)
SPACED_Q = re.compile(r'(?<= )\?(?= )')

def fix(path):
    with open(path, encoding='utf-8') as f:
        lines = f.readlines()
    in_check = False
    arrows = checks = 0
    out = []
    for ln in lines:
        if 'CÓMO SÉ QUE ESTÁ BIEN' in ln:
            in_check = True
            out.append(ln); continue
        if in_check and ('¿QUÉ NO SÉ' in ln or re.search(r'\b3\.', ln)):
            in_check = False
        if in_check:
            new, n = SPACED_Q.subn('✓', ln)
            checks += n
            out.append(new)
        else:
            new, n = SPACED_Q.subn('→', ln)
            arrows += n
            out.append(new)
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.writelines(out)
    print(f'{path}: {arrows} arrows fixed, {checks} checks fixed')

for p in sys.argv[1:]:
    fix(p)
