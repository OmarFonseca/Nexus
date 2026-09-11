#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fixture_indice.py — construye un indice de maquina de prueba, conforme al contrato.

POR QUE: `indice_consulta.py` no puede probarse contra el indice real, porque ese lo escribe la
app y cambia con la maquina. Este fixture crea uno chico y determinista con la forma exacta de
`nexus/indice.contract.md` §2, para que las pruebas midan el tool y no el estado del disco.

QUE NO ES: no es el indexador. El indexador de verdad vive en NEXUS Desktop (Rust) y lee
`.nexus/` de proyectos reales. Este archivo escribe filas a mano; si el contrato cambia, hay que
cambiar los dos (fila B54 del manifiesto de acoplamiento).

USO
  python nexus/tools/tests/fixture_indice.py <carpeta_destino>
      crea <carpeta_destino>/nexus/.indice/indice.sqlite y lo imprime
"""
import json
import os
import sqlite3
import sys

SCHEMA = 12

DDL = """
CREATE TABLE meta (clave TEXT PRIMARY KEY, valor TEXT);
CREATE TABLE proyectos (
  project_id TEXT PRIMARY KEY, nombre TEXT, repo_root TEXT, rama TEXT, modo TEXT,
  repo_hash_indexado TEXT, head_actual TEXT, commits_adelante INTEGER,
  indexado_en TEXT, etapa INTEGER, etapas_total INTEGER, porcentaje INTEGER,
  perfiles TEXT, identidad TEXT, duenos TEXT, legible INTEGER,
  ancla_tipo TEXT, archivos_cambiados INTEGER, commits_remotos INTEGER, autores_pendientes TEXT,
  tipo TEXT, lenguajes TEXT, framework TEXT, dominio TEXT, rasgos TEXT, stack_sin_perfil TEXT,
  remoto_host TEXT, nexus_versionado INTEGER);
CREATE TABLE corridas (
  id INTEGER PRIMARY KEY, project_id TEXT, skill TEXT, paso TEXT, outcome TEXT, run_id TEXT,
  inicio TEXT, fin TEXT, duracion_s INTEGER, hallado TEXT, hecho TEXT, decision TEXT, avance TEXT);
CREATE TABLE unidades (
  project_id TEXT, unit_id TEXT, kind TEXT, path TEXT, nombre TEXT, modulo TEXT,
  understanding TEXT, stale INTEGER, confidence TEXT, content_hash TEXT,
  PRIMARY KEY (project_id, unit_id));
CREATE TABLE comandos (
  project_id TEXT, command_id TEXT, kind TEXT, entry_file TEXT, line INTEGER, criticidad TEXT,
  PRIMARY KEY (project_id, command_id));
CREATE TABLE caminos (
  project_id TEXT, path_id TEXT, command_id TEXT, confidence TEXT, pasos INTEGER, hipotesis INTEGER,
  PRIMARY KEY (project_id, path_id));
CREATE TABLE pasos (
  project_id TEXT, path_id TEXT, orden INTEGER, node TEXT, kind TEXT, file TEXT, line INTEGER,
  dispatch TEXT, conditional INTEGER, etiqueta TEXT);
CREATE TABLE bugs (
  project_id TEXT, bug_id TEXT, titulo TEXT, estado TEXT, severidad TEXT, origen TEXT,
  componente TEXT, familia TEXT, ref_externa TEXT, ref_fix TEXT, fix_sha TEXT,
  descubierto TEXT, actualizado TEXT, resumen TEXT, avance INTEGER,
  PRIMARY KEY (project_id, bug_id));
CREATE TABLE designs (
  project_id TEXT, design_id TEXT, titulo TEXT, estado TEXT, severidad TEXT, alcance TEXT,
  actualizado TEXT, resumen TEXT, formato TEXT, ruta TEXT, avance INTEGER,
  PRIMARY KEY (project_id, design_id));
CREATE TABLE datos (
  project_id TEXT, data_unit_id TEXT, state_kind TEXT, esquema TEXT, nombre TEXT,
  scd2 INTEGER, confidence TEXT, dialectos TEXT,
  n_declaraciones INTEGER, n_escritores INTEGER, n_lectores INTEGER, n_fk INTEGER,
  modelada INTEGER, PRIMARY KEY (project_id, data_unit_id));
CREATE TABLE aristas_datos (
  project_id TEXT, origen TEXT, destino TEXT, tipo TEXT, file TEXT, line INTEGER, rule_id TEXT);
CREATE TABLE flujos (
  project_id TEXT, slug TEXT, target_kind TEXT, flow_kind TEXT, clasificacion TEXT,
  data_unit_ids TEXT, n_reglas INTEGER, scd TEXT, clave_natural TEXT, grano TEXT,
  PRIMARY KEY (project_id, slug));
CREATE TABLE reglas (
  project_id TEXT, regla_id TEXT, fuente TEXT, descripcion TEXT, confidence TEXT,
  verification_status TEXT, severity TEXT, flujo TEXT, file TEXT,
  line_start INTEGER, line_end INTEGER, PRIMARY KEY (project_id, regla_id, fuente));
CREATE TABLE hallazgos (
  project_id TEXT, fuente TEXT, hallazgo_id TEXT, severidad TEXT,
  texto TEXT, estado TEXT, file TEXT, line INTEGER);
CREATE TABLE simbolos (
  project_id TEXT, simbolo_id TEXT, kind TEXT, nombre TEXT, nombre_calificado TEXT,
  file TEXT, line_start INTEGER, line_end INTEGER, lenguaje TEXT,
  PRIMARY KEY (project_id, simbolo_id));
CREATE TABLE llamadas (
  project_id TEXT, origen TEXT, destino TEXT, tipo TEXT, file TEXT, line INTEGER,
  confianza TEXT);
CREATE TABLE decisiones (
  project_id TEXT, decision_id TEXT, fecha TEXT, quien TEXT, tipo TEXT, detalle TEXT,
  PRIMARY KEY (project_id, decision_id));
CREATE TABLE huecos (project_id TEXT, tipo TEXT, n INTEGER, detalle TEXT, comando TEXT, bloquea INTEGER);
CREATE TABLE informes (
  project_id TEXT, tipo TEXT, informe_id TEXT, fecha TEXT, resumen TEXT,
  decision TEXT, puntaje REAL, n_hallazgos INTEGER, ruta TEXT,
  PRIMARY KEY (project_id, tipo, informe_id));
CREATE VIRTUAL TABLE busqueda USING fts5(project_id UNINDEXED, clase, id, texto, path);
"""

PROYECTOS = [
    ("almacen", "almacen-datos", "C:/repos/almacen", "develop", "maintenance",
     "87efd0d", "87efd0d", 0, "2026-09-02T20:00:00Z", 3, 6, 50,
     json.dumps(["python-fastapi", "sql"]), "Almacen de emergencias en SQL Server", None, 1),
    ("asistente", "asistente-voz", "C:/repos/asistente", "main", "maintenance",
     "e143353", "aa11bb2", 11, "2026-09-02T20:00:00Z", 6, 6, 100,
     json.dumps(["python-fastapi"]), "Asistente de despacho por voz", None, 1),
]

UNIDADES = [
    ("almacen", "HND:fn_normaliza_texto", "handler", "api/sql/functions/fn_normaliza_texto.sql",
     "fn_normaliza_texto", "api/sql/functions", "modeled_confident", 0, "EXPLICITA", "a1"),
    ("almacen", "HND:EtlJobService.submit", "handler", "api/app/application/etl_job_service.py",
     "EtlJobService.submit", "api/app/application", "modeled_confident", 0, "EXPLICITA", "a2"),
    ("almacen", "FILE:api/app/main.py", "file", "api/app/main.py", "main.py", "api/app",
     "unknown", 0, None, "a3"),
    ("asistente", "HND:normalizar_texto", "handler", "src/utils/texto.py", "normalizar_texto",
     "src/utils", "modeled_confident", 1, "EXPLICITA", "b1"),
    ("asistente", "HND:buscar_calle", "handler", "src/plugins/cad/buscar.py", "buscar_calle",
     "src/plugins/cad", "modeled_confident", 0, "EXPLICITA", "b2"),
    ("asistente", "FILE:src/main.py", "file", "src/main.py", "main.py", "src", "unknown", 0, None, "b3"),
]

DATOS = [
    ("almacen", "DATA:dwh.dim_anio_vehiculo", "table", "dwh", "dim_anio_vehiculo", 1, "EXPLICITA",
     json.dumps(["tsql", "mysql"]), 8, 3, 24, 0, 1),
    ("almacen", "DATA:dwh.hec_emergencia", "table", "dwh", "hec_emergencia", 0, "EXPLICITA",
     json.dumps(["tsql"]), 4, 2, 45, 3, 0),
]

ARISTAS = [
    ("almacen", "DATA:stg.cat_vehiculo", "DATA:dwh.dim_anio_vehiculo", "writes",
     "api/sql/dimensions/cad/table_anio-vehiculo_update_insert.sql", 900, "RULE-LIN-SQL-INSERT-SELECT"),
    ("almacen", "DATA:dwh.dim_anio_vehiculo", "DATA:dwh.hec_emergencia", "fk",
     "sql/guanajuato/mssql/ddl/hec_emergencia.sql", 30, "RULE-LIN-SQL-FK"),
]

FLUJOS = [
    ("almacen", "data-dwh-dim_anio_vehiculo", "data_unit", "chassis", "complete",
     json.dumps(["DATA:dwh.dim_anio_vehiculo"]), 3, "type2", "anio_vehiculo",
     "una fila por anio-modelo y version"),
]

REGLAS = [
    ("almacen", "BRC-DATA-001", "flows",
     "La clave natural de la dimension es el anio, no el id de la fuente",
     "EXPLICITA", "candidata", "alta", "data-dwh-dim_anio_vehiculo",
     "api/sql/dimensions/saimon/table_anio-vehiculo_update_insert.sql", 102, 104),
    ("almacen", "BRC-DATA-003", "flows",
     "El anio se recorta y se normaliza con fn_normaliza_texto antes de comparar",
     "EXPLICITA", "candidata", "media", "data-dwh-dim_anio_vehiculo",
     "api/sql/dimensions/saimon/table_anio-vehiculo_update_insert.sql", 15, 16),
    ("asistente", "BR-cad-014", "registry",
     "Los nombres de calle se normalizan sin acentos antes de buscar",
     "EXPLICITA", "active", "alta", "buscar-calle", "src/plugins/cad/buscar.py", 88, 96),
]

HALLAZGOS = [
    ("asistente", "drift", "DRIFT-2026-08-30-001", "medium",
     "src/utils/texto.py cambio despues del commit verificado", "abierto", "src/utils/texto.py", 12),
    # Dos de audit en el almacen, en orden inverso de gravedad a proposito: --hallazgos debe ordenar.
    ("almacen", "audit", "AF-002", "informational",
     "sin capa de servicio: los controllers llaman al repositorio directo", "abierto", "src/api/rutas.py", 40),
    ("almacen", "audit", "AF-001", "important",
     "el validador no exige tipo al editar: 500 sin mensaje", "abierto", "src/api/validar.py", 51),
]

HUECOS = [
    ("almacen", "unidades_sin_modelar", 1, "DATA:dwh.hec_emergencia la leen 45 vistas y no tiene reglas",
     "/nexus-extract DATA:dwh.hec_emergencia", 0),
    ("almacen", "familia_sin_perfil", 2, "paquetes ssis y notebooks", "/nexus-solicitar", 0),
    # v12: uno que bloquea y uno para terminar, para probar el orden de la guia.
    ("almacen", "reconciliacion_pendiente", 1, "REC-20260901-001 · re_extract", "/nexus-extract --lote carga", 0),
    ("almacen", "artefacto_ilegible", 1, "audit.yaml no se puede leer", "/nexus-audit", 1),
]

SIMBOLOS = [
    ("almacen", "SYM:api/app/etl.py:EtlJobService", "clase", "EtlJobService", "EtlJobService",
     "api/app/etl.py", 10, 60, "python"),
    ("almacen", "SYM:api/app/etl.py:EtlJobService::submit", "metodo", "submit",
     "EtlJobService::submit", "api/app/etl.py", 22, 38, "python"),
]

LLAMADAS = [
    ("almacen", "run_etl", "submit", "llama", "api/app/api/routes.py", 40, "INFERIDA"),
    ("almacen", "api/app/api/routes.py", "app.application.etl_job_service", "importa",
     "api/app/api/routes.py", 3, "EXPLICITA"),
    ("almacen", "test_submit_ok", "submit", "prueba", "tests/test_etl.py", 12, "INFERIDA"),
]

DECISIONES = [
    ("almacen", "DEC-001", "2026-09-02T20:27:00Z", "nexus-inventory", "ignore_files",
     "bloques NEXUS ya presentes en .gitignore y .dockerignore"),
    ("almacen", "DEC-002", "2026-09-02T20:36:00Z", "architect", "map_review",
     "se acepta el mapa con 2 caminos en hipotesis: la config vive en el orquestador"),
]

CORRIDAS = [
    (1, "almacen", "nexus-map", "Mapa", "done", "map-001", "2026-09-02T20:34:00Z",
     "2026-09-02T20:36:10Z", 130, "18 comandos, 57 caminos, 2 unidades de datos",
     "operational_map.yaml promovido", "mapa aprobado por el architect", "etapa 3 de 6 - 50%"),
    (2, "almacen", "nexus-inventory", "Inventario", "done", "inv-001", "2026-09-02T20:34:00Z",
     "2026-09-02T20:34:12Z", 12, "1296 archivos en 7 tipos de unidad", "inventory.yaml promovido",
     None, "etapa 1 de 6 - 16%"),
]


def texto_busqueda(*partes):
    return " ".join(p for p in partes if p).lower()


def construir(destino):
    carpeta = os.path.join(destino, "nexus", ".indice")
    os.makedirs(carpeta, exist_ok=True)
    ruta = os.path.join(carpeta, "indice.sqlite")
    if os.path.exists(ruta):
        os.remove(ruta)
    con = sqlite3.connect(ruta)
    con.executescript(DDL)
    con.execute("INSERT INTO meta VALUES ('schema_version', ?)", (str(SCHEMA),))
    con.execute("INSERT INTO meta VALUES ('indexado_en', '2026-09-02T20:00:00Z')")
    con.execute("INSERT INTO meta VALUES ('app_version', '0.2.0')")
    # v8: las cuatro columnas de vigencia van al final y el fixture no las llena (NULL): las
    # consultas que las usan se prueban aparte; aqui solo importa que el esquema coincida.
    # Las columnas van nombradas: `VALUES` posicional obligaba a tocar esto en cada version del
    # esquema, y v9 sumo ocho columnas de la ficha que este fixture no necesita poblar.
    con.executemany(
        "INSERT INTO proyectos (project_id, nombre, repo_root, rama, modo, repo_hash_indexado,"
        " head_actual, commits_adelante, indexado_en, etapa, etapas_total, porcentaje,"
        " perfiles, identidad, duenos, legible) VALUES (%s)" % ",".join("?" * 16), PROYECTOS)
    con.executemany("INSERT INTO unidades VALUES (%s)" % ",".join("?" * 10), UNIDADES)
    con.executemany("INSERT INTO datos VALUES (%s)" % ",".join("?" * 13), DATOS)
    con.executemany("INSERT INTO aristas_datos VALUES (%s)" % ",".join("?" * 7), ARISTAS)
    con.executemany("INSERT INTO flujos VALUES (%s)" % ",".join("?" * 10), FLUJOS)
    con.executemany("INSERT INTO reglas VALUES (%s)" % ",".join("?" * 11), REGLAS)
    con.executemany("INSERT INTO hallazgos VALUES (%s)" % ",".join("?" * 8), HALLAZGOS)
    con.executemany("INSERT INTO huecos VALUES (?,?,?,?,?,?)", HUECOS)
    con.executemany("INSERT INTO decisiones VALUES (?,?,?,?,?,?)", DECISIONES)
    con.executemany("INSERT INTO simbolos VALUES (?,?,?,?,?,?,?,?,?)", SIMBOLOS)
    con.executemany("INSERT INTO llamadas VALUES (?,?,?,?,?,?,?)", LLAMADAS)
    con.execute("INSERT INTO bugs VALUES ('almacen','BUG-CARGA-DUPLICA','La carga duplica filas',"
                "'diagnosticado','alta','qa','sql/carga/dim_cliente.sql','carga-sin-clave',NULL,"
                "'','','2026-09-01','2026-09-02','Con dos fuentes activas la carga inserta dos veces',3)")
    # Segundo bug de la MISMA familia y ya cerrado: es el caso que `--bugs --familia` existe para
    # resolver ("¿ya arreglamos algo parecido?"). Con uno solo, agrupar por familia no prueba nada.
    con.execute("INSERT INTO bugs VALUES ('almacen','BUG-CARGA-DUPLICA-PROVEEDOR','El proveedor entra dos veces',"
                "'cerrado','media','soporte','sql/carga/dim_proveedor.sql','carga-sin-clave',NULL,"
                "'','a1b2c3d','2026-08-10','2026-08-12','Misma causa: la carga no declara clave natural',6)")
    con.execute("INSERT INTO designs VALUES ('almacen','DESIGN-20260901-001','Exportar la cartera a CSV',"
                "'aprobado','media','module','2026-09-01','Una descarga plana de la cartera para el area de cobranza',"
                "'front-matter','.nexus/designs/DESIGN-20260901-001.md',3)")
    # Un diseño del formato viejo (sin front-matter): `status: draft` se lee como borrador.
    con.execute("INSERT INTO designs VALUES ('almacen','DESIGN-20260801-001','Alertas por correo',"
                "'borrador',NULL,'cross_module','2026-08-01','Avisar por correo cuando una carga falla',"
                "'viejo','.nexus/designs/DESIGN-20260801-001.md',1)")
    con.executemany("INSERT INTO corridas VALUES (%s)" % ",".join("?" * 13), CORRIDAS)
    con.execute("INSERT INTO comandos VALUES ('almacen','CMD:http:POST /etl/run','http_endpoint',"
                "'api/app/api/routes.py',36,'critical')")
    con.execute("INSERT INTO caminos VALUES ('almacen','PATH:http:POST /etl/run:submit',"
                "'CMD:http:POST /etl/run','EXPLICITA',9,0)")
    for i, (n, k) in enumerate([("CMD:http:POST /etl/run", "command"), ("VAL:RunEtlRequest", "validator"),
                                ("HND:EtlJobService.submit", "handler")], 1):
        con.execute("INSERT INTO pasos VALUES ('almacen','PATH:http:POST /etl/run:submit',?,?,?,NULL,NULL,'static',0,NULL)", (i, n, k))

    # busqueda: el indexador normaliza (contrato 3.5). Aca se replica a mano para el fixture.
    for u in UNIDADES:
        con.execute("INSERT INTO busqueda VALUES (?,?,?,?,?)",
                    (u[0], "unidad", u[1], texto_busqueda(u[4].replace("_", " "), u[5]), u[3]))
    for d in DATOS:
        con.execute("INSERT INTO busqueda VALUES (?,?,?,?,?)",
                    (d[0], "dato", d[1], texto_busqueda(d[4].replace("_", " "), d[3]), None))
    for f in FLUJOS:
        con.execute("INSERT INTO busqueda VALUES (?,?,?,?,?)",
                    (f[0], "flujo", f[1], texto_busqueda(f[1].replace("-", " "), f[9]), None))
    for r in REGLAS:
        con.execute("INSERT INTO busqueda VALUES (?,?,?,?,?)",
                    (r[0], "regla", r[1], texto_busqueda(r[3]), r[8]))
    for d in DECISIONES:
        con.execute("INSERT INTO busqueda VALUES (?,?,?,?,?)",
                    (d[0], "decision", d[1], texto_busqueda(d[4], d[5]), None))
    for x in SIMBOLOS:
        con.execute("INSERT INTO busqueda VALUES (?,?,?,?,?)",
                    (x[0], "simbolo", x[1], texto_busqueda(x[3], x[2]), x[5]))
    for b in con.execute("SELECT project_id, bug_id, titulo, resumen, componente FROM bugs").fetchall():
        con.execute("INSERT INTO busqueda VALUES (?,?,?,?,?)",
                    (b[0], "bug", b[1], texto_busqueda(b[2], b[3]), b[4]))
    for d in con.execute("SELECT project_id, design_id, titulo, resumen FROM designs").fetchall():
        con.execute("INSERT INTO busqueda VALUES (?,?,?,?,?)",
                    (d[0], "design", d[1], texto_busqueda(d[2], d[3]), None))
    con.commit()
    con.close()
    return ruta


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.stderr.write("uso: fixture_indice.py <carpeta_destino>\n")
        sys.exit(2)
    print(construir(sys.argv[1]))
