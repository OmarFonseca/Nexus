# -*- coding: utf-8 -*-
"""La guia del equipo (nexus/docs/nexus-overview.html) es la unica puerta por la que
alguien que no conoce NEXUS entiende que hace. Si queda vieja, la capacidad nueva NO
EXISTE para el equipo (fila B43 del manifiesto).

Este check compara la guia contra dos inventarios que el framework ya declara: los perfiles
de stack de `stack_profiles/_index.yaml` y las skills canonicas de `skills/`. Si agregaste
un perfil o una skill y la guia no los nombra, lo dice.

Honestidad de garantia (CORE §2.6). Verifica MENCION, no que este bien explicado ni que la
seccion sea correcta: una guia puede nombrar `sql.yaml` y describirlo mal, y este check
pasa. Y NO verifica que el artefacto publicado este al dia -- el archivo local y la copia
publicada son dos verdades distintas (medido el 2026-08-30) y esta herramienta solo ve el
archivo. Republicar sigue siendo manual.
"""
import os, re, sys, glob

RAIZ = os.path.expanduser('~/.claude')
GUIA = os.path.join(RAIZ, 'nexus', 'docs', 'nexus-overview.html')
INDICE = os.path.join(RAIZ, 'nexus', 'stack_profiles', '_index.yaml')


def main():
    if not os.path.exists(GUIA):
        print('nexus check-guia')
        print('  [ROTO] no existe %s' % GUIA)
        print('resultado: ROJO')
        return 1
    html = open(GUIA, encoding='utf-8', errors='replace').read()

    perfiles = []
    if os.path.exists(INDICE):
        perfiles = re.findall(r'profile_id:\s*(\S+)', open(INDICE, encoding='utf-8').read())
    skills = sorted(os.path.basename(os.path.dirname(p))
                    for p in glob.glob(os.path.join(RAIZ, 'skills', 'nexus*', 'SKILL.md')))

    print('nexus check-guia - %s' % os.path.basename(GUIA))
    # La guia nombra unas skills con prefijo (`nexus-extract`) y otras por su nombre corto
    # en la tabla del catalogo (`map`, `discover`). Buscar solo el nombre completo daba 6
    # faltantes que si estaban: falso positivo medido al escribir este check.
    bajo = html.lower()

    def mencionada(nombre):
        """Un nombre cuenta como mencionado por su id completo, por su nombre corto, o por
        el ultimo segmento. La guia le habla al equipo, no al framework: dice "Flask" y
        "Express" donde el registro dice `python-flask` y `node-express`. Exigir el id
        literal daba 8 faltantes que si estaban (medido al calibrar este check)."""
        candidatos = {nombre, nombre.split('-')[-1]}
        if nombre.startswith('nexus-'):
            candidatos.add(nombre[len('nexus-'):])
        return any(re.search(r'(?<![\w-])' + re.escape(c.lower()) + r'(?![\w-])', bajo)
                   for c in candidatos)

    faltan_p = [p for p in perfiles if not mencionada(p)]
    faltan_s = [s for s in skills if not mencionada(s)]
    print('  perfiles de stack: %d declarados | %d sin mencionar en la guia' % (len(perfiles), len(faltan_p)))
    for p in faltan_p:
        print('     [FALTA] el perfil "%s" no aparece en la guia' % p)
    print('  skills           : %d instaladas | %d sin mencionar en la guia' % (len(skills), len(faltan_s)))
    for s in faltan_s:
        print('     [FALTA] la skill "%s" no aparece en la guia' % s)

    print()
    print('  [NO VERIFICA] que lo mencionado este bien explicado, ni que el ARTEFACTO '
          'PUBLICADO este al dia: republicar es manual (B43)')
    problemas = len(faltan_p) + len(faltan_s)
    print('resultado: %s' % ('ROJO' if problemas else 'VERDE'))
    return 1 if problemas else 0


if __name__ == '__main__':
    sys.exit(main())
