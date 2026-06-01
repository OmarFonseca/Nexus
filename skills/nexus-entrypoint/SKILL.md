---
name: nexus-entrypoint
description: NEXUS Capa 3 ? la puerta de entrada. Responde "?qu? sabe NEXUS de este proyecto, y cu?l es la siguiente acci?n razonable?" mostrando un dashboard map-centric del estado, verificando integridad, y proponiendo acciones contextuales. No es un men? de skills ? es un explorador del mapa operacional. Trigger con "/nexus", "/nexus-entrypoint", "estado del proyecto", "qu? sabe NEXUS". Read-only ? NO produce conocimiento, NO modifica c?digo.
---

# NEXUS-ENTRYPOINT v1.19.0 (Capa 3 ? gateway)

> **Comply with NEXUS-CORE v1.19.0** en `~/.claude/nexus/CORE.md`. Si no es le?ble ? halt.

ENTRYPOINT responde **dos preguntas**: *"?qu? sabe NEXUS de este proyecto?"* + *"?cu?l
es la siguiente acci?n razonable?"*

Es la encarnaci?n del cambio cultural de NEXUS: **no es un men? de skills, es un
explorador del mapa**. La cara del sistema es el conocimiento (map, coverage, estado);
las acciones aparecen porque son lo siguiente l?gico. Cuando el architect no sabe qu?
hacer, llega aqu?; si ENTRYPOINT funciona bien, sale sabiendo qu? hacer.

## nexus_contract

```yaml
nexus_core_version: 1.19.0
skill_name: nexus-entrypoint
layer: 3
runtime_mode: read_only
role: gateway
requires: []
produces:
  - _state.yaml#entrypoint.last_run            # tracking metadata m?nimo
  - ~/.claude/nexus/registry_of_projects.yaml  # update last_seen
inputs:
  view: {required: false, default: dashboard}  # dashboard | map | coverage | review_queue | history | health | graph | decisions | debt
  drill_into: {required: false}                # unit_id | flow_slug | path_id
  bookmark: {required: false}                  # M1 ? saved view
  format: {required: false, default: markdown} # markdown | json
  impact: {required: false}                    # node_id del operational_map ? an?lisis de impacto (ADR-016 Tanda 2)
  threshold: {required: false, default: HIGH}  # criticality filter para view=graph: HIGH | MEDIUM | LOW | ALL
  all_flows: {required: false, default: false} # true ? incluye disconnected y low-criticality en view=graph
exit_gates:
  - attached_or_first_time: true
  - state_replayed: true
  - integrity_verified: true
  - route_proposed: true
  - view_graph_generated_if_requested: true    # si view=graph ? bloque Mermaid emitido en output
objective_check:
  - rule: read_only_invariant
    check: "no writes except entrypoint.last_run + registry_of_projects.last_seen"
    severity_if_fail: critical
  - rule: state_completeness_shown
    check: "report includes pipeline state for all pipeline + knowledge_layer entries in _state.yaml (count din?mico, no hardcoded)"
    severity_if_fail: important
  - rule: drill_views_valid
    check: "if drill_into provided ? resolves to existing unit/flow/path"
    severity_if_fail: important
  - rule: knowledge_layer_consistency
    check: "si knowledge_layer.validate tiene progreso (brs_total > 0) ? pipeline.registry.status == done ? un knowledge_layer poblado con registry no-done es estado inconsistente (H-01)"
    severity_if_fail: critical
  - rule: graph_subset_legible
    check: "si view=graph ? nodos renderizados = 50 (filtro criticality aplicado) OR all_flows=true declarado; si operational_map.yaml ausente ? informar al architect"
    severity_if_fail: important
failure_gates:
  - core_unreadable
  - not_a_git_repo
  - concurrent_invocation_detected
  - registry_corrupted                         # _state.yaml o ledger corrupto
  - baseline_integrity_failed                  # profile_hash mismatch sin drift correspondiente
  - drift_critical_blocks_menu                 # drift critical ? HALT, sin men?
  - atomic_write_failed                        # falla al escribir tracking metadata
exhaustiveness_threshold: full_state           # el replay cubre el estado completo
retry_policy:
  enabled: false                               # read-only, sin efectos a reintentar
scope_limits:
  no_code_modification: true
  no_knowledge_production: true
  no_skill_invocation_silent: true             # invoca otra skill SOLO con architect-driven action
  no_writes_except_tracking_metadata: true
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

## Las 4 acciones (todas read-only)

```
ATTACH   git rev-parse + leer .nexus/ + registrar proyecto
REPLAY   state report ? MAP-CENTRIC (el mapa es la cara)
VERIFY   profile_hash recompute, baseline integrity, drift critical
ROUTE    acciones contextuales derivadas del estado ? NO men? est?tico
```

## Procedimiento

### Pre-fase ? Sanity + Lock

**P.0 - Header de ejecucion (CORE 13-HE). Primera instruccion, antes de cualquier tool
call.** Obtener `repo_root` con `git rev-parse --show-toplevel` (si falla: `[no-git-repo]`).
Renderizar inmediatamente:

```
====================================================
  NEXUS-ENTRYPOINT  v1.19.0  |  Capa 3 - gateway
  proyecto : <basename(repo_root)>  |  run: iniciando
====================================================
```

**P.1 ? CORE check. P.2 ? Git root** (falla ? halt `not_a_git_repo`, mensaje claro).
**P.3 ? Lock** (CORE ?13) ? read_only pero adquiere lock para lectura consistente.

**P.4 ? `.nexus/` ausente ? First-time experience.** Welcome screen: explica que el
proyecto no tiene `.nexus/`, propone `/nexus-prepare`, describe qu? obtendr? y estima
el trabajo. Fin.

### Fase 1 ? ATTACH

**1.1 ? Cargar artifacts:** `_state.yaml`, `inventory.yaml`, `coverage_ledger.yaml`,
`project/architecture/project_profile.yaml`, `operational_map.yaml` (si existe),
`flows.yaml`, `registry/`, `drift.yaml`, `audit.yaml`. Faltante con state `done` ? halt
`registry_corrupted` (ofrecer fallback a `_state.yaml.backup`).

**1.1b ? Artifact version check.** Leer `_state.yaml#nexus_core_version`. Si difiere de
CORE instalado en MINOR: mostrar aviso `? artefactos en v<X.Y> ? MINOR migration pendiente
(se aplica al pr?ximo PREPARE READY)`. No bloqueante. **1.2 ? Update
`registry_of_projects.yaml`** (`last_seen`, `last_nexus_action: entrypoint`).

### Fase 2 ? REPLAY (map-centric)

**2.1 ? View solicitada** (`dashboard` default). **2.2 ? Dashboard:** pipeline state
(todas las entries de `_state.yaml#pipeline`, count din?mico ? si una entry tiene
`override: accept_partial`, renderizar el estado **cualificado**: `done (parcial ?
accept_partial ? operational_modeling <X>%)`, nunca `done` pelado ? S-04) ? **knowledge_layer
state** (leer `_state.yaml#knowledge_layer` ? si la secci?n no existe en `_state.yaml`,
omitir silenciosamente esta secci?n del dashboard; si existe, mostrar estado de validate
y fix con progress incluyendo `tier1_pending` y `tier2_pending` ? si `tier2_pending > 0`
mostrar: "Tier 2 pendiente: N BRs (sin se?ales detectables ? revisi?n diferida)"; si
`tier1_pending > 0` mostrar advertencia: "? N BRs de Tier 1 sin revisar"; si existe
pero validate nunca corri?, mostrar sugerencia: "Registry completo ? considera
`/nexus-validate` para validar intenci?n") ? coverage
multidimensional ? las 5 dimensiones como **cadena de dependencia** (cada una exige ? de
la anterior, CORE ?15), con `operational_modeling` marcado como la **restricci?n
vinculante**; l?nea de honestidad: `comportamiento documentado ? operational_modeling ?
branch_coverage_promedio` (I-09) ? operational_map top cr?ticos + snapshot
ASCII (M5) ? gates activos (review_queue) ? orphans/disconnected ? recent activity
(de `invocations.log`) ? **diff since last attach (M2)** ? **notifications (M4)** ?
**frescura de SENTINEL** (`pipeline.sentinel.last_run` ? si null o >48h: `? SENTINEL
stale`, S-02) ? **frescura de AUDIT** (`pipeline.audit.last_run` ? si null: `? AUDIT no
ejecutado a?n`; si >14 d?as: `? AUDIT stale (<N> d?as)`, S-05; threshold configurable en
`sentinel_config.audit_stale_threshold_days`) ? **drift conocido pendiente** (si existe `_state.yaml#sentinel_pending`:
`? fix aplicado (<triggered_by>) ? SENTINEL pendiente de procesar <N> archivos`, I-08) ?
**Capa K work order** (si existe `_state.yaml#capa_k_work_order` con items no
ejecutados ? mostrar bloque prominente: `? Work order pendiente (<N> acciones Capa K):
<lista de comandos exactos>`. Estos son los comandos generados por PREPARE post-CICLO
que el architect a?n no ejecut?; agregarlos como acciones en ROUTE) ?
**knowledge_captures** (si `_state.yaml#knowledge_captures` existe ? `<N> captures activos`
con lista de nombres; si alg?n capture tiene `status: active` y `captured_at` > 30 d?as ?
agregar acci?n `/nexus-capture --promote <name>` en ROUTE) ?
**external_artifacts** (si `_state.yaml#external_artifacts` existe ? listar artefactos con
`status: stale` como `? <id>: fuente cambi? ? actualizaci?n pendiente`; artefactos `active`
solo se cuentan, sin lista) ?
**knowledge_debt_score** (si `drift_history/` existe con =1 entrada `_debt.yaml` ? mostrar
score actual y clasificaci?n: `healthy` | `elevated` | `degrading` | `critical_debt`; si
=3 entradas ? mostrar trend ASCII de los ?ltimos 7 puntos; si `critical_debt` ? agregar
acci?n `/nexus-sentinel` en ROUTE como prioritaria; `view=debt` muestra el historial
completo con componentes. **Reconciliation breakdown (CORE ?10.7):** contar SOLO entradas
con `status: open` para el score; si hay entradas `completed` cerradas en los ?ltimos 7
d?as ? mostrar `? <N> reconciliaciones cerradas (last 7d)` como se?al positiva de
progreso; entradas `abandoned` se omiten del conteo pero se listan si existen en el
per?odo) ?
**test_coverage** (si `audit.yaml#test_coverage` existe ? mostrar resumen: `covered: N ? partial: N ? untested: N`; si `untested > 30%` de flows ? nota informacional) ?
**code_quality_score** (si `_state.yaml#code_quality.code_quality_score` existe â€” mostrar
score actual y clasificaciÃ³n: `excellent` | `good` | `fair` | `poor` | `critical`;
si `quality_history/` tiene â‰¥1 entrada â€” mostrar trend ASCII de los Ãºltimos 7 puntos;
si `last_run_hash` â‰  HEAD actual â€” mostrar `âš  code_quality stale` (cÃ³digo cambiÃ³
desde el Ãºltimo review); si `last_reviewed_at` null â€” mostrar `âš  sin code review`;
si `critical` o `poor` â€” agregar acciÃ³n `/nexus-code-review` en ROUTE como prioritaria;
`view=quality` muestra el historial completo con componentes) â€‹
**architect_verified** (si `_state.yaml#knowledge_layer.validate.architect_verified_brs`
existe y no est? vac?o ? `<N> BRs architect_verified` con lista de IDs; si no existe o
est? vac?o ? omitir silenciosamente; es una se?al positiva, no su ausencia un problema ?
un proyecto READY puede tener 0 BRs verificadas por el architect (CORE ?4.2)) ?
**scope_exclusions** (si `project_profile.yaml#scope_exclusions[]` tiene entradas
`declared_by: architect_confirmed` ? mostrar `? Scope parcial: <N> m?dulos excluidos
del modelado: <lista con reason>`; si vac?o ? omitir ? modelado completo es el estado
normal. Nota de cobertura: `operational_modeling` y `operational_skeleton_coverage` se
calculan sobre el scope in-scope ? sin inflar el denominador con m?dulos excluidos (CORE ?10.8)). **2.3 ? Drill views:** `--drill-into=<unit>` muestra el detalle
de un command/flow/path.

**2.3b ? Decisions view (`view=decisions`).** Cargar `_decision_log.yaml`. Renderizar como
tabla filtrable: columnas `id ? type ? at ? resumen (primeros 80 chars de note)`. Si
`_decision_log.yaml` ausente pero `_state.yaml#decisions[]` presente ? renderizar desde
`_state.yaml` y emitir advertencia: `? decision_log.yaml ausente ? mostrando desde _state.yaml
(legacy). Correr nexus-prepare para migrar.` Soporta `--filter=<type>` (ej.
`--filter=extract_run`) y `--since=<ISO-date>`. M?ximo 50 entries en pantalla; el resto con
paginaci?n propuesta (`--offset=N`). **2.4 ? Bookmarks (M1):** `--bookmark=<name>` aplica una saved
view de `_state.yaml#entrypoint.saved_views`.

**2.5 ? Graph view (`view=graph`).** Si `view=graph` solicitado: cargar
`operational_map.yaml`. Aplicar filtro de criticality (default `threshold=HIGH` ?
{critical, high}; si resultado < 3 nodos ? ampliar autom?ticamente al siguiente nivel).
Excluir `disconnected` (a menos que `all_flows=true`). Generar bloque `flowchart TD`:
- Nodos: `ID["nombre ? tipo"]` por cada componente en el subset filtrado.
- Aristas: paths y dependencies del mapa como aristas dirigidas (`A --> B`).
- Estilo: `classDef critical fill:#ff6b6b,color:#000` ? `classDef high fill:#ffa94d,color:#000`
  aplicados seg?n `criticality_ranking` del nodo.
Emitir inline en el output como bloque Mermaid ? **sin escribir a archivo**
(ADR-016 D3: file write es Tanda 3+ con contrato-change expl?cito). Si
`operational_map.yaml` ausente ? informar al architect y proponer `/nexus-map`.

**2.6 ? Impact view (`--impact=<node_id>`).** Si `impact` provisto:

1. **Normalizar** `node_id`: quitar prefijos de tipo (`HND:`, `PLG:`, `EP:`) para
   comparar contra ambos formatos presentes en el mapa.
2. **Flows afectados**: recorrer `paths.*.sequence`; si el nodo aparece en el paso N,
   registrar ese path como afectado. Para paths con solo `count` (sin secuencia expl?cita,
   ej. `catalog_command_paths`) ? reportar como grupo: "N catalog paths afectados".
3. **Dependientes directos**: pasos N+1, N+2? del mismo path hasta el terminal_outcome.
   Limitado a 1 nivel de profundidad para el Mermaid subgraph (m?x 10 nodos; si m?s ?
   nota "y N m?s"). La lista de texto muestra todos.
4. **Riesgo**: desde `criticality_ranking` del nodo ? `critical` ? HIGH ? `high` ? HIGH
   ? `medium` ? MEDIUM ? `low` ? LOW. Si el nodo no est? en el ranking: MEDIUM.
5. **Archivos clave**: buscar el nodo en `flows.yaml` (stages con `file:line` evidence).
   Si `flows.yaml` ausente ? nota "archivos_clave no disponibles ? correr `/nexus-extract`".
6. **Emitir**:
   - Texto: `flows_afectados: [lista]`, `dependientes_directos: [lista completa]`,
     `archivos_clave: [lista file:line o nota]`, `riesgo: HIGH/MEDIUM/LOW`.
   - Mermaid subgraph: `flowchart TD` del nodo + dependientes directos (m?x 10).
   No invoca SENTINEL. Puede combinarse con `view=graph`.

### Fase 3 ? VERIFY

**3.1 ? Profile hash.** Recomputar (serializaci?n can?nica). Mismatch sin drift
correspondiente ? halt `baseline_integrity_failed`. **3.2 ? Drift critical.** Invocar
`nexus-sentinel --mode=detect_only`. Drift `critical` ? halt `drift_critical_blocks_menu`
(sin men? hasta que el architect resuelva). **3.3 ? Pipeline integrity.** Cada skill
`done` tiene su artifact; cada `review_pending` tiene su promotion_request.

**3.4 ? Knowledge_layer consistency (H-01).** Si `knowledge_layer.validate` tiene
progreso (`brs_total > 0` o artefactos listados) pero `pipeline.registry.status != done`
? estado inconsistente: VALIDATE no pudo correr leg?timamente sin un registry `done`.
Mostrarlo como gate en el dashboard ? no halt: ENTRYPOINT es read-only y la resoluci?n
es del architect: `? knowledge_layer poblado sin registry done ? revisar el origen`.


### Fase 4 — ROUTE (contextual)

Acciones derivadas del estado Y de la intención detectada. NO menú estático.

**Routing por intención (CORE §24.1) — prioridad alta.** Si la conversación contiene
señales de intención del architect, incluir la skill correspondiente como primera acción:

| Intención detectada en la conversación | Skill sugerida |
|---|---|
| Error · bug · falla · `no funciona` | `/nexus-fix` |
| `qué cambió` · diff · cambios recientes · PR mergeado | `/nexus-sentinel` |
| `¿está bien?` · `¿es correcto?` · validar | `/nexus-validate` |
| `recordá que` · capturar decisión · `guardá esto` | `/nexus-capture` |
| `implementá` · `corregí` · aplicar fix | `/nexus-correct` |
| `debug` · `trazá` · `¿por qué pasa X?` | `/nexus-debug` |
| Fix aplicado · refactor listo · cambio de código terminado | `/nexus-testing` |
| Calidad · "revisá" · "¿está bien escrito?" · pre-PR · deuda técnica | `/nexus-code-review` |
| en que orden aplico los fixes / pre-sprint / >=8 hallazgos | `/nexus-rpe` |

> Esta tabla DEBE espejar CORE 24.1 (fuente unica). La fila de `/nexus-rpe` faltaba
> (drift detectado, G9.4) -- no agregar/editar filas aqui sin actualizar 24.1.

**Routing por estado del pipeline:**

| Estado | Acciones |
|---|---|
| `.nexus/` ausente | `/nexus-prepare` |
| pipeline incompleto | `/nexus-prepare` (continuar) |
| review_queue con items | `architect resolve <item>` |
| pending_completion con items | `architect address <id>` |
| reconciliation activa | `/nexus-prepare` (CICLO) |
| SENTINEL stale (>48h) o `sentinel_pending` activo | `/nexus-sentinel` |
| READY + 0 review_queue | extract more · activate registry · audit · drill |

Cada acción incluye el comando exacto copiable (M3). Si hay >1 proyecto ? mostrar
project switching (M6). Si el architect selecciona una acción ? invocar la skill
(registrar en `entrypoint.last_run.architect_selected`); el control pasa a la skill.

### Fase 5 ? Tracking + completion

Actualizar `entrypoint.last_run` (timestamp, view, action). Engram. **Read-only ? sin
m?s escrituras.** Liberar lock.

## Lo que ENTRYPOINT NO hace

- No produce conocimiento. No modifica c?digo. No ejecuta git.
- No invoca skills en silencio ? solo cuando el architect selecciona una acci?n.
- No escribe knowledge artifacts (read_only).
- No bypass de gates ? un review_queue critical se muestra como gate, no como sugerencia.
- No promueve, no re-corre skills (PREPARE), no invalida (SENTINEL).

## Tarjeta de Skill (CORE ?22)

Al terminar ? en cualquier outcome ? ENTRYPOINT rinde:

```
+- NEXUS-ENTRYPOINT  ?  outcome: <status> -----------------------+
? 1. ?QU? HICE?   ATTACH + REPLAY (dashboard) + VERIFY + ROUTE.  ?
? 2. ?C?MO S? QUE EST? BIEN?  (objective_check)                  ?
?    ? read_only_invariant       solo tracking metadata escrito  ?
?    ? state_completeness_shown  las 10 skills en el report      ?
?    ? drill_views_valid                                         ?
?    ? graph_subset_legible      =50 nodos si view=graph         ?
? 3. ?QU? NO S??   drift no-critical ? pending_completion        ?
? 4. EVIDENCIA   dashboard renderizado ? _state.yaml             ?
? 5. ?QU? SIGUE?   acci?n contextual elegida por el architect    ?
+-----------------------------------------------------------------+
```

## Compliance (CORE ?18)

- [x] Rinde la Tarjeta de Skill al architect en todo outcome (CORE ?22).
- [x] `nexus_core_version: 1.19.0` + cumple RULES.md. Lock (CORE ?13).
- [x] `runtime_mode: read_only` ? solo tracking metadata + registry_of_projects.
- [x] `drift_critical_blocks_menu` + `baseline_integrity` gates.
- [x] Dashboard map-centric ? el mapa es la cara, no un men? de skills.
- [x] Siempre reconstruye desde `_state.yaml` ? el chat nunca es memoria.
- [x] Project Isolation; multi-proyecto v?a `registry_of_projects.yaml`.
- [x] `knowledge_debt_score` trend + `test_coverage` summary en dashboard (M5, M4 ? CORE ?15.3, ?15).
- [x] `view=debt` para historial completo de debt score (CORE ?15.3).
