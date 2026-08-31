# -*- coding: utf-8 -*-
"""Responde "que hay de NEXUS dentro de un archivo que no es solo de NEXUS".

Un archivo mixto (CLAUDE.md, .gitignore, settings.json) mezcla contenido del usuario
con contenido que NEXUS escribe y mantiene. Sin un delimitador explicito nadie sabe
donde termina lo del framework: no se puede desinstalar limpio, ni detectar que
alguien edito adentro, ni saber con que version se escribio.

Honestidad de garantia (CORE §2.6). Este check verifica que las firmas esten bien
formadas y al dia. NO verifica que el CONTENIDO dentro de la firma sea el que el
instalador escribiria: para eso hay que correr el instalador en modo --dry-run.
Y no cubre JSON, que no admite comentarios: ahi la propiedad se deduce de la ruta
del script en cada entrada, y se reporta como excepcion declarada, no como verde.
"""
import os, re, sys, json

BEGIN = re.compile(r'NEXUS:BEGIN\s+id=(?P<id>[\w-]+)(?:\s+v=(?P<v>[\w.]+))?(?:\s+gestiona=(?P<g>\S+))?')
END = re.compile(r'NEXUS:END\s+id=(?P<id>[\w-]+)')

HOME = os.path.expanduser('~/.claude')

# Archivos mixtos conocidos. Ampliar aca cuando NEXUS empiece a escribir en otro.
MIXTOS_HOME = ['CLAUDE.md', '.gitignore']
MIXTOS_REPO = ['CLAUDE.md', '.gitignore', '.dockerignore']
SIN_FIRMA_POSIBLE = ['settings.json', 'settings.local.json']


def version_core():
    try:
        t = open(os.path.join(HOME, 'nexus', 'CORE.md'), encoding='utf-8').read(4000)
        return re.search(r'^version:\s*(\S+)', t, re.M).group(1)
    except Exception:
        return None


def revisar(ruta):
    """Devuelve (bloques, problemas) del archivo."""
    try:
        t = open(ruta, encoding='utf-8').read()
    except Exception:
        return None, []
    abiertos, bloques, problemas = [], [], []
    for linea in t.splitlines():
        b = BEGIN.search(linea)
        if b:
            abiertos.append((b.group('id'), b.group('v'), b.group('g')))
            continue
        e = END.search(linea)
        if e:
            if not abiertos:
                problemas.append('cierre sin apertura: id=%s' % e.group('id'))
            elif abiertos[-1][0] != e.group('id'):
                problemas.append('cierre id=%s no corresponde a la apertura id=%s'
                                 % (e.group('id'), abiertos[-1][0]))
                abiertos.pop()
            else:
                bloques.append(abiertos.pop())
    for a in abiertos:
        problemas.append('bloque ABIERTO sin cierre: id=%s' % a[0])
    return bloques, problemas


def entradas_nexus_en_settings(ruta):
    try:
        s = json.load(open(ruta, encoding='utf-8'))
    except Exception:
        return None
    n = 0
    for grupos in (s.get('hooks') or {}).values():
        for g in grupos:
            for e in g.get('hooks', []):
                c = e.get('command', '').replace(chr(92), '/').lower()
                if 'nexus' in c or '.claude/hooks' in c:
                    n += 1
    return n


def main():
    core = version_core()
    repo = sys.argv[1] if len(sys.argv) > 1 else None
    objetivos = [(os.path.join(HOME, f), 'home') for f in MIXTOS_HOME]
    if repo:
        objetivos += [(os.path.join(repo, f), 'repo') for f in MIXTOS_REPO]

    print('nexus check-firmas - CORE %s' % (core or 'desconocida'))
    total_bloques = problemas_total = 0
    for ruta, donde in objetivos:
        if not os.path.exists(ruta):
            continue
        bloques, problemas = revisar(ruta)
        rel = ruta.replace(HOME, '~/.claude')
        if not bloques and not problemas:
            print('  [SIN FIRMA] %-34s no declara ningun bloque de NEXUS' % rel)
            continue
        for bid, v, g in bloques:
            total_bloques += 1
            stale = ' [VERSION STALE, CORE=%s]' % core if (v and core and v != core) else ''
            if stale:
                problemas_total += 1
            print('  [BLOQUE]    %-34s id=%-22s v=%-8s gestiona=%s%s'
                  % (rel, bid, v or '-', g or '-', stale))
        for p in problemas:
            problemas_total += 1
            print('  [ROTO]      %-34s %s' % (rel, p))

    for f in SIN_FIRMA_POSIBLE:
        ruta = os.path.join(HOME, f)
        if not os.path.exists(ruta):
            continue
        n = entradas_nexus_en_settings(ruta)
        print('  [EXCEPCION] ~/.claude/%-24s JSON no admite comentarios: %s entradas de NEXUS '
              'identificadas por la ruta del script' % (f, n if n is not None else '?'))

    print()
    print('  bloques firmados: %d | problemas: %d' % (total_bloques, problemas_total))
    print('  [NO VERIFICA] que el contenido dentro de la firma sea el que el instalador '
          'escribiria - para eso, el instalador en --dry-run')
    print('resultado: %s' % ('ROJO' if problemas_total else 'VERDE'))
    return 1 if problemas_total else 0


if __name__ == '__main__':
    sys.exit(main())
