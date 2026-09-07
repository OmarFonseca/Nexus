# PLAN · Ola 2 de perfiles, dialecto spark_sql y ensayo de instalación

**Para quién:** una sesión nueva (Opus), con este archivo como única instrucción.
**Por qué existe:** la Ola 1 de `DESIGN_entrega-equipo.md` quedó ejecutada el 2026-09-06 (seis
perfiles, `celdas.py`, `reglas.py`, `state_kind: collection`) y el architect decidió que la prueba
con un compañero (§5) se hace **sobre un producto terminado**: primero la Ola 2 completa, el
dialecto `spark_sql` que el contrato lista y no existe, y un ensayo de instalación desde cero.
**Estado del que se parte:** framework `~/.claude` en `200de73`, app `nexus-desktop` en `6e4c76e`,
22/22 tests, gates y bench en verde. Plan vivo previo cerrado en `.nexus/_plan-entrega-equipo.md`;
lo aprendido está en `.nexus/_handoff.md` y en la memoria `nexus-entrega-equipo-estado`.

## 0. Reglas de ejecución (no negociables)

1. **Contrato de anclaje antes de tocar nada** (`skills/nexus-anclaje`): `.nexus/_task_contract.json`
   en `~/.claude` con `puerta: construir`, `scope_in` = `['.nexus/*', 'nexus/tools/*',
   'nexus/tools/tests/*', 'nexus/*.contract.md', 'nexus/stack_profiles/*', 'nexus/framework_coupling.md',
   'nexus/acoplamiento_verificadores.yaml', 'nexus/MEJORAS.md', 'nexus/docs/nexus-overview.html',
   'nexus/registry_of_projects.yaml', 'nexus/DESIGN_entrega-equipo.md', 'nexus/PLAN_ola-2.md',
   'nexus/CORE.md', 'skills/**', 'hooks/*.py', 'C:/Proyectos_MOFV/nexus-desktop/**',
   'C:/Proyectos_MOFV/Nexus_bancos/**', 'projects/C--Users-mixtli-fonseca--claude/memory/*']` y
   `scope_out` = `['install.ps1', 'install.sh', 'C:/Proyectos_MOFV/asistente-voz/**',
   'C:/Proyectos_MOFV/Agentes-bigdata/**', 'C:/Proyectos_MOFV/Nexus_DWH/**']`. Los instaladores
   quedan fuera hasta la etapa 4, que los abre con confirmación del architect.
2. **Plan vivo** en `.nexus/_plan-ola-2.md` con las piezas de §2 y §3 como casillas; cada una se
   tacha con evidencia (test N/N, conteos del banco, commit). Todo desvío se declara.
3. **Nada se commitea ni se pushea en los bancos** (`Nexus_bancos/*`). Los commits van al
   framework y a la app, **sin push** en ninguno. Mensajes en español neutro, imperativo,
   <= 72 caracteres, sin rastro de IA; `python nexus/tools/check_lexico.py` antes de cada commit.
4. **Todo lo que el framework escribe lo lee la app.** Si una pieza crea una forma nueva (un
   `state_kind`, una sección, un campo), va al contrato del artefacto, a `indice.contract.md`
   §2.2 si el índice la lee, a un lector en `lectura.rs`, a un caso del `bench_indice.py` y a un
   test del framework. La Ola 2 no debería necesitar formas nuevas: `collection` y `model` ya
   existen en el enum de `state_kind`.
5. **B37, las cuatro copias.** Cada perfil nuevo va a `stack_profiles/_index.yaml` (entrada con
   `composition`), a la tabla §7 de `stack_profile.contract.md`, a la lista de CORE §20.6 y a la
   tabla de perfiles de `nexus/docs/nexus-overview.html`; y **retira su familia de
   `unprofiled_families`** si la cubre (`orquestador_alterno`, `motor_sin_dialecto`, etc.).
   `check_guia` y `check_perfiles` lo verifican en el pre-commit; las otras dos copias no tienen
   gate: grep de `orm-jpa` en los cuatro archivos muestra la forma.
6. **Los patrones se miden antes de escribirse.** `python Nexus_bancos/_nexus_run_scripts/medir_perfil.py
   <perfil.yaml> <banco> [--ext .py,.ipynb]` cuenta cada regla sobre el banco; los conteos van al
   test como referencia. Correr también sobre **dos bancos de control** que no usen el stack
   (`chat_langchain`, `deep_research`, `agentes`): toda regla que dispare ahí es un falso, y hoy
   cayeron siete clases de falsos así (`x = row["_id"]` como colección, `.search(` sobre
   `re.search`, `srv = Server()` de una clase propia, `= Agent(` sin palabra clave).
7. **Un test pasa por su código de salida, no por su última línea.** `python test.py > /dev/null;
   echo $?` — un `| tail -1` dentro de una cadena `&&` dejó entrar un commit con un test rojo.
8. **Los heredocs de Bash se comen las barras dobles** en esta máquina: un script de Python con
   regex se escribe con la herramienta Write a un archivo (en `_nexus_run_scripts/` o en
   `nexus/tools/`), nunca inline. Las ediciones con backslashes van con Edit, no con sed/python inline.
9. **Las corridas en vivo** (`_nexus_run_scripts/corrida_pipeline.py`) llevan en el prompt:
   *"Ejecuta cada skill en primer plano, en esta misma sesión: NO lances subagentes ni tareas en
   segundo plano"* y *"ante el gate de monorepo elige la opción recomendada sin preguntar"*. Sin
   lo primero `claude -p` cierra el turno esperando una notificación y la corrida muere (2.64 USD
   perdidos el 2026-09-06). Se lanzan en background y se espera la notificación; el clon es
   desechable (`_falsacion_<banco>`), se registra solo y se borra su `.nexus/` antes de repetir.
10. **El motor de los patrones es `re` sobre el archivo entero**, nunca grep por línea:
    `python nexus/tools/reglas.py <profile_id> <repo> --seccion <x> --json` devuelve cada acierto
    con `archivo:línea`. Si un patrón nuevo cruza renglón, se prueba con `reglas.py`, no con grep.
11. **Escalera del código que no se escribe.** Antes de una herramienta nueva: ¿ya existe en
    `nexus/tools/` (`reglas.py`, `celdas.py`, `medir_perfil.py`, `ancla.EXCLUIDOS`)? Reusar.

## 1. Procedimiento por perfil (el mismo para los cinco; ~1 h cada uno sin modelo)

1. **Banco.** `git clone -q --depth 1 [--filter=blob:none --sparse] <url> Nexus_bancos/<id>` (con
   `git sparse-checkout set <dir>` si el repo es grande). Confirmar que hay código real:
   `find <id> -name '*.py' | wc -l` y, si son notebooks, `python _nexus_run_scripts/medir_notebooks.py <id>`.
   Un clon que queda solo con `.git` (pasó con `weaviate/recipes`) se descarta y se anota.
2. **Formas reales.** `grep -rhoE` de los constructores, decoradores y verbos del stack sobre el
   banco, con `sort | uniq -c`. Escribir el perfil contra lo que hay, no contra la documentación.
3. **Perfil** `nexus/stack_profiles/<id>.yaml`: `profile_schema_version: 3`, `composition: additive`
   sobre `python` (salvo que se diga), cabecera con el POR QUÉ y los conteos medidos. Secciones
   según lo que el stack tenga: `detection` (deps + firmas de import), `endpoint_rules` /
   `handler_hint_patterns`, `state_rules` (solo con nombre literal; `state_kind` del enum),
   `discover_hints.dynamic_dispatch_signals` (nombres que llegan por variable o ambiente),
   `data_rules.lineage_rules` (`target_section: external_sources | storage_locations` cuando no
   es una unidad), `data_rules.orm_rules` cuando el acceso va por la variable que guarda el cliente
   (patrón `entity_table` + `access`, ver `nosql-vector.yaml`), `map_hints` (cli/worker/scheduled)
   y `notes` con lo que NO modela. Modelo: `python-mcp.yaml` (endpoints), `nosql-vector.yaml`
   (orm), `python-pyspark.yaml` (cadenas multi-renglón).
4. **Medir:** `medir_perfil.py <yaml> <banco>` y sobre los dos controles. Ajustar hasta que los
   controles den 0 en `RULE-*`. `python nexus/tools/check_perfiles.py` (claves de `detection`).
5. **Test** `nexus/tools/tests/test_perfil_<id>.py`: fixtures del banco (3 archivos: la forma
   principal, la secundaria, y un **control sin el stack** que comparta verbos), 5–6 casos, y un
   último caso `skipUnless(banco clonado)` con los conteos de referencia. Correr por código de salida.
6. **Cuatro copias** (regla 5) + retirar la familia de `unprofiled_families` si la cubre.
   `python nexus/tools/check_guia.py`.
7. **`reglas.py` en vivo:** `python nexus/tools/reglas.py <id> Nexus_bancos/<banco>` debe dar los
   mismos conteos que el test (es el motor que usarán INVENTORY y MAP).
8. **Commit** (`perfil: <id>, <qué modela en cinco palabras>`), tras `check_lexico`. El
   pre-commit corre la consistencia, `check_perfiles`, `check_guia`, `check_acoplamiento`, etc.
9. Tachar en el plan vivo con: tests N/N, conteos, commit, y los rojos que atrapó el test.

## 2. Las seis piezas (orden recomendado)

| # | Perfil | Detecta por | Unidades | Linaje / comandos | Banco público | Trampas conocidas |
|---|---|---|---|---|---|---|
| 1 | `python-llm-clients` | deps `openai`, `anthropic`, `google-generativeai`, `google-genai`, `azure-ai-inference`, `boto3` (Bedrock por firma `bedrock-runtime`), `vertexai`, `litellm`; firmas de import | ninguna | `lineage_rules` **reads** a `external_sources`: `client.chat.completions.create(`, `messages.create(`, `generate_content(`, `invoke_model(`, `litellm.completion(`; la fuente es el proveedor (grupo `source` fijo por alternativa) y, si `model=` es literal en la misma llamada, se captura como `var` en una `template_rule` | `chat_langchain`, `deep_research`, `agentes` (ya clonados) + `openai/openai-python` `examples/` (sparse) + `anthropics/anthropic-sdk-python` `examples/` | `.create(` es genérico: exigir el prefijo `.chat.completions.` o `.messages.`; `init_chat_model(` es de langchain, no cuenta aquí. Bancos de control: `pyspark`, `mongo_flask` |
| 2 | `python-kafka` | deps `kafka-python`, `confluent-kafka`, `aiokafka`, `pika`, `faststream`; firmas | topics y colas como `collection` cuando el nombre es literal: `KafkaProducer`/`Producer` con `.send("t"`/`.produce("t"`, `KafkaConsumer("t"`, `.subscribe(["t"`, `queue_declare(queue="q"`, `basic_publish(routing_key="q"` | writes: `send/produce/basic_publish`; reads: `subscribe/consume/basic_consume/poll`; acceso por variable con `orm_rules` (`producer = KafkaProducer(` → entidad); `map_hints.worker_patterns`: `for msg in consumer:`, `consumer.poll(`, `channel.start_consuming(` | `confluentinc/confluent-kafka-python` `examples/`; `dpkp/kafka-python` `example.py`; `pika/pika` `examples/` | `.send(` y `.poll(` son genéricos (sockets, asyncio): solo cuentan resueltos por variable o con topic literal. `queue_declare(queue=` puede venir en la línea siguiente: probar con `reglas.py` |
| 3 | `python-ml` | deps `scikit-learn`, `torch`, `tensorflow`, `transformers`, `mlflow`, `optuna`, `xgboost`, `lightgbm`; firmas | modelos como `state_kind: model` cuando se guardan con nombre o ruta literal: `mlflow.<flavor>.log_model(…, "nombre"`/`registered_model_name=`, `joblib.dump(m, "ruta.pkl"`, `torch.save(…, "ruta.pt"`, `.save_pretrained("ruta"`, `model.save("ruta"` | writes = los mismos guardados (a `storage_locations` si es ruta); reads: `joblib.load(`, `torch.load(`, `from_pretrained("nombre"` (external_source si es un id de Hub), `mlflow.pyfunc.load_model("models:/…"`; `map_hints.cli_patterns`: `argparse.ArgumentParser(` + `if __name__`, `@hydra.main`, `mlflow.start_run(`; `dynamic_dispatch_signals`: `args.model_path`, `os.environ["MODEL_`… | `mlflow/mlflow` `examples/` (sparse: `sklearn_elasticnet_wine`, `pytorch`); `huggingface/transformers` `examples/pytorch/text-classification` (sparse) | `.save(` y `.load(` son de todo: exigir el módulo (`torch.save`, `joblib.dump`) o la ruta literal con extensión (`.pkl`, `.pt`, `.h5`, `.joblib`). No confundir `model.fit(` con una unidad: es ejecución, no estado |
| 4 | `python-llamaindex` | deps `llama-index`, `llama-index-core`; firmas `from llama_index` | índices con nombre como `collection` (`PineconeVectorStore(index_name=`, `ChromaVectorStore(chroma_collection=`, `StorageContext.from_defaults(persist_dir="…"` → `storage_locations`) | writes: `VectorStoreIndex.from_documents(`, `.insert(`, `.persist(persist_dir=`; reads: `.as_query_engine(`, `.as_retriever(`, `.retrieve(`, `load_index_from_storage(`; handlers: `@tool`? no — `FunctionTool.from_defaults(fn=`, `QueryEngineTool(`; comandos: `AgentRunner`/`ReActAgent.from_tools(` | `run-llama/llama_index` `docs/docs/examples` (sparse; son `.ipynb`: `reglas.py` y `medir_perfil.py` los leen por celdas) | `.insert(` y `.retrieve(` genéricos: resolver por variable (`index = VectorStoreIndex…` → entidad). El vector store envuelto por LangChain NO es de este perfil |
| 5 | `python-agents-otros` | deps `pyautogen`/`autogen-agentchat`, `semantic-kernel`, `dspy`/`dspy-ai`; firmas | handlers: `register_function(`, `@kernel_function`, `class X(dspy.Module)`, `AssistantAgent(name="…"`, `ConversableAgent(` con `name=` literal (nombre del agente como sub-unit) | comandos: `initiate_chat(`, `GroupChat(`/`GroupChatManager(`, `kernel.invoke(`, `dspy.settings.configure(`; lecturas externas: `dspy.LM("proveedor/modelo"` a `external_sources` | `microsoft/autogen` `python/samples` (sparse); `microsoft/semantic-kernel` `python/samples` (sparse); `stanfordnlp/dspy` `examples/` | AutoGen tiene dos APIs (0.2 `autogen` y 0.4 `autogen_agentchat`): firmas para ambas. `Agent(` de CrewAI ya lo cubre `python-crewai`: no duplicar |
| 6 | dialecto `oracle` en `sql.yaml` | `dialect_detection` nuevo: `dialect: oracle`, `markers`: `CREATE\s+OR\s+REPLACE\s+PACKAGE`, `\bBEGIN\b.*\bEND\s*;`, `NVL\(`, `SYSDATE`, `FROM\s+DUAL`, `VARCHAR2`, `NUMBER\(`; `path_hints`: `\.pks$`, `\.pkb$`, `\.plb$`; `external_excludes`: `^(?:SYS|DBMS_\w+|UTL_\w+|ALL_\w+|USER_\w+|DBA_\w+)` | los `state_rules` de `sql` ya cubren `CREATE TABLE/VIEW/PROCEDURE/FUNCTION`; agregar `RULE-ST-SQL-PACKAGE` (`state_kind: procedure`, patrón `CREATE\s+OR\s+REPLACE\s+PACKAGE(?:\s+BODY)?\s+(?P<name>[\w.]+)`) y `language_extensions` `.pks/.pkb/.plb: sql` | `MERGE`/`INSERT` ya existen; `FROM DUAL` no es una fuente: va a `external_excludes` | `oracle-samples/db-sample-schemas` (tiene paquetes y DDL) | Retirar `motor_sin_dialecto` de `unprofiled_families` **solo la parte de Oracle** (DB2 y Teradata siguen sin dialecto: dejar la entrada con esos dos). `test_perfil_sql_oracle.py` con los marcadores y un control T-SQL que no debe dar oracle |

Después de las seis: **`spark_sql`** en `sql.yaml`, que el contrato §2 lista y no existe:
`markers` `USING\s+DELTA`, `CREATE\s+(?:OR\s+REPLACE\s+)?TEMP(?:ORARY)?\s+VIEW`, `OPTIMIZE\s+\w`,
`ZORDER\s+BY`, `MERGE\s+INTO.*WHEN\s+NOT\s+MATCHED`, `%sql`; `path_hints` `\.ipynb$` (desempate,
nunca gana solo). Banco: los `.ipynb` de `Nexus_bancos/delta` (87 notebooks, 156 `spark.sql`).

## 3. Corridas en vivo (las únicas que cuestan modelo)

- **Una corrida completa** de `nexus-prepare` sobre un banco que combine varios perfiles de la
  Ola 2. Candidato: `mlflow/mlflow` examples (ml + llm-clients) o `microsoft/autogen` samples
  (agents-otros + llm-clients). Clon desechable `_falsacion_<id>`, prompt de la regla 9,
  ~8 USD y 15–30 min reales. Verificar en el resultado: `stack_profiles_applied` con los perfiles
  nuevos y `basis`, `kind: handler`/`endpoint` con `detection_rule: <perfil>:…`, comandos con los
  `MAP-*` del perfil, `external_sources` con los proveedores, `data_units` con los `model`.
- **Un MAP solo** (`/nexus-map`, ~2.5 USD) sobre `Nexus_bancos/delta` tras `spark_sql`, para ver
  el dialecto aplicado a las celdas y las tablas Delta con sus escritores.
- Un defecto que aparezca en la corrida se anota con el formato de §6 y **se corrige en el
  framework** si es del framework (es lo que pasó tres veces en la Ola 1). Después de corregir,
  se vuelve a falsar lo corregido, no toda la corrida.

## 4. Ensayo de instalación desde cero (con el architect)

Requiere sus tres decisiones de `DESIGN_entrega-equipo.md` §7: destino del feed de releases y
`config.json#feed_url`; canal de las solicitudes de perfil; publicar la release 0.2.0 / 1.29.0
(`engine.py publicar --source … --destino … --msi …`). Con eso: en un perfil de Windows limpio o
con `NEXUS_CLAUDE_DIR` temporal, instalar desde la release, abrir la app, clonar un repo chico
(`Nexus_bancos/microdemo`), correr `/nexus` y el pipeline, y anotar cada fricción como defecto.
Aquí sí se abre el scope a `install.ps1`, con confirmación explícita.

## 5. Cierre

`MEJORAS.md` T-35 (la fila ya narra la Ola 1: agregar la Ola 2 y el ensayo), estado en la
cabecera de `DESIGN_entrega-equipo.md`, `.nexus/_handoff.md`, memoria (`mem_save` y el archivo
`nexus-entrega-equipo-estado.md`), todos los tests (`for t in nexus/tools/tests/test_*.py`),
`check_gates`, `check_indice`, `bench_indice.py` en la app, `npx --no-install tsc --noEmit` si se
tocó TypeScript. Commits sin push en ambos repos.

## 6. Formato de defecto (en el plan vivo, bajo la pieza)

```
- [+] <qué falló> · dónde (archivo:línea o corrida) · evidencia (conteo antes/después, costo) ·
  causa (perfil | framework | instrumento | banco) · fix (commit) o "queda" con motivo
```

## 7. Costo estimado

| Pieza | Modelo | Tiempo |
|---|---|---|
| Cinco perfiles + dialecto oracle | 0 | 6–7 h |
| `spark_sql` | 0 | 1 h |
| Corrida completa + MAP de delta | ~10–11 USD | 1 h de espera |
| Ensayo de instalación | 0 | 1–2 h, con el architect |
| Cierre | 0 | 1 h |
