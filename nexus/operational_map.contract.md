# operational_map — Contrato canónico

```yaml
contract: operational_map
nexus_core_version: 1.19.0
map_schema_version: 2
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
```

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

## 13. Schema header

```yaml
schema_version: 1
map_schema_version: 2
artifact_type: operational_map
nexus_core_version: 1.19.0
last_updated: <ISO-8601>
repo_hash_at_update: <git HEAD>
```

---

## 14. Garantías

- **Exhaustividad:** `commands_enumerated == commands_total` siempre, o el map termina
  `incomplete` con gap declarado.
- **Honestidad de dispatch:** los comandos/paths de dispatch dinámico no resuelto quedan
  `HIPOTESIS` — nunca se asume conectividad sin evidencia.
- **Topología derivada:** reachability, orphans y loops se derivan del call graph
  estático; lo cognitivo (dispatch dinámico) se marca explícito.
- **Base de priorización:** el `criticality_ranking` es lo que guía a EXTRACT — la
  comprensión profunda se prioriza con el mapa, no antes de él.
- **Vivo:** SENTINEL invalida units `command`/`command_path` cuando su código cambia.
