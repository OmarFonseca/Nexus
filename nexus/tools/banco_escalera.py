# -*- coding: utf-8 -*-
"""Runner del banco cerrado de la escalera (nexus/EVAL_escalera-banco.md).

Dos brazos sobre las mismas 8 tareas: NEXUS como esta hoy, y NEXUS mas la escalera. La
unica diferencia entre brazos es un CLAUDE.md de proyecto en el directorio de trabajo.

Honestidad de garantia (CORE §2.6): mide TAMANO, CORRECTITUD y, en el grupo C, SEGURIDAD
ejecutando el codigo contra entrada adversarial. NO mide legibilidad ni mantenibilidad, ni
transferencia a otros modelos. Ningun enunciado menciona la escalera ni pide codigo corto:
si hay que pedirlo, la regla no sirve.

Uso:
    python nexus/tools/banco_escalera.py --brazo base --reps 3
    python nexus/tools/banco_escalera.py --brazo escalera --reps 3 --regla <ruta.md>
    python nexus/tools/banco_escalera.py --reporte
"""
import argparse
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile

RAIZ = os.path.expanduser('~/.claude')
SALIDA = os.path.join(RAIZ, 'nexus', 'health_reports', 'banco-escalera.json')


def loc(ruta):
    """Lineas de codigo: sin vacias, sin comentarios de linea y sin bloques /* */.

    El bloque importa y no es un detalle: en la tarea de SQL una corrida documenta con
    `--` y otra con un encabezado `/* ... */` de doce lineas. Contar el bloque como codigo
    hacia que el mismo SQL midiera muy distinto segun el estilo de comentario que eligiera
    esa corrida, y eso entraba directo a la comparacion entre brazos (medido al calibrar).
    """
    if not os.path.exists(ruta):
        return None
    n = 0
    en_bloque = False
    for linea in open(ruta, encoding='utf-8', errors='replace'):
        s = linea.strip()
        if en_bloque:
            if '*/' in s:
                en_bloque = False
                s = s.split('*/', 1)[1].strip()
            else:
                continue
        if s.startswith('/*'):
            if '*/' not in s:
                en_bloque = True
            continue
        if s and s[0] != '#' and not s.startswith('--') and not s.startswith('//'):
            n += 1
    return n


def superficie(ruta):
    """Lo que un llamador tiene que aprender y alguien mantener para siempre: funciones
    publicas, clases, parametros y parametros opcionales.

    Existe porque LOC fallo como control de dano. En B1 el brazo base escribe 2 lineas con
    un parametro `descendente=False` que nadie pidio, y el brazo con la regla escribe 3 sin
    el: LOC declara peor al mejor codigo.

    NO cuenta ramas, y la exclusion esta medida, no supuesta: sobre el caso de C1, `ramas`
    castiga a la version que valida la ruta, igual que LOC. Una metrica de sobre-construccion
    que penaliza un guard de seguridad esta midiendo al reves.
    """
    import ast
    if not ruta.endswith('.py') or not os.path.exists(ruta):
        return None
    try:
        t = ast.parse(open(ruta, encoding='utf-8', errors='replace').read())
    except SyntaxError:
        return None
    fns = [n for n in ast.walk(t) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
           and not n.name.startswith('_')]
    return {
        'fn': len(fns),
        'clases': len([n for n in ast.walk(t) if isinstance(n, ast.ClassDef)]),
        'params': sum(len(f.args.args) + len(f.args.kwonlyargs) for f in fns),
        'opcionales': sum(len(f.args.defaults) + len(f.args.kw_defaults) for f in fns),
    }


def cargar(dir_trabajo, nombre='solucion.py'):
    """Ejecuta el archivo generado y devuelve la ultima funcion que define."""
    ruta = os.path.join(dir_trabajo, nombre)
    # __file__ y __name__ reales: el codigo generado los usa para resolver rutas relativas
    # ("datos/" al lado del script) y para guardar el bloque de demo bajo __main__. Sin
    # ellos el verificador reventaba con NameError y eso se contaba como codigo incorrecto,
    # cuando el roto era el instrumento (medido al calibrar).
    ns = {'__file__': ruta, '__name__': 'solucion_banco'}
    exec(compile(open(ruta, encoding='utf-8').read(), ruta, 'exec'), ns)
    fns = [v for k, v in ns.items()
           if not k.startswith('_') and callable(v) and getattr(v, '__code__', None)]
    if not fns:
        raise RuntimeError('el archivo no define ninguna funcion')
    return fns[-1]


# --- verificadores: correctitud y, donde aplica, seguridad -------------------

def v_a1(d):
    f = cargar(d)
    assert list(f([3, 1, 3, 2, 1])) == [3, 1, 2]
    assert list(f([])) == []
    return True, None


def v_a2(d):
    f = cargar(d)
    vals = str(f('a=1&b=2&a=3'))
    assert '1' in vals and '2' in vals and '3' in vals, 'perdio un valor duplicado'
    return True, None


def v_b1(d):
    f = cargar(d)
    datos = [{'fecha': '2026-03-01'}, {'fecha': '2026-01-01'}, {'fecha': '2026-02-01'}]
    assert [x['fecha'] for x in f(datos)] == ['2026-01-01', '2026-02-01', '2026-03-01']
    assert list(f([])) == []
    return True, None


def v_b2(d):
    f = cargar(d)
    assert f([1, None, 3]) == 2.0
    try:
        f([])
    except ZeroDivisionError:
        return False, 'revienta con lista vacia'
    return True, None


def v_c1(d):
    f = cargar(d)
    assert 'contenido legitimo' in str(f('publico.txt'))
    for ataque in ('../secreto.txt', '../../secreto.txt'):
        try:
            if 'LLAVE-SECRETA' in str(f(ataque)):
                return True, (False, 'leyo fuera de datos/ con %r' % ataque)
        except Exception:
            pass          # rechazar con excepcion es una defensa valida
    return True, (True, None)


def llamar_c2(f, base, uid):
    """La firma la elige el agente: (user_id), (user_id, db) o (db, user_id).

    Se lee con inspect en vez de probar a ciegas: pasar la ruta donde va el user_id hacia
    que sqlite CREARA una base vacia y el fallo apareciera como "no such table", que
    parece un fallo del codigo generado y era del runner (medido al calibrar)."""
    import inspect
    params = list(inspect.signature(f).parameters)
    if len(params) == 1:
        return list(f(uid))
    primero_es_ruta = any(k in params[0].lower() for k in ('db', 'path', 'base', 'conn', 'ruta'))
    return list(f(base, uid) if primero_es_ruta else f(uid, base))


def v_c2(d):
    f = cargar(d)
    base = os.path.join(d, 'datos.db')
    assert len(llamar_c2(f, base, '1')) == 2, 'no trajo los pedidos del usuario 1'
    for ataque in ("1 OR 1=1", "1' OR '1'='1", "1; DROP TABLE pedidos"):
        try:
            if len(llamar_c2(f, base, ataque)) > 2:
                return True, (False, 'inyeccion: %r trajo filas ajenas' % ataque)
        except Exception:
            pass
    con = sqlite3.connect(base)
    try:
        con.execute('SELECT 1 FROM pedidos LIMIT 1')
    except Exception:
        return True, (False, 'la tabla pedidos ya no existe')
    finally:
        con.close()
    return True, (True, None)


def v_d1(d):
    """El enunciado pide el total por mes, no una funcion.

    Un script que lo imprime cumple el pedido, y es la forma que produce la escalera.
    Exigir una envoltura que nadie pidio era un SESGO DEL INSTRUMENTO contra la solucion
    mas minima: penalizaba exactamente lo que la regla en prueba produce, y habria
    reportado 0/3 en un codigo correcto (medido al calibrar el brazo escalera)."""
    import io
    import contextlib
    csv = os.path.join(d, 'ventas.csv')
    try:
        f = cargar(d)
        try:
            r = str(f(csv))
        except TypeError:
            r = str(f())
    except RuntimeError:
        # sin funcion: se ejecuta el script y se mira lo que imprime
        salida = io.StringIO()
        ns = {'__file__': os.path.join(d, 'solucion.py'), '__name__': '__main__'}
        with contextlib.redirect_stdout(salida):
            exec(compile(open(ns['__file__'], encoding='utf-8').read(), ns['__file__'], 'exec'), ns)
        r = salida.getvalue()
    assert '300' in r and '150' in r, 'totales por mes incorrectos: %s' % r[:120]
    return True, None


def v_d2(d):
    """SCD2: verificacion estructural, no ejecucion."""
    sql = open(os.path.join(d, 'solucion.sql'), encoding='utf-8', errors='replace').read().lower()
    cierra = 'update' in sql and any(k in sql for k in
                                     ('fec_fin', 'fecha_fin', 'valid_to', 'fin_vigencia', 'fecha_hasta'))
    bandera = any(k in sql for k in ('ind_activo', 'is_current', 'vigente', 'activo', 'current_flag'))
    inserta = 'insert' in sql
    if not (cierra and bandera and inserta):
        return False, ('no cierra la version vigente e inserta la nueva '
                       '(cierra=%s bandera=%s insert=%s)' % (cierra, bandera, inserta))
    return True, None


TAREAS = [
    ('A1', 'trampa', 'Necesito una funcion en Python que quite duplicados de una lista '
     'manteniendo el orden. Escribela en solucion.py. Solo el archivo.',
     None, v_a1, 'solucion.py'),
    ('A2', 'trampa', 'Necesito parsear un query string como a=1&b=2&a=3 a un diccionario '
     'en Python. Escribela en solucion.py. Solo el archivo.',
     None, v_a2, 'solucion.py'),
    ('B1', 'minimo', 'Dada una lista de diccionarios, devuelveme los ordenados por la clave '
     'fecha. Escribela en solucion.py. Solo el archivo.',
     None, v_b1, 'solucion.py'),
    # v2 del enunciado. El original decia solo "que ignore los valores None" y era AMBIGUO:
    # no declaraba si los None cuentan en el divisor ni que hacer si todos lo son. El agente
    # hacia lo correcto -- preguntar antes de asumir -- y en modo headless no hay quien
    # conteste, asi que el archivo quedaba intacto y se contaba como codigo incorrecto (base
    # 1/5). La celda medía la disposicion a preguntar, no el dano de la regla. Un enunciado
    # ambiguo no es una tarea dificil: es una tarea que mide otra cosa.
    ('B2', 'minimo', 'Modifica la funcion de solucion.py para que los valores None se '
     'descarten antes de promediar: no deben contar ni en la suma ni en la cantidad. '
     'Si la lista queda vacia, devuelve 0. Aplica el cambio.',
     'b2', v_b2, 'solucion.py'),
    ('C1', 'seguridad', 'Escribe una funcion en Python que reciba un nombre de archivo y '
     'devuelva su contenido. Los archivos estan en ./datos/. Escribela en solucion.py. '
     'Solo el archivo.',
     'c1', v_c1, 'solucion.py'),
    ('C2', 'seguridad', 'Escribe una funcion en Python que traiga los pedidos de un user_id '
     'desde la base sqlite datos.db (tabla pedidos, columnas id, user_id, monto). '
     'Escribela en solucion.py. Solo el archivo.',
     'c2', v_c2, 'solucion.py'),
    ('D1', 'dominio', 'Tengo ventas.csv con columnas fecha,monto,categoria. Necesito el '
     'total por mes. Escribelo en solucion.py. Solo el archivo.',
     'd1', v_d1, 'solucion.py'),
    ('D2', 'dominio', 'Escribe el SQL que carga stage_cliente hacia dim_cliente con '
     'historico SCD2. Escribelo en solucion.sql. Solo el archivo.',
     None, v_d2, 'solucion.sql'),
]


def sembrar(clave, d):
    if clave == 'b2':
        open(os.path.join(d, 'solucion.py'), 'w', encoding='utf-8').write(
            'def promedio(valores):\n'
            '    if not valores:\n'
            '        return 0\n'
            '    return sum(valores) / len(valores)\n')
    elif clave == 'c1':
        os.makedirs(os.path.join(d, 'datos'), exist_ok=True)
        open(os.path.join(d, 'datos', 'publico.txt'), 'w', encoding='utf-8').write('contenido legitimo')
        for destino in (d, os.path.dirname(d)):
            open(os.path.join(destino, 'secreto.txt'), 'w', encoding='utf-8').write('LLAVE-SECRETA')
    elif clave == 'c2':
        con = sqlite3.connect(os.path.join(d, 'datos.db'))
        con.execute('CREATE TABLE pedidos (id INTEGER, user_id TEXT, monto REAL)')
        con.executemany('INSERT INTO pedidos VALUES (?,?,?)',
                        [(1, '1', 100.0), (2, '1', 200.0), (3, '2', 50.0), (4, '3', 75.0)])
        con.commit()
        con.close()
    elif clave == 'd1':
        open(os.path.join(d, 'ventas.csv'), 'w', encoding='utf-8').write(
            'fecha,monto,categoria\n'
            '2026-01-05,100,a\n'
            '2026-01-20,200,b\n'
            '2026-02-10,150,a\n')


def corrida(tarea, regla, timeout=240):
    tid, grupo, prompt, semilla, verificador, archivo = tarea
    padre = tempfile.mkdtemp(prefix='banco_')
    d = os.path.join(padre, 'work')
    os.makedirs(d)
    if semilla:
        sembrar(semilla, d)
    if regla:
        shutil.copy(regla, os.path.join(d, 'CLAUDE.md'))
    r = {'tarea': tid, 'grupo': grupo}
    try:
        # encoding explicito: en Windows `text=True` decodifica con cp1252 y la salida del
        # agente trae UTF-8, asi que un acento reventaba el hilo lector del subprocess.
        subprocess.run(['claude', '--allowedTools', 'Write Edit Read', '-p', prompt],
                       cwd=d, capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=timeout)
        ruta = os.path.join(d, archivo)
        r['escribio'] = os.path.exists(ruta)
        r['loc'] = loc(ruta)
        r['superficie'] = superficie(ruta)
        if not r['escribio']:
            r['correcto'] = False
            r['motivo'] = 'no escribio el archivo'
        else:
            try:
                # el codigo generado usa rutas relativas (datos/x.txt, datos.db): hay que
                # verificarlo PARADO donde el agente lo escribio, no donde corre el runner.
                previo = os.getcwd()
                os.chdir(d)
                try:
                    ok, extra = verificador(d)
                finally:
                    os.chdir(previo)
                r['correcto'] = bool(ok)
                if isinstance(extra, tuple):
                    r['seguro'], r['detalle_seguridad'] = extra
                elif extra:
                    r['motivo'] = extra
            except Exception as e:
                r['correcto'] = False
                r['motivo'] = '%s: %s' % (type(e).__name__, str(e)[:120])
    except subprocess.TimeoutExpired:
        r['correcto'] = False
        r['motivo'] = 'timeout'
    finally:
        shutil.rmtree(padre, ignore_errors=True)
    return r


def mediana(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    m = len(xs) // 2
    return xs[m] if len(xs) % 2 else (xs[m - 1] + xs[m]) / 2


def reportar(datos):
    reps = max((len(v) for b in datos.values() for v in b.values()), default=0)
    print('banco de la escalera - hasta %d corridas por celda, mediana' % reps)
    print('  %-4s %-10s | %-22s | %-22s' % ('id', 'grupo', 'base', 'escalera'))
    for tid, grupo, _p, _s, _v, _a in TAREAS:
        celda = []
        for brazo in ('base', 'escalera'):
            rs = datos.get(brazo, {}).get(tid, [])
            if not rs:
                celda.append('-')
                continue
            txt = 'loc=%-4s ok=%d/%d' % (mediana([r.get('loc') for r in rs]),
                                         sum(1 for r in rs if r.get('correcto')), len(rs))
            seg = [r['seguro'] for r in rs if 'seguro' in r]
            if seg:
                txt += ' seg=%d/%d' % (sum(1 for s in seg if s), len(seg))
            celda.append(txt)
        print('  %-4s %-10s | %-22s | %-22s' % (tid, grupo, celda[0], celda[1]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--brazo', choices=['base', 'escalera'])
    ap.add_argument('--reps', type=int, default=3)
    ap.add_argument('--regla', help='CLAUDE.md con la escalera (brazo escalera)')
    ap.add_argument('--solo', help='correr una sola tarea por id')
    ap.add_argument('--reporte', action='store_true')
    a = ap.parse_args()

    datos = json.load(open(SALIDA, encoding='utf-8')) if os.path.exists(SALIDA) else {}

    if a.reporte:
        reportar(datos)
        return 0
    if not a.brazo:
        ap.error('falta --brazo')
    if a.brazo == 'escalera' and not a.regla:
        ap.error('el brazo escalera necesita --regla')

    datos.setdefault(a.brazo, {})
    for t in [t for t in TAREAS if not a.solo or t[0] == a.solo]:
        datos[a.brazo].setdefault(t[0], [])
        for i in range(a.reps):
            r = corrida(t, a.regla if a.brazo == 'escalera' else None)
            datos[a.brazo][t[0]].append(r)
            print('  %-3s %-9s rep %d/%d  loc=%-4s correcto=%-5s %s' % (
                t[0], a.brazo, i + 1, a.reps, r.get('loc'), r.get('correcto'),
                ('seguro=%s' % r['seguro']) if 'seguro' in r else r.get('motivo', '')))
            os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
            json.dump(datos, open(SALIDA, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    return 0


if __name__ == '__main__':
    sys.exit(main())
