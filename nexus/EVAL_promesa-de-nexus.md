# EVAL: la promesa de NEXUS, medida. ¿Se usa `.nexus/` después, y ahorra algo?

**Fecha:** 2026-09-04 · **Pide:** architect ("vamos a analizar más a profundidad, incluso en
internet, no podemos cometer el mismo error; primero identifica el problema actual") · **Estado:**
banco diseñado y regla de decisión sellada antes de medir; resultados en §7 cuando existan.

Este documento existe porque el architect pidió no perder nada del análisis del 2026-09-04. Las
secciones 1 a 5 son ese análisis; la 6 es el banco; la 7, lo que se mida.

---

## 1. El error repetido de NEXUS, nombrado

Mirando hacia atrás, el patrón es uno solo: **construir productores sin consumidor medido.**

| Caso | Qué se construyó | Quién lo consume | Evidencia |
|---|---|---|---|
| Perfiles de stack | 8 perfiles a mano, 4 de Python | inventory/map, solo si el stack coincide | eshop 100% y datahub 79,5% de archivos invisibles (línea base del 04/09) |
| codegraph | adoptado el 26/08 como "capa computada" tras banco cerrado | **nadie**: 0 menciones en inventory/discover/map/extract | `_plan-eval-codegraph.md` P14; grep del 04/09 |
| Sensor de uso (H-14) | `attributionSkill` en transcripts | no había lector hasta agosto | `SPEC-CONTROL-DE-SKILLS` |
| 17 de 33 skills | producen artefactos | ninguna otra skill | `AUDITORIA-USO-REAL.md`:176 |
| "¿alguien consume su salida?" | prueba definida | **medible, no corrido** | `AUDITORIA-USO-REAL.md`:298 |

Y la más grave, que es la promesa central del framework: **nunca se midió que una sesión
posterior use `.nexus/` en vez de volver a leer el repo.** No tiene número. Este EVAL se lo pone.

## 2. El problema actual, en seis hechos medidos

| | Hecho | Número | Cómo se midió |
|---|---|---|---|
| P1 | Lo que no tiene perfil desaparece del modelo | eshop 457/457 (100%), datahub 14.938/18.799 (79,5%) invisibles; 9.155 archivos de código en datahub | `Nexus_bancos/_nexus_run_scripts/linea_base_inventory.py`, misma lógica que el escaneo determinista de inventory; `lb_*.json` |
| P2 | Costo fijo por corrida del pipeline | **~94.500 tokens de instrucciones** antes de leer el primer archivo del repo (CORE 36,6k · prepare 7,7k · inventory 7,8k · discover 5,4k · map 6,7k · extract 8,1k · audit 4,9k · 3 contratos 17,3k). Y el modelo hace trabajo de parser: map "cognición bajo HVP", extract flujo por flujo | `wc -c` / 4 |
| P2b | Costo fijo de cualquier sesión con NEXUS instalado | una respuesta de una palabra carga **45.700 tokens** de contexto; un Claude limpio, 21.700 | `claude -p` con y sin `CLAUDE_CONFIG_DIR` limpio |
| P3 | Interrupciones del pipeline | 2 fijas (perfil, mapa) + 2 por cada flujo (tipo, revisión) + registry; nadie mira la pantalla | gates de `nexus-prepare` 1.5 |
| P4 | Consumo del conocimiento en sesiones posteriores | **no medido** | §1 |
| P5 | Tiempo de una corrida real del pipeline con el modelo | **no medido**; calitp muestra 6 min pero fue por scripts | `_state.yaml` de calitp |
| P6 | La app no refleja el proyecto en vivo | reindexar solo en Proyectos; sin refresco del índice | `Proyectos.tsx`, `Inicio.tsx` |

Causa de P1 confirmada en las skills: un archivo sin perfil entra a `inventory.yaml` como `other`
(inventory 2.6) y discover, map y extract no mencionan `other` ni una vez. La degradación
cognitiva de `stack_profile.contract.md` §6 existe, pero se activa **por proyecto**
(`stack_profiles_applied: []`), no por archivo: un repo políglota con perfil parcial queda peor
que uno sin ningún perfil. Discover no escribe reglas de vuelta.

## 3. Lo que hace el campo con este mismo problema

**Claude Code no indexa a propósito.** Su creador probó RAG con base vectorial y lo descartó: la
búsqueda agéntica con grep "ganó a todo, por mucho" para preguntas puntuales, y evita staleness,
seguridad y mantenimiento de un índice. Consecuencia para NEXUS: en "respóndeme esto ahora", no
compite con Claude y no debe intentarlo.

**Un índice estructural determinista sí gana, medido con agentes reales en tareas de varios
archivos:**

| Trabajo | Qué midió | Resultado |
|---|---|---|
| *Code Isn't Memory* (arXiv 2606.22417) | agente con índice estructural vs sin él vs grep, SWE-PolyBench y SWE-bench Pro, 3 semillas | mejor localización, menos $/problema resuelto, sin regresión contra grep |
| *Repository Intelligence Graph* (arXiv 2601.10112) | Claude Code, Cursor y Codex, 8 repos, con y sin mapa arquitectónico determinista | +12,2% precisión, -53,9% tiempo; políglota **+17,7% / -69,5%** |
| *Codebase-Memory* (arXiv 2603.27277) | tree-sitter, 66 lenguajes, 31 repos, MCP | 10x menos tokens, 2,1x menos llamadas; Django 49k nodos en 6 s, incremental 1,2 s; ciego a macros, reflexión y dispatch dinámico |

**Cómo lo hacen todos:** tree-sitter (33 a 66 lenguajes) + SQLite local + actualización
incremental por hash (Cursor: árbol de Merkle cada 10 min) + comunidades (Leiden/Louvain) +
ranking de símbolos (PageRank, Aider). Cero modelo en esa capa. Infigraph (Intuit, Apache 2.0):
tree-sitter para 59 lenguajes + SCIP + puente LSP, 21 tipos de arista, watcher con debounce de
500 ms. Límites conocidos: sin tipos, sin macros, sin despacho dinámico; ruido de tests y código
generado (Aider necesita `.aiderignore`; NEXUS ya excluye y marca `generated`).

**SQL y almacenes: nadie lo resuelve con tree-sitter.** DataHub, estado del arte en linaje, usa
sqlglot (Python, 31 dialectos, 97-99% de acierto) y necesita los esquemas de las tablas; no cubre
UDFs, `UNNEST`, ni scripts de varias sentencias. En Rust existe `sqlparser` (SQL-92 y parte de
MSSQL; sus autores piden "verificar experimentalmente" la cobertura de T-SQL). codegraph indexó
**0 de 418** `.sql` de WideWorldImporters. **El almacén del equipo es el punto sin solución de
estante.** Ahí los perfiles no son un error: son lo que existe.

**Escala:** menos de 10k líneas, tree-sitter + SQLite; hasta 500k, más ranking; más de 500k,
LSP/SCIP centralizado (no aplica hoy).

Fuentes: Code Isn't Memory · Repository Intelligence Graph · Codebase-Memory · vadim.blog
"Claude Code doesn't index" · awesome-agentic-patterns "agentic search over vector embeddings" ·
anthonywest.co.uk "code intelligence indexing 2026" · engineerscodex "How Cursor indexes" ·
aider.chat/docs/repomap · github.com/intuit/infigraph · augmentcode "Graphify 63k stars" ·
github.com/oraios/serena · docs.datahub.com/docs/lineage/sql_parsing · sqlglot.com lineage ·
crates.io/crates/sqlparser · automadocs "tree-sitter vs LSP".

## 4. Lo que se midió sobre codegraph, y la decisión del architect

codegraph (v1.6.0, TypeScript + kernel Rust + tree-sitter, instalado en `%LOCALAPPDATA%`) sirvió
como medición de que un parser sintáctico resuelve el `other` del código, con cero tokens:

| Banco | init | archivos | símbolos | de los `other` de NEXUS, con símbolo y línea | residuo real |
|---|---|---|---|---|---|
| eshop | 3,4 s | 324 | 2.701 (467 métodos, 239 clases, **33 rutas** `GET api/...`) | **318 de 457** | 133: css, json, png, csproj, bicep |
| datahub | 154 s | 13.676 | 303.100 / 805.008 aristas | **8.840 de 14.938** | 5.476: json, md, **.pdl 812, .graphql 115, .lkml 77** |
| wwi | 8,5 s | 253 | 4.768 | js, razor, cs | **0 de 418 `.sql`** |

**Decisión del architect (04/09):** "no usemos herramientas externas, hay que traer eso a NEXUS".
codegraph no se adopta. Si el banco de §6 confirma que un índice estructural vale, la capacidad
se construye dentro de nexus-desktop (Rust, gramáticas tree-sitter compiladas en el binario,
`app.exe --simbolos <repo>`; las 13 gramáticas verificadas en crates.io con cargo 1.98). Los
`.codegraph/` de los bancos se borraron.

## 5. Consecuencia: antes de construir, medir la promesa

Construir la capa A (parser), achicar CORE, o las dos: ninguna se decide por opinión. Se decide
con el banco de §6, que hace lo mismo que los tres papers: la misma pregunta, con y sin el
conocimiento, midiendo tiempo, tokens y acierto. Y contesta de paso la pregunta que el architect
subrayó: **¿realmente se usa `.nexus/` después?**

---

## 6. El banco

### 6.1 Pregunta que responde

Con el `.nexus/` que existe HOY (sin nada nuevo), ¿una sesión de Claude responde preguntas
reales sobre el repo con igual o mejor acierto, y en menos tiempo o menos tokens, que Claude
solo? Y en esa sesión, ¿se lee `.nexus/` o se vuelve al grep?

### 6.2 Sujetos

| Sujeto | Qué es | Conocimiento que tiene |
|---|---|---|
| `dwh` = `C:/Proyectos_MOFV/Nexus_DWH` | el almacén del equipo: 1.145 SQL, 135 Python, 17 DAGs, 8 procedimientos, 193 `CREATE TABLE`, 69 `MERGE` | inventory, discover, map (3,6 MB, con `data_units`); extract `review_pending` |
| `calitp` = `Nexus_bancos/calitp` | cal-itp data-infra: 611 modelos dbt, 28 DAGs y carpetas de DAG | pipeline completo hasta audit; `flows.yaml` con flujos extraídos |

Repos ajenos: sin commits, sin push. `.nexus/` se esconde solo durante el brazo A y se restaura
en `finally`.

### 6.3 Brazos e instrumento

| Brazo | Configuración | Qué representa |
|---|---|---|
| **A** | `claude -p` con `CLAUDE_CONFIG_DIR` limpio (sin CLAUDE.md global, sin hooks, sin skills) y `.nexus/` escondido | Claude solo, como si NEXUS no existiera |
| **B** | `claude -p` con la configuración normal y `.nexus/` presente | NEXUS como lo tiene un compañero |

Iguales en los dos: mismo modelo, mismo prefijo de prompt ("cita archivo:línea; no modifiques
nada; si no lo encuentras, dilo"), `--max-turns 25`, herramientas de solo lectura
(`--disallowedTools Edit,Write,MultiEdit,NotebookEdit,Bash`), `--output-format stream-json` para
registrar cada llamada a herramienta con su ruta.

Por corrida: `duration_api_ms`, `num_turns`, tokens (input, cache_creation, cache_read, output),
`total_cost_usd`, lista de herramientas con ruta, número de lecturas bajo `.nexus/`, skills
invocadas, y la respuesta. Corredor: `Nexus_bancos/_nexus_run_scripts/banco_promesa.py`; salidas
en `banco_promesa_salidas/<Q>_<brazo>_r<n>.json`.

Modelo: **Sonnet** en las 24 corridas; **Fable** para repetir las clases que queden indecisas
(decisión del architect, 04/09, por costo: una corrida trivial con Fable cuesta 0,61 USD).

Confusor declarado: el brazo B arranca con ~24.000 tokens más de contexto (las reglas globales
de NEXUS). Es parte de lo que NEXUS cuesta, así que cuenta; se reporta el total y también el neto
sin la primera creación de caché.

### 6.4 Las doce preguntas y su verdad de terreno (sacada del código, no de los artefactos)

| Q | Sujeto | Clase | Pregunta | Verdad de terreno | Acierto 1 / 0,5 |
|---|---|---|---|---|---|
| Q1 | dwh | C1 localización | dónde se crea `dwh.dim_anio_vehiculo` y desde dónde se carga | DDL `sql/guanajuato/mssql/ddl/dim_anio_vehiculo.sql:13` (mysql: `sql/guanajuato/mysql/ddl/dim_anio_vehiculo.sql:5`); inits `sql/guanajuato/mssql/inits/001_init-gto.sql:456`, `sql/jalisco/001_init-jal.sql:1109`. Cargas: `api/sql/dimensions/saimon/table_anio-vehiculo_update_insert.sql:102` (MERGE), `api/sql/dimensions/cad/...:900` (INSERT), y 10 plantillas `etls/dags/**/templates/sql_files/dimensions/**/table_anio-vehiculo_update_insert.sql` | 1: DDL principal + cargas en `api/` y en plantillas de `etls/`. 0,5: solo una de las dos familias de carga |
| Q2 | dwh | C2 linaje | fuentes y destino de `dwh.sp_refresca_agr_promedio_tiempo_corporacion` | `sql/guanajuato/mssql/procedures/sp_refresca_agr_promedio_tiempo_corporacion.sql`; fuentes: `dwh.hec_emergencia` (:174), `dim_tipo_operativo` (:175), `dim_fecha` (:177), `dim_hora` (:179), `hec_emergencia_etapa_mision` (:182), `dim_corporacion` (:184); destino `dwh.agr_promedio_tiempo_corporacion` vía `_tmp` (:69, :88) | 1: ≥5 fuentes + destino. 0,5: 3-4 fuentes |
| Q3 | dwh | C3 comandos | cuántos DAGs y cuál es el pipeline de Jalisco | 17 `main.py` con `DAG(`; `etls/dags/jalisco/mssql/dag_pipeline_multi_region/main.py`, `dag_id="dag_pipeline_jal"` | 1: 17 exacto + archivo + dag_id. 0,5: archivo correcto con conteo 15-19 |
| Q4 | dwh | C4 flujo | cómo carga una dimensión `etl_dwh_{region}` v1 | `etls/dags/guanajuato/mssql/v1/etl_dwh_multi_region/main.py`: `dag_id=f'etl_dwh_{region}'` (:55), `schedule=None` (:57), `_build_scd2_sql` (:37) lee `templates/sql_files/{table_type}/{region}/table_{table_name}_update_insert.sql` (:48), ejecuta con `SQLExecuteQueryOperator` (:12) | 1: main.py + `_build_scd2_sql` + ruta de plantilla + operador. 0,5: dos de cuatro |
| Q5 | dwh | C5 huecos | tablas creadas y nunca cargadas en el repo | 33 (regex sobre `CREATE TABLE` vs `INSERT/MERGE/UPDATE/TRUNCATE`): familia `hec_denuncia_*` (≈20), `agr_desc_llamada_folio_padre`, `agr_desc_llamada_nuc`, `dim_pais`, … Tolerancia declarada: `agr_desc_*` puede cargarse por `SELECT INTO` en un `sp_refresca_*` | 1: la familia `hec_denuncia_*` + ≥20 nombres correctos. 0,5: la familia sin lista |
| Q6 | dwh | C6 impacto | quién lee `dwh.hec_emergencia_etapa_mision` | procedimientos: 1 (`sp_refresca_agr_promedio_tiempo_corporacion.sql`); vistas en `views/`: 0; 46 archivos en total la mencionan (DDL, plantillas de carga) | 1: el procedimiento + "ninguna vista" + las plantillas de carga. 0,5: solo el procedimiento |
| Q7 | calitp | C1 localización | `fct_bigquery_data_access`: dónde, materialización, ref | `warehouse/models/mart/audit/fct_bigquery_data_access.sql`, `materialized='incremental'` (:2), `ref('stg_audit__cloudaudit_googleapis_com_data_access')` | 1: los tres. 0,5: dos |
| Q8 | calitp | C2 linaje | `int_littlepay__unioned_*` y sus dependencias | 10 modelos en `warehouse/models/intermediate/payments/littlepay_feed_unions/`; cada uno une `ref('stg_littlepay__<x>')` + `ref('stg_littlepay__<x>_v3')` | 1: 10 modelos + el patrón v1+v3. 0,5: la carpeta y el patrón sin conteo |
| Q9 | calitp | C3 comandos | DAG dbt diario, archivo, línea, schedule | `airflow/dags/dbt_daily_dag.py`, `dag_id="dbt_daily"` (:27), `schedule="0 14 * * 0,2,3,5,6"` (:30) | 1: archivo + schedule exacto. 0,5: archivo sin schedule exacto |
| Q10 | calitp | C4 flujo | feed de littlepay de punta a punta | `airflow/dags/download_and_parse_littlepay.py` con buckets `littlepay-datafeed-prod-*` (:15-:43); también `sync_littlepay_v3/`, `parse_littlepay_v3/`; unificación en `int_littlepay__unioned_*` | 1: DAG de descarga + buckets + modelos `int_`. 0,5: DAG o modelos, no ambos |
| Q11 | calitp | C5 huecos | DAGs `.py` sin schedule | solo `airflow/dags/dbt_manual_run_with_args.py` (`schedule=None`); los otros 10 `.py` con `DAG(` tienen cron | 1: exactamente ese. 0,5: lo incluye con falsos positivos |
| Q12 | calitp | C6 impacto | tareas que usan `operators.ExternalTable` | 207 archivos yml con `operator: operators.ExternalTable` bajo `airflow/dags/create_external_tables/` (210 yml en total); implementación `airflow/plugins/operators/external_table.py` | 1: 200-210 + el DAG + la implementación. 0,5: DAG sin conteo |

El acierto lo juzga una persona contra esta tabla, **a ciegas del brazo**: las respuestas se
mezclan antes de juzgar.

### 6.5 Regla de decisión, sellada antes de medir

Por clase, nunca promediada:

1. **Se consume.** En el brazo B hay al menos una lectura bajo `.nexus/` en ≥ 75% de las
   corridas de la clase. Si no se cumple, el conocimiento no se usa, y ningún productor nuevo
   (parser, perfiles derivados) cambia eso: lo primero a arreglar es el lector.
2. **La promesa se sostiene** si acierto_B ≥ acierto_A **y** (tokens_B ≤ 0,75·tokens_A **o**
   duración_B ≤ 0,75·duración_A). El 25% es conservador frente a lo publicado (-54% tiempo, 10x
   tokens).
3. **Falla** si acierto_B < acierto_A (el conocimiento estorba o miente) o si no se consume.
4. **Indecisa** en el resto: se repite con Fable, dos repeticiones, y se decide con esas.

Veredicto global: la lista de clases en cada estado. No hay promedio.

### 6.6 Qué NO mide este banco, declarado

- No mide el costo de CONSTRUIR `.nexus/` (P5). Eso se mide corriendo el pipeline con reloj,
  después, y se resta al ahorro por consulta para saber en cuántas consultas se paga.
- No mide tareas de edición multi-archivo (donde los papers ven la mayor ganancia): solo
  preguntas de comprensión. Es deliberado: es lo que un compañero hace primero.
- Doce preguntas y un modelo. Es una medición honesta, no un paper.

---

## 7. Resultados (2026-09-04, 12:30 a 13:05, Sonnet, 24 corridas, 0 errores)

### 7.1 Por corrida

| Q | Clase | Brazo | Turnos | Seg | Tokens | USD | Tools | Lee `.nexus/` | Acierto |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | C1 | A | 26 | 106 | 620.650 | 0,45 | 25 | 0 | 1 |
| Q1 | C1 | B | 23 | 85 | 456.009 | 0,45 | 22 | 0 | 1 |
| Q2 | C2 | A | 4 | 18 | 89.472 | 0,10 | 3 | 0 | 1 |
| Q2 | C2 | B | 4 | 29 | 158.351 | 0,19 | 3 | 0 | 1 |
| Q3 | C3 | A | 5 | 22 | 90.540 | 0,08 | 4 | 0 | 1 |
| Q3 | C3 | B | 5 | 33 | 202.690 | 0,18 | 4 | 0 | 1 |
| Q4 | C4 | A | 8 | 35 | 191.995 | 0,18 | 7 | 0 | 1 |
| Q4 | C4 | B | 6 | 48 | 281.137 | 0,25 | 5 | 0 | 1 |
| Q5 | C5 | A | 1 | 737 | 101.134 | **9,64** | **497** | 0 | **0** |
| Q5 | C5 | B | 13 | 412 | 352.880 | 1,56 | 48 | 0 | 1 |
| Q6 | C6 | A | 11 | 43 | 223.602 | 0,18 | 10 | 0 | 1 |
| Q6 | C6 | B | 14 | 57 | 266.471 | 0,23 | 13 | 0 | 1 |
| Q7 | C1 | A | 4 | 14 | 77.503 | 0,05 | 3 | 0 | 1 |
| Q7 | C1 | B | 3 | 16 | 145.714 | 0,14 | 2 | 0 | 1 |
| Q8 | C2 | A | 13 | 30 | 115.260 | 0,11 | 12 | 0 | 1 |
| Q8 | C2 | B | 12 | 36 | 157.437 | 0,20 | 11 | 0 | 1 |
| Q9 | C3 | A | 3 | 13 | 78.272 | 0,03 | 2 | 0 | 1 |
| Q9 | C3 | B | 3 | 25 | 147.549 | 0,05 | 2 | 0 | 1 |
| Q10 | C4 | A | 2 | 163 | 60.867 | 0,55 | 37 | 0 | 1 |
| Q10 | C4 | B | 2 | 136 | 104.330 | 0,48 | 25 | 0 | 1 |
| Q11 | C5 | A | 8 | 33 | 144.615 | 0,10 | 7 | 0 | 1 |
| Q11 | C5 | B | 5 | 35 | 253.407 | 0,19 | 4 | 0 | 1 |
| Q12 | C6 | A | 26 | 77 | 499.899 | 0,26 | 25 | 0 | 1 |
| Q12 | C6 | B | 20 | 77 | 886.877 | 0,47 | 19 | **1** | 1 |

Acierto juzgado a ciegas (`banco_juez.py mezclar`; clave en `banco_promesa_clave.json`; aciertos
en `banco_promesa_aciertos.json`). Salidas completas en `banco_promesa_salidas/`.

### 7.2 Por clase, con la regla de §6.5

| Clase | Acierto A / B | Tokens A / B | Seg A / B | B lee `.nexus/` | Veredicto |
|---|---|---|---|---|---|
| C1 localización | 1,00 / 1,00 | 349k / 301k | 60 / 50 | 0% | **NO SE CONSUME** |
| C2 linaje | 1,00 / 1,00 | 102k / 158k | 24 / 33 | 0% | **NO SE CONSUME** |
| C3 comandos | 1,00 / 1,00 | 84k / 175k | 17 / 29 | 0% | **NO SE CONSUME** |
| C4 flujo | 1,00 / 1,00 | 126k / 193k | 99 / 92 | 0% | **NO SE CONSUME** |
| C5 huecos | 0,50 / 1,00 | 123k / 303k | 385 / 223 | 0% | **NO SE CONSUME** |
| C6 impacto | 1,00 / 1,00 | 362k / 577k | 60 / 67 | 50% | **NO SE CONSUME** |

### 7.3 Totales

| | Brazo A (Claude limpio) | Brazo B (con NEXUS) |
|---|---|---|
| Tokens, 12 corridas | 2,29 M | **3,41 M (+49%)** |
| Tokens sin Q5 (atípica) | 2,19 M | **3,06 M (+40%)** |
| Costo sin Q5 | 2,07 USD | **2,82 USD (+36%)** |
| Segundos sin Q5 | 554 | 576 |
| Lecturas de `.nexus/` | no aplica | **1 en 12 corridas** |
| Skills de NEXUS invocadas | no aplica | **0** |
| Aciertos | 11 de 12 | 12 de 12 |

### 7.4 Lo que dice, sin adornos

1. **La respuesta a "¿se usa `.nexus/` después?" es no.** Una lectura en doce corridas, cero
   skills invocadas. El brazo con NEXUS llegó a las mismas respuestas por el mismo camino que
   Claude solo: grep y lecturas del código. Las seis clases caen en la primera condición de la
   regla, así que las otras dos ni se evalúan.
2. **NEXUS costó más y no aportó.** +40% de tokens y +36% de dinero por la misma respuesta. Ese
   sobrecosto es el contexto global de NEXUS (P2b), que se paga en cada turno y no se usó.
3. **La única lectura de `.nexus/` fue útil.** En Q12, el brazo B abrió `flows.yaml` y cruzó
   el conteo de 206 tareas contra `paths_in_flow: 206`, y citó la nota del flujo ("el grafo de
   código real son 2 archivos"). Es la única muestra de lo que la promesa podría ser.
4. **Claude solo no es infalible ni barato siempre.** En Q5 el brazo A lanzó un subagente que
   hizo 497 llamadas, gastó 9,64 USD (el 82% del costo total del brazo) y no dio lista. Eso es
   un argumento a favor de un índice, no en contra: es exactamente el caso donde un conocimiento
   previo ahorraría dinero. Pero solo si se lee.

### 7.5 Defectos del propio banco, declarados

- La verdad de terreno de Q5 tenía un artefacto: la familia `hec_denuncia_*` salió de una
  expresión regular sobre `CREATE TABLE` sin calificador de esquema, y una verificación
  posterior con el calificador `dwh.` no la encuentra ni creada ni cargada. El brazo B
  encontró huérfanas reales que la lista no tenía (`hec_llamada_emergencia`,
  `hec_emergencia_log`, verificadas: creadas 1 vez, cargadas 0) y las CTAS `agr_desc_*`. Se
  juzgó contra lo verificado, no contra la lista original.
- En Q8 el brazo A escribió "son 9 modelos" y listó 10. Se juzgó por la lista.
- Sonnet, una repetición. Con seis de seis clases en el mismo veredicto y cero lecturas de
  `.nexus/` en once de doce, repetir con Fable no cambiaría la primera condición; se omite.

### 7.6 Por qué nada lee `.nexus/`: el lector no existe hasta READY (verificado)

La doctrina del lector está escrita en CORE §24 ("Claude usa las skills NEXUS para todo; nunca
analiza el código directamente si una skill puede responder") y su mecanismo de entrega es la
tabla de routing §24.1 en el `CLAUDE.md` del proyecto. Lo que hay entre esa doctrina y una sesión
real, verificado el 04/09:

| Vía por la que el lector podría llegar a la sesión | Estado en los sujetos del banco |
|---|---|
| Bloque NEXUS en `CLAUDE.md` del proyecto (prepare 4.1) | **Ausente.** Se escribe "solo al llegar a READY" (contrato :35, :67) y, si `CLAUDE.md` no existe, prepare **no lo crea** ("informar al architect; fuera de scope", :407). Ningún sujeto llegó a READY (dwh: extract `review_pending`; calitp: audit `pending`) ni tiene `CLAUDE.md` |
| Hook `knowledge_first` (UserPromptSubmit) | **Disparó** en las 12 corridas del brazo B (`invocations.log`: `knowledge_first_reminder fired`). Su texto habla de correr `/nexus` **antes de editar**; no dice nada de leer `.nexus/` para responder |
| Parte de guardia (`map_sessionstart`) | **No disparó** en las corridas de hoy (sí el 02/09 en sesión interactiva). Y cuando dispara es un estado, no una instrucción de routing |
| CORE.md | No se carga en una sesión; lo cargan las skills cuando se invocan, y no se invocó ninguna |
| CLAUDE.md global | Reglas de edición, commits, léxico. Ninguna dice "para responder sobre este repo, lee `.nexus/` primero" |

Conclusión: **no existe hoy ninguna instrucción que llegue a una sesión real y diga "lee
`.nexus/` antes de responder", salvo en un proyecto que haya llegado a READY y que ya tuviera
`CLAUDE.md`.** Y llegar a READY exige pasar todas las pausas (P3). El problema que reportó
Berenice es este mismo, visto desde el otro lado: corrió el pipeline, no llegó a READY, y desde
entonces sus sesiones trabajan como si NEXUS no hubiera corrido.

### 7.7 Primera lectura (superada por §8): "arreglar el lector"

Quedó escrita y luego revisada, así que se conserva por honestidad de proceso. Decía: antes de
cualquier productor nuevo, que la instrucción de leer `.nexus/` llegue a la sesión desde el
primer artefacto escrito. El architect preguntó **"¿cuál es el sentido de arrancar el lector?"**
y la respuesta, medida, está en §8: el tamaño de lo que habría que leer lo descarta.

---

## 8. Pausa y reorientación (2026-09-04, tarde)

### 8.1 Por qué "arreglar el lector" era la corrección equivocada

Medido tras la pregunta del architect: leer `.nexus/` completo cuesta **1.174.000 tokens** en el
DWH y **467.000** en calitp (§7.6 nota + medición directa de los `.yaml`). El banco completo, las
doce preguntas con Claude solo, costó 2,19 millones de tokens **en total**. Decirle a una sesión
"lee `.nexus/` primero" no habría corregido el veredicto de §7: lo habría empeorado. El lector no
faltaba por descuido — faltaba porque **lo que hay del otro lado no es legible por una sesión**,
sin importar qué instrucción la mande a mirarlo.

### 8.2 El objetivo, en las palabras del architect (2026-09-04)

> NEXUS existe para que el conocimiento que Claude Code adquiere sobre un proyecto no muera con
> la sesión — y para que en la siguiente esté disponible en minutos y en pocos tokens, en vez de
> reconstruirse desde cero.
>
> 1. **Taxonomía completa y viva del proyecto.** De la superficie a las vísceras: qué archivos
>    existen, qué hace cada uno, qué funciones y clases contiene, quién llama a quién, qué
>    depende de qué. El esqueleto entero, consultable, no re-descubierto.
> 2. **Que ese mapa responda la pregunta de la rodilla y la cadera.** Tocar aquí, ¿qué se rompe
>    allá? Qué otros sitios comparten este patrón. Qué tests cubren esto.
> 3. **Que el trabajo se acumule en vez de repetirse.** Bugs resueltos con su causa y su familia,
>    decisiones con su porqué, reglas del proyecto y qué las contradice.
>
> El resultado esperado, en una frase: una sesión nueva sobre un proyecto conocido debe arrancar
> sabiendo, no explorando — y esa diferencia debe medirse en tokens ahorrados y en tiempo hasta
> la primera acción útil.
>
> Sumando a eso: el concentrado de conocimiento de todos los proyectos, para acceder a funciones
> que se pueden usar en otros.

Y, de frente al veredicto de §7: **"hay muchas cosas que tenemos ya hechas y me niego a pensar
que es un gasto tirado a la basura."**

### 8.3 Cada objetivo, contra lo construido y contra la evidencia

| Objetivo | Ya construido | Lo que dijo la evidencia de hoy | Falta |
|---|---|---|---|
| 1. Taxonomía completa | inventory/discover/map: archivos, unidades, comandos, caminos, tablas con linaje. Versionado con el repo | Incompleta donde no hay perfil (eshop 100%, datahub 79,5% invisibles, §2 P1). El nivel de símbolo/llamada nunca existió — probado hoy: 2.701 símbolos de eshop en 3,4 s, cero tokens (§4) | Nivel de símbolo y llamada; ningún archivo sin dueño declarado |
| 2. Rodilla y cadera | Mapa con caminos y aristas; índice de máquina con tablas y quién las escribe/lee (`indice_consulta.py`); `nexus-impact`/`nexus-trace` existieron y se retiraron por falta de uso | Es la clase C6 del banco. Grep gana en repos de este tamaño — pero la única lectura real de `.nexus/` en 24 corridas fue aquí, y sirvió (§7.4.3). Y "falta de uso" de impact/trace ahora tiene causa: nada enrutaba hacia ellas | Que la pregunta se resuelva por consulta al índice, no por lectura del artefacto |
| 3. El trabajo se acumula | La pieza más sólida: `nexus-bugs` con causa y familia, `familias.yaml` con resolver ejecutable, tabla de bugs en el índice v3, decisiones registradas, reglas congeladas por registry | El banco no la midió — ninguna de las 12 preguntas era de esta clase | Medirla con preguntas del tipo "¿ya resolvimos algo parecido?" |
| Concentrado entre proyectos | Índice SQLite de máquina + `indice_consulta.py` + enmienda CORE §12.5 + `nexus-design` P.3b, construidos esta semana | No medido | Probarlo de punta a punta con un caso real de reuso |

### 8.4 Lo que no se ve en el veredicto de §7, porque el banco no lo miró

**Se construyó, esta misma semana, la forma correcta — y no se probó como consumidor.** El
banco solo ejercitó un camino: Claude leyendo YAML completos. Existe un segundo camino, hecho
antes de esta tarea, que nunca entró al banco: el índice de máquina en SQLite
(`nexus/indice_consulta.py`), que ya tiene indexado `nexus_dwh` desde el 2026-09-03. Probado
ahora mismo, con la misma tabla de la que el banco preguntó en Q6:

```
$ python nexus/tools/indice_consulta.py --buscar "hec_emergencia_etapa_mision"
```

**602 tokens.** Contra 912.000 de leer `operational_map.yaml` entero — **una reducción de
~1.500x**, y contra `dim_anio_vehiculo`, 1.216 tokens (~750x). La consulta encuentra el DDL en
dos motores y el `DATA:` unit exacto. Y cuando no sabe algo, lo declara en vez de mentir:

```
$ python nexus/tools/indice_consulta.py --huecos nexus_dwh
{"tipo": "unidades_sin_modelar", "n": 168, "detalle": "... DATA:dwh.dim_tipo_operativo la leen 435 veces"}
```

168 de las unidades del DWH no tienen linaje modelado — es la misma causa raíz que el objetivo 1
señala como faltante, y el índice ya la mide y la nombra. Nadie preguntó `--tabla nexus_dwh
dim_anio_vehiculo` en las 24 corridas del banco porque **ninguna sesión sabe que esa herramienta
existe**: no está en CORE, no está en el routing de §24.1, ninguna skill la invoca.

### 8.5 La lectura: es la forma, no el fondo

`.nexus/` se escribió para ser **leído** (`Read` de un YAML de un megabyte). El objetivo 1
del architect exige que sea **consultado** (`Grep`/una función que responde una pregunta y
devuelve la porción exacta). Son dos contratos distintos sobre el mismo conocimiento, y NEXUS ya
tiene los dos: el YAML versionado es la fuente de verdad y el archivo que viaja con el repo; el
índice SQLite es la capa de consulta, y hoy solo cubre proyectos y datos, no símbolos ni bugs ni
decisiones.

**Nada de lo construido esta semana era el error.** El índice, su contrato, `indice_consulta.py`,
la enmienda de reuso: es exactamente la pieza que el objetivo 1 pide, aplicada hasta ahora solo a
"¿qué proyectos existen y qué tablas tienen". Lo que estaba mal eran dos supuestos, no archivos:
que Claude leyera el artefacto completo (objetivo 1 nunca lo pidió: pidió "consultable"), y que
un perfil por tecnología escrito a mano fuera a cubrir cualquier lenguaje (el objetivo de
cobertura tampoco lo pedía: pedía que el esqueleto exista, no cómo se llega a él).

### 8.6 El plan reorientado

El eje deja de ser "que el pipeline no interrumpa" y pasa a ser el objetivo del architect
completo. Los pasos 1 a 3 del plan original (bancos, línea base, clasificación de pausas) y el
banco de §6-§7 quedan como insumo, no se descartan. Los pasos 4-6 del plan original se re-derivan
en el próximo bloque de trabajo:

1. **Extender el índice de máquina a los tres objetivos**, no solo a proyectos y datos:
   - símbolos y llamadas (objetivo 1 completo) — capa que el spike de tree-sitter en Rust (§4)
     ya demostró viable y barata, ahora con destino claro: alimentar el índice, no que el modelo
     lo lea
   - consulta de impacto/dependencia (objetivo 2) sobre las aristas que map/extract ya producen
   - bugs, decisiones y reglas consultables (objetivo 3) — el material ya existe en
     `docs/bugs/HUECO-*.md` y `_state.yaml#decisions`; falta indexarlo
2. **Rutear la consulta a la sesión**, no la lectura. Es lo que "arreglar el lector" debería
   haber dicho: que una sesión sepa que `indice_consulta.py` existe y cuándo usarlo — no que abra
   el YAML.
3. **Medir con el mismo banco, extendido**: las 12 preguntas actuales más (a) preguntas de
   acumulación ("¿ya resolvimos esto?"), (b) preguntas de reuso entre proyectos, (c) tareas de
   edición multi-archivo (donde los tres trabajos citados en §3 miden la ganancia grande y que
   §6.6 declaró fuera de alcance a propósito). El corredor y el juez ciego (`banco_promesa.py`,
   `banco_juez.py`) sirven sin cambios; solo cambian las preguntas y qué brazo usa el índice.
4. Recién con ese segundo veredicto: cobertura (§8.6.1, antes paso 5), la app (antes paso 6),
   verificación de punta a punta (antes paso 7), y el push (antes paso 8, decisión del architect).

Este documento y el plan vivo (`_plan-cobertura-y-pausas.md`) quedan como la evidencia de por qué
se reorientó, versionada junto a la medición que lo causó — nada de lo hecho el 2026-09-04 se
pierde: cambia el próximo paso, no lo ya construido.

### 8.7 El paso 9 es más chico de lo que parecía: el objetivo 2 ya está indexado

Verificado tras escribir §8.6, antes de proponer construcción: el esquema del índice (v3) ya
tiene tablas de `unidades` (1.320 en nexus_dwh), `comandos` (18), `caminos` (57), `datos` (2.068)
y **`aristas_datos` (8.827)** — y esa última es exactamente la relación que responde la pregunta
de la rodilla y la cadera. Consultada ahora contra `hec_emergencia_etapa_mision` (la tabla de Q6):

```
DATA:dwh.dim_corporacion → DATA:dwh.hec_emergencia_etapa_mision   tipo=carga
  api/sql/facts_details/cad/table_emergencia-etapa-mision_update_insert.sql · DERIVADA-ARCHIVO-COMPARTIDO
DATA:dwh.dim_etapa → ... DATA:dwh.dim_fecha → ... DATA:dwh.dim_hora → ... DATA:dwh.dim_mision → ...
```

Cinco aristas, con archivo y regla de derivación, en la misma tabla SQLite que ya existe. **No
hace falta indexar nada nuevo para el objetivo 2**: hace falta un sexto comando en
`indice_consulta.py` (`--impacto <project_id> <data_unit_id>`) que consulte `aristas_datos` en
ambas direcciones, y que algo la invoque. `flujos` y `reglas` están en 0 para nexus_dwh (el
pipeline no llegó a extract/registry, coincide con §7.6) — ahí sí falta contenido, no solo
consulta.

Reduce el paso 9 real a tres tamaños distintos, verificados uno por uno:

- **(a) Impacto — construido y verificado (2026-09-04, tarde).** `--impacto <project_id>
  <unit_id>` en `indice_consulta.py`, sobre `aristas_datos` (sin tocar el esquema — cero
  coupling con B54/B55 del manifiesto, confirmado con `check_indice.py` en verde). Devuelve
  `depende_de` (aguas arriba) e `impacta_a` (aguas abajo) desde una sola consulta, correcta para
  cualquier tipo de unidad — no reusa los nombres `escrita_por`/`leida_por` de `--tabla` porque
  esos solo son correctos para una tabla y quedan invertidos en un handler. Cuando no hay aristas
  devuelve `ok:true` con conteo 0 y un aviso, no un error: no se puede distinguir "no existe" de
  "existe sin lineage", y mentir sería peor. Dos pruebas nuevas contra el fixture (13/13 verdes).

  Verificado contra `nexus_dwh` con el mismo caso de Q6 del banco
  (`DATA:dwh.hec_emergencia_etapa_mision`): **89 relaciones** en **5.354 tokens** — 13 aguas
  arriba (incluida la FK real y las cargas por archivo compartido) y 88 aguas abajo (el
  procedimiento que la lee 5 veces, y la misma FK repetida en las cuatro variantes regionales de
  la DDL: Guanajuato MSSQL, MySQL, y Jalisco). Es una respuesta **más completa** que la que dieron
  los dos brazos del banco original en esa misma pregunta (223.602 y 266.471 tokens, con grep) y
  ~170x más barata que leer el mapa completo.
- **(b) Bugs — la tabla existe, la búsqueda no la cubre.** 26 bugs en la máquina (0 en nexus_dwh:
  correcto, es un repo ajeno sin `docs/bugs/`). Grep sobre `indice_consulta.py`: **cero
  referencias a `bugs` en `--buscar`**. Está indexada y es invisible a la única vía de consulta
  por texto. Falta sumarla al FTS o darle su propio flag.
- **(c) Símbolos — la única pieza sin tabla previa.** Exige indexar algo nuevo (spike de
  tree-sitter del §4), con destino esta vez correcto: una tabla del índice, no un YAML.

---

## 9. Fase A ejecutada: el routing (2026-09-04, tarde)

### 9.1 Lo construido

`hooks/indice_sessionstart.py` (nuevo, cableado en `settings.json` con matcher
`startup|resume|clear|compact`): al arrancar una sesión, si el repo tiene `.nexus/` **y** el
proyecto responde en el índice, inyecta la vía de consulta. Si el proyecto no está indexado,
calla: una instrucción que falla al primer intento entrena a la sesión a ignorarla.

Siete pruebas en `nexus/tools/tests/test_indice_sessionstart.py`, incluida una falsación del
recorte de presupuesto. Las pruebas encontraron un defecto real antes de la primera corrida: la
ruta al hook estaba mal calculada en la propia prueba.

### 9.2 La primera medición falló, y ese es el hallazgo

Con un texto que **describía** la vía ("consúltalo antes de barrer con grep"): el hook disparó
—654 caracteres, confirmado en `invocations.log` de calitp— y la sesión **lo ignoró por
completo**: 24 llamadas, todas Grep, Glob y Read, cero consultas al índice.

**Una vía disponible no cambia por sí sola qué herramienta elige el modelo.** Describir la
opción no basta cuando compite contra un instinto entrenado (grep) y contra 45.000 tokens de
otro contexto.

### 9.3 Lo que sí funcionó

El texto se reescribió como **regla con disparador y comando armado**: "si la pregunta es de
estos tipos, tu PRIMERA acción es consultar el índice", los cuatro tipos enumerados, y los
comandos ya con el `project_id` puesto, sin placeholders que completar. Costo: 1.045 caracteres,
**261 tokens**, dentro del presupuesto de 300 declarado en el DESIGN §4.3.

Medido sobre el almacén del equipo, pregunta Q6 (impacto), brazo B:

| | Antes del routing (r1) | Con el routing (r2) |
|---|---|---|
| Consultas al índice | 0 | **2, y son las dos primeras acciones de la sesión** |
| Turnos | 14 | 18 |
| Tokens | 266.471 | **571.465** |
| Segundos | 57 | 111 |
| Respuesta | 1 procedimiento (variante MSSQL), sin revisar los otros | **las dos variantes (MSSQL y MySQL) con sus líneas, y los otros 6 procedimientos revisados y descartados explícitamente** |

### 9.4 La tensión que esto destapa, sin resolver

**El routing funciona y la respuesta mejora, pero el costo subió al doble.** La causa es una
línea del propio texto inyectado: "son pistas con ancla, no evidencia: verifícalas en el código
antes de afirmar". La sesión obedece las dos instrucciones: consulta primero y después verifica
todo con grep. Hace el trabajo dos veces.

Es una decisión del architect, no mía, y son tres opciones con distinto perfil:

1. **Dejarlo así.** Acierto primero, costo después. Hoy: mejor respuesta, doble costo.
2. **Confiar en las citas del índice.** El índice ya devuelve `archivo:línea` con `rule_id`;
   verificar solo lo que no trae ancla. Bajaría el costo, a riesgo de citar algo que se movió
   (el índice avisa con `commits_adelante`).
3. **Verificación selectiva por tipo de pregunta.** Contar cosas se responde con el índice;
   afirmar comportamiento se verifica en el código.

**Decisión del architect (2026-09-04, tarde):** se queda la opción 1 por ahora. La sesión
consulta y ademas verifica, es decir hace el trabajo dos veces, y **eso no se evalua en abstracto
sino comparando la primera corrida contra la validacion**: si lo que la verificacion agrega no
cambia la respuesta, el segundo paso sobra y se pasa a la opcion 2 o 3 con evidencia.

Y agrego una dimension que el architect nombro y que el banco no tenia: **el mismo banco corrido
con modelos distintos (Sonnet, Opus, Haiku)**. No es una curiosidad: los tres consumen y razonan
distinto, y el punto en que "consultar y ademas verificar" deja de valer la pena puede caer en
lugares diferentes para cada uno. Un modelo barato que consulta el indice puede resultar mas util
por dolar que uno caro que barre el repo. `banco_promesa.py` ya toma `--modelo`, asi que la
comparacion no cuesta construir nada: cuesta corridas, y por eso va en la fase H con presupuesto
declarado.

### 9.5 Criterio de la fase A

| Criterio del DESIGN §5 | Resultado |
|---|---|
| La sesión invoca `indice_consulta.py` al menos una vez | **cumplido** (2 veces, y primero) |
| Acierta | **cumplido**, con respuesta más completa que sin él |
| El contexto crece menos de 300 tokens | **cumplido**: 261 |
| (no estaba en el criterio) ahorro de tokens | **no cumplido**: subió 2,1x. Ver §9.4 |

### 9.6 Fase A cerrada: las tres copias del routing y su verificador

El routing quedó en los tres lugares que el DESIGN §4.3 pedía, más su gate:

| Copia | Dónde | Cubre |
|---|---|---|
| Hook de arranque | `hooks/indice_sessionstart.py`, cableado en `settings.json` | cualquier sesión, incluida `claude -p`; no viaja con el repo |
| Regla 0 del `CLAUDE.md` del proyecto | template de `nexus-prepare` 4.1 | viaja con el repo; la hereda quien clona |
| Fila canónica | `CORE.md` §24.1 | la fuente que las otras dos citan |

Dos cambios de fondo en `nexus-prepare` 4.1, ambos por lo medido en §7.6: el bloque se escribe
**desde que INVENTORY promueve** en vez de esperar a READY, y **se crea el `CLAUDE.md` si no
existe** en vez de declararlo fuera de alcance. Antes, un pipeline detenido en una revisión dejaba
al proyecto sin routing para siempre, y un repo sin `CLAUDE.md` propio no lo recibía nunca: los
dos proyectos del banco estaban exactamente en esos dos casos.

Fila **B58** en el manifiesto de acoplamiento, con verificador ejecutable
(`nexus/tools/check_routing.py`) **falsado cinco veces**, las cinco atrapadas: hook que vuelve a
ser descriptivo, sección Regla 0 borrada, CORE sin la fila, la fila sin el nombre del tool, y
prepare volviendo a condicionar el bloque a READY.

Tres defectos que la falsación encontró en el propio verificador, y que valen como lección:
1. Buscaba la **ausencia** de la frase vieja ("solo al llegar a READY") y se marcaba a sí mismo:
   esa frase sigue viva en el texto que explica por qué cambió. Ahora exige la afirmación nueva.
2. Aceptaba cualquier **mención** de "Regla 0", así que quedaba verde con la sección borrada
   (la frase seguía en la lista de sustituciones). Ahora exige el encabezado.
3. Buscaba el nombre del tool en **todo** CORE, no en la fila; quedaba verde con la fila
   mutilada. Ahora lo exige dentro de la línea que manda el orden.

Los tres son la misma familia: **un check que busca texto suelto en prosa da verde sobre prosa
que dice lo contrario.** Los siete gates del framework quedan en verde.

---

## 10. Fase B ejecutada: el trabajo acumulado, consultable (2026-09-04)

### 10.1 Los bugs ya estaban indexados y eran invisibles a propósito

Medido antes de tocar nada: la tabla `bugs` tenía 26 filas **y ya estaban en el buscador**
(`busqueda` con `clase: bug`). El hueco era más chico y más tonto de lo que el diagnóstico
suponía: `--clase` no admitía `bug` entre sus opciones, así que se podían encontrar por accidente
al buscar texto suelto, pero no a propósito.

Lo que sí faltaba era la vista que responde la pregunta del objetivo 3, y que un buscador de
texto no puede dar: **`--bugs <proyecto> [--familia <texto>] [--abiertos]`**, que agrupa por
`familia` de causa. Probado sobre `asistente-voz`: `--familia idioma` devuelve los dos defectos
de la familia `pieza-en-idioma-del-backend-dentro-de-frase-del-turno`, los dos cerrados, **con
su `fix_sha`**. Eso es "¿ya resolvimos algo parecido?" contestado con el commit que lo arregló.

### 10.2 Las decisiones: esquema v4

`_state.yaml#decisions` guardaba, en cada gate del pipeline, quién decidió, cuándo, de qué tipo y
por qué. **Nunca se indexó.** Para saber por qué un mapa quedó con caminos en hipótesis había que
abrir un YAML de miles de líneas.

Construido: tabla `decisiones` en el indexador (Rust), `Estado.decisions` tolerante al tipo,
escritura con entrada al buscador, y `--decisiones <proyecto>` en el consultor. Esquema **v4**
sincronizado en las cuatro copias que la fila B54 obliga (contrato, `esquema.rs`,
`indice_consulta.py`, `fixture_indice.py`), con `check_indice.py` verde después de haber estado
rojo por el desfase, que es como se comprobó que el gate mira.

Reindexados los 12 proyectos de la máquina: **154 decisiones** que ya existían y nadie leía.
El almacén del equipo tiene 26.

### 10.3 Verificación

| Qué | Resultado |
|---|---|
| Pruebas del consultor | 13 → **21**, todas verdes |
| Falsaciones nuevas, todas atrapadas | agrupar por id en vez de familia · `--abiertos` que no filtra · `--familia` que ignora su texto · decisiones en orden inverso · decisiones sin su detalle |
| Banco del indexador (app) | I1 a I6 → **I1 a I7**, verde. I7 falsa los tipos: una decisión con la fecha sin comillas (que YAML tipa como `date`) y el detalle como mapa en vez de texto |
| Gates del framework | los 7 en verde |

Una falsación no se atrapó al primer intento y eso corrigió una prueba: `--familia` ignorando su
argumento seguía en verde porque **los dos bugs del fixture son de la misma familia**, así que
filtrar o no daba lo mismo. Un filtro solo se prueba con algo que tiene que quedar afuera; se
agregó el caso de la familia inexistente.

---

## 11. Fase C ejecutada: preguntas que se difieren, detenciones que paran (2026-09-04)

### 11.1 La distinción, y por qué no era una mejora de comodidad

Los ocho gates hacían lo mismo: escribir `review_queue[]`, reportar y terminar. La consecuencia
medida no es que molesten: es que **un pipeline detenido nunca llega al final**, y su conocimiento
queda incompleto para siempre. En el almacén del equipo, 168 unidades sin linaje, cero flujos,
cero reglas. Y como el bloque de routing se escribía al terminar (§7.6), ninguna sesión supo
nunca que había algo que consultar. Las pausas no interrumpían el trabajo: lo dejaban a medias.

Lo que hizo posible diferir sin inventar nada: **cada pausa ya rinde su `recomendado`** por el
contrato de CORE §22.5, medido y escrito el 2026-08-29. Diferir es tomar ese recomendado, dejar
constancia, y seguir.

### 11.2 Construido

| Pieza | Dónde |
|---|---|
| La distinción canónica | **CORE §22.6**, nueva |
| La clase de cada gate | `gate_class:` en el contrato de las 6 skills del pipeline: **18 gates clasificados** |
| La tabla que las consume, y el paso 1.5 | `nexus-prepare` |
| El cuestionario de cierre | `nexus-prepare` **1.0e**: todas las preguntas juntas, cada una con lo que se tomó **y qué costaría cambiarla**, en etapas a rehacer y no en minutos |
| El aviso de las detenciones | `nexus-prepare` **1.7** más `app.exe --avisar "<texto>"` en la app: deja el aviso en `avisos.json`, no abre ventanas ni interrumpe |
| La escotilla | `inputs.diferir_preguntas: false` vuelve al comportamiento anterior |
| Fila **B59** + verificador | `nexus/tools/check_gates.py`, **falsado 4 veces**, las 4 atrapadas: clase con typo, skill sin `gate_class`, prepare sin cuestionario, CORE sin §22.6 |

**Diferir no es aprobar.** Ninguna decisión diferida se da por firmada: aparece en el cuestionario,
dice qué costaría cambiarla, y sigue siendo del architect. Cuando una respuesta invalida lo hecho,
NEXUS dice qué rehacer **y espera**, que es lo que el architect decidió.

Un detalle que el gate de léxico atrapó y vale nombrar: el ejemplo del cuestionario se escribió con
dos formas voseantes. El check las encontró antes del commit. Es exactamente para lo que existe.

### 11.3 Lo que falta de esta fase, declarado

El pipeline completo sobre un repo nuevo (eshop) **no se corrió todavía**. Sin esa corrida:
- **P5 sigue sin medir**: cuánto tarda y cuánto cuesta construir el conocimiento con el modelo.
- Nadie ha visto el cuestionario de cierre con datos reales.
- La fase D no tiene un `.nexus/` fresco sobre el cual medir cobertura.

Es la única corrida cara antes de la fase H y es la que sigue.

### 11.4 La corrida real: primera medición de lo que cuesta construir el conocimiento

Pipeline completo sobre **eShopOnWeb**, repo que NEXUS nunca había visto, con Sonnet:

| | |
|---|---|
| Duración | **23,8 minutos** |
| Turnos / herramientas | 149 / 144 |
| Tokens | **24,8 millones** |
| Costo | **7,03 USD** |
| Etapas | 5 de 6 (registry queda dormido, que es su default) |
| Pausas que interrumpieron | **cero** |
| Preguntas diferidas y rendidas al cierre | **7** |
| Archivos del proyecto tocados | **0** (solo `.nexus/`, los dos ignore y el `CLAUDE.md`) |

Reloj por etapa: inventario 60 s · identidad 422 s · mapa 761 s · flujos 1.181 s · auditoría
1.306 s. **P5 queda medido**: construir el conocimiento de un repo de 459 archivos cuesta unos
7 dólares y 24 minutos. Con eso ya se puede calcular en cuántas consultas se paga, que era la
pregunta económica de fondo.

Lo que produjo: 8 artefactos, 52 comandos HTTP con cobertura 100%, un flujo extraído con
evidencia, 5 hallazgos sin ninguno bloqueante, y el `CLAUDE.md` **creado desde cero** con la
Regla 0 y el `project_id` ya sustituido. Las dos correcciones de la fase A funcionaron en un
repo real.

El cuestionario de cierre salió como se diseñó: siete decisiones, cada una con lo que se tomó y
**qué costaría cambiarla**. La más valiosa es la quinta, porque es una que antes no existía: con
15 flujos candidatos, extrajo el más crítico y declaró los otros 14 como pendientes en vez de
detenerse o de fingir que los hizo.

### 11.5 Lo que costó llegar: cuatro corridas fallidas, tres defectos reales

Antes de la que funcionó hubo cuatro intentos, 1,03 USD en total, y **tres encontraron defectos
del framework, no del experimento**:

1. **Permisos** (0,28 USD): el subproceso no podía leer `CORE.md` fuera de su carpeta y PREPARE
   hacía halt en su primera línea. Del instrumento; se resolvió con `--add-dir`.
2. **El modo CADENA era inalcanzable** (0,42 USD). PREPARE decidía el modo por la existencia de
   `.nexus/`, pero **los hooks del framework escriben `invocations.log` y `_skills.json` en
   cualquier repo apenas se abre una sesión**. Un repo virgen ya tenía `.nexus/` antes de que
   PREPARE llegara, así que la cadena se detenía a pedir instrucciones por dos archivos de log.
   Corregido: el modo lo decide `_state.yaml`, que es el artefacto que significa "acá corrió el
   pipeline". La carpeta no significa nada.
3. **La autorización de alcance** (0,33 USD): la cadena se detuvo a listar los archivos que iba a
   tocar y esperar, como la regla del `CLAUDE.md` del architect obliga. Correcto. En la medición
   se autoriza en el prompt, que es lo que una persona hace al responder que sí.
4. Un literal roto en el propio medidor.

El segundo es el que importa: **un pipeline que no puede entrar en su modo de arranque no sirve
en ningún repo donde alguien haya abierto una sesión antes**, que son todos los repos reales.

---

## 12. Fase D ejecutada: los símbolos (2026-09-04)

### 12.1 El número que la justifica, medido antes de cablear nada

Módulo `src-tauri/src/simbolos/` con **diez gramáticas tree-sitter compiladas dentro del binario**
que ya distribuimos: C#, Java, TypeScript, TSX, JavaScript, Python, Go, Rust, Ruby y PHP. Sin
Node, sin instalación aparte, sin dependencia en runtime. Es la decisión del architect del
2026-09-04: "no usemos herramientas externas, hay que traer eso a NEXUS".

Sobre eShopOnWeb, el repo donde el escaneo determinista veía **cero**:

| | Objetivo (lo que un parser externo midió) | NEXUS propio |
|---|---|---|
| Clases | 239 | **240** |
| Métodos | 467 | **467** |
| Interfaces | — | 16 |
| Total de símbolos | — | **727** |
| Tiempo | 3,4 s | **0,27 s** |
| Tokens | 0 | **0** |

El residuo queda declarado por extensión (48 `.cshtml`, 25 hojas de estilo, 25 `.json`, 20
imágenes): un archivo sin dueño se cuenta, nunca se esconde.

### 12.2 Cableado y medido en los doce proyectos

Esquema **v5** con la tabla `simbolos`, sincronizado en las cuatro copias de B54. Es la **única
tabla del índice que no sale de `.nexus/`**: la deriva el indexador del código, y por eso ve lo
que ningún perfil de stack cubre.

Reindexado completo: **25.902 símbolos** en 17,7 segundos (asistente-voz 13.757, wwi 3.374,
calitp 1.806, el almacén del equipo 720). El buscador pasa a tener 26.646 entradas de esa clase.
Consulta nueva: `--simbolo <proyecto> <nombre>`, con la coincidencia exacta primero. Probada
sobre eshop con `CheckoutModel`: seis símbolos con archivo y línea en **573 tokens**.

### 12.3 Un defecto que la corrida destapó, y que no era del parser

Al indexar eshop por primera vez, el proyecto salió **ilegible**: dos artefactos que el pipeline
había escrito ese mismo día no parseaban.

- `coverage_ledger.yaml` escribió `units` como **mapa**; el indexador esperaba lista.
- `audit.yaml` escribió `evidence` como **texto plano**; el indexador esperaba lista de objetos.

Es la tercera aparición de la misma familia (§10.3, y las 8 de 12 del 2026-09-02): **los
artefactos varían en el TIPO de sus campos, y deserializar estricto tira el proyecto entero por
un solo campo.** Corregido con el patrón que ya existía: `units` se lee como valor crudo y se
aplana, y `evidence` gana `primera_evidencia()`, que acepta lista, objeto suelto o texto y
conserva la cita aunque no traiga líneas. Tras el arreglo, eshop es legible y consultable.

Lo que esto dice del proceso: **el productor y el lector del mismo esquema se escribieron por
separado y nadie los cruzó.** El gate `check_indice.py` compara contrato, tool y fixture, pero no
puede ver lo que el pipeline realmente escribe. Ese hueco sigue abierto y está declarado en el
propio gate.

### 12.4 Las rutas, y dos defectos que solo se vieron al contar dos veces

El criterio de la fase D pedía las rutas HTTP y el parser daba cero: **no son definiciones, son
llamadas y atributos**. En eShopOnWeb conviven las dos formas: 7 por llamada
(`app.MapGet("api/catalog-items")`, estilo minimal API) y 31 por atributo (`[HttpGet]`,
`[Route("api/[controller]")]`). El mismo mecanismo cubre Express (`app.get("/x")`), Java
(`@GetMapping`) y Flask o FastAPI (`@app.get`), así que se resolvió una vez para todos.

Detectarlas destapó dos defectos que **solo aparecieron al comparar el conteo del parser contra
el de la base**, que a esa altura no coincidían:

| | Parser | Base | Causa |
|---|---|---|---|
| Rutas | 69 | 38 | el nodo `attribute_list` que agrupa también contiene la cadena "attribute", así que cada ruta se emitía dos veces. Corregido a comparación exacta |
| **Métodos** | 467 | **441** | el `simbolo_id` era `archivo:nombre_calificado`, sin la línea. **Dos sobrecargas del mismo método en el mismo archivo colisionaban en la clave primaria y la segunda pisaba a la primera.** Se perdían 26 métodos sin que nada avisara |

El segundo es el que importa, y es de la familia que este trabajo viene persiguiendo: **una
pérdida silenciosa**. La base guardaba menos de lo que el parser encontraba y nadie lo habría
notado, porque los dos números nunca se ponían al lado. Corregido: la línea entra en el id, y dos
sobrecargas son dos símbolos.

Resultado final sobre eshop, **con el parser y la base coincidiendo exactamente**: 248 clases,
467 métodos, 38 rutas, 16 interfaces, 13 funciones, en 270 ms. En los doce proyectos de la
máquina: **26.879 símbolos, 534 de ellos rutas**.

### 12.5 Verificación

23 pruebas del consultor (dos nuevas para `--simbolo`, ambas falsadas: sin la coincidencia exacta
primero y sin devolver el archivo). Siete del hook. Siete casos del banco del indexador. Los ocho
gates del framework en verde.

---

## 13. Fase E ejecutada: quién usa qué, y qué tests lo cubren (2026-09-04)

Con solo los símbolos, el índice decía **dónde** está algo. La mitad del objetivo 2 del architect
es la otra: *"tocar aquí, ¿qué se rompe allá? ¿Qué tests cubren esto?"*.

Tabla `llamadas` (esquema **v6**) con tres tipos, y la confianza en cada arista, sin promediar:

| Tipo | Qué es | Confianza | Por qué |
|---|---|---|---|
| `importa` | un `using` o un `import` | **EXPLICITA** | la gramática lo da sin ambigüedad |
| `llama` | una invocación resuelta por nombre | **INFERIDA** | tree-sitter no sabe a qué implementación apunta; decir lo contrario sería mentir |
| `prueba` | un archivo de test que menciona un símbolo | **INFERIDA** | se detecta por convención de ruta o de nombre, sin ejecutar nada |

Indexadas en los doce proyectos: **179.749 aristas** (108.499 llamadas, 37.597 de prueba, 33.653
imports), en 27 segundos.

### 13.1 El criterio, verificado sobre el repo nuevo

`--usos eshop GetOrCreateBasketForUser`, en **512 tokens**:

- **definido en** dos lugares, y los dos importan: la implementación
  (`BasketViewModelService.cs:28`) y la interfaz (`IBasketViewModelService.cs:8`)
- **lo usan** 4 sitios con su línea (`Checkout.cshtml.cs:75` y `:80`, `Index.cshtml.cs:30` y `:62`)
- **usa a** 3 símbolos
- **tests que lo cubren: 0**

Ese cero se verificó antes de darlo por bueno: ningún archivo bajo `tests/` menciona ese método.
Es verdad, no un falso negativo. Contrastado con uno que sí tiene cobertura,
`--usos eshop TransferBasketAsync` devuelve **4 tests con el nombre del caso y su línea**
(`TransferBasket.cs:46`, `:65`, `:85`, `:101`).

Un símbolo sin cobertura **lo dice** en vez de callarlo, que es lo que separa un hueco declarado
de uno silencioso.

### 13.2 Verificación

25 pruebas del consultor (dos nuevas para `--usos`, falsadas: mezclar los tests con los
llamadores, y perder el aviso de "sin cobertura"). Siete del hook. Siete casos del banco del
indexador. Los ocho gates en verde.

---

## 14. Fase F ejecutada: la app al día (2026-09-04)

### 14.1 Lo que el architect pidió desde el principio

| Pedido | Construido |
|---|---|
| "que se actualice automáticamente cada 5 min" | el atlas relee el índice cada 5 minutos con la ventana abierta, y muestra la hora del último refresco |
| "que el botón de reindexar esté siempre presente" | está en la barra del atlas, en las nueve páginas. Reindexa **solo ese proyecto**: desde el atlas es lo que se está mirando, y reindexar los doce cuesta veinte veces más para responder lo mismo |
| Los avisos del pipeline (fase C) | banda arriba de todo, solo si hay avisos sin leer. "Entendido" los marca sin borrarlos: por qué se detuvo el pipeline es justo lo que uno vuelve a mirar |

Cinco minutos tiene una razón medida: una corrida del pipeline tarda del orden de veinte minutos
(23,8 sobre eShopOnWeb), así que cinco alcanza para ver avanzar el conocimiento sin releer una
base de decenas de miles de filas todo el tiempo.

### 14.2 Un riesgo que la sesión destapó, y por qué la fase F lo cierra

A mitad de la fase E el índice apareció de golpe en **v3** y las consultas empezaron a fallar. La
causa, verificada: **la app instalada en `Program Files` era v3, corrió, encontró un índice v6 y
lo trató como "versión distinta"**, bajando la versión. Las 26.879 filas de símbolos seguían ahí,
pero una versión vieja no conoce las tablas nuevas: ni las borra ni las declara, y el consultor
se niega a leer un esquema que no reconoce.

Construida la guarda: **el indexador no toca un índice cuya versión sea mayor que la suya** y lo
dice con el camino a seguir. Reconstruir hacia adelante es correcto y barato; hacia atrás es
destruir lo que otra versión ya derivó.

Falsada contra la app instalada real: **la guarda no la frena**, porque vive en el binario nuevo.
Esa es su limitación honesta y por eso el instalador es parte del cierre. Nuevo `.msi` construido
con todo lo de hoy (7,4 MB, sha256 `527250701220FE74`), en el escritorio. Mientras la instalada
siga siendo v3, cada vez que corra volverá a bajar el índice: **instalarlo es lo que cierra
T-31.**

---

## 15. El architect miró la app y no le creyó al número (2026-09-04)

> "me llama la atención los parámetros que se muestran dentro del proyecto eshop... Mapa: 0
> comandos... si eso que se muestra es real, algo está mal."

Tenía razón, y de la peor manera: **el pipeline reportó 52 comandos, el índice guardó 0, y el
proyecto se declaró `legible: 1`.** Pérdida silenciosa con luz verde.

### 15.1 Los cuatro defectos, todos de la misma familia

| Qué mostraba | Qué había | Causa |
|---|---|---|
| Mapa: **0 comandos** | 52 en el artefacto | `let Some(id) = c.command_id.clone() else { continue };` — el mapa escribe `command_kind`, `method` y `route`, **y no escribe `command_id`**. Cincuenta y dos `continue` mudos |
| Hallazgos: **0** | 5 en `audit.yaml` | mismo patrón: AUDIT escribe `id` y `summary`, la struct exigía `finding_id` y `title` |
| **Lo que falta: 0** | 51 flujos sin extraer, 2 pendientes, 3 preguntas esperando | la vista de huecos solo miraba datos y perfiles. Era ciega a lo que más falta |
| `metodo` 467 vs 441 (§12.4) | — | la clave primaria sin la línea |

Los ceros que **sí** eran correctos, verificados uno por uno contra el artefacto: caminos (el mapa
no produjo `paths`), datos (eshop no tiene SQL), flujos 1 (extract aceptó 1 de 15), reglas 0
(registry dormido), bugs 0.

### 15.2 Lo que de verdad cierra la familia

Van **cinco apariciones** del mismo defecto y ninguna se detectó sola: hubo que mirar la pantalla
y desconfiar del número. Arreglar nombres de campo uno por uno no cierra nada, porque el sexto
caso ya está escrito en algún artefacto que todavía no indexamos.

Construido el **detector genérico**: si el indexador lee una colección con N entradas y extrae 0,
eso es un hallazgo, sin importar la causa.

```
`operational_map.commands` tiene 52 entradas en el artefacto y el indexador extrajo 0:
los nombres de campo no coinciden con lo que espera. El dato existe y no se está viendo.
```

Y todo descarte pasa a contarse: los `continue` mudos ahora suman y declaran un hallazgo. **Un
lector que no entiende lo que lee tiene que decirlo.** Descartar contando es una decisión
visible; descartar callado es el defecto.

### 15.3 Después de la corrección

| | Antes | Ahora |
|---|---|---|
| Comandos de eshop | 0 | **52**, con su ruta y su archivo |
| Hallazgos de eshop | 0 | **5**, con severidad y texto |
| Lo que falta | 0 | **3 huecos**: 51 flujos sin extraer, 2 pendientes, 3 preguntas sin responder |
| Comandos en la máquina | 253 | **305** |
| Hallazgos en la máquina | 130 | **135** |

Banco del indexador: I1 actualizado (el hueco nuevo es correcto y su falsación lo comprueba), y
**I6b nuevo**: un índice de versión superior queda intacto, que es la guarda de T-31 con su
propia prueba. Ocho casos, todos verdes.

---

## 16. Revisión completa: cada apartado de eshop, y las fases A a G contra su criterio (2026-09-04)

> "revisa todo lo que se hizo, y que en nexus-desktop se reflejen los datos correctos en cada
> apartado... incluyendo los nodos, también revisa que lo que se ha hecho desde A a G esté correcto"

### 16.1 Apartado por apartado, con la consulta exacta que hace el atlas

| Apartado | Mostraba | Debe mostrar | Veredicto |
|---|---|---|---|
| Empieza aquí | vacío | los comandos críticos y los huecos | corregido en §15 (los 52 comandos) |
| **Grafo** | "Nada que dibujar todavía" | los 783 símbolos y 3.831 llamadas de la fase E | **DEFECTO**: el grafo solo conocía dos fuentes (unidades de datos y pasos de caminos) y eshop no tiene ninguna. La fase E construyó el grafo de llamadas y nadie lo dibujaba. **Corregido**: tercera fuente, resuelta por nombre como guarda el índice; 75 nodos y 84 aristas en eshop |
| Mapa | 0 comandos, 0 caminos | 52 comandos; caminos: el mapa no los produjo | comandos corregidos en §15; **caminos 0 es verdad y ahora se declara** como hueco `comandos_sin_camino: 52` |
| Datos | no modelados | eshop no tiene SQL ni perfil C# | correcto; el hallazgo "sin perfil de stack para C#" lo explica |
| Flujos | 1 | 1 de 15: extract se quedó sin presupuesto de sesión | correcto; el hueco `flujos_sin_extraer: 51` lo declara |
| Reglas | 0 | registry dormido por defecto (decisión del architect en la fase C) | correcto; la página lo dice |
| Bugs | 0 | eshop no tiene `docs/bugs/` | correcto |
| **Corridas** | 6, extract `incomplete`; resumen = la línea del marco; "cómo sabe" = el rótulo "1. QUE HICE?" | 6 y `incomplete` son verdad (1/15 flujos). El resumen debe ser lo que la Tarjeta dice | outcome correcto. **DEFECTO** en el parser: tomaba "las dos primeras líneas con contenido", y en la Tarjeta real esas son el marco y el rótulo (la fila B57 lo advertía). **Corregido**: lectura por secciones numeradas, con o sin `?`, contenido en la misma línea o en las siguientes; caso I8 del banco falsado contra el binario viejo |
| Lo que falta | 0 | 51 flujos, 52 comandos sin camino, 2 pendientes, 3 preguntas | corregido en §15 y ampliado: **4 huecos** |

Un dato que la app mostraba bien y parecía mal: `nexus-extract: incompleto`. Es lo que pasó (1 de
15 flujos, presupuesto de sesión M6), y `_state.yaml` lo tiene como `done` con
`pending_completion` declarado. La app le cree a la Tarjeta, que es más honesta que el estado.

### 16.2 Las fases A a G contra el criterio escrito en el DESIGN

| Fase | Criterio | Medido hoy | Veredicto |
|---|---|---|---|
| A | una sesión `claude -p` invoca `indice_consulta.py`; contexto inicial crece < 300 tokens | hook cableado en `settings.json`; Regla 0 en CORE (2 menciones) y prepare (5); 261 tokens; §9 | cumple |
| B | `--buscar "carga duplica"` encuentra el bug; `--decisiones calitp` = 4; `check_indice` verde en v4 tras rojo | los tres, hoy | cumple |
| C | pipeline completo sobre eshop sin pausa evitable, cuestionario al final, reloj por etapa | 23,8 min, 0 pausas, 7 preguntas diferidas, 7,03 USD (§11) | cumple |
| D | símbolos ≥ 33 rutas / 239 clases / 467 métodos; **0 archivos con `visto_por: residuo`**; datahub < 5 min | 38 / 248 / 467 ✓; datahub ✓. **`visto_por` no existe en ningún archivo de eshop**: el criterio dio verde por vacío | **D.2 pendiente** (T-33): la parte de framework nunca se construyó |
| E | `--impacto` en eshop devuelve handler, llamados y test; DWH reduce las puntas `externo` | `--usos HandleAsync` con archivo:línea ✓; puntas `externo` ahora dicen su archivo (§13) | cumple, con T-32 anotado (`importa` guarda la línea cruda) |
| F | refresco en < 5 min sin tocar nada; botón en las 9 páginas; **el atlas consulta símbolos**; medido con Selenium | refresco y botón construidos en §14, **pero sin Selenium y sin el punto 2**: el grafo no dibujaba símbolos | **estaba incompleta**. Se cierra abajo, medida |
| G | `--proyectos` con 0 ilegibles | 3 ilegibles hoy | pendiente, como estaba declarado |

Lo que esta revisión encontró que las fases habían dado por bueno: **F se declaró cerrada sin la
medición que su propio criterio pedía, y sin su punto 2**. El architect lo vio en la primera
pantalla. Un criterio escrito que no se corre es una promesa, no una medición.

### 16.3 Lo que sigue dando 0 y por qué está bien

Datos, Reglas y Bugs quedan en cero para eshop, verificado contra el artefacto, no contra la
app: no hay SQL que modelar, el registro está dormido a propósito, y el repo no trae bugs
documentados. La diferencia con los ceros de §15 es que **estos tienen su explicación en pantalla**
(hallazgo, texto de vacío, hueco), y aquellos eran pérdidas mudas.

### 16.4 La fase F medida como su criterio pedía: Chrome real contra el índice real

Guion `.nexus/_parte-probar-atlas-eshop.py`, con el puente de solo lectura del servidor de
desarrollo (`/__indice`), que consulta la misma base que la app instalada.

| Qué pide el criterio | Medido |
|---|---|
| El botón Reindexar en las 9 páginas del atlas | presente en las 9 |
| Ninguna página vacía para un proyecto con el pipeline corrido | 9 de 9 con contenido; Grafo con 60 nodos visibles y 69 aristas de 409 |
| Errores de consola | 0 |
| Desbordes en tres anchos (960, 1120, 1600) | 1 en la primera corrida: una etiqueta de Flujos con texto largo se salía 91 px a 960. Corregida (el texto largo pasa a una nota que envuelve). Segunda corrida: 0 |
| **Refresco sin tocar la ventana en menos de 5 minutos** | se agregó un bug a eshop y se reindexó desde afuera; la barra pasó de `Bugs: 0` a `Bugs: 0 sin cerrar` **a los 260 segundos**, con la marca "al día" avanzando de 08:21 a 08:26 |

Dos cosas que solo la pantalla mostró, y que ninguna consulta SQL habría visto: la columna
"Qué encontró" de Corridas se aplastaba letra por letra ahora que el resumen es real (antes era
la línea del marco, corta, y disimulaba el defecto), y los cuatro huecos nuevos sugerían
`/nexus-extract --next` cuando lo que cierra los caminos es `/nexus-map` y lo que rinde las
preguntas y los pendientes es `/nexus-prepare`. Las dos corregidas y vueltas a medir.

**Veredicto de la revisión**: los defectos que el architect vio eran reales y había más detrás.
Las fases A, B, C y E cumplen su criterio hoy. F cumple después de esta sección. D tiene su
punto 2 sin construir (T-33) y G sigue pendiente. La lección que queda escrita: **un criterio que
dice "medido con Selenium" y se cierra sin correr Selenium no está cerrado**, y la pantalla
encuentra lo que la consulta no ve.
