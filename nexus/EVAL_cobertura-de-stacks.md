# EVAL: cobertura de stacks. Qué necesita NEXUS para un data warehouse

Fecha: 2026-08-28. Rama de trabajo: `main @ c39b419`. Puerta: entender, luego construir.
Banco y corrida completos: `.nexus/_banco-dwh.md` (estado de sesión; lo durable está aquí).

## 0. Por qué existe este documento

Tras la presentación al equipo, un interesado quiere usar NEXUS en un data warehouse, y el
architect fijó el alcance: no un stack cerrado, sino cobertura del espacio. Regla aplicada: banco
cerrado y criterios sellados antes de construir nada (F-G0), la misma disciplina que codegraph y
ast-grep. Repo de prueba: `bigdata-seguritech/data-warehouse`, rama `develop @ 87efd0d`, clonado
en `C:/Proyectos_MOFV/Nexus_DWH`. Es un repo ajeno: prohibido push, sin commits; lo que NEXUS
escribió ahí queda local y se descarta al terminar.

## 1. Estado de partida (medido, no supuesto)

- Tres perfiles de stack, todos web: `python-fastapi`, `python-flask`, `node-express`.
- Contrato del perfil (schema v2): `detection` por manifiestos EN LA RAÍZ; `inventory_rules` con
  `endpoint_rules` (solo kind `endpoint`); `map_hints` para cli, worker y scheduled. Ninguna regla
  para unidades de estado ni para aristas de datos.
- Contrato §4 regla 3: varios perfiles del mismo lenguaje se desempatan por `priority`; se aplica UNO.
- Registry de esta máquina: 9 proyectos, 6 con pipeline completo; 3 en `unknown_stack`
  (`asistente_fiscalia`, `asistente_fiscalia_transcription`, `orderflow`) y `pronostico_incidentes`
  sin datos. Los cuatro son Python sin framework web (workers `pika`, gRPC, Python puro): les falta
  un perfil base `python` (`framework: null`, permitido por el contrato §2), no un schema nuevo.
- `framework_coupling.md` no tenía ninguna fila para perfiles de stack.

## 2. El espacio de un DWH (once dimensiones en las que un DWH varía)

`[ej]` = presente en el repo de prueba; `[no]` = ausente. La cobertura se piensa sobre el espacio,
no sobre el ejemplo.

| Dimensión | Variantes | Ejemplo | Qué exige a NEXUS |
|---|---|---|---|
| Motor y dialecto | SQL Server (T-SQL), MySQL, Postgres, BigQuery, Snowflake, Redshift, Oracle, Spark SQL, DuckDB | `[ej]` mssql + mysql | dialecto POR ARCHIVO: polyglot de motor, no de lenguaje |
| Transformación | plantillas SQL con placeholders, procedimientos, funciones, triggers, eventos, vistas materializadas, dbt, Spark | `[ej]` plantillas, 4 procs, 5 funcs, 1 evento; `[no]` dbt, Spark | unidad de procesamiento parametrizada (una plantilla, N esquemas) |
| Ingesta | Airbyte, Fivetran, CDC, Kafka Connect, archivos, APIs | `[ej]` Airbyte por HTTP; `[no]` CDC | entrada externa cuyo código no está en el repo |
| Orquestación | Airflow, Prefect, Dagster, SSIS, ADF, cron, eventos en la base | `[ej]` Airflow x3 generaciones + API propia + evento MySQL | `scheduled_task` y el orden de carga como flujo |
| Modelado | dimensional SCD2, Data Vault (hashdiff), staging/ODS, medallion, OBT | `[ej]` dimensional + hashdiff + snapshots `agr_` | reglas que viven en el patrón, no en un `if` |
| Calidad | reconciliación de conteos, validaciones SQL, dbt tests, Great Expectations, Soda | `[ej]` reconciliación por API + `sql/validacion` | validación que corre fuera del flujo que valida |
| Metadatos y linaje | extractor propio, OpenLineage, DataHub, `ref()`/`source()`, FK | `[ej]` extractor con `column_source` por columna | aristas entre unidades de estado (tabla y columna) |
| Esquema desplegado | migraciones, inits + alters, volcados fechados, Terraform | `[ej]` inits + alters + volcado 2025-10-30 | verdad fuera del repo: solo se ancla, nunca se afirma |
| Consumo | vistas, capa semántica, notebooks, reportes | `[ej]` 84 vistas | salida = tabla o vista publicada |
| Ambientes y regiones | multi-región, esquemas staging, qa/prod, conexiones | `[ej]` REGIONS/SUBCENTERS, airflow vs airflow_qa | configuración (CORE §2.7) |
| Datos semilla y operación | catálogos, `dim_fecha`/`dim_hora` precargadas, GRANT, índices, extended properties | `[ej]` 86 400 filas de `dim_hora`, 17 mil líneas de extended properties | inventariar sin contar como esqueleto |

Traducción al UOM (CORE §1.1): el vocabulario alcanza. Punto de entrada = DAG, job, evento, llamada
de ingesta; unidad de procesamiento = plantilla, procedimiento, modelo; unidad de estado = tabla,
vista, snapshot; arista = `INSERT ... SELECT`, `MERGE ... USING`, FK, `ref()`; portador de regla =
SCD2, registro -1, hashdiff; flujo = orden de carga. Un DWH no agrega conceptos: agrega adaptadores.

## 3. Banco sellado y resultado

18 preguntas en 7 clases, selladas ANTES de correr; criterio: cita `archivo:línea` verificable y grado
coherente; veredicto por clase, sin promediar. NEXUS corrió tal cual: sin perfil de datos, sin
`stack_profile_override`. Pipeline: inventory, discover (+ Profile Review Session), map, health both.

| Clase | Contestadas | Parciales | No |
|---|---|---|---|
| 1 Puntos de entrada (DAGs, API, worker, generación viva) | 4/4 | 0 | 0 |
| 2 Unidades de estado (tablas, linaje, FK, vistas, impacto) | 0/5 | 3 | 2 |
| 3 Flujo y orden (orden de carga, SCD2, mssql vs mysql) | 1/3 | 1 | 1 |
| 4 Reglas y validaciones | 1/2 | 0 | 1 |
| 5 Configuración | 1/2 | 1 | 0 |
| 6 Efectos en la base (procedimientos, evento) | 0/1 | 1 | 0 |
| 7 Verdad fuera del repo | 0/1 | 1 | 0 |

**7 contestadas, 8 parciales, 3 no.** Todo lo que corre por Python se contesta; todo lo que es SQL
como sistema sale parcial o no, y lo poco que asoma viene de una extensión que el ejecutor inventó en
map (`sql_processing_units`, `persistence_targets` por regex), no de una capacidad de NEXUS. Grado
máximo en toda la corrida: INFERIDA (tope de la degradación §20.5).

Controles: la pregunta 2 (positivo, rutas FastAPI) salió correcta con cita literal pero INFERIDA en
vez de EXPLICITA: falló la detección por raíz (`api/pyproject.toml` fue visto e ignorado), no el perfil.
Los cuatro negativos (6, 8, 9, 17) salieron INFERIDA o nada, como se predijo.

Health: `architecture_universality: UNIVERSAL` (cero referencias al piloto en núcleo, contratos,
perfiles y 34 skills; cero contaminación cruzada); `adapter_coverage: PROFILE_MISSING`;
`PILOT_SPECIFIC`: nada. Veredicto cross_project **PROFILE_GAP**: falta adaptador, no arquitectura.

Lo que NEXUS vio y la documentación del DWH no dice: `facts_calc` sin emisor y 30 scripts
`consolidadas_*` solo alcanzables vía `custom` sin cliente; 36 de 103 tablas destino sin DDL en el
repo; 31 plantillas de v3 muertas porque v3 usa la API; v1 y v3 incompatibles en la misma instancia.
Lo que un dueño del DWH notaría al instante: sin linaje ni FK; las 86 vistas solo por nombre; las
reglas del negocio invisibles (`-1 DESCONOCIDO`, hashdiff, SCD2, `EVERY 30 MINUTE`).

Defectos del banco, para el siguiente: la verdad de la pregunta 7 citaba `alter_fk_relations.sql`,
que no existe en `87efd0d` (las FK viven en 14 `ddl/hec_*.sql`); el evento de la 17 es sintaxis
MySQL bajo la carpeta `mssql/`.

## 4. Lo que la corrida enseñó sobre el propio framework

1. **Detección ciega a subdirectorios.** Contrato §4 paso 1 mira solo la raíz. Un monorepo con la
   app en `api/` queda `unknown_stack` aunque el perfil exista y el manifiesto lo declare.
2. **Un perfil por lenguaje.** Contrato §4 regla 3. Base + framework + orquestador del mismo lenguaje
   no pueden apilarse; sin composición, "todo cubierto" es imposible.
3. **Sin regla de unidad de estado ni de arista de datos** en el schema v2. Discover propuso excluir
   el modelo dimensional entero (excl-003: "nada lo ejecuta"); para un DWH las tablas SON el sistema.
4. **Verde que no ancla.** El gate del 85% pasó con 0.9868 con denominador degenerado
   (`structural_units` 0 en unknown_stack) y la reconciliación de endpoints fue 0 == 0.
5. **El pipeline se detiene en la Profile Review Session** con ocho decisiones que un compañero sin
   contexto no puede tomar; no hay "aplicar recomendación" ni default honesto.
6. **Huecos de procedimiento en unknown_stack**: sin `module_markers` genérico (inventory 2.1 lo
   promete, 2.3 no lo define); `project_mode` de un repo sin bootstrap; conflicto SKILL map 7.3 vs
   CORE §15.1 sobre `modeled_partial`; discover y map no actualizan el registry.
7. **Defectos propios hallados de paso**: `scope_guard` compara rutas relativas a `~/.claude` (una
   entrada absoluta nunca autoriza); `check-consistency` C1b admite un solo guion tras `NEXUS`
   (tres skills con skew de versión pasan el gate; falso verde verificado).

## 5. Decisión 1.6 (architect, 2026-08-28)

Tres entregables, en orden, cada uno con su verificación:

- **E1. Detección en sub-roots.** Contrato §4 e inventory 2.1: manifiestos en la raíz y en
  sub-roots (profundidad acotada). Verificación: la pregunta 2 pasa a EXPLICITA; `orderflow` y la
  API del DWH salen de `unknown_stack`.
- **E2. Perfiles `python` (base, `framework: null`) y `python-airflow` (aditivo), con la regla de
  composición "primario + aditivos" en el contrato §4 e inventory 2.2.** Verificación: los 4
  proyectos locales sin perfil dejan de degradar; los 8 DAGs del DWH se enumeran por `scheduled_patterns`
  y no por cognición.
- **E3. Schema v3 del perfil: `state_rules` y `lineage_rules`** (más dialecto por archivo y
  `truth_anchors`). Es lo único que mueve la clase 2. **No se construye sin un segundo banco** con
  otro repo (dbt u otro motor): el de este repo ya está gastado.

No se resucitan `impact` ni `trace` (retiradas el 2026-08-26): el banco mostró que faltan
respuestas (7, 8, 9), pero la causa raíz es la ausencia de aristas de datos; sin E3 devolverían vacío.
Se decide después de E3, con banco.

## 6. E1 y E2 construidos y falsados (2026-08-28)

Cambios: contrato §2 (`composition`), §4 (sub-roots, confirmación por tipo, composición),
§7 (tabla); `nexus-inventory` 2.1 paso 3 y 3b, 2.2, input `manifest_scan_depth`; CORE §20.3 y
§20.6 (sin bump); perfiles `python` (base) y `python-airflow` (aditivo); `composition` en los
cinco perfiles y en `_index.yaml`; `framework_coupling.md` B37 y B38; ledger `USO-012` y
`HUECO-PERFIL-DATOS-SCHEMA-V3`. `check-consistency` OK, léxico verde.

Verificación fijada antes de construir, ejecutada por un verificador independiente que
implementó el texto del contrato tal cual, sin ayudar al resultado:

| Corrida | Clon DWH | orderflow |
|---|---|---|
| 1 (texto inicial) | E1 CONFIRMADO: 4 manifiestos en sub-roots, `python-fastapi` primario `matched_in: api`, 6 endpoints exactos (`routes.py:36,69,83,105,110,129`). Aditivo Airflow **REFUTADO**: ningún manifiesto declara `apache-airflow` (el core viene de la imagen Docker; `requirements.txt` solo trae providers) y los DAGs viven en `etls/`, sin manifiesto | CONFIRMADO: `['python']` |
| 2 (regla corregida) | **CONFIRMADO**: `['python-fastapi', 'python-airflow']`; Airflow por firma en 39 archivos (`matched_in: contenedores/airflow, contenedores/airflow_qa, etls/dags`); 48 matches de `scheduled_patterns` habilitados (17 `with DAG(`, 22 `SQLExecuteQueryOperator(`, 9 `TriggerDagRunOperator(`) | CONFIRMADO: `['python']` |

La refutación cambió la regla por principio, no por parche: un aditivo describe un uso dentro
del código del lenguaje, no un sub-proyecto desplegable, así que confirma por firma en todo el
código del lenguaje; primarios y base confirman por manifiesto. Cinco ambigüedades de texto que
el verificador citó se cerraron en el contrato (profundidad: raíz 0, se barren 1 y 2;
exclusiones: las de INVENTORY 1.1 y 1.1b como fuente única; secciones de dependencias que
cuentan; `matched_in` como lista con desempate alfabético; `matched_in` de un aditivo por
firma o por dependencia).

Lo que E1 y E2 NO cambian: la clase 2 del banco (tablas, linaje, FK, vistas, impacto) sigue
0/5 hasta E3. La pregunta 2 pasa a poder ser EXPLICITA; las 6, 7, 8, 9 y 17 no se mueven.

## 7. Segundo banco (E3): dos repos públicos, 20 preguntas, 8 clases (2026-08-29)

No había otro repo de datos propio; se usaron dos públicos con licencia MIT, clonados con push
deshabilitado y sin commits: `cagov/data-infrastructure` (CalData: dbt + Snowflake + Airflow con dbt
Cloud + Terraform; `88393bc`) y `microsoft/sql-server-samples` WideWorldImportersDW (T-SQL en SSDT,
ETL en procedimientos + 1 paquete SSIS, OLTP fuente en el mismo repo; `0c20dee2`). El contraste
buscado: CalData tiene adaptador de lenguaje (Python base + Airflow aditivo, por E1/E2) y no de datos;
WWI no tiene adaptador alguno. Banco sellado antes de correr, verdades extraídas mecánicamente
(grafo `ref()`/`source()`; procs, FK, SCD2 y SSIS), calificación solo con artefactos y citas
verificadas. Detalle y tablas: `.nexus/_banco-e3.md`.

| Clase (candidato v3) | CalData | WWI |
|---|---|---|
| A unidades de estado (`state_rules`) | PARCIAL | PARCIAL |
| B aristas de datos (`lineage_rules`) | PARCIAL, toda en extensión | CONTESTADA **solo por extensión**; por capacidad NO |
| C jobs y orquestación (`job_rules`) | CONTESTADA (12 por perfil, EXPLICITA) | CONTESTADA |
| D parametrización (`template_rules`) | PARCIAL | (no aplica) |
| E motor y dialecto | CONTESTADA | CONTESTADA |
| F verdad fuera del repo (`truth_anchors`) | CONTESTADA | CONTESTADA |
| G reglas y validaciones | CONTESTADA | CONTESTADA |

Lo que E1/E2 demostraron por tercera vez: base por manifiesto, Airflow por firma (ningún manifiesto
declara `apache-airflow`), y el control positivo salió del perfil con `rule_id` y EXPLICITA.
Corrección de paso: la firma `[\w.]` no es POSIX ERE (0 con `grep -E`, 6 con Python); cambiada a
`[A-Za-z0-9_.]`.

Lo que los tres repos dicen juntos: **la cognición ve las unidades de estado y las aristas de datos;
el contrato no tiene dónde recibirlas.** Cada ejecutor inventó su sección (`sql_processing_units`,
`data_units_in_scope`, `dbt_processing_units`), con calidad desigual (staging marcadas SCD2, citas
sin línea, conteos que se contradicen) y no reproducible por otro ejecutor. Lo que sí gobierna un
perfil (DAGs) sale EXPLICITA y reproducible. Y el gate del 85% pasó en los tres con denominador cero.
F y G salieron mejor de lo previsto por cognición: `truth_anchors` es menos urgente que `state_rules`
y `lineage_rules`.

## 8. Diseño de v3, derivado del número (propuesta; no construido)

Principio: no enseñarle a NEXUS a ver tablas y linaje (ya las ve); darle al contrato un lugar donde
recibirlas con grado, ancla `archivo:línea` y regla reproducible. Cuatro piezas, en orden de lo que
más mueve:

1. **`state_rules` en el perfil (schema v3) + sección `data_units` en `operational_map.contract.md`.**
   Regla mecánica por dialecto: `CREATE TABLE|VIEW|MATERIALIZED VIEW|PROCEDURE|FUNCTION|EVENT` en SQL,
   `{{ config(...) }}` + carpeta en dbt, `snowflake_table` en Terraform. Cada unidad de estado lleva
   `kind`, `schema.table`, `archivo:línea`, `materialization`, `scd2` (por columnas `Valid From/To`,
   `ind_activo`... solo en dimensiones, nunca en staging), `partitioned`, `columnstore`. Mueve la
   clase A en los tres repos y saca a las tablas de `kind: file`.
2. **`lineage_rules` + campos `reads`/`writes` en handlers (contrato §5).** Patrones por dialecto:
   `INSERT INTO x SELECT ... FROM y`, `MERGE INTO x USING y`, `UPDATE x ... FROM y`, `REFERENCES`
   (FK), `ref('x')`/`source('a','b')`, `{schema}.tabla` en plantillas parametrizadas. Cada arista con
   `archivo:línea` del lado que la declara. Mueve la clase B de "solo por extensión" a capacidad, y
   es lo único que permite decidir después sobre `impact`/`trace` con datos.
3. **`job_rules` + vocabulario.** Hoy 127 procedimientos salen `cli` por falta de valor: el enum
   `command_kind` (CORE §21.2) necesita `procedure_call` y `package` (SSIS/ADF), y `kind` (§21.1)
   necesita `state`. Agregar valores al registro exige bump de CORE (§21) y A1 obliga a re-estampar
   las 27 skills: **es la pieza cara**, y la decide el architect. Alternativa sin bump: seguir con
   `cli` + `kind_note`, que es un mapa que miente en el nombre.
4. **`template_rules` y `dialect`.** Placeholders (`{schema}`, `{{ var }}`) = una unidad, N
   instancias por configuración; dialecto por archivo (T-SQL, MySQL, Postgres, BigQuery, Snowflake)
   para elegir los patrones de 1 y 2. Mueve la clase D y hace que 1 y 2 no se escriban cuatro veces.

Fuera de v3 por ahora: `truth_anchors` (F salió contestada por cognición en ambos) y resucitar
`impact`/`trace` (se decide después de 2, con banco).

Verificación fijada antes de construir v3: re-correr los tres bancos (DWH, CalData, WWI) y exigir que
las clases A y B salgan por capacidad declarada, con `rule_id` y `archivo:línea`, y que el gate del
85% deje de pasar con denominador cero (`structural_units` > 0 en los tres).

## 9. v3 construido (2026-08-29): piezas 1, 2 y 4

Se construyeron las tres piezas que no exigen bump de CORE. La pieza 3 (valores nuevos de enum:
`state`, `procedure_call`, `package`) queda como tarea propia con gatillo en el ledger
(`HUECO-ENUM-UNIDAD-DE-ESTADO`): subir §21 obliga a re-estampar las 27 skills canónicas (A1), y esa
decisión no se cuela dentro de otra entrega.

| Pieza | Dónde | Qué hace |
|---|---|---|
| `state_rules` | contrato del perfil §2; `sql.yaml` (6 reglas), `dbt.yaml` (2) | tabla, vista, vista materializada, procedimiento, función, evento y modelo dejan de ser archivos |
| `data_rules.lineage_rules` | contrato del perfil §2; `sql.yaml` (6), `dbt.yaml` (2) | `INSERT/MERGE/UPDATE/DELETE`, `FROM/JOIN`, `REFERENCES`, `ref()`, `source()` como aristas con línea |
| `data_units` y `external_sources` | contrato del mapa §5b, §5b.1 | dónde las recibe el mapa, cómo normaliza nombres, deduplica y resuelve lecturas |
| `template_rules`, `dialect_detection` | contrato del perfil §2; `sql.yaml` (5 dialectos) | una plantilla es N instancias; el dialecto se decide por archivo |
| Cableado | `nexus-inventory` 2.2, `nexus-map` Fase 4b | quién aplica las reglas y quién construye las aristas |
| Gate | `data_units_from_rules_only` (critical) | toda unidad y toda arista lleva `rule_id` y línea, o la sección no existe |

Tres decisiones de diseño que salieron de medir, no de suponer:

1. **SQL no tiene manifiesto.** Un data warehouse entero puede no declarar una sola dependencia, así
   que un perfil `base` sin `manifest_files` confirma por presencia de archivos de sus extensiones
   (`detection.min_files`, contrato §4 paso 2). Sin esto, `sql` nunca se habría activado.
2. **Deduplicación por nombre calificado.** Las reglas encontraron 2602 declaraciones en el DWH que
   colapsan a 2072 unidades, con 163 declaradas en más de un archivo (la misma tabla en las
   plantillas de dos generaciones de DAGs y en el script de inicialización). `declared_in` es una
   lista y `redeclared: true` es señal de duplicación entre ramas, no un error a ocultar.
3. **Las lecturas se parten en tres, no en dos.** De 18 799 lecturas crudas en el DWH, 8889 resuelven
   a una unidad conocida; el resto son alias y CTE (se descartan) o **fuentes reales fuera del repo**
   (`sdcw_gto.stg_stage_mission_log`), que van a `external_sources` porque descartarlas sería perder
   justo la respuesta a "qué alimenta esta tabla".

Falsación previa al cableado (`.nexus/_verifica_v3.py`): las reglas aplicadas a los tres repos dan
CalData 29 modelos, 19 `ref`, 20 `source` (exacto contra la verdad sellada) y WWI 8 dimensiones,
6 hechos, 15 tablas de integración con las FK a `Customer` desde Movement, Order, Sale y Transaction
(exacto, y además encontró tablas y procedimientos en esquemas que la verdad no contaba).

Límite declarado, no disimulado: el enum `kind` de CORE §21.1 no tiene valor para tabla ni vista, así
que una `data_unit` no es una unit del ledger (el archivo sigue `kind: file` y gana
`defines_data_units`), solo procedimientos y funciones reciben `kind: handler`, y `data_units` no
entra en la fórmula del esqueleto. Cerrarlo es la pieza 3.

## 10. Verificación de v3 sobre WWI: CONFIRMADA, con diez defectos corregidos

Se re-corrió el pipeline sobre WideWorldImportersDW, el caso que antes no tenía adaptador alguno:

- INVENTORY aplicó el perfil `sql` (base, por presencia: 419 archivos `.sql` sobre `min_files: 3`),
  173 archivos pasaron a `kind: handler` (antes 0) y 284 ganaron `defines_data_units`.
- MAP produjo **278 unidades de estado y 864 aristas, todas con `rule_id` y `archivo:línea`**, y
  eliminó la sección improvisada de la corrida anterior (83 entradas, cero `rule_id`).
- Las tres preguntas que fallaban por capacidad se contestan ahora por regla, con citas verificadas
  una por una: qué alimenta `Fact.Sale`, qué hechos referencian `Dimension.Customer` (Movement,
  Order, Sale, Transaction) y qué toca `Dimension.[Stock Item]` (los 6 procedimientos y las 5 FK).
- El anclaje más fuerte no lo buscábamos: los 167 handlers que la corrida **cognitiva** había
  producido coinciden exactamente con los 167 procedimientos y funciones que derivan las reglas del
  perfil. Intersección perfecta, cero de cada lado. La cognición y la regla ven lo mismo; la
  diferencia es que ahora está anclado.
- `scd2_excludes` se ganó su lugar empíricamente: 7 tablas de staging tienen columnas de versionado
  y sin el exclude habrían quedado marcadas como SCD2.

El verificador entregó **diez defectos, todos corregidos en la misma sesión**: comentarios SQL que
producían unidades falsas; la confusión entre el scope del handler y el dueño de una FK; `ALTER
TABLE ... REFERENCES` sin dueño derivable; las temporal tables sin `edge_kind` (una regresión real
frente a la cognición, que sí las marcaba); el catálogo del motor colándose como fuente externa; el
`matched_in` de un base por presencia sin especificar; el alcance de `scd2_markers` sin declarar;
MAP leyendo los perfiles activos del artefacto equivocado (lo que saltaba la Fase 4b **en silencio
con el gate en verde**); el salto state-aware de INVENTORY ciego a la instalación de un perfil
nuevo; y el lector que es una vista y no un handler. Detalle en el ledger, `USO-013`.

Ocho de los diez eran defectos de **especificación**, no de código: el contrato decía "el handler que
contiene el match" sin definir qué es contener. Un ejecutor cuidadoso los resuelve bien y no reporta
nada; otro los resuelve distinto y nadie lo nota. Aparecieron solo porque el verificador tenía
instrucción explícita de reportar lo ambiguo en vez de elegir por su cuenta.

Frente 2 (conocimiento centralizado) y frente 3 (skills del equipo) esperan a que cierre el frente 1.
