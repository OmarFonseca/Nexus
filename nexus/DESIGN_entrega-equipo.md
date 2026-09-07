# DESIGN · Entrega al equipo: perfiles del stack real, consulta primero, vigencia automática, app al día

Nace de la decisión del architect del 2026-09-06: NEXUS se pasa a los compañeros y tiene que dar
buenos resultados en sus repos, sean los que sean. Tres exigencias explícitas: (1) que conteste
**lo que sea** del repo una vez corrido el pipeline; (2) que **detecte sola** commits propios y
push de otros y corra sentinel avisando con el diff contra lo que tiene; (3) que NEXUS Desktop y
el framework estén **siempre al día**. Más los seis roles del equipo, que fijan qué perfiles
faltan. **Nada de esto está hecho**: es el plan, con mecanismo, archivo y falsación por pieza.

> **Estado al 2026-09-06 (misma sesión):** ejecutado §3b (git opcional), §3, §4, §2, §1.2 y la Ola 1 completa,
> cada pieza con test y falsación ROJO→VERDE; plan vivo en `.nexus/_plan-entrega-equipo.md`. La corrida en
> vivo de crewAI-examples con `python-crewai` pasó de `PARCIAL` a 24 comandos y 43 handlers con cobertura 1.00,
> y atrapó dos huecos del framework (INVENTORY no leía `handler_hint_patterns`; MAP 4b exigía `state_rules`).
> **Ola 2 ejecutada el 2026-09-07** (`PLAN_ola-2.md`): los cinco perfiles de la tabla de §1.1 más los dialectos `oracle` y
> `spark_sql`. 20 perfiles activos. Quedan: §5 con un compañero, el ensayo de instalación desde cero, la Ola 3 (declarativa,
> que este diseño deja para cuando un repo real la traiga) y las decisiones de §7.

Lo verificado antes de escribirlo (2026-09-06): no hay ningún hook que corra sentinel ni que
niegue un `Grep` antes de consultar el índice (18 hooks cableados, ninguno de esos dos); el motor
de la app ya sabe actualizar el framework desde un repo (`engine.py update --repo <url>`); el
framework tiene remoto en el GitLab del equipo (`skills-nexus`) y la app el suyo
(`nexus-desktop`); los 9 perfiles instalados cubren Python web, Airflow, SQL, dbt y dos ORM.

## 1. Los seis roles, un solo lenguaje, y lo que hoy queda invisible

Los seis roles son **Python + datos**. Lo que NEXUS ya modela bien es la punta SQL/dbt/Airflow
(medido en tres almacenes). Lo que hoy declara como *familia sin perfil* y no modela es
exactamente el núcleo de cuatro de los seis roles: Spark/Databricks, notebooks, LLM/agentes,
NoSQL y vectoriales.

| Rol | Lo que NEXUS ya modela | Lo que hoy NO modela y le importa al rol |
|---|---|---|
| Big Data Engineer | Airflow, dbt, SQL con 5 dialectos | **Spark/PySpark/Delta** (lecturas y escrituras de tablas y rutas), Databricks notebooks, Kafka, ADF/Synapse/Glue declarativos |
| Data Scientist | scripts Python, FastAPI | **notebooks `.ipynb`**, entrypoints de entrenamiento/inferencia, MLflow, modelos como artefactos |
| Prompt / AI Engineer | FastAPI, scripts | **LangChain/LangGraph** (tools, grafos, cadenas), LlamaIndex, llamadas a APIs de modelos, **vector stores**, evaluaciones (DeepEval/Ragas) |
| Agent Engineer | — | **CrewAI** (agents.yaml/tasks.yaml; medido `PARCIAL` en crewAI-examples), **LangGraph**, AutoGen, Semantic Kernel, **MCP servers**, colas (Kafka/RabbitMQ/Redis) |
| DBA | Postgres, MySQL, SQL Server, dialectos | **Oracle PL/SQL** (familia declarada), **MongoDB, Redis, Cassandra, DynamoDB**, **Elasticsearch/OpenSearch**, **Weaviate/Milvus/Pinecone/pgvector** como unidades de datos |
| AI Engineer | igual que Prompt Engineer | igual, más MLflow/Bedrock/Vertex/Azure AI como dependencias declaradas |

### 1.1 Catálogo de perfiles a construir, por olas

Cada perfil sigue el contrato (`stack_profile.contract.md`): detección determinista, unidades
(`state_rules` para lo que persiste, `endpoint_rules`/`handler_hint_patterns` para lo que se
ejecuta), y linaje (`lineage_rules`/`orm_rules`) donde hay datos. Todos **aditivos** sobre
`python` (base) salvo donde se dice. Cada uno se falsa sobre un repo público antes de instalarse.

**Ola 1 — el núcleo de los seis roles (6 perfiles)**

| Perfil | Detecta por | Unidades que crea | Linaje | Banco público para falsar |
|---|---|---|---|---|
| `python-pyspark` | `pyspark`, `databricks-*`, `delta-spark`; firma `from pyspark` / `SparkSession` | tablas y rutas (`spark.table("x")`, `saveAsTable("x")`, `.load("s3://…")`, `.save(path)`), jobs (`if __name__` + `SparkSession.builder`) | `writes`: `saveAsTable`, `insertInto`, `.write…save`, `MERGE INTO` (Delta); `reads`: `spark.table`, `spark.read…load`, `spark.sql(FROM …)` — las sentencias SQL en strings las leen las `lineage_rules` de `sql` vía `scan_extensions` (ya activo) | `databricks/delta-examples` o `apache/spark` `examples/src/main/python` (chico) |
| `notebooks` (base por extensión) | `.ipynb` (min_files 1) y `.py` de Databricks (`# Databricks notebook source`) | cada notebook = `module`; cada celda con `def`/`class` = unidad; celdas `%sql`/`spark.sql` entran al linaje | el de `python-pyspark`/`sql` sobre el código de las celdas | `databricks/notebook-best-practices`; un repo de Kaggle con `.ipynb` |
| `python-langchain` | `langchain`, `langgraph`, `langchain-core`; firmas `from langchain`, `StateGraph(` | **tools** (`@tool`, `StructuredTool`), **grafos** (`StateGraph`, `add_node`, `add_edge`), cadenas (`| ` Runnable), **retrievers/vector stores** (`PGVector(`, `Weaviate(`, `Pinecone(`, `Milvus(`) como unidades de datos | `writes`: `add_documents`, `from_documents`; `reads`: `similarity_search`, `as_retriever`, `invoke` sobre retriever | `langchain-ai/langgraph` `examples/`; `langchain-ai/rag-from-scratch` |
| `python-crewai` | `crewai`; firmas `from crewai`, `agents.yaml`/`tasks.yaml` | **agentes**, **tareas**, **crews** y **flows** (`@agent`, `@task`, `@crew`, `Flow`, `@start`/`@listen`) + su config YAML | tools de cada agente → `reads` de la fuente que abren | `crewAIInc/crewAI-examples` (ya clonado como `agentes`; hoy `PARCIAL` sin perfil: es la falsación directa) |
| `python-mcp` | `mcp`, `fastmcp`; firmas `FastMCP(`, `@mcp.tool` | **comandos MCP**: cada `@mcp.tool()`/`@server.tool()`/`@mcp.resource()`/`@mcp.prompt()` es un comando con su handler; el transporte (`stdio`/`sse`/`http`) es el `kind` | side effects: lo que el tool lea/escriba lo cubren los demás perfiles | `modelcontextprotocol/python-sdk` `examples/servers` |
| `nosql-vector` | `pymongo`/`motor`/`mongoengine`, `redis`, `cassandra-driver`, `boto3` (DynamoDB), `elasticsearch`/`opensearch-py`, `weaviate-client`, `pymilvus`, `pinecone`, `psycopg`+`pgvector` | **colecciones/índices/keys/tablas** como unidades de datos (`db["x"]`, `db.x`, `Table("x")`, `indices.create(index="x")`, `client.collections.create("X")`, `Collection("x")`, `Index("x")`); pgvector entra por `sql` | `orm_rules` de tres saltos como JPA: cliente → colección; `writes`: `insert_one/many`, `update_*`, `replace_one`, `delete_*`, `bulk_write`, `set/hset/lpush/xadd`, `put_item/batch_write`, `index(`/`bulk(`, `upsert(`/`insert(`; `reads`: `find*`, `aggregate`, `get/hget/xread`, `get_item/query/scan`, `search(`/`query(`/`similarity` | un repo Flask+Mongo (`MongoEngine` examples), `weaviate/recipes`, `pinecone-io/examples` |

**Ola 2 — lo que cada rol usa detrás (5 perfiles + 1 dialecto)**

| Perfil | Qué modela | Banco |
|---|---|---|
| `python-kafka` (`kafka-python`, `confluent-kafka`, `aiokafka`, `pika` para RabbitMQ) | **topics/colas** como unidades de datos; `send/produce/publish` = `writes`, `subscribe/consume/basic_consume` = `reads`; cada consumer loop = comando `worker` | `confluentinc/confluent-kafka-python` `examples/` |
| `python-ml` (`scikit-learn`, `torch`, `tensorflow`, `transformers`, `mlflow`, `optuna`) | entrypoints de entrenamiento/inferencia (`argparse`, `hydra`, `if __name__`) como comandos `cli`; `mlflow.log_model`/`save_pretrained`/`joblib.dump` = **modelos como unidades** (`state_kind: model`); `load_model`/`from_pretrained` = `reads` | `mlflow/mlflow` `examples/sklearn_elasticnet_wine`; `huggingface/transformers` `examples/pytorch` (uno) |
| `python-llamaindex` | índices, `VectorStoreIndex.from_documents` (writes), `as_query_engine`/`retrieve` (reads) | `run-llama/llama_index` `docs/examples` (uno) |
| `python-agents-otros` (AutoGen, Semantic Kernel, DSPy) | agentes y funciones registradas (`register_function`, `@kernel_function`, `dspy.Module`) como comandos/handlers | ejemplos oficiales |
| `python-llm-clients` (`openai`, `anthropic`, `google-generativeai`, `azure-ai-*`, `boto3` Bedrock, `vertexai`) | cada llamada `chat.completions.create` / `messages.create` / `generate_content` = **side effect externo** con el modelo como `external_source`; sirve a "qué modelos usa este repo y desde dónde" | cualquiera de los bancos de Ola 1 |
| dialecto `oracle` en `sql.yaml` | PL/SQL (`CREATE OR REPLACE PACKAGE`, `.pks/.pkb`), hoy familia declarada sin dialecto | un repo con paquetes PL/SQL |

**Ola 3 — declarativo y cloud (familias ya reconocidas):** ADF/Synapse (`pipeline/*.json`),
Glue/Dataflow (Beam), Terraform, Kubernetes. Cada uno es un perfil de `applies_to` sobre JSON/YAML/HCL.
Se construyen cuando un repo real del equipo los traiga (la notificación de §1.2 lo dirá).

### 1.2 Enterarse cuando a un compañero le falta un perfil

Hoy INVENTORY escribe `unprofiled_families_found` y `unknown_stack` (en el repo y en el registry
local) y nadie fuera de esa máquina lo ve. Mecanismo:

1. **INVENTORY crea la solicitud sola.** Si termina en `unknown_stack` o con familias sin
   perfil, P.6 anexa una entrada `perfil_faltante` con `{stack, familias, n_archivos, ejemplos,
   repo, quien, fecha}` en `~/.claude/nexus/solicitudes/perfiles.yaml` (con `registry.py`: anexar,
   no reescribir) y lo dice en la Tarjeta.
2. **La app las lleva a un lugar compartido.** NEXUS Desktop ya tiene la vista Solicitudes; se le
   agrega "enviar": un commit al repo `skills-nexus` del equipo en `solicitudes/<maquina>.yaml`
   (rama `solicitudes`, sin tocar `main`) o, si el compañero no tiene acceso de escritura, un
   archivo en una carpeta de red que el architect decida. **Decisión del architect (§7.2).**
3. **El architect lo ve al arrancar:** el SessionStart del framework lista las solicitudes nuevas
   (`N perfiles pedidos: pyspark (3 repos), mongo (1)`).

Falsación: correr INVENTORY sobre `microdemo` (Go/C#, sin perfil) → aparece la solicitud con las
familias; la app la muestra; el commit en `solicitudes/` llega.

## 2. "Lo que sea del repo se contesta con NEXUS": consulta primero

**Qué significa, con honestidad:** el índice responde *dónde está, quién lo usa, qué se rompe,
qué sabemos de la tabla, qué riesgos hay, qué se decidió, qué no sabemos*. Una pregunta de
*por qué* una función hace algo se contesta **leyendo el código que el índice señala**. Lo que
se garantiza es el orden: **primero el índice, después el código, nunca al revés**. Hoy eso es
prosa que el modelo obedece 3 de 6 veces (medido). Para garantizarlo hace falta un candado.

**Mecanismo: `hooks/consulta_gate.py` (PreToolUse `Grep|Glob`).** En un repo indexado, el primer
`Grep`/`Glob` sobre archivos del repo dentro de un turno se **niega** si en ese turno no hubo
ninguna llamada a `indice_consulta.py`. El mensaje de denegación trae los comandos de la Regla 0
ya armados (`regla_cero.py`), así que la sesión los copia y sigue. Después de una consulta, el
resto del turno es libre: el índice guió, el código se lee.

- Estado por turno: `hooks/knowledge_first.py` (UserPromptSubmit, existe) estampa
  `.nexus/_turno.json` `{n, consultas: 0}`; un PostToolUse `Bash` suma cuando el comando
  contiene `indice_consulta.py`. `Read` no se gatea (abrir un archivo que el índice citó es lo
  correcto).
- Escotillas: la respuesta del índice con `n: 0` o `huecos` libera el turno (no tiene sentido
  exigir dos consultas vacías); el architect puede escribir `sin índice` en el prompt; y el
  gate solo actúa si `proyectos.legible = 1` en el índice.
- Modo `avisar` (deja pasar y agrega el aviso) vs `deny`: configurable en el bloque NEXUS del
  `CLAUDE.md` del repo (`consulta_primero: deny`). **Recomendación: `deny` por defecto** para el
  equipo; es el único modo que garantiza algo. **Decisión del architect (§7.1).**
- Es la misma clase que `scope_guard`: cableado en `settings.json` por el instalador, con su
  evento en el log para verificar que vive (verificación-de-vida, `framework_coupling.md`).

**Falsación:** `banco_promesa.py` brazo B sobre las 6 preguntas de petclinic: hoy 3/6 consultas;
con el gate, 6/6, y la respuesta no empeora. Test unitario del hook con un turno sin consulta
(deny) y con consulta (allow).

## 3. Vigencia automática: detectar commits y push de otros, correr sentinel, avisar

Sentinel es una skill: clasifica cada cambio (tipo, intención, severidad) e invalida el ledger.
Eso necesita al modelo y cuesta; **no se puede correr desde un hook**. Lo que sí es mecánico y
gratis es **saber que hay cambios, de quién, y qué conocimiento tocan**, y eso es lo que se
automatiza. Sentinel corre cuando la persona dice que sí — con toda la información delante.

**Mecanismo A — `hooks/vigencia_sessionstart.py` (SessionStart, todos los eventos).** En un repo
indexado:
1. `git fetch --quiet` con tope de 5 s (si no hay red, se dice y se sigue; nunca bloquea).
2. Compara `repo_hash_indexado` (del índice) con `HEAD` y con `@{upstream}`: commits **propios**
   sin analizar (autor = `git config user.email`) y commits **de otros** sin traer o sin analizar.
3. Cruza los archivos cambiados (`git diff --stat <hash>..HEAD` y `..@{upstream}`) con
   `coverage_ledger.yaml#source_files` → **qué unidades y flujos quedaron en duda**, y con
   `operational_map.yaml#data_units` → qué tablas.
4. Imprime la advertencia, corta y accionable:
   ```
   [NEXUS] El conocimiento de este repo va 4 commits atrás (2 tuyos, 2 de <compañero>).
           Tocan 6 archivos → 3 flujos y 1 tabla modelados quedan en duda:
             src/api/orders.py  → FLOW:create-order, DATA:orders
             src/api/users.py   → FLOW:create-user, FLOW:update-user
           Es importante mantener NEXUS al día: corre /nexus-sentinel (ver el diff y reclasificar)
           y después /nexus-extract --next para lo que quede stale.
   ```
   La misma línea entra a la Regla 0 (`regla_cero.py` ya tiene `adelante`; se le agrega el
   detalle) para que una sesión que consulta sepa que puede estar citando líneas movidas.
5. Mientras no se corra sentinel, `knowledge_first.py` repite el aviso en una línea por prompt.

**Mecanismo B — la app.** En el refresco de 5 minutos hace el mismo `git fetch` + comparación por
proyecto y muestra en Proyectos y en *Empieza aquí*: "**N commits sin analizar (M de otros)**",
con el detalle de unidades en duda y el botón que ya existe (Reindexar) más uno nuevo que abre la
terminal con `/nexus-sentinel` en ese repo. `--avisar` ya existe para la notificación de escritorio.

**Lo que NO hace:** correr sentinel ni re-extraer sin que alguien lo pida. Re-extraer cuesta
dinero por flujo; es una decisión de la persona con el aviso delante, no de un hook.

**Falsación:** en `spring_petclinic`, hacer dos commits locales (uno propio, uno con `--author`
distinto) que toquen `OwnerController.java`; abrir sesión → el aviso nombra los 2 commits, el
archivo y `FLOW:create-owner` + `DATA:owners`; la app muestra "2 commits sin analizar". Test del
hook con un repo de fixture.

## 4. NEXUS Desktop y el framework siempre al día

Dos cosas distintas que hoy se confunden: **el framework** (`~/.claude/nexus`, skills, hooks) y
**la app** (el MSI). La app ya instala y actualiza el framework (`engine.py update --repo <url>`);
lo que falta es que alguien lo dispare y que la app sepa que ella misma está vieja.

**Framework (mecanismo existente, se automatiza):**
1. Al arrancar, la app consulta la versión remota (`git ls-remote` del repo `skills-nexus` del
   equipo o el `CORE.md` crudo) y la compara con `nexus/.installed/manifest.json`. Si hay nueva:
   banda "Framework 1.30.0 disponible (tienes 1.29.0) — Actualizar" → `engine.py update --repo`.
2. El SessionStart del framework dice lo mismo en la terminal, una línea.
3. `nexus-prepare` P.1 exige una **versión mínima de la app instalada** que el framework declara
   (`nexus/.installed/manifest.json#app_min`); si la app es vieja, lo dice antes de correr (es lo
   que pasó con la 0.1.0: la guarda de T-31 se negaba en silencio a tocar el índice v7).

**App (nuevo):**
1. Publicar cada MSI como **release en el GitLab de `nexus-desktop`** (tag `v0.2.0`, el `.msi` y
   un `latest.json` `{version, url, notas}`). Es un paso del cierre de cada versión, no manual.
2. La app consulta `latest.json` al arrancar y en el refresco; si hay versión mayor: banda
   "NEXUS Desktop 0.3.0 disponible — Descargar" con el enlace. Instalar sigue siendo doble clic
   con elevación; el actualizador automático de Tauri (firma + endpoint HTTPS) es la versión
   completa y se hace cuando el GitLab tenga el endpoint estable.
3. **Decisión del architect (§7.2):** el GitLab del equipo como canal único (releases de la app +
   `skills-nexus` para el framework + rama `solicitudes`), o una carpeta de red.

**Falsación:** con la 0.2.0 instalada y un `latest.json` que diga 0.3.0, la app muestra la
banda; con `CORE.md` remoto en 1.30.0 y local 1.29.0, la banda del framework y la línea del
SessionStart aparecen; `prepare` con `app_min` mayor que la instalada se detiene diciendo cuál.

## 3b. Repos sin git: se pregunta una vez, y nada se fuerza

**Decisión del architect (2026-09-06):** varios compañeros tienen repos de investigación que no
van a subir a git. NEXUS **pregunta** si el repo va a vivir en git y **no obliga** a configurarlo.

Medido antes de diseñar: 23 de 33 skills mencionan git, pero lo *necesitan* tres: INVENTORY (el
ancla `repo_hash_at_update` es el commit), los handoffs de DISCOVER/MAP/EXTRACT (verifican esa
ancla) y SENTINEL (usa `git diff` para rangos de línea y `git log` para el historial). Sentinel ya
compara por `content_hash` de **todos** los archivos (umbral 1.00): detectar qué cambió no depende
de git. Hoy, sin git, el header dice `[no-git-repo]` y el ancla queda `pending`: el conocimiento se
escribe sin poder saber después si sigue vigente.

**Mecanismo:**
1. **Una pregunta, una vez.** En `nexus-prepare` P.0 (o en INVENTORY si se invoca sola), cuando
   `git rev-parse` falla: «Este repo no está en git. ¿Va a estarlo? — **sí** (inicialízalo tú, o
   dime y lo hago con `git init`) / **no, es de investigación**». La respuesta se guarda en
   `_state.yaml#repo.vcs: git | ninguno` y en el registry, y no se vuelve a preguntar. NEXUS nunca
   corre `git init` por su cuenta.
2. **Una sola fuente del ancla: `nexus/tools/ancla.py`.** Devuelve `{tipo: git, hash: <sha>}` o
   `{tipo: arbol, hash: sha256 de (ruta, content_hash) de todos los archivos en scope}` — los
   mismos `content_hash` que INVENTORY ya calcula, con las mismas exclusiones. Las skills que hoy
   hacen `git rev-parse HEAD` para el ancla llaman a la herramienta; el campo sigue llamándose
   `repo_hash_at_update` (ningún lector cambia) y gana `ancla_tipo`. El índice y la app lo tratan
   igual: un hash es un hash.
3. **Vigencia sin git.** El hook de §3 y el refresco de la app recalculan el hash del árbol
   (`mtime`+tamaño primero; hash completo solo si algo cambió) y dicen «**N archivos cambiados
   sin analizar**» en vez de «N commits», con el mismo cruce contra el ledger. Sin git no hay
   «de otros»: se dice «sin autor (repo sin git)».
4. **Sentinel sin git.** El camino por `content_hash` es el principal y no cambia; los rangos de
   línea (`git diff`) y el historial (`git log`) pasan a **opcionales**: sin git, el cambio se
   clasifica a nivel archivo y se invalidan las units cuyos `source_files` cambiaron (que es la
   regla INVALIDATE del ledger). Se declara en la Tarjeta: «sin git: cambios a nivel archivo».
5. **Ignore.** El bloque de `.gitignore` solo se escribe con `vcs: git`; `.dockerignore` sigue
   si hay `Dockerfile`; `solo_temporal/` y `.nexus_preview/` siguen excluidos del escaneo por
   INVENTORY, con o sin git.
6. **Lo que se pierde sin git, dicho:** no hay "quién cambió qué" ni historial para `--vigencia`;
   la Regla 0 lo advierte con «repo sin git: la vigencia es por contenido».

**Falsación:** copiar `spring_petclinic` sin `.git` → `prepare` pregunta, se responde «no»,
corre entero, `repo_hash_at_update` trae un hash de árbol con `ancla_tipo: arbol`, el índice lo
indexa y la app lo muestra «al día»; tocar un archivo → el hook y la app dicen «1 archivo cambiado
sin analizar → FLOW:x, DATA:y»; `/nexus-sentinel` invalida esas units. Test de `ancla.py`: mismo
árbol → mismo hash; un byte distinto → otro hash; con `.git` → el sha del commit.

## 5. La prueba de entrega (una sola vez, después de las olas 1 y de §2–§4)

En la máquina de **un compañero**: instalar el MSI → `/nexus-prepare` sobre **su** repo (con
alguien mirando la app) → sesión nueva con seis preguntas de las clases C1–C10 → un ciclo real
`/nexus-fix` → `/nexus-correct` → `/nexus-testing` sobre un bug de ese repo → un commit y una
sesión nueva para ver el aviso de vigencia. Lo que falle ahí es lo que se corrige antes de
repartirlo; lo que no, se documenta como límite conocido y se entrega.

## 6. Orden y costo

| Pieza | Costo en modelo | Tiempo | Depende de |
|---|---|---|---|
| §2 consulta primero (hook + test + banco B 6/6) | ~2 USD (banco) | medio día | decisión §7.1 |
| §3 vigencia (hook + app + test) | 0 | un día | — |
| §4 app y framework al día | 0 + publicar release | un día | decisión §7.2 |
| §1.2 solicitudes automáticas | 0 | medio día | decisión §7.2 |
| Ola 1 (6 perfiles, cada uno con banco público) | ~3–4 USD por perfil (inventory + map) ≈ 20–25 USD | 3–4 días | — |
| Ola 2 | ≈ 20 USD | 3 días | ola 1 |
| §5 prueba de entrega | ~15 USD (pipeline + preguntas + fix) | medio día con el compañero | todo lo anterior |

Orden recomendado: **§3 y §4 primero** (son los que cambian la experiencia diaria y no cuestan
modelo), luego **§2**, luego la **Ola 1** empezando por `python-pyspark`, `python-crewai` (banco ya
clonado) y `python-langchain`, y la prueba de entrega con el primer compañero cuyo repo caiga en
esos perfiles.

## 7. Decisiones del architect

1. **Modo del candado de consulta:** `deny` por defecto (recomendado) o `avisar`.
2. **Canal compartido:** el GitLab del equipo (`skills-nexus` para framework y solicitudes;
   releases de `nexus-desktop` para el MSI) — recomendado — o una carpeta de red.
3. **Confirmar la Ola 1** y su orden, o mover a la Ola 1 alguno de la 2 si un compañero lo
   necesita ya (por ejemplo `python-kafka` si el primer repo es de streaming).
