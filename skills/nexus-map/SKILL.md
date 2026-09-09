---
name: nexus-map
description: NEXUS Capa 2 — construye el MAPA OPERACIONAL GLOBAL del sistema. Responde "¿cómo se conecta operacionalmente?" enumerando exhaustivamente comandos, caminos, plugins activos, handlers alcanzables, validators ejecutados, loops y componentes desconectados. Produce operational_map.yaml + el ranking de criticidad. Es la skill que impide la falsa sensación de comprensión: el mapa del bosque antes que los árboles. Trigger con "/nexus-map", "mapea el sistema", "qué comandos y caminos existen". NO traza comportamiento profundo (EXTRACT), NO ejecuta código. Agnóstico de stack (CORE §20).
---

# NEXUS-MAP v1.29.0 (Capa 2 — híbrida)

> **Comply with NEXUS-CORE v1.29.0** en `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

MAP responde **una sola pregunta**: *"¿cómo se conecta operacionalmente este sistema?"*

Construye el **esqueleto operacional global** ANTES de cualquier comprensión profunda
por flujo. Es breadth-first: cubre todo el sistema a profundidad superficial. Su
existencia obliga a confrontar la cobertura panorámica antes de poder extraer un flujo
— la respuesta estructural al modo de fallo que originó NEXUS. Detalle del artefacto:
`operational_map.contract.md`.

## nexus_contract

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-map
layer: 2
runtime_mode: hybrid
role: executor
requires: [nexus-discover]
produces:
  - .nexus_preview/operational_map.yaml
  - .nexus_preview/operational_map_summary.md  # view legible humano (M3)
  - coverage_ledger (UPDATE)                   # crea units command/command_path
inputs:
  static_analysis_depth: {required: false, default: full}      # full | bounded:<N>
  dynamic_dispatch_strategy: {required: false, default: cognitive_with_architect_fallback}
  desde_ancla: {required: false, default: false}               # P1.2 — rehacer solo lo que el drift tocó
exit_gates:
  - mapa_delta_completo: true                  # solo con `desde_ancla`: todo comando conservado sigue existiendo
  - inventory_consumed: true
  - discover_consumed: true
  - dynamic_dispatch_suspicion_addressed: true
  - all_commands_enumerated: true              # cobertura cognitiva declarada + reconciliacion cuadra (NO "0 faltantes" mecanico -- garantia cognitiva, CORE 2.6)
  - all_static_paths_resolved: true            # paths trazados cognitivamente bajo HVP; lo no resuelto queda HIPOTESIS, no se oculta
  - dynamic_dispatch_resolved_or_hypothesis: true
  - reachability_computed: true
  - loops_detected: true
  - disconnected_identified: true
  - endpoint_reconciliation_complete: true     # S-03 — unidades kind:endpoint del inventario 100% contabilizadas
  - command_reconciliation_complete: true      # contrato §12b — comandos cruzados contra su fuente EXTERNA
  - identity_fields_resolved: true             # contrato §14 — sin placeholders irresolubles
  - criticality_ranked: true
  - operational_skeleton_coverage: ">= 0.85"   # NEXUS-INV-002
  - summary_generated: true
  - atomic_write_succeeded: true
objective_check:
  - rule: artifact_validates_mechanically
    check: "`python ~/.claude/nexus/tools/validar_artefacto.py <ruta>.tmp --tipo operational_map` devuelve 0 antes del rename; el comando y su primera linea de salida se transcriben en la Tarjeta. Es una regla y no prosa porque, como prosa, spring_rw la omitio 5/5 y react_rw la cumplio 5/5 en la misma version (EVAL_verificacion-correcciones.md VER-spring_rw-002)"
    severity_if_fail: critical
  - rule: skeleton_coverage_reproducible
    check: "recompute operational_skeleton_coverage with formula == stored"
    severity_if_fail: critical
  - rule: commands_entry_points_valid
    check: "every command.entry_point.file exists in inventory.yaml"
    severity_if_fail: critical
  - rule: inventory_endpoints_reconciled
    check: "endpoint_reconciliation.unaccounted == 0 AND endpoint_reconciliation.inventory_endpoint_units == count(inventory.yaml kind:endpoint units + EP: sub_units) AND sum(endpoint_reconciliation.accounted.*) == inventory_endpoint_units"
    severity_if_fail: critical
  - rule: commands_reconciled_against_source
    check: "si command_reconciliation.source_of_truth.kind no es `none` — source_total fue OBTENIDO ejecutando la fuente en esta corrida (no transcrito) AND map_enumerated == len(commands[]) AND unaccounted == 0. Contrato §12b: la garantía commands_enumerated == commands_total es autoconsistente y NO detecta deriva"
    severity_if_fail: critical
  - rule: no_unresolved_placeholders
    check: "repo_hash_at_update y last_updated tienen valores resueltos — un literal `<...>`, `TODO` o vacío hace fallar ABIERTO todo gate que los compare (contrato §14)"
    severity_if_fail: critical
  - rule: path_nodes_resolvable
    check: "every path.sequence[].node resolves to a unit in inventory or map's commands/paths"
    severity_if_fail: critical
  - rule: handler_reachability_consistent
    check: "every handler.reachable_from references an existing command"
    severity_if_fail: critical
  - rule: loops_have_classification
    check: "every loop has base_case_detected:true OR risk:high"
    severity_if_fail: important
  - rule: criticality_ranking_complete
    check: "every unit with operational_criticality has derivable score"
    severity_if_fail: important
  - rule: artifact_schema_declared
    check: "map_schema_version del artefacto == el que exige operational_map.contract.md §13 para las secciones presentes (3 si hay data_units o external_sources). Un artefacto que declara un schema viejo con secciones nuevas es ilegible para su consumidor y ningun gate lo veia (medido: las 3 primeras corridas de v3 escribieron 2 con data_units dentro)"
    severity_if_fail: important
  - rule: confidence_enum_not_shadowed
    check: "ninguna arista ni entrada de data_units/external_sources usa la clave `confidence` con la escala high|medium|low: esa escala es `classification_confidence` (CORE §21.2) y `confidence` es el enum framework-wide EXPLICITA|INFERIDA|CONDICIONAL|HIPOTESIS (§21.1). Medido: una corrida escribio la clave equivocada en 12829 lugares sin que nada lo detectara"
    severity_if_fail: important
  - rule: data_units_from_rules_only
    check: "DOS DIRECCIONES. (a) si data_units está presente: TODA entrada y TODA arista (written_by/read_by/fk_to/versioned_by/external_sources) lleva rule_id de una state_rule/lineage_rule de un perfil activo y archivo:línea; y map_coverage.data_units NO es not_modeled. (b) si algún perfil de inventory.yaml#stack_profiles_applied declara state_rules, data_units NO puede estar ausente ni not_modeled: la ausencia con reglas disponibles significa que la Fase 4b se saltó (por leer los perfiles del artefacto equivocado, D8) y el gate debe FALLAR, no aprobar. Sin ningún perfil con state_rules — sección AUSENTE y map_coverage.data_units == not_modeled. (c) si algún perfil activo declara lineage_rules con target_section external_sources o storage_locations, esas secciones existen (vacías si el código no matchea, nunca ausentes): su ausencia significa que 4b.2 se saltó (crewAI-examples, 2026-09-06). El gate impide que el ejecutor invente su propia sección de tablas cuando el contrato no se la da (defecto medido en 3 data warehouses, 2026-08-29)"
    severity_if_fail: critical
failure_gates:
  - core_unreadable
  - discover_not_done
  - prerequisites_stale
  - concurrent_invocation_detected
  - command_enumeration_incomplete
  - dispatcher_unresolvable                    # dispatch dinámico sin evidence ni architect input
  - operational_skeleton_below_threshold       # < 0.85 sin override
  - call_graph_explosion                       # > 10000 nodes
  - recursive_path_unsafe                      # recursión sin base case detectable
  - endpoint_reconciliation_incomplete         # unidades kind:endpoint del inventario sin contabilizar (Fase 4.1b)
  - command_reconciliation_incomplete          # comandos del map sin cuadrar contra su fuente externa (Fase 4.1c)
  - unresolved_placeholder_detected            # campo de identidad con literal irresoluble (contrato §14)
  - atomic_write_failed
exhaustiveness_threshold: 0.85                 # operational_skeleton_coverage mínimo (NEXUS-INV-002)
retry_policy:
  enabled: true
  max_retries: 1
  retry_eligible: [atomic_write_failed]
  retry_blocked: [operational_skeleton_below_threshold, dispatcher_unresolvable, call_graph_explosion]
scope_limits:
  no_code_modification: true
  no_deep_behavioral_trace: true               # eso es EXTRACT
  no_runtime_execution: true                   # análisis estático + cognitivo
  no_rule_extraction: true
  max_call_depth: 8          # cap de seguridad anti-explosión (= map_config.static_analysis_depth); >cap → truncated_at_depth ruidoso, no silencioso
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
gate_class:
  map_review: pregunta            # 7.6
  operational_skeleton_below_threshold: pregunta_o_detencion  # 6.2 — pregunta si la causa es
    # dato fuera del repo (`approve_partial_skeleton` ya es el recomendado); detencion si hay
    # `pending_completion` resoluble, porque ahi el dato SI esta y seguir lo tira
  command_enumeration_incomplete: detencion
  call_graph_explosion: detencion
```

## Procedimiento

### Pre-fase — Sanity + Lock + Handoff

**P.0 — Header de ejecucion (CORE §13-HE). Primera instruccion — antes de cualquier
tool call.** Obtener `repo_root` con `git rev-parse --show-toplevel` (si falla:
`[sin git]`). Renderizar inmediatamente:

```
====================================================
  NEXUS-MAP  v1.29.0  |  Capa 2 - hibrida
  proyecto : <basename(repo_root)>  |  run: iniciando
====================================================
```

**P.1 — CORE check. P.2 — Lock (CORE §13).**

**P.3 — Handoff de DISCOVER.** `pipeline.discover.status == done`, `repo_hash` match.
Cargar `inventory.yaml`, `project.yaml`, `architecture.yaml`, `project_profile.yaml`.
Leer `architecture.yaml#pattern_confidence`: si es `INFERIDA` o menor, la topología se
construye sobre un patrón no confirmado y la dependencia epistémica se hereda. MAP lo
declara así en `operational_map_summary.md`, en la Map Review Session y en la Tarjeta
(parte 3): "topología interpretada bajo patrón `<confidence>` — su corrección depende
de la del patrón de DISCOVER".

**P.3b — Scope exclusions (CORE §10.8).** Leer `project_profile.yaml#scope_exclusions[]`.
Filtrar solo entradas con `declared_by: architect_confirmed` y `applies_to` incluye
`map` o `all`. Construir `excluded_modules` (set) y `excluded_patterns` (globs). Reportar
al inicio de Fase 1: `? Scope: <N> módulos excluidos del mapeo: <lista>`. Si vacío: mapeo
completo, continuar normalmente.

**P.4 — `dynamic_dispatch_suspicion`.** Si `project_profile.dynamic_dispatch_suspicion.present
== true` -> MAP arranca sabiendo que hay dispatchers dinámicos a resolver.

**P.5 — Config.** Cargar `_state.yaml#map_config` (pesos de criticidad,
`static_analysis_depth`, `approve_partial_skeleton`). Si existe map parcial de una
corrida halted previa -> resume preservando lo resuelto.

### Fase 0b — `desde_ancla`: rehacer solo lo que el drift tocó (P1.2)

Con `desde_ancla`, MAP **no vuelve a enumerar el repositorio entero**. Toma el `impact_set` que
SENTINEL ya derivó en `drift.yaml` —la lista de archivos cambiados y las unidades que tocan— y
rehace únicamente:

1. **los comandos cuyo `entry_point.file` está en la lista de archivos cambiados**, más los que
   ya no existen (su archivo desapareció, o el archivo dejó de tener ese punto de entrada);
2. **los caminos que pasan por un archivo cambiado**: un `path` cuya `sequence[]` cita en
   cualquier paso un archivo tocado se vuelve a trazar entero, porque un paso movido cambia el
   recorrido completo;
3. **las unidades de datos y sus aristas** (Fase 4b) cuyos `declared_in`, `written_by` o
   `read_by` citan un archivo cambiado.

Todo lo demás se conserva **con su misma línea y su mismo grado**. Copiar un comando que nadie
tocó no es un atajo: es la misma respuesta, y volver a derivarla cuesta lo mismo que derivarla
la primera vez.

**Precondiciones que la skill comprueba antes de aceptar el delta:**
- existe `drift.yaml` con un `impact_set` de una corrida de SENTINEL **posterior** al
  `repo_hash_at_update` del mapa. Sin eso no se sabe qué cambió → corrida completa;
- `inventory.yaml` está al día contra el árbol (el gate `delta_consistente` de INVENTORY): un
  mapa delta sobre un inventario viejo hereda su desfase;
- los perfiles de stack no cambiaron: una `map_hints` nueva puede encontrar comandos en archivos
  que nadie tocó → corrida completa.
En los tres casos se declara el motivo y se corre completo, sin preguntar.

**Gate de salida `mapa_delta_completo`.** Cada comando conservado se comprueba contra el
inventario actual: su `entry_point.file` tiene que seguir existiendo en `files[]`. Un comando
que apunta a un archivo que ya no está es peor que un comando faltante — el faltante se nota,
el fantasma se cita. Si aparece uno, **halt** y corrida completa.

**Lo que el delta NO puede saber, y por eso se declara en el mapa:** un archivo que no cambió
puede haber dejado de ser alcanzable porque cambió quien lo llamaba. Las fases 4 (orphan, dead,
disconnected) y 6 (cobertura) se recalculan **siempre enteras**, sobre el mapa fusionado: son
las que miran el grafo completo y son baratas comparadas con volver a enumerar.

---

### Fase 1 — Enumeración exhaustiva de comandos

**Filtro de scope (aplicar a 1.1–1.5).** Antes de enumerar: excluir unidades cuyo
`source_file` o módulo pertenece a `excluded_modules` o `excluded_patterns` (P.3b). Las
unidades excluidas se registran en `operational_map.yaml#scope_excluded[]` como
`{unit_id, module, reason: scope_exclusion_id}` — no como `disconnected`.

**1.1 — HTTP.** Del inventario, todos los `endpoint` + sub_units `EP:*` que NO estén excluidos.

**1.2 — CLI.** Leer `map_hints.cli_patterns` del/los perfil(es) activo(s)
(`project.yaml#stack_profiles[]` -> `~/.claude/nexus/stack_profiles/<id>.yaml`).
Por cada patrón: `reglas.py <profile_id> <repo_root> --seccion map --json` (o grep solo si el patrón es de una línea); hits con `confidence: high` -> comando CLI
confirmado; `medium` -> candidato (DISCOVER confirma); `low` -> HIPOTESIS bajo HVP.
Perfil sin `map_hints.cli_patterns` o `unknown_stack` -> cognición bajo HVP: identificar
puntos de entrada CLI por evidencia estructural (imports de librerías CLI, parsing de
argv, scripts declarados en manifests); resultados quedan `INFERIDA`.

**1.3 — Workers / scheduled.** Leer `map_hints.worker_patterns` y
`map_hints.scheduled_patterns` del/los perfil(es) activo(s).
Por cada patrón: grep acotado; clasificar `command_kind: worker` o `scheduled` según
la sección de donde proviene el patrón; aplicar reglas de confidence iguales a 1.2.
Perfil sin esas secciones o `unknown_stack` -> cognición bajo HVP: buscar patrones de
concurrencia/scheduling por evidencia estructural; resultados quedan `INFERIDA`.

**1.4 — Conversational turns** (si `project_type` lo indica). Registries de turn
handlers, clases `*TurnHandler`/`*IntentHandler`, decoradores `@intent`/`@turn`.
**1.5 — Comandos dinámicos.** Si `dynamic_dispatch_suspicion`: inspeccionar el registry;
registros estáticos -> enumerar; `[project.entry-points.*]` -> enumerar. No resoluble ?
estrategia `dynamic_dispatch_strategy`: `cognitive_with_architect_fallback` (escalar
pidiendo manifest) · `manifest_required` (halt) · `static_only` (marcar HIPOTESIS).
**1.6 — Validación.** `command_enumeration_incomplete` -> halt.

### Fase 2 — Resolución de paths estáticos

Por cada comando: **2.1** identificar entry function. **2.2** trazar el call graph
**cognitivamente** (lectura de codigo bajo HVP -- no hay parser AST real; es garantia
cognitiva, CORE 2.6) — límite `max_call_depth: 8`; >8 sin terminal -> `truncated_at_depth`.
Acumulado >10000 nodes -> halt `call_graph_explosion` (escalar: ampliar `bounded:<N>`
con decisión registrada, o exclusiones). **2.3** identificar terminales (`return`,
`raise`, side effect, dispatch a otro turn). **2.4** branches -> un path por rama,
`branched_from`. **2.5** documentar plugins/validators del path. **2.6** confidence del
path. **Recursión (M4):** base case detectado -> `path_kind: recursive, safe: true`; sin
base case -> halt `recursive_path_unsafe`.

### Fase 3 — Resolución de dispatch dinámico

Por cada punto de dispatch dinámico: **3.1** analizar el dispatcher. **3.2** resolver por
evidencia (registros estáticos -> tabla de resolución). **3.3** si falla -> escalar al
architect (manifest) o registrar `_pending_completion`; los paths afectados quedan
`HIPOTESIS`.

### Fase 4 — Cobertura: orphan, dead, disconnected, loops

**4.1 — Reachability sweep.** Handler sin path -> `orphan`. Validator sin path -> `dead`.
**4.1b — Reconciliación de endpoints (INVENTORY -> MAP).** INVENTORY es la autoridad
canónica sobre qué existe (Capa 1, exhaustiva). Enumerar TODAS las unidades
`kind: endpoint` de `inventory.yaml` — incluidas las sub_units `EP:`. Cada una debe
quedar contabilizada en exactamente uno de: comando enumerado (Fase 1), path
health/frontend, `disconnected` (4.2), **o `scope_excluded` (P.3b)**. Una unidad
`endpoint` del inventario sin contabilizar -> halt `endpoint_reconciliation_incomplete`:
MAP no se declara `done` con endpoints del inventario sin explicar. INVENTORY cuenta
unidades, MAP las clasifica — pero el conjunto debe cuadrar, no solo la cifra agregada.
El cruce se persiste en `operational_map.yaml#endpoint_reconciliation` (contrato §12) —
el cross-walk explícito unidad→bucket, para que el `objective_check` de PREPARE lo
re-derive y verifique. **Las unidades `scope_excluded` no son `disconnected`** — son
exclusiones conscientes declaradas por el architect; el denominador de
`operational_skeleton_coverage` (NEXUS-INV-002) y `operational_modeling` (§15) excluye
estas unidades.

**4.1c — Reconciliación de comandos contra su FUENTE EXTERNA (contrato §12b).** La 4.1b ancla
los endpoints contra INVENTORY. Pero los comandos que no nacen de una unidad de código
—catálogos, tablas de routing, registries— no tienen ese ancla, y la garantía
`commands_enumerated == commands_total` los compara contra el propio map: es autoconsistente
y **no detecta deriva**. Por eso, si el sistema resuelve comandos desde una fuente externa:

1. Declarar la fuente en `command_reconciliation.source_of_truth` (`kind` + `ref` ejecutable).
2. **Obtener `source_total` EJECUTANDO esa fuente en esta corrida** — leer el catálogo, invocar
   el repositorio, listar el registry. Transcribir un número a mano no reconcilia nada.
3. Cruzar contra `len(commands[])`. `unaccounted` distinto de 0 → halt
   `command_reconciliation_incomplete`.

Sistemas cuyos comandos viven íntegramente en el código: `kind: none` y el bloque se omite —
§12 ya es la reconciliación completa. **Guardar un resumen contado** (`commands: {count: N}`)
en vez de la lista viola §2 y vuelve imposible este cruce.

**4.1d — Campos de identidad resueltos (contrato §14).** Verificar que `repo_hash_at_update` y
`last_updated` lleven valores reales. Un literal tipo `<git-head>`, `TODO` o vacío es
irresoluble: cualquier gate downstream que lo compare contra un hash **nunca puede
satisfacerse** y por lo tanto deja de bloquear — falla ABIERTO, en silencio. Halt
`unresolved_placeholder_detected`.

**4.2 — Disconnected.** Componentes sin alcance desde ningún comando. Clasificar la
**causa** de cada uno en `cause: {dead_code | unresolved_dispatch | deliberate_isolation
| unknown}`, con la evidencia que la sustenta — la causa decide qué hacer con el
componente y la consume el architect en la Map Review.
**4.3 — Loops.** DFS sobre el call graph fusionado. Detectar base case -> `risk`.

### Fase 4b — Unidades de estado y linaje (v3, solo si el perfil las declara)

Responde *"qué persiste el sistema y qué lo alimenta"*: es la pregunta central de un data
warehouse, donde el activo no son los endpoints sino las tablas. Schema y reglas de resolución:
`operational_map.contract.md` §5b y §5b.1.

**Precondición.** Algún perfil activo declara `inventory_rules.state_rules` **o**
`data_rules.lineage_rules`. La lista de perfiles
activos se lee de **`inventory.yaml#stack_profiles_applied`**, que es quien los resuelve y escribe:
`project.yaml#stack_profiles[]` puede estar desfasado si DISCOVER no se re-corrió tras instalar un
perfil, y entonces esta fase se saltaría en silencio con el gate en verde (defecto D8, 2026-08-29). Si ninguno lo hace ->
escribir `map_coverage.data_units: not_modeled`, omitir la sección y seguir. **Con solo
`lineage_rules`** (sin `state_rules`): 4b.1 no tiene unidades y `data_units` queda `not_modeled`, pero
4b.2 SÍ corre para las reglas con `target_section: external_sources | storage_locations` — lo que
el sistema lee de afuera (una herramienta web, un archivo, otro servidor MCP) existe aunque no
persista nada. Medido el 2026-09-06: crewAI-examples con `python-crewai` salió con 24 comandos y
43 handlers, y 0 fuentes externas teniendo 32 herramientas web declaradas por regla, porque esta
precondición pedía `state_rules`. **No sustituir con
cognición:** una sección improvisada por el ejecutor no es reproducible por otro (medido en tres
data warehouses, `EVAL_cobertura-de-stacks.md` §7) y ese es justo el defecto que 4b cierra.

**4b.1 — Unidades.** Tomar `defines_data_units` del inventario (INVENTORY ya aplicó `state_rules`).
Deduplicar por `data_unit_id` normalizado: varias declaraciones del mismo nombre se acumulan en
`declared_in` y marcan `redeclared: true` (señal de duplicación entre ramas, no error). **Reconciliar
la calificación por base de datos** (contrato §5b.1 regla 1): si existen `base.esquema.objeto` y
`esquema.objeto`, son el mismo objeto físico: una sola unidad, el nombre corto como canónico y el
largo en `aliases[]`. Toda arista que apunte a cualquiera de los dos va a la unidad fusionada.

**4b.2 — Aristas.** Aplicar `data_rules.lineage_rules` del perfil sobre los archivos en scope
(`python ~/.claude/nexus/tools/reglas.py <profile_id> <repo_root> --seccion lineage --json`, y
`--seccion orm` para 4b.2b: `re` sobre el archivo entero, nunca `grep` por línea — una cadena
`spark.read…load` de cuatro renglones no existe para grep),
**ignorando el texto comentado** (`--`, `/* */`). Antes de atribuir, resolver DOS scopes distintos, que
no son el mismo (defecto D2, 2026-08-29):
- **scope de handler** (quién ejecuta la sentencia): el último `CREATE PROCEDURE|FUNCTION` anterior al
  match. Si no hay ninguno, la sentencia es de script y `handler_id: null`.
- **dueño de la declaración** (de quién es la FK o el versionado): el último `CREATE TABLE` o
  `ALTER TABLE` anterior, o el grupo `(?P<source>)` de la regla si lo trae.
- **lector que no es handler**: si el archivo no tiene `CREATE PROCEDURE|FUNCTION` pero declara una
  unidad de estado (una vista), el lector ES esa unidad: `handler_id: null` y `source_unit` con la
  unidad declarada más cercana por encima del match (contrato §5b.1 regla 4).
- **archivo que no declara nada** (una plantilla ETL: solo `INSERT` y `SELECT`): aplicar
  `data_rules.file_owner_rules` del perfil. Primero las reglas con `pattern` (el archivo suele
  decir su propósito en un encabezado: `-- Tabla destino: dwh.x`); si ninguna matchea, la regla con
  `from_edge: writes` toma como dueño el objeto que el archivo escribe. Sin esto, las lecturas de
  esas plantillas quedan sin actor, y "quién consume esta tabla" (la primera pregunta de cualquiera
  con un almacén) se contesta a medias.
Las aristas se deduplican por `(origen, destino, archivo, línea)`: dos reglas pueden matchear la
misma línea y producir la misma arista dos veces (§5b.1 regla 3).
Confundirlos cuelga un `INSERT` de la tabla que un `ALTER TABLE` dejó abierta doce líneas antes.
Por cada match, resolver el nombre contra las unidades de 4b.1 y clasificar en tres grupos (§5b.1):
unidad conocida -> el campo que le corresponde a su `edge_kind` según la tabla del contrato §5b
(`writes`->`written_by`, `reads` y `ref`->`read_by`, `fk`->`fk_to`, `versioned_by`->`versioned_by`,
`source`->`external_sources`), con `archivo:línea` y `rule_id`; nombre calificado
que no existe en el repo y NO matchea `external_excludes` del dialecto -> `external_sources[]` con
`classification_confidence: medium` (es una fuente real fuera del repo: descartarla pierde la respuesta a "qué
alimenta esta tabla"); nombre sin calificar que no resuelve, o catálogo del motor (`sys.*`) ->
descartar, es alias, CTE u objeto del motor. El handler que contiene el match recibe la unidad en su
`reads`/`writes` (contrato §5).

**Archivos en scope de 4b.2:** los de `language_extensions` del perfil que declara las reglas **más**
los de `data_rules.scan_extensions` (contrato §2): el SQL embebido en un mapper XML de MyBatis o en
un string de Java/Python/C# es SQL, y las mismas `lineage_rules` lo leen. Medido: spring_rw tenía 7
tablas y 0 escritores porque todos los `INSERT` vivían en `mapper/*.xml` (2026-09-05). Un `.ipynb`
en scope se lee con `python ~/.claude/nexus/tools/celdas.py <ruta>` (texto de sus celdas de código,
nunca el JSON) y la cita es `archivo:celda N:línea`; `sql` y `python-pyspark` lo declaran desde el
2026-09-06 (delta-examples: 128 lecturas y 164 escrituras en 87 notebooks que antes no existían).

**4b.2b — Linaje a través de un ORM (`data_rules.orm_rules`, contrato §2).** Cuando el código no
nombra la tabla sino la entidad (JPA, Prisma), las aristas salen de **componer tres patrones**, cada
salto con `archivo:línea`:
1. `entity_table`: `@Table(name = "owners")` sobre `class Owner` → `Owner ⇒ owners`; si la
   anotación no trae nombre, `default_table` del perfil decide (`entity_name` = `Owner`,
   `entity_snake` = `owner`) y la arista queda `classification_confidence: medium`.
2. `repository_entity`: `interface OwnerRepository extends JpaRepository<Owner, Integer>` →
   `OwnerRepository ⇒ Owner`; en Prisma el cliente es `prisma.owner` y la entidad es `owner`.
3. `access`: `this.owners.save(owner)` → `edge_kind: writes` sobre el repositorio `owners`; la
   variable se resuelve a su TIPO declarado **en el mismo archivo** (`private final OwnerRepository
   owners;` o el parámetro del constructor) → `OwnerRepository` → paso 2 → paso 1 → la unidad de
   4b.1. `written_by`/`read_by` llevan `{file, line, rule_id, handler_id}` **exactamente como las
   aristas SQL** (contrato del mapa §5b): el índice y la app no distinguen de dónde salió la arista.
Si un salto no resuelve (variable sin tipo en el archivo, entidad sin `@Table` y sin `default_table`),
la arista **se descarta contando**: `map_coverage.orm_sin_resolver: N` con los `archivo:línea`. No se
inventa la tabla. Medido el 2026-09-06 (VER-spring_petclinic, hueco de linaje por ORM): `owners` la
escriben `OwnerController.java:84,159`, `PetController.java:126,199`, `VisitController.java:109` y
el índice decía `n_escritores: 3` (los `data.sql`) y `n_lectores: 0`.

**4b.3 — Parametrización.** Si el perfil declara `template_rules`, registrar `instances` por unidad.
El número de instancias sale de configuración: si esa configuración no está en el repo, queda
`HIPOTESIS`, nunca un conteo inventado.

**4b.4 — Resumen legible.** Agregar a `operational_map_summary.md` el conteo por esquema y por
`state_kind`, las unidades `redeclared`, y cuántas quedaron sin ninguna arista. Con miles de
unidades, el YAML es para herramientas y el resumen es para la Map Review.

**4b.5 — Grado.** Una unidad o arista derivada de una regla del perfil sobre una declaración del
código es `EXPLICITA` (con `rule_id` y línea). Lo que dependa de configuración externa, `HIPOTESIS`.
Nada de esta fase entra en la fórmula del esqueleto (§11) mientras el enum de CORE §21.1 no tenga un
`kind` para unidad de estado: sumarla al numerador sin estar en el denominador inflaría la cobertura.

### Fase 5 — Criticality ranking

`criticality_score(unit) = f(fan_in, blast_radius, centralidad, dependency_count)` con
pesos de `map_config` (M2, default commands=0.30 paths=0.30 plugins=0.15 handlers=0.15
validators=0.10). **Estos pesos son una heurística default NO validada empíricamente** (CORE 2.6):
ordenan la prioridad de EXTRACT pero no pretenden precisión — override en `map_config` si
el ranking resultante no refleja la criticidad real del proyecto. Buckets:
`critical · high · standard · low · minimal`. Aplicar al ledger como `operational_criticality`.

### Fase 6 — Cobertura final

**6.1** Calcular `operational_skeleton_coverage` (fórmula en `operational_map.contract.md`
§11; **un término con `total == 0` se omite del numerador y del denominador**, y se declara cuál en
`map_coverage.terms_omitted`: un DWH sin validators no debe ser penalizado ni premiado por eso) y escribir `map_coverage.data_units` (`not_modeled`, o `{total, with_lineage, rules_from}`;
no entra en la fórmula, §5b). **6.2 — Gate NEXUS-INV-002:** `>= 0.85` -> OK. `< 0.85` -> si hay
`pending_completion` sin resolver -> halt `operational_skeleton_below_threshold`; si el
architect aceptó `approve_partial_skeleton` -> continuar con override registrado (EXTRACT lo
respeta y marca los flujos como derivados de esqueleto parcial).

La pausa **traduce el número antes de pedir la decisión** (CORE §22.5). No se muestra
`0.8438 < 0.85` a secas, sino qué significa para su proyecto:

```
  El mapa quedó al <X>%: <N> de tus <M> caminos son suposición, porque <la causa concreta:
  la configuración vive fuera del repo / el dispatch se arma en runtime / faltan N comandos>.

  recomendado : approve_partial_skeleton si la causa es que el dato vive fuera del repo
                (una variable del orquestador, una config de ambiente). El mapa sirve igual
                para lo que ya resolvió, y lo incompleto queda marcado como tal.
  si eliges otra : resolve pide que aportes el dato faltante ahora; declare_irrecoverable
                deja constancia de que no se puede saber desde el repo; manual_override
                fuerza el número sin registrar la causa (no recomendado: pierde la razón).
  reversible : sí — aportando el dato faltante y re-corriendo MAP.
```

### Fase 7 — Self-audit + Write + Report

**7.1** Self-audit: cada path `HIPOTESIS` justificado o -> `_pending_completion`.
**7.2** Atomic write `operational_map.yaml`. **7.2a** Generar `operational_map_summary.md`
(M3 — top-20 críticos, loops, orphans, top-10 paths, coverage). **7.3** UPDATE ledger con
`python ~/.claude/nexus/tools/ledger.py update --repo <repo_root> --skill nexus-map ...` (contrato
§6, no un script): crear units `command`/`command_path` (`--crear --kind command`); subir units
estructurales tocadas a `modeled_partial` + `--topology-resolved` + `--criticality`. **7.4**
`_state.yaml` -> `pipeline.map.status = review_pending`; backup antes. **7.5** Log +
engram. Liberar lock.

**Validación mecánica del artefacto (obligatoria, antes del `rename`; es la regla
`artifact_validates_mechanically` del `objective_check`, con su fila en la Tarjeta).**
El paso «validar» de arriba **se ejecuta**, no se lee:

```
python ~/.claude/nexus/tools/validar_artefacto.py <ruta>.tmp --tipo operational_map
```

Código distinto de 0 → **halt**, con la línea del error en la Tarjeta. El comando y su salida
van en el `objective_check`. Nació el 2026-09-05: el `inventory.yaml` de crewAI-examples salió
con una lista separada de su clave, YAML inválido, y dejó el proyecto entero ilegible para el
índice sin que ninguna verificación declarada lo notara (EVAL_cobertura-universal.md C6).


**7.6 — STOP — Map Review Session.** Reportar el map + summary.md. Architect valida
criticality ranking, decide sobre orphans, aprueba `pending_completion`, y responde
`approve | reject_with_feedback | request_changes`.

## Lo que MAP NO hace

- No traza behavior profundo de cada flujo (EXTRACT).
- No documenta side effects en detalle (solo presencia + kind).
- No extrae business rules (REGISTRY). No ejecuta código.
- No modifica código. No promueve.
- No infiere reachability sin evidencia — un dispatcher sin resolver es HIPOTESIS.

## Tarjeta de Skill (CORE §22)

Al terminar — en cualquier outcome — MAP rinde:

```
+- NEXUS-MAP  ·  outcome: <status> ------------------------------+
¦ 1. ¿QUÉ HICE?   Topología operacional: comandos, paths,        ¦
¦    plugins, handlers, loops, desconectados, criticidad.        ¦
¦ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?  (objective_check)                  ¦
¦    OK skeleton_coverage_reproducible   <valor>                  ¦
¦    OK commands_entry_points_valid      N/N en inventory         ¦
¦    OK path_nodes_resolvable            todos resuelven          ¦
¦    OK handler_reachability_consistent  refs válidas             ¦
¦    OK loops_have_classification        base_case/risk c/u       ¦
¦    OK criticality_ranking_complete                              ¦
¦    OK artifact_validates_mech  validar_artefacto.py -> 0       ¦
¦ 3. ¿QUÉ NO SÉ?   dispatch dinámico HIPOTESIS · pending_compl.  ¦
¦ 4. EVIDENCIA   operational_map.yaml + summary.md               ¦
¦ 5. ¿QUÉ SIGUE?   gate NEXUS-INV-002 -> Map Review -> extract     ¦
+-----------------------------------------------------------------+
```

**Y la anexa** (CORE §22.2 regla 5): rendirla en la terminal no basta — lo que la skill
observó se pierde con el scroll. Al cerrar, en cualquier outcome:

```
python nexus/tools/bitacora.py append --skill nexus-map --outcome <outcome> --run-id <run_id> --archivo -
```

## Compliance (CORE §18)

- [x] Rinde la Tarjeta de Skill al architect en todo outcome (CORE §22).
- [x] Anexa esa Tarjeta a `.nexus/bitacora.md` (CORE §22.2 regla 5).
- [x] `nexus_core_version: 1.29.0` + cumple RULES.md. Lock (CORE §13).
- [x] `runtime_mode: hybrid` — Shadow Mode.
- [x] Enumeración EXHAUSTIVA de comandos (NEXUS-PRINCIPLE-001).
- [x] Gate NEXUS-INV-002 — skeleton >= 0.85 antes de permitir EXTRACT.
- [x] Enums `command_kind`, `path_kind`, `outcome_kind`, `plugin_kind`, `loop_kind`,
      `turn_subkind`, `side_effect_kind` exactamente como CORE §21.2.
- [x] Crea units `command`/`command_path` en el ledger (UPDATE).
- [x] Atomic write; `_state.yaml.backup`; Project Isolation; engram `project:<id>`.
- [x] NEXUS-INV-006 — Agnosticismo de Stack. Fase 1.2 (CLI) y 1.3 (Workers/Scheduled)
      leen `map_hints` del/los Stack Profile(s) activo(s). Cero patrones de lenguaje o
      framework hardcodeados en esta skill. Stack sin perfil o perfil sin `map_hints` ?
      cognición bajo HVP (degradación, no fallo).
