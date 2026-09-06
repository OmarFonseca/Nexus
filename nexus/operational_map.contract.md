# operational_map — Contrato canónico

```yaml
contract: operational_map
nexus_core_version: 1.29.0
map_schema_version: 3
status: active
referenced_by: CORE.md §1, §15
produced_by: nexus-map
```

> Contrato del artefacto `<repo>/.nexus/operational_map.yaml`. Es el **esqueleto
> operacional global** del sistema: la topología completa de cómo el sistema se conecta
> — antes de cualquier comprensión profunda por flujo. Es la respuesta directa al modo
> de fallo que originó NEXUS: comprender el mapa del bosque antes que los árboles.

---

## 1. Principio

El operational_map responde **¿cómo se conecta operacionalmente el sistema?** No
documenta comportamiento profundo (eso es `flows.yaml` vía EXTRACT) — documenta la
topología: qué comandos existen, qué caminos recorren, qué alcanzan, qué queda
desconectado, qué es crítico.

`map_schema_version` es independiente de `nexus_core_version`: el schema del map puede
evolucionar sin un bump de CORE (migración local del artefacto).

El map se construye **exhaustivamente** (NEXUS-PRINCIPLE-001): ningún comando sin
enumerar, ningún path sin clasificar, ningún plugin sin resolver-o-marcado-HIPOTESIS.

---

## 2. `commands` — puntos de entrada al sistema

```yaml
commands:
  - command_id: "CMD:http:GET /api/users"
    kind: http_endpoint                  # http_endpoint | cli | worker | scheduled_task | conversational_turn | ui_interaction
    identifier: "GET /api/users"
    entry_point: {file: <ruta>, line_start: <int>, line_end: <int>, function: <nombre>}
    arguments_schema: <brief>
    decorator_chain: ["@router.get('/api/users')", "@requires_auth"]
    registration_mechanism: static | dynamic
    dynamic_resolution_evidence: [...]    # solo si registration_mechanism: dynamic
    confidence: EXPLICITA | INFERIDA | HIPOTESIS
    evidence: [{file, line_start, line_end, excerpt}]
```

`command` se enumera de forma exhaustiva. Los comandos de dispatch dinámico que no se
resuelven estáticamente quedan `confidence: HIPOTESIS` + entran en `pending_completion`.

---

## 3. `paths` — caminos estáticamente alcanzables

```yaml
paths:
  - path_id: "PATH:http:GET /api/users:list_users→UserService.list→200"
    command_id: "CMD:http:GET /api/users"
    sequence:
      - {step: 1, node: "EP:GET /api/users",  kind: endpoint,  file: <r>, line: <n>}
      - {step: 2, node: "VAL:UserListRequest", kind: validator, conditional: false}
      - {step: 3, node: "PLG:requires_auth",   kind: plugin,    active_by_default: true}
      - {step: 4, node: "HND:UserService.list",kind: handler}
      - {step: 5, node: "OUT:http_200_user_list", kind: terminal_outcome}
    path_kind: linear                     # linear | branching | conditional | recursive
    branched_from: <path_id | null>       # si es rama de otro path
    branch_condition: <texto | null>
    recursion_metadata:                   # solo si path_kind: recursive
      base_case_detected: true
      base_case_evidence: {file, line, condition}
      safe: true
    plugins_invoked: ["PLG:requires_auth"]
    validators_executed: ["VAL:UserListRequest"]
    confidence: EXPLICITA | INFERIDA | HIPOTESIS
    truncated_at_depth: <int | null>      # si call graph excedió max_call_depth (8)
    evidence: [...]
```

Límite `max_call_depth: 8` por path. Recursión sin base case detectable → halt
`recursive_path_unsafe`.

---

## 4. `plugins` — enumerados con estado de activación

```yaml
plugins:
  - plugin_id: "PLG:requires_auth"
    name: "requires_auth"
    kind: middleware                      # middleware | hook | extension | filter
    registered: true
    active_by_default: true | false
    activation_mechanism: "decorator on endpoint" | "config file" | "feature flag"
    activation_evidence: [{file, line, excerpt}]
    invoked_in_paths: [<path_id>…]
    confidence: EXPLICITA | INFERIDA | HIPOTESIS
```

---

## 5. `handlers` — alcance

```yaml
handlers:
  - handler_id: "HND:UserService.list"
    reachable_from_commands: ["CMD:http:GET /api/users"]
    reachable: true
    orphan: false                         # true si reachable_from_commands == []
    likely_cause: <texto>                 # si orphan: true
    methods_called: ["db.execute", "format_response"]
    fan_in: 1                             # nº de commands que lo alcanzan
    fan_out: 2                            # nº de nodes que invoca
    reads:  [<data_unit_id>…]             # v3 — unidades de estado que lee (§5b); [] si ninguna
    writes: [<data_unit_id>…]             # v3 — unidades de estado que escribe
```

`reads`/`writes` se pueblan SOLO desde `data_rules.lineage_rules` del perfil activo
(`stack_profile.contract.md` §2). Sin perfil que las declare, ambas quedan `[]` y el linaje se
reporta como no modelado, nunca como vacío real.

---

## 5b. `data_units` — unidades de estado y sus aristas (v3)

Qué persiste el sistema y qué lo alimenta. Se puebla desde `inventory_rules.state_rules` y
`data_rules.lineage_rules` del perfil activo; **sin perfil que las declare, la sección se omite** y
MAP lo dice en `map_coverage` (`data_units: not_modeled`), en vez de dejar que cada ejecutor invente
su propia sección.

```yaml
data_units:
  - data_unit_id: "DATA:dwh.hec_emergencia"     # DATA:<esquema>.<nombre>
    state_kind: table | view | materialized_view | procedure | function | scheduled_event
                | model | sequence | type | collection   # collection: colección NoSQL, índice vectorial
                                          # o topic (2026-09-06); mismas aristas que una tabla
    declared_in:                                # LISTA: la misma unidad puede declararse en varios archivos
      - {file: "sql/ddl/hec_emergencia.sql", line: 12}
      - {file: "sql/inits/001_init-gto.sql", line: 3466}
    redeclared: true | false                    # declared_in con mas de una entrada: SENAL, no error
    aliases: ["DATA:dwh.dwh.dim_tipo_operativo"] # otras calificaciones del mismo objeto fisico (5b.1)
    rule_id: "RULE-ST-TSQL-CREATE-TABLE"        # la regla del perfil que lo derivó
    confidence: EXPLICITA | INFERIDA | HIPOTESIS
    dialect: [tsql] | [tsql, mysql]             # LISTA: la misma unidad puede existir en dos motores
                                                # (el mismo procedimiento en mssql/ y en mysql/): son
                                                # dos objetos fisicos y un solo nombre (DWH 2026-08-29)
    scd2: true | false                          # scd2_markers y NO scd2_excludes (staging no versiona)
    written_by: [{handler_id: "HND:…", file: "…", line: 88, rule_id: "RULE-LIN-…"}]
    read_by:    [{handler_id: "HND:…", file: "…", line: 55, rule_id: "RULE-LIN-…"}]
    # quien lee o escribe no siempre es un handler: una vista que hace FROM sobre una tabla es una
    # unidad de estado leyendo a otra. En ese caso handler_id: null y source_unit: DATA:<vista>.
    # En un DW de vistas encadenadas, ESE es todo el linaje (WWI, 2026-08-29).
    fk_to:      [{data_unit_id: "DATA:dwh.dim_corporacion", file: "…", line: 30}]
    # edge_kind -> campo (el enum del perfil y estos campos son la MISMA lista, §2 del perfil):
    #   writes -> written_by · reads y ref -> read_by · fk -> fk_to · versioned_by -> versioned_by
    #   source -> external_sources[] (la fuente esta declarada, pero su DDL no vive en el repo)
    # `ref` es una lectura declarada entre dos unidades (dbt): va en read_by con handler_id null y
    # source_unit. Sin esta tabla, cada ejecutor inventa un campo propio justo donde el linaje es
    # EXPLICITO, que es lo que v3 vino a cerrar (CalData, 2026-08-29).
    versioned_by: {data_unit_id: "DATA:Application.Cities_Archive", file: "…", line: 41}  # temporal tables
    instances:  {count: <int|null>, from: <texto>, confidence: HIPOTESIS}   # template_rules

storage_locations:                              # rutas de almacenamiento (buckets, prefijos), NO tablas
  - path: "agency.txt_parsing_results/{dt:DATE}/"
    read_by: [{file: "airflow/dags/.../agency.yml", line: 11, rule_id: "RULE-LIN-AIRFLOW-READS-BUCKET"}]
    classification_confidence: medium
    # Una regla con `target_section: storage_locations` escribe AQUI y no en external_sources.
    # Un prefijo de bucket suele tener un punto y termina pareciendo `esquema.tabla`: mezclarlo
    # con las fuentes reales contamina la respuesta a "que alimenta esta tabla", que es lo
    # primero que abre quien usa un almacen (23 de 33 fuentes eran rutas, cal-itp 2026-08-30).

external_sources:                               # leidas por el sistema, declaradas fuera del repo (5b.1)
  - name: "sdcw_gto.stg_stage_mission_log"
    read_by: [{file: "api/sql/facts/cad/table_emergencia_update_insert.sql", line: 55}]
    classification_confidence: medium           # §21.2; `confidence` es el enum framework-wide
```

### 5b.1 Normalización, deduplicación y resolución de lecturas

Tres reglas mecánicas, derivadas de medir las reglas del perfil sobre tres data warehouses
(2026-08-29). Sin ellas, la sección produce ruido en vez de conocimiento:

1. **Normalización del nombre.** Se quitan corchetes (`[Dimension].[Stock Item]`), acentos graves
   (MySQL), espacios redundantes, y se compara sin distinguir mayúsculas. `[Dimension].[Customer]`
   y `Dimension.Customer` son la misma unidad.
   **Reconciliación de la calificación por base de datos.** Un nombre de tres partes
   (`base.esquema.objeto`) y uno de dos (`esquema.objeto`) designan el MISMO objeto físico cuando
   coinciden en las dos últimas partes: se fusionan en una sola `data_unit`, con el nombre de dos
   partes como canónico y el de tres en `aliases[]`. Sin esto, `dwh.dwh.dim_tipo_operativo` y
   `dwh.dim_tipo_operativo` quedan como dos unidades y **una consulta de impacto devuelve la mitad
   de la verdad**: en el DWH medido, 45 vistas quedaban fuera del radio de una tabla sin que nada
   lo advirtiera (2026-08-29). Es el modo de fallo más caro de esta sección, porque la respuesta
   incompleta se ve igual de bien que la completa.
2. **Deduplicación por nombre calificado.** Una unidad es única por `data_unit_id`, no por archivo:
   varias declaraciones del mismo nombre se acumulan en `declared_in` y marcan `redeclared: true`.
   Medido: 2602 declaraciones colapsan a 2072 unidades, y 163 de ellas están declaradas en más de un
   archivo (la misma tabla en las plantillas de dos generaciones de DAGs y en el script de
   inicialización). Contarlas por separado infla el modelo; ocultarlas pierde una señal real de
   duplicación entre ramas del proyecto.
3. **Deduplicación de aristas.** Dos reglas del mismo perfil pueden matchear la misma línea (un
   `ALTER TABLE ... REFERENCES` dispara la regla de FK y la de FK por ALTER): la arista es única por
   `(origen, destino, archivo, línea)` y se queda con el `rule_id` de la regla más específica.
   Medido: 1625 aristas de FK con 726 duplicadas, el 44.7%.
4. **`source_unit` de una lectura.** Cuando el archivo que lee no contiene ningún
   `CREATE PROCEDURE|FUNCTION` pero sí declara una unidad de estado (una vista con su `FROM`), el
   lector es esa unidad: `handler_id: null`, `source_unit: DATA:<la unidad declarada más cercana
   por encima del match>`. Sin esta regla, el schema pide un campo que nadie computa y el linaje
   entre vistas se pierde entero (medido: 3 de 319 lecturas con `source_unit`, DWH 2026-08-29).
5. **Resolución de lecturas en tres grupos** (una lectura `FROM`/`JOIN` no siempre es una tabla):
   - el nombre resuelve a una `data_unit` conocida → arista `read_by`, `confidence: high`;
   - el nombre está calificado con un esquema que no existe en el repo (`sdcw_gto.stg_mission_log`)
     → `external_sources[]`, `classification_confidence: medium`: es una fuente real fuera del repo, y perderla
     es perder justo la respuesta a "qué alimenta esta tabla";
   - el nombre no está calificado y no resuelve (`src`, `this`, `rowstocloseoff`) → se descarta:
     es un alias o una CTE. Medido en WWI: 134 lecturas crudas, 112 a unidades conocidas, 22
     descartadas, todas alias o catálogo del sistema.

**Reglas duras:**

- Toda entrada lleva `rule_id` y `declared_in` con línea. Una unidad o arista sin regla que la
  derive NO se escribe: eso es cognición, y va a `pending_completion`, no aquí.
- `fk_to` y `read_by`/`written_by` citan la línea del lado que declara la relación, no el archivo
  entero.
- **Límite declarado (CORE §21.1):** el enum `kind` de unit no tiene valor para tabla ni vista, así
  que una `data_unit` **no es una unit del ledger**: el archivo que la declara sigue siendo
  `kind: file` y gana `defines_data_units: [<data_unit_id>…]`. Solo `procedure` y `function` se
  registran además como `kind: handler`, que sí está en el enum. Cerrar esa asimetría exige un
  valor nuevo en §21.1 y un bump de CORE: es tarea propia, y hasta entonces la asimetría se
  declara, no se disimula.
- **Legibilidad.** Una sección de miles de unidades es consultable por herramienta, no por una
  persona (medido: 5.4 MB y 2069 unidades en un DWH real). MAP escribe además en
  `operational_map_summary.md` un resumen por esquema y `state_kind`, y marca las unidades sin
  ninguna arista, que son las que más ruido hacen y menos dicen.
- `data_units` NO entra en la fórmula del esqueleto (§11) mientras el enum no tenga su kind: sumarla
  al numerador sin estar en el denominador canónico inflaría una cobertura que no le corresponde.

---

## 6. `validators` — uso

```yaml
validators:
  - validator_id: "VAL:UserListRequest"
    executed_in_paths: [<path_id>…]
    executes_conditionally: false
    dead: false                           # true si executed_in_paths == []
    likely_cause: <texto>                 # si dead: true
```

---

## 7. `loops` — ciclos detectados

```yaml
loops:
  - loop_id: "LOOP:plugin_chain_recursion"
    kind: direct_recursion | indirect_cycle | mutual_recursion
    members: ["HND:HandlerA", "PLG:PluginB", "HND:HandlerA"]
    base_case_detected: true | false
    risk: high | medium | low             # high si no base case detectado
    affects_paths: [<path_id>…]
    evidence: [...]
```

---

## 8. `disconnected` — componentes sin alcance

```yaml
disconnected:
  - unit_id: "HND:LegacyUserHandler"
    kind: handler
    reason: "no command reaches this"
    probable_cause: "removed from router but file remains"
    recommended_action: "verify with architect — candidate for archive or removal"
```

---

## 9. `outcomes` — qué devuelve el sistema al exterior

```yaml
outcomes:
  - outcome_id: "OUT:http_200_user_list"
    kind: response                        # response | side_effect | error | event_emitted | conversational_turn
    schema_brief: "{users: [...], pagination: {...}}"
    reached_by_paths: [<path_id>…]

  # Para sistemas conversacionales:
  - outcome_id: "OUT:turn:greeting→awaiting_user_response"
    kind: conversational_turn
    turn_subkind: awaiting_user_input     # awaiting_user_input | awaiting_system_event | session_terminated | timeout | escalation
    state_transition: {from_state: <s>, to_state: <s>}
    next_expected: user_input | system_event | timeout
    fallback_path: <path_id>
    reached_by_paths: [<path_id>…]

  # Para side effects:
  - outcome_id: "OUT:db_write_user_created"
    kind: side_effect
    side_effect_kind: persistence         # CORE §21.2 side_effect_kind enum
    reached_by_paths: [<path_id>…]
```

---

## 10. `criticality_ranking`

```yaml
criticality_ranking:
  - {unit_id: "PLG:requires_auth", criticality: critical, fan_in: 23, blast_radius: system_wide, reasoning: <texto>}
  - {unit_id: "HND:UserService.list", criticality: high, fan_in: 8, blast_radius: cross_module}
  - ...
```

`criticality_score` por unit, con pesos configurables (`_state.yaml#map_config.criticality_weights`):

```
criticality_score(unit) = f(fan_in, blast_radius, centralidad en paths, dependency_count)
```

Buckets: `critical` (en ≥50% de comandos críticos) · `high` (fan_in ≥ 5 o blast_radius
≥ cross_module) · `standard` (fan_in 1-4, blast_radius ≤ module) · `low` (fan_in bajo,
blast_radius flow_only) · `minimal` (orphan/dead/fan_in 0).

El ranking se escribe al ledger como `operational_criticality` por unit (UPDATE).

---

## 11. `map_coverage` — y la fórmula del skeleton

```yaml
map_coverage:
  commands_total: 47
  commands_enumerated: 47                 # exhaustivo — debe == total
  commands_resolved_static: 44
  commands_resolved_cognitive: 2
  commands_resolved_architect: 1
  commands_with_hypothesis: 0

  paths_total: 198
  paths_static: 187
  paths_with_hypothesis: 11
  paths_unresolvable: 0

  plugins_total: 8
  plugins_active_resolved: 6
  plugins_hypothesis: 1

  handlers_total: 34
  handlers_reachable: 31
  handlers_orphan: 3

  validators_total: 12
  validators_executed: 11
  validators_dead: 1

  loops_detected: 1
  disconnected_components: 3

  data_units: not_modeled                 # v3 — not_modeled | {total, with_lineage, rules_from: <profile_id>}
                                          # not_modeled = ningún perfil activo declara state_rules.
                                          # NO entra en la fórmula (§5b, límite del enum §21.1)

  operational_skeleton_coverage: 0.94     # ↓ fórmula
```

**Fórmula de `operational_skeleton_coverage`:**

```
operational_skeleton_coverage =
  ( w_commands  * (commands_resolved / commands_total)
  + w_paths     * ((paths_static + paths_with_hypothesis*0.5) / paths_total)
  + w_plugins   * (plugins_resolved / plugins_total)
  + w_handlers  * (handlers_classified / handlers_total)
  + w_validators* (validators_classified / validators_total)
  ) / (w_commands + w_paths + w_plugins + w_handlers + w_validators)
```

**Términos vacíos (`total == 0`).** Un sistema real puede no tener una de estas categorías: un data
warehouse no tiene capa de validators, un servicio sin plugins no tiene plugins. En ese caso el
término **se omite del numerador Y del denominador** (se renormaliza), no se cuenta como 0 ni como 1:
- contarlo 0 penaliza por no tener algo que el sistema no necesita;
- contarlo 1 regala cobertura que nadie midió.

Sin esta regla el resultado quedaba indefinido y el destino del pipeline dependía de qué eligiera el
ejecutor: sobre el mismo data warehouse, descartar el término daba 0.8438 (halt) y tratarlo como 1.0
daba 0.8594 (pasa). Medido el 2026-08-29. `map_coverage` declara qué términos se omitieron.

Pesos default: `commands=0.30, paths=0.30, plugins=0.15, handlers=0.15, validators=0.10`.
Overrideable por proyecto en `_state.yaml#map_config.criticality_weights`.

**Gate NEXUS-INV-002:** EXTRACT bloqueado si `operational_skeleton_coverage < 0.85`.

---

## 12. `endpoint_reconciliation` — reconciliación INVENTORY → MAP

```yaml
endpoint_reconciliation:
  inventory_endpoint_units: <int>          # unidades kind:endpoint de inventory.yaml + sub_units EP:
  accounted:
    as_command: <int>                      # enumeradas como command (§2)
    as_health_frontend_path: <int>         # clasificadas en un path health/frontend
    as_disconnected: <int>                 # listadas en disconnected[] (§8) con causa
    as_scope_excluded: <int>               # en scope_exclusions declaradas (CORE §10.8) — scope_excluded, NO disconnected (1.10)
  unaccounted: <int>                       # DEBE ser 0 para que MAP llegue a `done`
  units:                                   # cross-walk explícito — una entrada por unidad endpoint del inventario
    - {unit_id: "EP:POST /adv/llm/ask", bucket: command,             ref: "CMD:http:POST /adv/llm/ask"}
    - {unit_id: "EP:GET /health",       bucket: health_frontend_path, ref: <path_id>}
    - {unit_id: "EP:...",               bucket: disconnected,         ref: <unit_id en disconnected[]>}
```

INVENTORY (Capa 1, exhaustiva) es la autoridad canónica sobre qué endpoints existen;
MAP los clasifica. Este bloque hace el cruce **explícito y verificable**: cada unidad
`kind:endpoint` del inventario (incluidas las sub_units `EP:`) queda asignada a
exactamente un bucket (command · health_frontend_path · disconnected · scope_excluded). Una
unidad en una `scope_exclusion` declarada (CORE §10.8) se cuenta `scope_excluded`, nunca
`disconnected`. `unaccounted > 0` → MAP halt `endpoint_reconciliation_incomplete`
(no llega a `done`). El `objective_check` `inventory_endpoints_reconciled` de nexus-map
re-deriva este bloque desde `inventory.yaml` + este artefacto — resuelve la discrepancia
histórica de conteo de endpoints (18 INVENTORY vs 14 MAP en ADV, hallazgo S-03).

---

## 12b. `command_reconciliation` — reconciliación FUENTE EXTERNA → MAP

**Por qué existe.** La garantía `commands_enumerated == commands_total` (§14) compara el map
**consigo mismo**: un map que declara 55 y enumera 55 la cumple aunque el sistema tenga 143
comandos reales. La reconciliación de endpoints (§12) no sufre eso porque ancla contra
INVENTORY, una autoridad **externa**. Los comandos que NO nacen de una unidad de código
—catálogos, registries, tablas de routing— no tienen ese ancla, y son justamente los que
derivan sin que nada avise (hallazgo ADV 2026-08-08: 55 declarados, 143 hojas reales).

```yaml
command_reconciliation:
  source_of_truth:
    kind: catalog_file | code_enumeration | registry_api | none
    ref: <cómo se obtiene — ruta + símbolo o comando ejecutable>
    resolved_at: <ISO-8601>
  source_total: <int>            # OBTENIDO EJECUTANDO la fuente, nunca transcrito
  map_enumerated: <int>          # len(commands[]) de ESTE artefacto
  unaccounted: <int>             # source_total - map_enumerated; DEBE ser 0
  divergence_note: <texto>       # obligatorio si unaccounted no es 0
```

Reglas:

- `source_total` se **obtiene ejecutando** la fuente durante la corrida (leer el catálogo,
  invocar el repositorio, listar el registry). Un número escrito a mano no reconcilia nada:
  reproduce el mismo defecto que este bloque viene a cerrar.
- `kind: none` es válido **solo** si el sistema no tiene comandos fuera del código; entonces
  §12 ya es la reconciliación completa y este bloque se omite.
- `unaccounted` distinto de 0 → MAP halt `command_reconciliation_incomplete`.
- Guardar un **resumen contado** (`commands: {count: N}`) en lugar de la lista **viola §2** y
  vuelve imposible este cruce. `commands` es una enumeración, no un agregado.

---

## 13. Schema header

```yaml
schema_version: 1
map_schema_version: 3                     # 3 desde 2026-08-29: data_units + external_sources (§5b)
artifact_type: operational_map
nexus_core_version: 1.28.0
last_updated: <ISO-8601>
repo_hash_at_update: <git HEAD>
```

---

## 14. Garantías

- **Exhaustividad:** `commands_enumerated == commands_total` siempre, o el map termina
  `incomplete` con gap declarado. **Esto es autoconsistencia, no verdad** — ambos números
  salen del propio artefacto. La verdad la aporta el anclaje externo: `endpoint_reconciliation`
  (§12) contra INVENTORY y `command_reconciliation` (§12b) contra la fuente del catálogo.
- **Sin placeholders irresolubles:** todo campo de identidad (`repo_hash_at_update`,
  `last_updated`) lleva un valor **resuelto**. Un literal tipo `<git-head>`, `TODO` o vacío es
  irresoluble: cualquier gate que lo compare contra un hash real nunca puede satisfacerse y por
  lo tanto **falla ABIERTO** — deja de bloquear en silencio. MAP halt
  `unresolved_placeholder_detected` (hallazgo ADV: `<git-head>` sin resolver desde 2026-05-20,
  neutralizó el gate P.3 de EXTRACT durante ~3 meses sin una sola señal).
- **Honestidad de dispatch:** los comandos/paths de dispatch dinámico no resuelto quedan
  `HIPOTESIS` — nunca se asume conectividad sin evidencia.
- **Topología derivada:** reachability, orphans y loops se derivan del call graph
  estático; lo cognitivo (dispatch dinámico) se marca explícito.
- **Base de priorización:** el `criticality_ranking` es lo que guía a EXTRACT — la
  comprensión profunda se prioriza con el mapa, no antes de él.
- **Vivo:** SENTINEL invalida units `command`/`command_path` cuando su código cambia.
- **El estado y su linaje son del framework, no del ejecutor (v3, §5b):** `data_units` solo se
  escribe desde reglas del perfil, con `rule_id` y `archivo:línea`. Sin perfil que las declare,
  `map_coverage.data_units: not_modeled` y la sección se omite: un hueco declarado es preferible a
  una sección improvisada que otro ejecutor no reproduce (medido en tres data warehouses,
  `EVAL_cobertura-de-stacks.md` §7).
