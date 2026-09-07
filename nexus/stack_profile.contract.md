# stack_profile — Contrato canónico

```yaml
contract: stack_profile
nexus_core_version: 1.29.0
profile_schema_version: 3
status: active
referenced_by: CORE.md §20, NEXUS-INV-006
consumed_by: nexus-inventory, nexus-discover, nexus-map
```

> Contrato de los archivos del registry `~/.claude/nexus/stack_profiles/*.yaml`. Un
> Stack Profile declara cómo NEXUS **detecta** e **inventaría** un stack concreto
> (lenguaje + framework). Es el mecanismo que hace a NEXUS agnóstico de stack: las
> reglas de detección viven en perfiles, nunca hardcodeadas en una skill.

---

## 1. Principio — NEXUS-INV-006

NEXUS no asume el stack del proyecto piloto. Toda regla de detección — qué es un
endpoint, qué marca un módulo, qué archivo es generado, qué extensión es qué lenguaje —
vive en un Stack Profile declarativo. Una skill **lee** perfiles; nunca contiene
patrones de un lenguaje específico.

> **Soportar un stack nuevo = agregar un archivo de perfil, nunca modificar una skill.**

El perfil **traduce hacia el Modelo Operacional Universal** (CORE §1.1): mapea la
sintaxis de un stack hacia los conceptos universales — punto de entrada, handler,
validación, salida — y **nunca introduce un concepto nuevo** (CORE §1.2). Esa es la
regla anti-acreción: el vocabulario conceptual no crece, solo crecen sus traducciones.

`profile_schema_version` es independiente de `nexus_core_version`: el schema del perfil
puede evolucionar sin un bump de CORE.

---

## 2. Schema del perfil

```yaml
schema_version: 1
profile_schema_version: 3                        # v2 sigue siendo válido: lo de v3 es opcional (§2.1)
artifact_type: stack_profile
nexus_core_version: 1.28.0
profile_id: <kebab-case — ej. python-fastapi>   # único en el registry
language: <python | javascript | typescript | ...>
framework: <fastapi | flask | express | null>   # null si el perfil es solo-lenguaje
status: active | deprecated | archived           # lifecycle (Regla 7)
composition: base | primary | additive           # §4 regla 3. Omitido = primary (perfiles previos a 2026-08-28)
last_updated: <ISO-8601>

# — DETECTION: cómo INVENTORY/DISCOVER identifican este stack (determinista) —
detection:
  manifest_files: [<archivo>…]          # presencia → candidato a este perfil
  manifest_dependency_names: [<paquete>…]  # nombre de la dependencia en el manifest
  signature_patterns: [<regex>…]        # imports/strings que confirman el framework
  priority: <int>                       # desempate si varios perfiles del mismo lenguaje matchean
  min_files: <int>                      # v3, solo base sin manifest_files: nº mínimo de archivos
                                        # de sus language_extensions para confirmar (§4 regla 3)
  path_signals: [<fragmento de ruta>…]  # v3, solo base sin manifest_files: rutas relativas que por
                                        # sí solas confirman el stack (`db/migration/`); §4 regla 3
  path_signals_min_files: <int>         # v3: nº mínimo de archivos de language_extensions bajo una
                                        # señal de ruta para confirmar (default 1)

# — INVENTORY_RULES: reglas mecánicas de la Capa 1 para este stack —
inventory_rules:
  language_extensions: {<.ext>: <language>…}   # extensión → lenguaje
  module_markers:                       # un directorio es `module` si matchea uno
    - marker_kind: file | declaration   # file: nombre de archivo (ej. __init__.py, package.json)
                                        # declaration: patrón dentro de los archivos del dir
                                        #   (ej. Go — '^package\s+\w+'; cada dir es un paquete)
      pattern: <nombre de archivo | regex>
  generated_patterns: [<glob>…]         # archivos marcados `generated: true`
  endpoint_rules:                       # detección de units kind: endpoint
    - rule_id: <RULE-EP-…>
      kind: endpoint
      classification_confidence: high | medium | low
      pattern: <regex>
  handler_hint_patterns: [<regex>…]     # heurística — candidatos a kind: handler (opcional)
  state_rules:                          # v3 — unidades de estado (tabla, vista, procedimiento, modelo)
    - rule_id: <RULE-ST-…>
      state_kind: table | view | materialized_view | procedure | function | scheduled_event
                  | model | sequence | type | collection   # collection (2026-09-06): unidad de datos
                                        # con nombre que no es relacional — colección NoSQL, índice
                                        # vectorial o de búsqueda, topic. Nace con python-langchain y
                                        # nosql-vector (Ola 1); MAP la trata como una tabla para linaje
      classification_confidence: high | medium | low
      pattern: <regex; con name_from: pattern_group debe traer el grupo (?P<name>…)>
      name_from: pattern_group | file_basename   # default pattern_group. file_basename es para stacks
                                        # donde el nombre de la unidad ES el del archivo (dbt): ahi el
                                        # patron solo CONFIRMA que el archivo es una unidad. Sin este
                                        # campo, un ejecutor deduce el basename y acierta y otro produce
                                        # cero unidades, y la salida se ve bien en ambos casos (H67-08)
      owner_pattern: <regex>            # opcional — captura el dueño cuando la declaración no es
                                        # un CREATE (ej. ALTER TABLE x ADD CONSTRAINT ... REFERENCES)
      scd2_markers: [<regex>…]          # opcional — columnas de versionado, evaluadas SOLO dentro del
                                        # bloque de la unidad (de su declaración a la siguiente), nunca
                                        # sobre el archivo entero: un init con 200 tablas las marcaría todas
      scd2_excludes: [<regex>…]         # opcional — evaluados contra el ULTIMO SEGMENTO del nombre
                                        # (el objeto), no contra el id calificado: `^stg_` no matchea
                                        # `dwh.stg_x` y el exclude no muerde (medido 2026-08-29).
                                        # Nombres que NUNCA son SCD2 (staging, temporales):
                                        # una tabla de staging con columnas de versionado NO versiona
                                        # nada, solo las transporta (error real, WWI 2026-08-29)
      applies_to: [<glob>…]             # opcional — acota a rutas (ej. models/**, ddl/**).
                                        # PUEDE apuntar a archivos FUERA de language_extensions:
                                        # un orquestador declara sus tablas y sus tareas en YAML
                                        # o JSON aunque su lenguaje sea Python, y sin esto esas
                                        # unidades no existen para NEXUS (208 tablas externas
                                        # invisibles en un almacen real, cal-itp 2026-08-30).
                                        # La regla manda sobre la extension, no al reves.

# — DATA_RULES: aristas entre unidades de estado y parametrización (v3, opcional) —
data_rules:
  lineage_rules:
    - rule_id: <RULE-LIN-…>
      edge_kind: writes | reads | fk | ref | source | versioned_by
      pattern: <regex con grupos (?P<target>…) y/o (?P<source>…)>
      classification_confidence: high | medium | low   # §21.2. NO `confidence`: ese enum es
                                        # framework-wide y vale EXPLICITA|INFERIDA|CONDICIONAL|HIPOTESIS
  file_owner_rules:                     # v3 — de quién son las lecturas de un archivo que no
                                        # declara ningún objeto (una plantilla ETL: solo INSERT
                                        # y SELECT, sin CREATE). Sin esto sus lecturas quedan sin
                                        # actor y "quién consume esta tabla" se responde a medias
                                        # (182 de 185 lecturas sin dueño, 2026-08-30)
    - rule_id: <RULE-OWN-…>
      pattern: <regex con grupo (?P<owner>…)>   # el archivo declara su propósito en un encabezado
      classification_confidence: high | medium | low
    - rule_id: <RULE-OWN-…-FALLBACK>
      from_edge: writes                 # sin encabezado: el objeto que el archivo ESCRIBE es su
                                        # dueño; un archivo que solo escribe una tabla es, para el
                                        # linaje, el productor de esa tabla
      classification_confidence: medium

  template_rules:                       # una unidad parametrizada = N instancias por configuración
    - rule_id: <RULE-TPL-…>
      placeholder_pattern: <regex>      # ej. \{schema\} · \{\{\s*var\(
      instances_from: <texto — de dónde salen las instancias; si vive fuera del repo, HIPOTESIS>

  scan_extensions: [<.ext>…]            # 2026-09-06 — ADEMÁS de language_extensions, archivos donde
                                        # MAP 4b.2 aplica las lineage_rules: SQL embebido en código
                                        # (mappers MyBatis `.xml`, strings en `.java`/`.py`/`.cs`).
                                        # Sin esto, un backend con MyBatis tenía 7 tablas y 0 escritores
                                        # (spring_rw, 2026-09-05): la escritura vivía en el XML.

  orm_rules:                            # 2026-09-06 — linaje a través de un ORM, donde el código no
                                        # nombra la tabla: la nombra la entidad, y la entidad la declara.
                                        # Tres patrones que MAP 4b.2b compone (contrato §5b.1 regla 6):
    entity_table:                       # entidad -> tabla. Sin match, la tabla es el nombre de la
      - {rule_id: <RULE-ORM-ENT-…>, pattern: <regex con (?P<entity>…) y (?P<target>…)>,
         default_table: entity_name | entity_snake | none}   # qué asumir si la anotación no da nombre
    repository_entity:                  # repositorio/cliente -> entidad (JpaRepository<Owner, …>,
      - {rule_id: <RULE-ORM-REPO-…>, pattern: <regex con (?P<repo>…) y (?P<entity>…)>}   # prisma.owner)
    access:                             # llamada -> escritura o lectura sobre el repositorio/cliente
      - {rule_id: <RULE-ORM-W-…>, edge_kind: writes, pattern: <regex con (?P<repo>…) o (?P<entity>…)>}
      - {rule_id: <RULE-ORM-R-…>, edge_kind: reads,  pattern: <regex con (?P<repo>…) o (?P<entity>…)>}
    # Resolución (MAP 4b.2b): access.repo -> el TIPO declarado de esa variable en el mismo archivo
    # (`private final OwnerRepository owners;`) -> repository_entity -> entity_table -> unidad de
    # datos de 4b.1. Cada salto cita archivo:línea; si un salto no resuelve, la arista se descarta
    # CONTANDO (hallazgo `orm_sin_resolver`), nunca se inventa la tabla.

# — DIALECTO (v3, opcional). Orden de autoridad: lo DECLARADO gana a lo inferido —
dialect_declared_by:                    # evidencia dura: el motor que el proyecto declara
  - {source: manifest_dependency, pattern: <regex con grupo (?P<dialect>…)>}
  - {source: file, path: <archivo>, pattern: <regex con grupo (?P<dialect>…)>}
# Si alguna de estas resuelve, ESE es el dialecto de los archivos del sub-root, y no se
# cuentan marcas. Un proyecto que declara `dbt-bigquery` en su manifest ES BigQuery, por
# más que su SQL use sintaxis que otro motor comparte. Contar marcas primero dio 71% de
# archivos sin dialecto y 17% con el motor equivocado (cal-itp, 2026-08-30), y un dialecto
# mal atribuido aplica los patrones de otro motor: el error se propaga a las aristas.

dialect_detection:
  - dialect: <tsql | mysql | postgres | bigquery | snowflake | oracle | spark_sql>
    markers: [<regex>…]                 # el dialecto con más marcas gana; empate → unknown
    path_hints: [<regex>…]              # desempate por RUTA cuando el contenido calla: una plantilla
                                        # de INSERT no trae DDL, y un marcador ambiguo la manda al
                                        # dialecto equivocado (71 de 77 archivos MySQL, DWH 2026-08-29).
                                        # Solo desempata; nunca gana contra marcas del contenido
    external_excludes: [<regex>…]       # nombres que NO son fuentes externas aunque no estén en el repo:
                                        # catálogo del motor (sys.*, INFORMATION_SCHEMA.*). Sin esto, 16
                                        # de 18 external_sources fueron objetos del motor (WWI, 2026-08-29)

# — DISCOVER_HINTS: señales para la fase cognitiva (opcional) —
discover_hints:
  dependency_manifests: [<archivo>…]    # archivos que DISCOVER parsea para dependencias
  dynamic_dispatch_signals: [<regex>…]  # patrones que sugieren dispatch dinámico

# — MAP_HINTS: patrones de enumeración de command kinds para MAP Fase 1 (opcional) —
# MAP lee estas secciones para enumerar comandos no-HTTP sin hardcodear sintaxis de stack.
# Ausencia de map_hints → MAP degrada a cognición bajo HVP (igual que unknown_stack).
map_hints:
  cli_patterns:                         # command_kind: cli — puntos de entrada CLI
    - rule_id: <MAP-CLI-…>              # identificador único dentro del perfil
      pattern: <regex>                  # patrón de detección en source
      confidence: high | medium | low   # confianza de clasificación
      notes: <texto libre — opcional>
  worker_patterns:                      # command_kind: worker — background workers
    - rule_id: <MAP-WRK-…>
      pattern: <regex>
      confidence: high | medium | low
      notes: <texto libre — opcional>
  scheduled_patterns:                   # command_kind: scheduled — tareas programadas / cron
    - rule_id: <MAP-SCH-…>
      pattern: <regex>
      confidence: high | medium | low
      notes: <texto libre — opcional>

notes: <texto libre — alcance y limitaciones conocidas del perfil>
```

**Semántica de todo `pattern` (2026-09-06).** Expresión regular de Python (`re`), aplicada con
`re.M` sobre el **texto entero del archivo** (o de las celdas de un `.ipynb`, ver `celdas.py`):
`\s*` cruza renglón, y las reglas que lo usan a propósito —`Task(\s*description=`, la cadena
`spark.read…load`, un `MERGE` de varias líneas— **no existen para un `grep` línea por línea**.
El ejecutor no elige el motor: `python ~/.claude/nexus/tools/reglas.py <profile_id> <repo>
[--seccion …] [--json]` aplica cada regla del perfil y devuelve `archivo:línea`
(`archivo:celda N:línea` en notebooks), respetando `applies_to`, `scan_extensions` y las
exclusiones de INVENTORY. Medido: EXTRACT hizo halt en crewAI-examples porque el ejecutor aplicó
`Task\(\s*description=` con grep y no vio el kwarg en la línea siguiente.

### 2.1 v3: por qué existe y qué garantiza

**Compatibilidad.** `state_rules`, `data_rules` y `dialect_detection` son OPCIONALES: un perfil v2 sin
ellas sigue siendo válido y se comporta igual que antes. Un perfil que las declara sube su
`profile_schema_version` a 3. Ningún consumidor puede exigirlas.

**Por qué.** Medido sobre tres data warehouses reales (un DWH de emergencias con plantillas SQL y
Airflow, CalData con dbt sobre Snowflake, WideWorldImporters con T-SQL y SSIS; `EVAL_cobertura-de-stacks.md`
§7): en los tres, la fase cognitiva IDENTIFICÓ tablas, claves foráneas, SCD2 y linaje, y en los tres el
contrato no tenía dónde recibirlo, así que cada ejecutor inventó su propia sección con calidad desigual
(tablas de staging marcadas como SCD2, aristas sin `archivo:línea`, conteos contradictorios) y no
reproducible por otro ejecutor. Lo que un perfil sí gobernaba (los DAGs, vía `map_hints`) salió
`EXPLICITA` y reproducible. La diferencia no era de capacidad: era de contrato.

**Qué garantiza cada regla nueva:**

| Regla | Responde | Sin ella |
|---|---|---|
| `state_rules` | qué tablas, vistas, procedimientos y modelos existen, y cuáles versionan (SCD2) | las tablas son `kind: file`, `understanding: unknown`, y el activo central del proyecto no está modelado |
| `data_rules.lineage_rules` | qué alimenta una tabla, quién la consume, qué se rompe si cambia una columna | la única arista disponible es de módulo a módulo; el impacto no baja a la tabla |
| `data_rules.template_rules` | una plantilla parametrizada es N ejecuciones, una por esquema o región | N instancias reales se cuentan como una, o como ninguna |
| `dialect_detection` | qué patrones aplicar en un repo con varios motores | los patrones de un motor se aplican a archivos de otro |

**Los comentarios no declaran nada.** Antes de aplicar cualquier `state_rule` o `lineage_rule` se
descarta el texto comentado (`--` hasta fin de línea, `/* */`, `#` donde el dialecto lo use). Sin esto,
un comentario como `-- Create procedure that populates ...` produce la unidad `DATA:that` y marca su
archivo como `handler` (medido en WWI, 2026-08-29). Un patrón que matchea dentro de un comentario es un
falso positivo silencioso: nadie lo revisa porque el artefacto se ve bien.

**Disciplina de grado (no se relaja).** Una unidad o arista producida por estas reglas es `EXPLICITA`
solo si la regla la deriva mecánicamente de una declaración del código (un `CREATE TABLE`, un
`FOREIGN KEY`, un `ref()`), con `archivo:línea`. Lo que dependa de configuración fuera del repo (el
valor de una variable, el número de esquemas de una plantilla) queda `HIPOTESIS`, como siempre.

---

`endpoint_rules` reemplaza las reglas `RULE-EP-*` que en v1.0.0 estaban hardcodeadas en
`nexus-inventory`. `module_markers` reemplaza el `__init__.py` hardcodeado.

---

## 3. El registry

```
~/.claude/nexus/stack_profiles/
  python-fastapi.yaml
  python-flask.yaml
  node-express.yaml
  <stack-nuevo>.yaml       # extensible
```

El índice del registry (`_index.yaml`) declara dos cosas: los perfiles instalados y, desde
2026-08-29, `unprofiled_families`: **las familias que NEXUS reconoce y NO sabe modelar** (paquetes
SSIS, notebooks, Prefect, Dagster, Spark, migraciones, capa semántica de BI, suites de calidad,
linaje externo, ETL gráfico, motores sin dialecto). INVENTORY las busca (paso 2.3b) y reporta las
que encuentre en la parte 3 de su Tarjeta, con la consecuencia declarada. No cambian ningún `kind`
ni bloquean nada. Existen porque un repo con paquetes SSIS se inventaría completo, el gate da 1.00
y el usuario cree que NEXUS los miró: **un hueco declarado deja decidir, uno silencioso hace creer.**
Agregar un perfil para una familia es quitar su entrada de esa lista.

El registry es **framework knowledge** — global, viaja entre proyectos, vive fuera de
cualquier `<repo>/.nexus/`. Agregar o modificar un perfil cae bajo `framework_authority`
(CORE §3): es decisión explícita del architect. `nexus-health` valida que cada perfil
parsee y cumpla este contrato.

---

## 4. Selección de perfil

INVENTORY, en pre-fase, selecciona de forma **determinista** — matching mecánico, sin
razonamiento cognitivo, compatible con el mandato de la Capa 1:

1. Enumerar los `detection.manifest_files` presentes en el repo root **y en sus sub-roots**:
   la raíz es profundidad 0 y se barren directorios de profundidad 1 y 2, saltando las
   exclusiones built-in de INVENTORY 1.1 (fuente única; este contrato no las repite).
   Cada match registra en qué sub-root ocurrió (`matched_in`: lista, el más cercano a la
   raíz primero; a igual profundidad, orden alfabético). Motivo: un monorepo con la app en `api/` y la raíz vacía quedaba
   `unknown_stack` aunque el perfil existiera (medido el 2026-08-28 sobre un data
   warehouse: la API FastAPI fue vista e ignorada).
2. Confirmación. Cuentan las secciones de dependencias de runtime, dev y opcionales del
   manifest (en `pyproject.toml`: `[project].dependencies`, `optional-dependencies`,
   `dependency-groups`, `tool.poetry.*`; NO `[build-system].requires`); el nombre se
   compara exacto, sin prefijos. Todo grep de firmas respeta las mismas exclusiones que el
   barrido del árbol (INVENTORY 1.1 y 1.1b).
   **Dónde se buscan las firmas (2026-09-07).** En los archivos de `language_extensions`
   **más los de `data_rules.scan_extensions`**, y estos últimos por su contenido real: un
   `.ipynb` se lee con `nexus/tools/celdas.py`, nunca como JSON. Un perfil que declara
   `.ipynb` en `scan_extensions` está diciendo *"mi código también vive ahí"*, y buscar su
   firma solo en `.py` lo deja sin confirmar. Medido el 2026-09-07 sobre delta-examples
   (87 notebooks, 1 `.py`): 22 notebooks importan `pyspark` y `python-pyspark` NO confirmó,
   así que sus reglas de linaje no se aplicaron a un repo que es Spark de punta a punta.
   Es el caso normal de dos de los seis roles del equipo, no una rareza.
   - `composition: base` o `primary`: confirma por manifest. Un perfil cuyo manifest
     matchea confirma con `manifest_dependency_names` **y**, si el perfil también declara
     `signature_patterns`, con al menos una firma en el código acotado al sub-root de ese
     manifest: la dependencia dice que el paquete está instalado, la firma dice que se usa.
     Con una sola de las dos listas declarada, esa basta. Ambas vacías (caso del base): la
     presencia del manifest basta. Motivo (fase G, 2026-09-05): `python-fastapi` se aplicó a
     un repo que traía `fastapi` en `requirements.txt` y no lo importaba en ningún archivo —
     un perfil aplicado por error trae `endpoint_rules` que no encuentran nada y deja al
     inventario creyendo que ya clasificó.
   - `composition: additive`: describe un USO dentro del código del lenguaje, no un
     sub-proyecto desplegable, así que confirma por `manifest_dependency_names` en
     cualquier manifest enumerado **o** por `signature_patterns` sobre todos los archivos
     de las `language_extensions` del lenguaje, en todo el repo; `matched_in` = por cada
     archivo con firma, su ancestro más profundo de profundidad <= 2 (sin duplicados);
     si confirmó solo por dependencia, el sub-root de ese manifest. Motivo: Airflow con el
     core provisto por la imagen Docker y solo providers en `requirements.txt`, y los
     DAGs en un directorio sin manifest, no confirmaba por manifest (medido el
     2026-08-28); la evidencia de que se usa un orquestador son sus DAGs.
3. **Composición por lenguaje.** Por cada lenguaje con perfiles confirmados se aplica UN
   perfil **primario** más TODOS los **aditivos** confirmados:
   - `composition: primary` (o campo omitido): candidatos a primario; si hay varios
     confirmados, gana el `detection.priority` más alto.
   - `composition: base`: primario de respaldo. Se aplica solo si ningún `primary` del
     mismo lenguaje confirmó. Trae extensiones, `module_markers` y hints genéricos; no
     trae `endpoint_rules`. Un base con `manifest_files: []` confirma de dos maneras, y basta
     una: **por presencia de archivos** de sus `language_extensions`, al menos
     `detection.min_files` (default 1); **o por señal de ruta**, al menos
     `detection.path_signals_min_files` (default 1) de esos archivos cuya ruta relativa contiene
     alguno de `detection.path_signals`. La primera es la única vía para lenguajes sin
     manifiesto, como SQL, donde un data warehouse entero puede no declarar ninguna dependencia
     (medido en WideWorldImporters, 2026-08-29). La segunda existe porque un backend con ORM
     declara su base entera en UNA migración (`db/migration/V1__create_tables.sql`: 7 tablas,
     spring_rw, 2026-09-05) y con `min_files: 3` quedaba sin perfil y sin una sola unidad de
     datos; bajar `min_files` a 1 habría hecho perfil a cualquier repo con un `.sql` suelto.
     `matched_in`: por presencia, los directorios de profundidad <= 2 que contienen esos
     archivos, mismo criterio que un aditivo por firma (no el ancestro común, que para 419
     archivos sería un solo directorio sin información); por señal de ruta, el directorio que
     contiene la señal.
   - `composition: additive`: nunca compite por primario. Agrega **todas** sus reglas a las del
     primario: `endpoint_rules`, `generated_patterns`, `discover_hints`, `map_hints` y, si las
     declara, `state_rules`, `data_rules` y `dialect_detection`. En conflicto de
     `language_extensions` o `module_markers`, gana el primario. Un aditivo cuya capacidad ENTERA
     vive en v3 es el caso normal, no la excepción: `dbt` no aporta un solo `endpoint_rule` y es
     quien hace explícito el linaje (si esta lista omitiera v3, ese perfil no aportaría nada).
   Sin esta regla, framework + orquestador + worker del mismo lenguaje no podían coexistir
   (un solo perfil por lenguaje) y "cobertura del espacio" era imposible por composición.
4. El/los perfil(es) seleccionado(s) se registran, primario primero y aditivos después, con
   **esta forma y no otra** en `inventory.yaml#stack_profiles_applied[]`:
   ```yaml
   stack_profiles_applied:
     - profile_id: sql
       matched_in: [src/main/resources/db]
       basis: path_signal          # dependency | signature | presence | path_signal | override
   ```
   `_state.yaml#stack_profiles_applied[]` y `registry_of_projects.yaml` llevan **solo la lista de
   `profile_id`** (strings): el lector del índice los espera así (`lectura.rs#ProyectoRegistrado`).
   Si DISCOVER los copia a `project.yaml#stack_profiles[]`, usa la forma de objetos. Medido el
   2026-09-06 (VER-spring_petclinic-003): con la forma escrita como «lista» la skill escribió
   `- sql` y `matched_in`, que este contrato manda cuatro veces, no tuvo dónde caer. El lector del
   índice acepta ambas formas (`PerfilFlexible`), así que un inventario anterior sigue legible.

DISCOVER, después, **refina**: confirma el framework exacto, detecta dispatch dinámico,
y puede escalar si la evidencia contradice la selección mecánica de INVENTORY.

---

## 5. Polyglot

Manifests de más de un lenguaje → más de un perfil. NEXUS **no aborta**: carga todos
los perfiles que matchean y los aplica por sus `language_extensions`. El
`coverage_view.scope` (CORE §15) refleja el alcance: `full`, `<profile_id>_subset` o
`polyglot`. Ningún componente queda sin declarar — lo no modelado va con `modeled: false`.

---

## 6. Stack sin perfil — degradación cognitiva

Si ningún perfil matchea, NEXUS **no se rinde**: degrada a comprensión cognitiva
(CORE §1.2 modo 2, §20.5). INVENTORY produce el inventario a nivel `file` (enumeración
mecánica — nunca falla en seco); DISCOVER intenta identificar los conceptos del UOM por
evidencia estructural, bajo el HVP — lo así detectado queda `INFERIDA` / `HIPOTESIS`,
nunca `EXPLICITA`. Solo si la cognición no resuelve un punto crítico, DISCOVER halt
`unsupported_stack` y escala al architect (perfil nuevo o input).

La detección cognitiva **no es exclusiva de los stacks sin perfil.** Ciertos idioms —
la concurrencia (goroutines, threads, `async`), el cableado dinámico de dependencias —
no se capturan con regex ni siquiera en un stack conocido. Por eso un perfil declara
`discover_hints.dynamic_dispatch_signals` como pistas, pero la resolución final de esos
idioms es cognitiva. El perfil es el camino rápido y barato; la cognición es la red
universal — ambos son de primera clase.

---

## 7. Perfiles incluidos (composición desde 2026-08-28; schema v3 desde 2026-08-29)

| profile_id | language | framework | composition | manifest principal |
|---|---|---|---|---|
| `python` | python | null | base | `requirements.txt` / `pyproject.toml` / `setup.py` / `Pipfile` (2026-08-28) |
| `python-fastapi` | python | fastapi | primary | `requirements.txt` / `pyproject.toml` / `Pipfile` |
| `python-flask` | python | flask | primary | `requirements.txt` / `pyproject.toml` / `Pipfile` |
| `python-airflow` | python | airflow | additive | `requirements.txt` / `pyproject.toml` con `apache-airflow` (2026-08-28) |
| `node-express` | javascript | express | primary | `package.json` |
| `sql` | sql | null | base | ninguno: confirma por presencia de archivos (`min_files`, 2026-08-29) o por señal de ruta (`path_signals`, 2026-09-05) |
| `dbt` | sql | dbt | additive | `dbt_project.yml` o dependencia `dbt-*` (2026-08-29) |
| `orm-jpa` | java | jpa | additive | `pom.xml` / `build.gradle` con `spring-boot-starter-data-jpa` o `hibernate` (2026-09-06) |
| `orm-prisma` | typescript | prisma | additive | `package.json` con `@prisma/client` o `schema.prisma` (2026-09-06) |
| `python-crewai` | python | crewai | additive | `pyproject.toml` / `requirements.txt` con `crewai` (2026-09-06, Ola 1 de DESIGN_entrega-equipo.md) |
| `python-pyspark` | python | pyspark | additive | `requirements.txt` / `pyproject.toml` con `pyspark` o `delta-spark`, o firma `from pyspark` (2026-09-06, Ola 1) |
| `python-langchain` | python | langchain | additive | `pyproject.toml` / `requirements.txt` con `langchain*` o `langgraph`, o `langgraph.json` (2026-09-06, Ola 1) |
| `notebooks` | notebook | null | base | ninguno: presencia de `.ipynb` (`min_files: 1`); se lee por celdas con `nexus/tools/celdas.py` (2026-09-06, Ola 1) |
| `python-mcp` | python | mcp | additive | `pyproject.toml` / `requirements.txt` con `mcp` o `fastmcp` (2026-09-06, Ola 1) |
| `python-agents-otros` | python | agents-otros | additive | dependencia `pyautogen`/`autogen-agentchat`/`semantic-kernel`/`dspy` (2026-09-07, Ola 2) |
| `python-llamaindex` | python | llamaindex | additive | dependencia `llama-index` o `llama-index-core` (2026-09-07, Ola 2) |
| `python-ml` | python | ml | additive | dependencia `scikit-learn`/`torch`/`tensorflow`/`transformers`/`mlflow`/`optuna`/`xgboost`/`lightgbm` (2026-09-07, Ola 2) |
| `python-kafka` | python | kafka | additive | dependencia `kafka-python`/`confluent-kafka`/`aiokafka`/`pika`/`faststream` (2026-09-07, Ola 2) |
| `python-llm-clients` | python | llm-clients | additive | dependencia `openai`/`anthropic`/`google-genai`/`litellm`/`vertexai`/`azure-ai-inference`, o firma `boto3.client("bedrock-runtime")` (2026-09-07, Ola 2) |
| `nosql-vector` | python | nosql | additive | dependencia `pymongo`/`redis`/`elasticsearch`/`pinecone`/`weaviate-client`/`pymilvus`/`qdrant-client`/`chromadb`, o firma `boto3.resource("dynamodb")` (2026-09-06, Ola 1) |

Los perfiles `sql` y `dbt` son los primeros `profile_schema_version: 3`: declaran `state_rules` y
`data_rules` (§2.1); `orm-jpa`, `orm-prisma`, `python-crewai`, `python-pyspark`, `python-langchain`, `notebooks`, `python-mcp` y `nosql-vector` también son v3
(`orm_rules` en los ORM y en langchain, `lineage_rules` en los demás; `notebooks` declara `state_rules` y hereda el linaje
de `sql` y `python-pyspark` por `scan_extensions`). Los cinco de python y javascript anteriores siguen en v2 y son válidos tal cual.

---

## 8. Garantías

- **Cero hardcoding de stack en skills:** `nexus-health` falla si un SKILL.md contiene
  patrones de detección de un lenguaje (NEXUS-INV-006). Cubre INVENTORY, DISCOVER y MAP.
- **Extensible sin tocar código:** un stack nuevo es un archivo de perfil. Soporte CLI/
  workers/scheduled para un stack nuevo = agregar `map_hints` al perfil, nunca modificar
  `nexus-map`.
- **Detección determinista:** la selección por manifest es mecánica y reproducible —
  INVENTORY no razona sobre el stack.
- **Falla honesta:** sin perfil que matchee, NEXUS declara `unsupported_stack`, nunca
  produce un inventario confiado-pero-falso.
- **Polyglot sin aborto:** múltiples perfiles coexisten; el scope se declara explícito.
- **Degradación cognitiva de MAP:** si un perfil activo no declara `map_hints`, o si
  ningún perfil matchea, MAP degrada a cognición bajo HVP — enumera CLI/workers/scheduled
  por evidencia estructural; resultados quedan `INFERIDA`/`HIPOTESIS`.
- **Las unidades de estado y el linaje son capacidad, no improvisación (v3):** un perfil con
  `state_rules` y `data_rules` produce unidades y aristas con `rule_id` y `archivo:línea`,
  reproducibles entre ejecutores. Sin ellas, MAP degrada a cognición y lo detectado queda
  `INFERIDA` fuera de la fórmula del esqueleto: la respuesta puede ser correcta, pero no es del
  framework.
