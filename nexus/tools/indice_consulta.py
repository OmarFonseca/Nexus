#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""indice_consulta.py — la única vía por la que una skill consulta el índice de máquina.

POR QUE (2026-09-02): CORE §12 prohíbe que una skill lea el `.nexus/` de otro repo, y esa
prohibición se mantiene. Pero sin ninguna vía, `nexus-design` no podía responder la pregunta
que el architect hizo explícita: "¿algún proyecto ya tiene una función que se pueda reciclar?".
CORE §12.5 sanciona el índice de máquina como esa vía, y este archivo la implementa. Concentrar
aquí las consultas es lo que hace auditable el permiso: se ve en un solo lugar qué se puede
preguntar y qué devuelve.

QUE HACE
  Diez consultas de SOLO LECTURA sobre `~/.claude/nexus/.indice/indice.sqlite`
  (`nexus/indice.contract.md`). Salida JSON siempre, para que una skill la lea sin parsear prosa.

QUE NO HACE (honestidad de garantía, CORE §2.6)
  - NO escribe: abre la base en modo lectura. Si el índice no existe, lo dice y no lo crea;
    construirlo es trabajo de NEXUS Desktop.
  - NO verifica que el índice esté al día. Devuelve el ancla (`repo_hash_indexado`) y cuántos
    commits va adelante el repositorio, y quien lee decide. Un resultado con
    `commits_adelante > 0` puede citar una línea que ya se movió.
  - NO es evidencia. Lo que devuelve es una PISTA: antes de reusar algo de otro proyecto hay que
    abrirlo y verificarlo en su código (CORE §12.5). Este tool no puede hacer esa verificación
    porque no lee repos ajenos, solo el derivado.
  - NO lee `.nexus/` de ningún proyecto. Solo la base derivada.

USO
  python nexus/tools/indice_consulta.py --proyectos
  python nexus/tools/indice_consulta.py --buscar "normaliza texto" [--clase regla] [--excepto dwh]
  python nexus/tools/indice_consulta.py --tabla <project_id> <data_unit_id>
  python nexus/tools/indice_consulta.py --vigencia <project_id>
  python nexus/tools/indice_consulta.py --huecos <project_id>
  python nexus/tools/indice_consulta.py --impacto <project_id> <unit_id>
  python nexus/tools/indice_consulta.py --bugs <project_id> [--familia <texto>] [--abiertos]
  python nexus/tools/indice_consulta.py --decisiones <project_id>
  python nexus/tools/indice_consulta.py --designs <project_id> [--abiertos]
  python nexus/tools/indice_consulta.py --hallazgos <project_id> [--severidad critical,important] [--fuente audit]
  python nexus/tools/indice_consulta.py --simbolo <project_id> <nombre>
  python nexus/tools/indice_consulta.py --usos <project_id> <nombre>
"""
import argparse
import json
import os
import sqlite3
import sys
import unicodedata

SCHEMA_ESPERADO = 12
RAIZ = os.environ.get("NEXUS_CLAUDE_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
INDICE = os.path.join(RAIZ, "nexus", ".indice", "indice.sqlite")
CAMINO = "abrir NEXUS Desktop, o correr `app.exe --indexar` desde la instalacion de la app"


def salida(obj, codigo=0):
    print(json.dumps(obj, ensure_ascii=False, indent=2))
    return codigo


def normaliza(texto):
    """Minusculas, sin acentos, y snake_case/camelCase partidos en palabras.

    Es la misma normalizacion que el indexador aplica a `busqueda.texto` (contrato §3.5). Si las
    dos divergen, la busqueda deja de encontrar lo que si esta indexado: por eso vive aca y en el
    indexador de la app, y la fila B54 del manifiesto obliga a cambiarlas juntas.
    """
    t = unicodedata.normalize("NFKD", texto or "")
    t = "".join(c for c in t if not unicodedata.combining(c))
    partido = []
    for palabra in t.replace("_", " ").replace("-", " ").replace(".", " ").split():
        actual = ""
        for c in palabra:
            if c.isupper() and actual and not actual[-1].isupper():
                partido.append(actual)
                actual = c
            else:
                actual += c
        if actual:
            partido.append(actual)
    return " ".join(p.lower() for p in partido if p)


def abrir():
    """Devuelve (conexion, error). La conexion es de solo lectura por URI."""
    if not os.path.isfile(INDICE):
        return None, {"ok": False, "error": "sin indice",
                      "detalle": "no existe %s" % INDICE, "camino": CAMINO}
    try:
        con = sqlite3.connect("file:%s?mode=ro" % INDICE.replace("?", "%3f"), uri=True)
        con.row_factory = sqlite3.Row
    except sqlite3.Error as e:
        return None, {"ok": False, "error": "no se pudo abrir el indice",
                      "detalle": str(e)[:200], "camino": CAMINO}
    try:
        fila = con.execute("SELECT valor FROM meta WHERE clave = 'schema_version'").fetchone()
        version = int(fila["valor"]) if fila else 0
    except sqlite3.Error as e:
        con.close()
        return None, {"ok": False, "error": "indice ilegible",
                      "detalle": str(e)[:200], "camino": CAMINO}
    if version != SCHEMA_ESPERADO:
        con.close()
        return None, {"ok": False, "error": "version de esquema distinta",
                      "detalle": "el indice declara %s y este tool espera %s" % (version, SCHEMA_ESPERADO),
                      "camino": "reindexar con la version actual de la app"}
    return con, None


def filas(con, sql, params=()):
    try:
        return [dict(r) for r in con.execute(sql, params).fetchall()], None
    except sqlite3.Error as e:
        return None, {"ok": False, "error": "consulta fallida", "detalle": str(e)[:200]}


def cmd_proyectos(con, _a):
    f, err = filas(con, """
        SELECT project_id, nombre, rama, modo, repo_hash_indexado, commits_adelante,
               indexado_en, etapa, etapas_total, porcentaje, perfiles, identidad, legible
        FROM proyectos ORDER BY nombre""")
    if err:
        return err, 1
    for p in f:
        p["perfiles"] = json.loads(p["perfiles"]) if p.get("perfiles") else []
    ilegibles = [p["project_id"] for p in f if not p.get("legible")]
    return {"ok": True, "n": len(f), "ilegibles": ilegibles, "proyectos": f}, 0


def cmd_buscar(con, a):
    consulta = normaliza(a.buscar)
    if not consulta:
        return {"ok": False, "error": "consulta vacia"}, 1
    # FTS5 con MATCH: cada palabra es un termino, citado para que un guion o dos puntos
    # residuales no se lean como sintaxis del motor. Los terminos de 4+ letras llevan PREFIJO
    # (`normaliza*`), y esa no es una comodidad: medido al escribir la prueba T2, la busqueda
    # exacta encontraba `fn_normaliza_texto` en un proyecto y NO `normalizar_texto` en el otro,
    # que es exactamente el caso que el reuso entre proyectos viene a resolver. Dos equipos
    # rara vez eligen la misma forma verbal. Bajo 4 letras no se prefija: `de*` trae todo.
    expr = " ".join(
        '"%s"%s' % (p.replace('"', '""'), "*" if len(p) >= 4 else "")
        for p in consulta.split())
    sql = ["SELECT b.project_id, b.clase, b.id, b.path, b.texto,",
           "       p.nombre AS proyecto, p.repo_hash_indexado, p.commits_adelante",
           "FROM busqueda b LEFT JOIN proyectos p ON p.project_id = b.project_id",
           "WHERE busqueda MATCH ?"]
    params = [expr]
    if a.clase:
        sql.append("AND b.clase = ?")
        params.append(a.clase)
    if a.excepto:
        sql.append("AND b.project_id != ?")
        params.append(a.excepto)
    # El recuento por proyecto sale de TODAS las coincidencias, no de la pagina que se
    # devuelve. Medido el 2026-09-05 (EVAL_cobertura-universal.md C3): "JWT" tenia 32 hits en
    # tres proyectos y los 10 primeros eran todos de uno solo; los otros dos quedaban
    # invisibles, que es justo lo contrario de la promesa de reuso entre proyectos.
    conteo = dict(con.execute(
        "\n".join(sql).replace(
            "SELECT b.project_id, b.clase, b.id, b.path, b.texto,\n"
            "       p.nombre AS proyecto, p.repo_hash_indexado, p.commits_adelante",
            "SELECT b.project_id, COUNT(*)") + " GROUP BY b.project_id",
        tuple(params)).fetchall())
    # Que CLASES coinciden por proyecto, y si el proyecto tiene datos modelados o no. Medido el
    # 2026-09-05 (EVAL_verificacion-correcciones.md, Q30): una sesion pregunto por la tabla
    # `articles`, --buscar devolvio 54 coincidencias (todas simbolos y caminos, ninguna `dato`
    # porque el proyecto no tenia unidades de datos), y la sesion repitio la misma consulta
    # cuatro veces antes de rendirse. La respuesta era correcta e inutil: no decia que lo que
    # buscaba no existia en el indice. Ahora lo dice.
    clases = {}
    for pid, clase, n in con.execute(
            "\n".join(sql).replace(
                "SELECT b.project_id, b.clase, b.id, b.path, b.texto,\n"
                "       p.nombre AS proyecto, p.repo_hash_indexado, p.commits_adelante",
                "SELECT b.project_id, b.clase, COUNT(*)") + " GROUP BY b.project_id, b.clase",
            tuple(params)).fetchall():
        clases.setdefault(pid, {})[clase] = n
    con_datos = {r[0] for r in con.execute(
        "SELECT DISTINCT project_id FROM datos WHERE project_id IN (%s)"
        % ",".join("?" * len(conteo)), tuple(conteo)).fetchall()} if conteo else set()
    sin_datos = sorted(p for p in conteo if p not in con_datos)

    if a.por_proyecto:
        sql.append("ORDER BY b.project_id, rank")
        f, err = filas(con, "\n".join(sql), tuple(params))
        if err:
            return err, 1
        recortado, vistos = [], {}
        for r in f:
            pid = r["project_id"]
            if vistos.get(pid, 0) < a.por_proyecto:
                vistos[pid] = vistos.get(pid, 0) + 1
                recortado.append(r)
        f = recortado
    else:
        sql.append("ORDER BY rank LIMIT ?")
        params.append(a.limite)
        f, err = filas(con, "\n".join(sql), tuple(params))
        if err:
            return err, 1

    ocultos = sorted(p for p in conteo if p not in {r["project_id"] for r in f})
    salida = {"ok": True, "consulta": a.buscar, "normalizada": consulta,
              "n": len(f), "n_total": sum(conteo.values()),
              "proyectos": dict(sorted(conteo.items(), key=lambda kv: -kv[1])),
              "clases": clases,
              "resultados": f,
              "aviso": "pistas con ancla, no evidencia: verificar en el codigo del proyecto "
                       "origen antes de reusar (CORE 12.5)"}
    if sin_datos:
        salida["sin_datos_modelados"] = sin_datos
        salida["aviso_datos"] = ("estos proyectos no tienen unidades de datos en el indice: para "
                                 "linaje de una tabla (quien la escribe, quien la lee) el indice no "
                                 "tiene la respuesta; ir al codigo, no repetir la busqueda")
    if ocultos:
        salida["proyectos_sin_mostrar"] = ocultos
        salida["como_verlos"] = "--por-proyecto 3"
    return salida, 0


def cmd_tabla(con, a):
    pid, uid = a.tabla
    f, err = filas(con, "SELECT * FROM datos WHERE project_id = ? AND data_unit_id = ?", (pid, uid))
    if err:
        return err, 1
    if not f:
        return {"ok": False, "error": "no esta en el indice",
                "detalle": "%s no tiene la unidad %s" % (pid, uid)}, 1
    unidad = f[0]
    arriba, _ = filas(con, """SELECT origen, tipo, file, line, rule_id FROM aristas_datos
                              WHERE project_id = ? AND destino = ? LIMIT 50""", (pid, uid))
    abajo, _ = filas(con, """SELECT destino, tipo, file, line, rule_id FROM aristas_datos
                             WHERE project_id = ? AND origen = ? LIMIT 50""", (pid, uid))
    flujos, _ = filas(con, """SELECT slug, target_kind, flow_kind, scd, clave_natural, grano, n_reglas
                              FROM flujos WHERE project_id = ? AND data_unit_ids LIKE ?""",
                      (pid, "%" + uid + "%"))
    reglas = []
    if flujos:
        marcas = ",".join("?" * len(flujos))
        reglas, _ = filas(con, """SELECT regla_id, fuente, descripcion, confidence,
                                         verification_status, file, line_start, line_end
                                  FROM reglas WHERE project_id = ? AND flujo IN (%s)""" % marcas,
                          tuple([pid] + [x["slug"] for x in flujos]))
    return {"ok": True, "unidad": unidad, "escrita_por": arriba or [], "leida_por": abajo or [],
            "flujos": flujos or [], "reglas": reglas or []}, 0


def cmd_vigencia(con, a):
    f, err = filas(con, """SELECT project_id, nombre, repo_hash_indexado, head_actual,
                                  commits_adelante, indexado_en, legible
                           FROM proyectos WHERE project_id = ?""", (a.vigencia,))
    if err:
        return err, 1
    if not f:
        return {"ok": False, "error": "proyecto no esta en el indice", "detalle": a.vigencia}, 1
    p = f[0]
    stale, _ = filas(con, """SELECT unit_id, path, kind FROM unidades
                             WHERE project_id = ? AND stale = 1 LIMIT 200""", (a.vigencia,))
    drift, _ = filas(con, """SELECT hallazgo_id, texto, file, line FROM hallazgos
                             WHERE project_id = ? AND fuente = 'drift' AND estado != 'cerrado'""",
                     (a.vigencia,))
    p["unidades_en_duda"] = len(stale or [])
    p["al_dia"] = (p.get("commits_adelante") or 0) == 0 and not stale
    return {"ok": True, "proyecto": p, "en_duda": stale or [], "drift_abierto": drift or []}, 0


def _utiles(aristas):
    """`externo` repetido no es informacion; el archivo que lo declara si.

    El mapa marca `externo` la punta que no supo resolver. Medido el 2026-09-04: 4.841 de 8.827
    aristas del almacen del equipo (54,8%), TODAS con su `file` conocido. Devolver trece filas
    que dicen "externo" gasta tokens y no dice nada; devolver el archivo deja a quien pregunta
    exactamente donde mirar.

    LO QUE NO HACE: no resuelve cual es la unidad del otro lado. Eso exige parsear el SQL de
    origen, que es trabajo del perfil de stack (`sql`, `dbt`) y ya corrio sin lograrlo. Duplicar
    esa logica aca seria tener dos verdades del mismo linaje. Queda declarado en MEJORAS.
    """
    vistas, out = set(), []
    for r in aristas or []:
        if r.get("id") == "externo":
            r = dict(r)
            r["id"] = "FILE:" + (r.get("file") or "?")
            r["sin_resolver"] = ("el mapa no supo que unidad hay del otro lado; el archivo si se "
                                 "conoce")
        clave = (r["id"], r.get("tipo"), r.get("file"), r.get("line"))
        if clave in vistas:
            continue
        vistas.add(clave)
        out.append(r)
    return out


def cmd_impacto(con, a):
    """Si cambio esta unidad, ¿qué se rompe (aguas abajo) y de qué depende (aguas arriba)?

    `aristas_datos.origen -> destino` es siempre "el efecto fluye de origen a destino", sin
    importar si son tablas o handlers: una tabla que un handler lee (tipo `reads`, origen=tabla,
    destino=handler) fluye hacia el handler igual que un handler que escribe una tabla (tipo
    `writes`, origen=handler, destino=tabla) fluye hacia la tabla. Por eso una sola consulta sirve
    para cualquier `unit_id`, y por eso NO se llama "escrita_por"/"leida_por" como en `--tabla`
    (esos nombres solo son correctos para una unidad de datos; en un handler quedarían al revés).
    """
    pid, uid = a.impacto
    depende_de, err = filas(con, """SELECT origen AS id, tipo, file, line, rule_id
                                    FROM aristas_datos WHERE project_id = ? AND destino = ?""",
                            (pid, uid))
    if err:
        return err, 1
    impacta_a, err = filas(con, """SELECT destino AS id, tipo, file, line, rule_id
                                   FROM aristas_datos WHERE project_id = ? AND origen = ?""",
                           (pid, uid))
    if err:
        return err, 1
    depende_de = _utiles(depende_de)
    impacta_a = _utiles(impacta_a)
    res = {"ok": True, "unidad": uid,
           "depende_de": depende_de or [], "n_depende_de": len(depende_de or []),
           "impacta_a": impacta_a or [], "n_impacta_a": len(impacta_a or [])}
    if not depende_de and not impacta_a:
        res["aviso"] = ("sin aristas registradas para esta unidad: puede no existir, o estar "
                         "modelada sin lineage (perfil sin state_rules/lineage_rules)")
    return res, 0


def cmd_bugs(con, a):
    """Lo que ya se resolvio, y sobre todo POR QUE FAMILIA de causa.

    Responde la pregunta del objetivo 3 del architect: "¿ya resolvimos algo parecido?". La
    respuesta util no es el titulo del bug sino su `familia`: dos defectos con sintomas
    distintos y la misma familia comparten causa, y el segundo se arregla mirando como se
    arreglo el primero. `--familia` agrupa; sin ella, lista con el avance de cada uno.

    Los bugs ya estaban indexados y ya eran buscables por texto (`--buscar` los devuelve con
    `clase: bug`). Lo que faltaba era la vista estructurada: por familia, por estado, con la
    cadena de avance. Sin eso hay que abrir los `docs/bugs/*.md` uno por uno.
    """
    pid = a.bugs
    where, params = ["project_id = ?"], [pid]
    if a.familia:
        where.append("LOWER(familia) LIKE ?")
        params.append("%" + a.familia.lower() + "%")
    if a.abiertos:
        where.append("estado NOT IN ('cerrado', 'descartado')")
    f, err = filas(con, """SELECT bug_id, titulo, estado, severidad, familia, componente,
                                  origen, ref_externa, ref_fix, fix_sha, descubierto, actualizado,
                                  resumen, avance
                           FROM bugs WHERE %s ORDER BY actualizado DESC, bug_id
                           LIMIT ?""" % " AND ".join(where), tuple(params + [a.limite]))
    if err:
        return err, 1
    familias = {}
    for b in f:
        familias.setdefault(b.get("familia") or "(sin familia)", []).append(b["bug_id"])
    res = {"ok": True, "proyecto": pid, "n": len(f),
           "familias": {k: v for k, v in sorted(familias.items(), key=lambda x: -len(x[1]))},
           "bugs": f}
    if not f:
        res["aviso"] = ("sin bugs registrados con ese filtro. `nexus-bugs` los escribe en "
                        "`docs/bugs/` del repo; si el proyecto nunca lo corrio, no hay nada que "
                        "acumular todavia")
    return res, 0


def cmd_designs(con, a):
    """Los diseños del proyecto: que funcion nueva se planeo, en que estado esta y donde vive.

    Sin esto, saber si algo ya se diseño exigia abrir `.nexus/designs/` uno por uno. Con
    `--abiertos` quedan los que todavia no llegaron a `aprobado` ni a `cerrado`.
    """
    pid = a.designs
    where, params = ["project_id = ?"], [pid]
    if a.abiertos:
        where.append("estado NOT IN ('aprobado', 'cerrado')")
    f, err = filas(con, """SELECT design_id, titulo, estado, severidad, alcance, actualizado,
                                  resumen, formato, ruta, avance
                           FROM designs WHERE %s ORDER BY actualizado DESC, design_id DESC
                           LIMIT ?""" % " AND ".join(where), tuple(params + [a.limite]))
    if err:
        return err, 1
    res = {"ok": True, "proyecto": pid, "n": len(f), "designs": f}
    if not f:
        res["aviso"] = "sin diseños con ese filtro; `nexus-design` los escribe en `.nexus/designs/`"
    return res, 0


def cmd_decisiones(con, a):
    """Que se decidio en este proyecto, cuando, quien y por que.

    Objetivo 3 del architect: "decisiones con su porque". Ya se escribian en
    `_state.yaml#decisions` en cada gate del pipeline, y no las leia nadie: para saber por que
    un mapa quedo con caminos en hipotesis habia que abrir un YAML de miles de lineas.
    """
    f, err = filas(con, """SELECT decision_id, fecha, quien, tipo, detalle FROM decisiones
                           WHERE project_id = ? ORDER BY fecha DESC, decision_id LIMIT ?""",
                   (a.decisiones, a.limite))
    if err:
        return err, 1
    res = {"ok": True, "proyecto": a.decisiones, "n": len(f), "decisiones": f}
    if not f:
        res["aviso"] = ("sin decisiones registradas: el pipeline no llego a ningun gate que las "
                        "escriba, o el proyecto se indexo con un esquema anterior a v4")
    return res, 0


ORDEN_SEVERIDAD = {"blocker": 0, "critical": 1, "critica": 1, "high": 2, "alta": 2, "important": 2,
                   "medium": 3, "media": 3, "low": 4, "baja": 4, "informational": 5, "info": 5}


def cmd_hallazgos(con, a):
    """Los hallazgos de auditoria (y de drift) de un proyecto, del mas grave al menos, con archivo:linea.

    Medido el 2026-09-06 (EVAL_pipeline-repo-nuevo.md VER-spring_petclinic-004): la tabla
    `hallazgos` estaba indexada desde la fase B y solo la leia `--vigencia` para el drift. Nadie
    podia preguntar "que riesgos tiene este sistema" al indice, asi que la Regla 0 tampoco lo
    ofrecia y el modelo abria `audit.yaml` a mano. Es la misma clase que los bugs en la fase B:
    indexado y buscable por accidente, no a proposito.
    """
    pid = a.hallazgos
    where, params = ["project_id = ?"], [pid]
    if a.fuente:
        where.append("fuente = ?")
        params.append(a.fuente)
    if a.severidad:
        sev = [s.strip().lower() for s in a.severidad.split(",") if s.strip()]
        where.append("LOWER(severidad) IN (%s)" % ",".join("?" * len(sev)))
        params += sev
    f, err = filas(con, """SELECT fuente, hallazgo_id, severidad, estado, texto, file, line
                           FROM hallazgos WHERE %s""" % " AND ".join(where), tuple(params))
    if err:
        return err, 1
    f.sort(key=lambda h: (ORDEN_SEVERIDAD.get((h.get("severidad") or "").lower(), 9), h.get("hallazgo_id") or ""))
    f = f[:a.limite]
    por_sev = {}
    for h in f:
        por_sev[h.get("severidad") or "(sin severidad)"] = por_sev.get(h.get("severidad") or "(sin severidad)", 0) + 1
    res = {"ok": True, "proyecto": pid, "n": len(f), "por_severidad": por_sev, "hallazgos": f}
    if not f:
        res["aviso"] = ("sin hallazgos con ese filtro. `nexus-audit` los escribe en `audit.yaml`; si el "
                        "pipeline no llego a AUDIT, no hay nada indexado todavia")
    return res, 0


def cmd_simbolo(con, a):
    """Donde esta definido algo, con archivo y linea.

    Es la respuesta al objetivo 1 del architect ("que funciones y clases contiene") para
    CUALQUIER lenguaje: los simbolos los parsea el indexador con tree-sitter, no un perfil de
    stack escrito a mano. Medido sobre eShopOnWeb: 727 simbolos donde el escaneo determinista
    veia 0, en 270 ms y sin un token.
    """
    pid, nombre = a.simbolo
    f, err = filas(con, """SELECT simbolo_id, kind, nombre, nombre_calificado, file,
                                  line_start, line_end, lenguaje
                           FROM simbolos
                           WHERE project_id = ? AND (nombre = ? OR nombre LIKE ?
                                                     OR nombre_calificado LIKE ?)
                           ORDER BY (nombre = ?) DESC, file LIMIT ?""",
                   (pid, nombre, "%" + nombre + "%", "%" + nombre + "%", nombre, a.limite))
    if err:
        return err, 1
    res = {"ok": True, "proyecto": pid, "consulta": nombre, "n": len(f), "simbolos": f}
    if not f:
        res["aviso"] = ("sin simbolos con ese nombre: puede no existir, o su lenguaje no tener "
                        "gramatica todavia (el indice declara el residuo por extension)")
    return res, 0


def cmd_usos(con, a):
    """Quien usa esto, que usa esto, y que tests lo cubren.

    Objetivo 2 del architect: "tocar aqui, que se rompe alla. Que tests cubren esto."
    `--impacto` responde lo mismo sobre los DATOS (tablas y su linaje); este responde sobre el
    CODIGO. Son dos tablas distintas porque vienen de fuentes distintas: el linaje sale de los
    artefactos del pipeline, las llamadas salen de parsear el codigo.

    La confianza va en cada arista y no se promedia: un `importa` es EXPLICITA porque la
    gramatica lo da sin ambiguedad; un `llama` es INFERIDA porque se resolvio por nombre y
    tree-sitter no sabe a que implementacion apunta.
    """
    pid, nombre = a.usos
    llamadores, err = filas(con, """SELECT origen, tipo, file, line, confianza FROM llamadas
                                    WHERE project_id = ? AND destino = ? AND tipo != 'prueba'
                                    LIMIT ?""", (pid, nombre, a.limite))
    if err:
        return err, 1
    pruebas, _ = filas(con, """SELECT origen, file, line FROM llamadas
                               WHERE project_id = ? AND destino = ? AND tipo = 'prueba'
                               LIMIT ?""", (pid, nombre, a.limite))
    llamados, _ = filas(con, """SELECT destino, tipo, file, line, confianza FROM llamadas
                                WHERE project_id = ? AND origen = ? LIMIT ?""",
                        (pid, nombre, a.limite))
    definido, _ = filas(con, """SELECT kind, nombre_calificado, file, line_start FROM simbolos
                                WHERE project_id = ? AND nombre = ? LIMIT 10""", (pid, nombre))
    res = {"ok": True, "proyecto": pid, "simbolo": nombre,
           "definido_en": definido or [],
           "lo_usan": llamadores or [], "n_lo_usan": len(llamadores or []),
           "tests_que_lo_cubren": pruebas or [], "n_tests": len(pruebas or []),
           "usa_a": llamados or [], "n_usa_a": len(llamados or [])}
    if not (llamadores or pruebas or llamados):
        res["aviso"] = ("sin aristas para ese nombre: puede no existir, o su lenguaje no tener "
                        "gramatica. Las llamadas se resuelven por NOMBRE: una llamada a traves "
                        "de una interfaz apunta al metodo, no al implementador")
    if not pruebas:
        res["aviso_tests"] = ("ningun archivo de prueba lo menciona. Se detectan por convencion "
                             "de ruta o de nombre, no ejecutando nada")
    return res, 0


# Lo que falta para TERMINAR un proyecto, a diferencia de la profundidad del conocimiento
# (indice.contract.md §2.3). Va despues de lo que bloquea y antes que el resto.
PARA_TERMINAR = ("pipeline_incompleto", "conocimiento_desfasado", "reconciliacion_pendiente",
                 "diseno_espera_decision", "preguntas_sin_responder", "pendientes_declarados")


def cmd_huecos(con, a):
    """Lo que falta en un proyecto, cada cosa con su comando, en el orden en que conviene hacerla:
    lo que impide ver resultados, lo que falta para terminar, y la profundidad por tamano."""
    marcas = ",".join("?" * len(PARA_TERMINAR))
    f, err = filas(con, """SELECT tipo, n, detalle, comando, bloquea FROM huecos WHERE project_id = ?
                           ORDER BY COALESCE(bloquea, 0) DESC,
                                    CASE WHEN tipo IN (%s) THEN 0 ELSE 1 END, n DESC""" % marcas,
                   (a.huecos,) + PARA_TERMINAR)
    if err:
        return err, 1
    bloquean = sum(1 for h in f if h.get("bloquea"))
    terminar = sum(1 for h in f if h.get("tipo") in PARA_TERMINAR)
    res = {"ok": True, "proyecto": a.huecos, "n": len(f), "bloquean": bloquean,
           "para_terminar": terminar, "huecos": f}
    if f:
        res["siguiente"] = f[0].get("comando")
    return res, 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="consulta de solo lectura del indice de maquina")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--proyectos", action="store_true", help="proyectos indexados y su vigencia")
    g.add_argument("--buscar", metavar="TEXTO", help="busca en unidades, flujos, reglas y tablas")
    g.add_argument("--tabla", nargs=2, metavar=("PROYECTO", "DATA_UNIT_ID"),
                   help="una unidad de datos con sus aristas, flujos y reglas")
    g.add_argument("--vigencia", metavar="PROYECTO", help="ancla, commits adelante y unidades en duda")
    g.add_argument("--huecos", metavar="PROYECTO", help="lo que NEXUS declara que no sabe")
    g.add_argument("--impacto", nargs=2, metavar=("PROYECTO", "UNIT_ID"),
                   help="si cambio esta unidad, que se rompe (aguas abajo) y de que depende (aguas arriba)")
    g.add_argument("--bugs", metavar="PROYECTO",
                   help="lo ya resuelto, agrupado por familia de causa: ¿ya resolvimos algo parecido?")
    g.add_argument("--decisiones", metavar="PROYECTO",
                   help="que se decidio en cada gate, cuando, quien y por que")
    g.add_argument("--designs", metavar="PROYECTO",
                   help="los diseños de nexus-design: que se planeo, en que estado esta y donde vive")
    g.add_argument("--hallazgos", metavar="PROYECTO",
                   help="los hallazgos de auditoria del mas grave al menos, con archivo:linea")
    g.add_argument("--simbolo", nargs=2, metavar=("PROYECTO", "NOMBRE"),
                   help="donde esta definida una funcion, clase o metodo, con archivo:linea")
    g.add_argument("--usos", nargs=2, metavar=("PROYECTO", "NOMBRE"),
                   help="quien usa este simbolo, que usa el, y que tests lo cubren")
    # `bug` estaba indexado y era buscable, pero `--clase` no lo admitia: se podia encontrar por
    # accidente y no a proposito (medido el 2026-09-04, fase B).
    ap.add_argument("--clase", choices=["unidad", "flujo", "regla", "dato", "bug", "decision", "simbolo", "design"], help="con --buscar")
    ap.add_argument("--excepto", metavar="PROYECTO", help="con --buscar: excluir este proyecto")
    ap.add_argument("--familia", metavar="TEXTO", help="con --bugs: filtra por familia de causa")
    ap.add_argument("--abiertos", action="store_true", help="con --bugs y --designs: solo los que no cerraron")
    ap.add_argument("--severidad", metavar="LISTA", help="con --hallazgos: solo estas severidades, separadas por coma")
    ap.add_argument("--fuente", metavar="FUENTE", help="con --hallazgos: audit | drift (default: todas)")
    ap.add_argument("--limite", type=int, default=10, help="con --buscar y --bugs (default 10)")
    ap.add_argument("--por-proyecto", type=int, default=0,
                   help="los N mejores de CADA proyecto, en vez de los N mejores globales")
    a = ap.parse_args(argv)

    con, err = abrir()
    if err:
        return salida(err, 2)
    try:
        if a.proyectos:
            res, codigo = cmd_proyectos(con, a)
        elif a.buscar:
            res, codigo = cmd_buscar(con, a)
        elif a.tabla:
            res, codigo = cmd_tabla(con, a)
        elif a.vigencia:
            res, codigo = cmd_vigencia(con, a)
        elif a.impacto:
            res, codigo = cmd_impacto(con, a)
        elif a.bugs:
            res, codigo = cmd_bugs(con, a)
        elif a.decisiones:
            res, codigo = cmd_decisiones(con, a)
        elif a.designs:
            res, codigo = cmd_designs(con, a)
        elif a.hallazgos:
            res, codigo = cmd_hallazgos(con, a)
        elif a.simbolo:
            res, codigo = cmd_simbolo(con, a)
        elif a.usos:
            res, codigo = cmd_usos(con, a)
        else:
            res, codigo = cmd_huecos(con, a)
    finally:
        con.close()
    return salida(res, codigo)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
