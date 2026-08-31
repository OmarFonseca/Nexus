# -*- coding: utf-8 -*-
"""NEXUS - instalador del bloque de doctrina en el CLAUDE.md global.

El CLAUDE.md de una persona es SUYO: lleva sus reglas de estilo, de commits, de trabajo.
NEXUS necesita que ahi vivan unas pocas reglas propias (donde van los temporales, que se
versiona, como se ejecuta un plan), y por eso NO se copia el archivo: se inyecta un bloque
firmado (B42) y se deja intacto todo lo demas.

Uso:
    python claude_md.py                          # instala/actualiza el bloque
    python claude_md.py --dry-run                # muestra que haria, no escribe
    python claude_md.py --uninstall              # quita SOLO el bloque de NEXUS
    python claude_md.py --claude-md <path>       # otro destino (default: ~/.claude/CLAUDE.md)

Garantias:
  - idempotente: re-correr no duplica (reemplaza el bloque propio por su marcador).
  - aditivo: nunca toca una linea fuera de <!-- NEXUS:BEGIN id=doctrina --> .. <!-- NEXUS:END -->.
  - backup: copia a CLAUDE.md.bak-<timestamp>-doctrina antes de escribir.
  - si el archivo no existe, lo crea con el bloque y nada mas.

Lo que NO hace: no toca las reglas personales, no reordena el archivo, no decide que es de
NEXUS mas alla de su propio bloque.
"""
import os, re, sys, shutil, datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)                       # ~/.claude/nexus
PLANTILLA = os.path.join(RAIZ, 'plantillas', 'claude-md-doctrina.md')
CORE = os.path.join(RAIZ, 'CORE.md')
ID = 'doctrina'
BLOQUE_RE = re.compile(r'(?ms)^<!-- NEXUS:BEGIN id=' + ID + r'\b.*?<!-- NEXUS:END id=' + ID + r' -->\n?')


def version():
    try:
        return re.search(r'^version:\s*(\S+)', open(CORE, encoding='utf-8').read(4000), re.M).group(1)
    except Exception:
        return 'desconocida'


def bloque():
    cuerpo = open(PLANTILLA, encoding='utf-8').read().strip()
    return (
        '<!-- NEXUS:BEGIN id=%s v=%s gestiona=nexus/install/claude_md.py -->\n'
        '<!-- Bloque gestionado por NEXUS. Se reescribe al instalar o actualizar.\n'
        '     Lo que edites aqui a mano se pierde en la proxima instalacion. -->\n\n'
        '%s\n\n'
        '<!-- NEXUS:END id=%s -->\n' % (ID, version(), cuerpo, ID)
    )


def main():
    argv = sys.argv[1:]
    dry = '--dry-run' in argv
    quitar = '--uninstall' in argv
    destino = os.path.expanduser('~/.claude/CLAUDE.md')
    if '--claude-md' in argv:
        destino = os.path.abspath(os.path.expanduser(argv[argv.index('--claude-md') + 1]))

    print('[nexus-doctrina] %s bloque id=%s' % ('desinstalando' if quitar else 'instalando', ID))
    print('  destino  : %s' % destino)
    print('  plantilla: %s' % PLANTILLA)

    if not os.path.exists(PLANTILLA):
        print('  ! falta la plantilla; abortando para no escribir un bloque vacio')
        return 1

    existia = os.path.exists(destino)
    original = open(destino, encoding='utf-8').read() if existia else ''
    presente = bool(BLOQUE_RE.search(original))

    if quitar:
        if not presente:
            print('  no habia bloque de NEXUS; nada que quitar')
            return 0
        nuevo = re.sub(r'\n{3,}', '\n\n', BLOQUE_RE.sub('', original)).rstrip()
        # el separador que precedia al bloque queda huerfano al retirarlo
        nuevo = re.sub(r'\n+-{3,}\s*$', '', nuevo) + '\n'
        accion = 'bloque retirado'
    else:
        cuerpo = bloque()
        if presente:
            nuevo, accion = BLOQUE_RE.sub(lambda _: cuerpo, original), 'bloque actualizado'
        elif existia:
            nuevo = original.rstrip() + '\n\n---\n\n' + cuerpo
            accion = 'bloque agregado al final (las reglas existentes no se tocaron)'
        else:
            nuevo, accion = cuerpo, 'CLAUDE.md creado con el bloque'

    if nuevo == original:
        print('  sin cambios (ya estaba al dia)')
        return 0

    if dry:
        print('  [dry-run] %s | %d lineas -> %d' % (accion, len(original.splitlines()), len(nuevo.splitlines())))
        return 0

    if existia:
        marca = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
        bak = '%s.bak-%s-doctrina' % (destino, marca)
        shutil.copy2(destino, bak)
        print('  backup   : %s' % os.path.basename(bak))
    else:
        os.makedirs(os.path.dirname(destino), exist_ok=True)

    with open(destino, 'w', encoding='utf-8', newline='\n') as f:
        f.write(nuevo)
    print('  OK - %s' % accion)
    return 0


if __name__ == '__main__':
    sys.exit(main())
