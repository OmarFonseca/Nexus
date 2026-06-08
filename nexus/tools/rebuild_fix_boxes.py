#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Reconstruye marcos/reglas/iconos corruptos en nexus-fix/SKILL.md.
Swap 1:1 de caracteres de marco -> preserva el ancho/alineacion exacta.
  marcos:  + esquina/cruce, - -> ─, ¦ -> │
  reglas:  corridas de ? -> ─
  iconos:  '? ' -> '⚠ '  ·  '?? ' -> '▸ '
Lineas de marco identificadas por numero (estables); reglas/iconos por patron."""
import re

PATH = 'skills/nexus-fix/SKILL.md'
TOP, BOT, SEP = {243, 642}, {249, 652}, {245}

def conv(s, lead, mid, end, last_bar=None):
    ch = list(s)
    plus = [i for i, c in enumerate(ch) if c == '+']
    for i in plus:
        ch[i] = mid
    if plus:
        ch[plus[0]] = lead
        ch[plus[-1]] = end
    ch = ['─' if c == '-' else c for c in ch]
    s = ''.join(ch)
    if last_bar:                       # separador: ultima │ -> ┤
        j = s.rfind('│')
        if j != -1:
            s = s[:j] + last_bar + s[j+1:]
    return s

raw = open(PATH, encoding='utf-8').read().split('\n')
out, stats = [], {'frames': 0, 'rules': 0, 'icons': 0}
for idx, ln in enumerate(raw):
    n = idx + 1
    if '¦' in ln:
        ln = ln.replace('¦', '│'); stats['frames'] += 1
    if n in TOP:
        ln = conv(ln, '┌', '┬', '┐'); stats['frames'] += 1
    elif n in BOT:
        ln = conv(ln, '└', '┴', '┘'); stats['frames'] += 1
    elif n in SEP:
        # el borde derecho era ¦ (-> │ -> ┤ via last_bar); los '+' son todos cruces ┼
        ln = conv(ln, '├', '┼', '┼', last_bar='┤'); stats['frames'] += 1
    elif re.search(r'\?{3,}', ln):
        ln = ln.replace('?', '─'); stats['rules'] += 1
    elif ln.startswith('?? '):
        ln = '▸ ' + ln[3:]; stats['icons'] += 1
    elif ln.startswith('? '):
        ln = '⚠ ' + ln[2:]; stats['icons'] += 1
    ln = ln.replace('NEXUS─FIX', 'NEXUS-FIX')   # restaura el guion real del nombre
    out.append(ln)

open(PATH, 'w', encoding='utf-8', newline='').write('\n'.join(out))
print('rebuilt:', stats)
