# -*- coding: utf-8 -*-
"""Cruza el manifiesto de acoplamiento contra sus verificadores.

El manifiesto dice QUE sincronizar. Este check dice QUIEN LO COMPRUEBA, y sobre todo
delata la fila que **nadie** comprueba. Nace de un incumplimiento medido: la ola que
agrego los perfiles `sql` y `dbt` actualizo el indice y olvido la tabla del contrato y la
lista de CORE, en la misma sesion en que se escribia la fila B39 de ese mismo manifiesto.
Un manifiesto se consulta al empezar y se olvida al terminar; por eso hace falta algo que
pregunte al final.

Regla dura: **una fila nueva sin verificador declarado hace fallar el check.** No para
exigir que todo sea mecanico -- muchas filas no lo son -- sino para obligar a DECIDIR, y a
escribir `manual` con su motivo en vez de dejarlo en el aire.

Honestidad de garantia (CORE §2.6): esto verifica que cada fila DECLARE quien la comprueba.
NO verifica que ese comprobador efectivamente atrape el caso: para eso hay que romperlo a
proposito y ver si falla (falsacion), que es responsabilidad de cada check.
"""
import os, re, sys

RAIZ = os.path.expanduser('~/.claude')
MANIFIESTO = os.path.join(RAIZ, 'nexus', 'framework_coupling.md')
REGISTRO = os.path.join(RAIZ, 'nexus', 'acoplamiento_verificadores.yaml')


def filas_del_manifiesto():
    t = open(MANIFIESTO, encoding='utf-8').read()
    out = []
    for m in re.finditer(r'(?m)^\| (B\d+) \| (.*?) \|', t):
        out.append((m.group(1), m.group(2).strip()))
    return out


def registro():
    if not os.path.exists(REGISTRO):
        return None
    d = {}
    for linea in open(REGISTRO, encoding='utf-8'):
        m = re.match(r'\s+(B\d+):\s*\{verifica:\s*"?([^",}]+)"?', linea)
        if m:
            # cortar un comentario inline: sin esto "manual  # motivo" no coincide con
            # "manual" y el check lo trata como una ruta de archivo (defecto medido)
            d[m.group(1)] = m.group(2).split('#')[0].strip()
    return d


def main():
    filas = filas_del_manifiesto()
    reg = registro()
    print('nexus check-acoplamiento - %d filas en el manifiesto' % len(filas))
    if reg is None:
        print('  [ROTO] falta %s' % REGISTRO)
        print('resultado: ROJO')
        return 1

    sin_declarar = [b for b, _ in filas if b not in reg]
    huerfanas = [b for b in reg if b not in dict(filas)]
    mecanicas = [b for b, _ in filas if reg.get(b) not in (None, 'ninguno', 'manual')]
    manuales = [b for b, _ in filas if reg.get(b) == 'manual']
    deuda = [b for b, _ in filas if reg.get(b) == 'ninguno']

    print('  con check mecanico : %d' % len(mecanicas))
    print('  manuales declaradas: %d' % len(manuales))
    print('  [DEUDA] sin verificador: %d -> %s' % (len(deuda), ' '.join(deuda) if deuda else '-'))

    problemas = 0
    for b in sin_declarar:
        problemas += 1
        print('  [FALTA] %s esta en el manifiesto y NO declara verificador. Agregalo a '
              '%s con un comando, o con `manual` y el motivo' % (b, os.path.basename(REGISTRO)))
    for b in huerfanas:
        problemas += 1
        print('  [HUERFANA] %s esta en el registro y ya no existe en el manifiesto' % b)

    # los comandos declarados tienen que existir en disco
    for b in mecanicas:
        cmd = reg[b].split()[0]
        if not os.path.exists(os.path.join(RAIZ, cmd)):
            problemas += 1
            print('  [ROTO] %s declara "%s" y ese archivo no existe' % (b, cmd))

    print()
    print('  [NO VERIFICA] que el comprobador declarado ATRAPE el caso - eso exige romperlo '
          'a proposito (falsacion), y es responsabilidad de cada check')
    print('resultado: %s' % ('ROJO' if problemas else 'VERDE (con deuda declarada)' if deuda else 'VERDE'))
    return 1 if problemas else 0


if __name__ == '__main__':
    sys.exit(main())
