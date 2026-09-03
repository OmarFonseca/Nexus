---
name: nexus-entrypoint
description: NEXUS Capa 3 — la puerta de entrada. Responde "¿qué sabe NEXUS de este proyecto, y cuál es la siguiente acción razonable?" mostrando un dashboard map-centric del estado, verificando integridad, y proponiendo acciones contextuales. No es un menú de skills — es un explorador del mapa operacional. Trigger con "/nexus", "/nexus-entrypoint", "estado del proyecto", "qué sabe NEXUS". Read-only — NO produce conocimiento, NO modifica código.
---

# NEXUS-ENTRYPOINT v1.29.0 (Capa 3 — gateway)

> **Comply with NEXUS-CORE v1.29.0** en `~/.claude/nexus/CORE.md`. Si no es leíble — halt.

ENTRYPOINT responde **dos preguntas**: *"¿qué sabe NEXUS de este proyecto?"* + *"¿cuál
es la siguiente acción razonable?"*

Es la encarnación del cambio cultural de NEXUS: **no es un menú de skills, es un
explorador del mapa**. La cara del sistema es el conocimiento (map, coverage, estado);
las acciones aparecen porque son lo siguiente lógico. Cuando el architect no sabe qué
hacer, llega aquí; si ENTRYPOINT funciona bien, sale sabiendo qué hacer.

## nexus_contract

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-entrypoint
layer: 3
runtime_mode: read_only
role: gateway
requires: []
produces:
  - _state.yaml#entrypoint.last_run            # tracking metadata mínimo
  - ~/.claude/nexus/registry_of_projects.yaml  # update last_seen
inputs:
  view: {required: false, default: dashboard}  # dashboard | map | coverage | review_queue | history | health | graph | decisions | debt
  drill_into: {required: false}                # unit_id | flow_slug | path_id
  bookmark: {required: false}                  # M1 — saved view
  format: {required: false, default: markdown} # markdown | json
  impact: {required: false}                    # node_id del operational_map — análisis de impacto (ADR-016 Tanda 2)
  threshold: {required: false, default: HIGH}  # criticality filter para view=graph: HIGH | MEDIUM | LOW | ALL
  all_flows: {required: false, default: false} # true — incluye disconnected y low-criticality en view=graph
exit_gates:
  - attached_or_first_time: true
  - state_replayed: true
  - integrity_verified: true
  - route_proposed: true
  - view_graph_generated_if_requested: true    # si view=graph — bloque Mermaid emitido en output
objective_check:
  - rule: read_only_invariant
    check: "no writes except entrypoint.last_run + registry_of_projects.last_seen"
    severity_if_fail: critical
  - rule: state_completeness_shown
    check: "report includes pipeline state for all pipeline + knowledge_layer entries in _state.yaml (count dinámico, no hardcoded)"
    severity_if_fail: important
  - rule: drill_views_valid
    check: "if drill_into provided — resolves to existing unit/flow/path"
    severity_if_fail: important
  - rule: knowledge_layer_consistency
    check: "si knowledge_layer.validate tiene progreso (brs_total > 0) → pipeline.registry.status == done — un knowledge_layer poblado con registry no-done es estado inconsistente (H-01)"
    severity_if_fail: critical
  - rule: graph_subset_legible
    check: "si view=graph — nodos renderizados <= 50 (filtro criticality aplicado) OR all_flows=true declarado; si operational_map.yaml ausente — informar al architect"
    severity_if_fail: important
failure_gates:
  - core_unreadable
  - not_a_git_repo
  - concurrent_invocation_detected
  - registry_corrupted                         # _state.yaml o ledger corrupto
  - baseline_integrity_failed                  # profile_hash mismatch sin drift correspondiente
  - drift_critical_blocks_menu                 # drift critical — HALT, sin menú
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
REPLAY   state report — MAP-CENTRIC (el mapa es la cara)
VERIFY   profile_hash recompute, baseline integrity, drift critical
ROUTE    acciones contextuales derivadas del estado — NO menú estático
```

## Procedimiento

### Pre-fase — Sanity + Lock

**P.0 - Header de ejecucion (CORE 13-HE). Primera instruccion, antes de cualquier tool
call.** Obtener `repo_root` con `git rev-parse --show-toplevel` (si falla: `[no-git-repo]`).
Renderizar inmediatamente:

```
====================================================
  NEXUS-ENTRYPOINT  v1.29.0  |  Capa 3 - gateway
  proyecto : <basename(repo_root)>  |  run: iniciando
====================================================
```

**P.1 — CORE check. P.2 — Git root** (falla — halt `not_a_git_repo`, mensaje claro).
**P.3 — Lock** (CORE §13) → read_only pero adquiere lock para lectura consistente.

**P.4 — `.nexus/` ausente — First-time experience.** Welcome screen: explica que el
proyecto no tiene `.nexus/`, propone `/nexus-prepare`, describe qué obtendrá y estima
el trabajo. Fin.

### Fase 1 — ATTACH

**1.1 — Cargar artifacts:** `_state.yaml`, `inventory.yaml`, `coverage_ledger.yaml`,
`project/architecture/project_profile.yaml`, `operational_map.yaml` (si existe),
`flows.yaml`, `registry/`, `drift.yaml`, `audit.yaml`. Faltante con state `done` — halt
`registry_corrupted` (ofrecer fallback a `_state.yaml.backup`).

**1.1b — Artifact version check.** Leer `_state.yaml#nexus_core_version`. Si difiere de
CORE instalado en MINOR: mostrar aviso `→ artefactos en v<X.Y> → MINOR migration pendiente
(se aplica al próximo PREPARE READY)`. No bloqueante. **1.2 — Update
`registry_of_projects.yaml`** (`last_seen`, `last_nexus_action: entrypoint`).

### Fase 2 — REPLAY (map-centric)

**2.1 — View solicitada** (`dashboard` default). **2.2 — Dashboard (default, map-centric — ADR-010).** El default es un **resumen escaneable**, no un volcado de todo: muestra qué sabe NEXUS, qué necesita atención y qué sigue. El detalle vive en views (`view=X`) y en `--drill-into`. Las secciones que `_state.yaml` no tiene se omiten silenciosamente (no son findings).

**(a) Núcleo map-centric:**
- **Pipeline state** — entries de `_state.yaml#pipeline` (count dinámico). Entry con `override: accept_partial` → estado **cualificado** `done (parcial · accept_partial · operational_modeling <X>%)`, nunca `done` pelado (S-04).
- **Restricción vinculante** — `operational_modeling <X>%` como binding constraint + línea de honestidad `comportamiento documentado <= operational_modeling <= branch_coverage_promedio` (I-09).
- **Top críticos del operational_map** + snapshot ASCII (M5). Topología completa → `view=map` / `view=graph`.

**(b) Bloque de ALERTAS** — renderizar SOLO las que disparan (si ninguna → `✓ sin alertas`). Cada alerta agrega su acción a ROUTE (Fase 4); el cómputo de estas condiciones alimenta ROUTE aunque el render sea una línea:
- `⚠ SENTINEL stale` — `pipeline.sentinel.last_run` null o >48h (S-02).
- `⚠ AUDIT no ejecutado` (null) · `⚠ AUDIT stale (<N>d)` (>14d; threshold en `sentinel_config.audit_stale_threshold_days`) (S-05).
- `⚠ drift pendiente` — `_state.yaml#sentinel_pending`: `fix aplicado (<triggered_by>) · SENTINEL pendiente de <N> archivos` (I-08).
- `⚠ Work order Capa K (<N>)` — `_state.yaml#capa_k_work_order` con items no ejecutados → listar los comandos exactos (PREPARE post-CICLO). Bloque prominente.
- `⚠ <N> BRs Tier 1 sin revisar` — `knowledge_layer.validate.tier1_pending > 0`.
- `⚠ debt <clasificación>` — `knowledge_debt_score` ∈ {`degrading`, `critical_debt`} (cuenta SOLO reconciliations `status: open`; cerradas últimos 7d → señal positiva, CORE §10.7).
- `⚠ code_quality <clasificación>` ∈ {`poor`, `critical`} · `⚠ code_quality stale` (`last_run_hash != HEAD`) · `⚠ sin code review` (`last_reviewed_at` null).
- `⚠ external_artifacts stale` — listar los `status: stale`.
- `⚠ <N> unidades de datos escritas · <M> modeladas` — solo si `operational_map.yaml#data_units[]`
  existe (v3). N = unidades con `written_by` no vacío; M = las que alguna entrada de `flows.yaml` cita
  en `map_linkage.data_unit_ids`. Dispara si N > M. Acción en ROUTE: `/nexus-extract DATA:<la no
  modelada con mayor fan-in>` (más `read_by` y `fk_to` entrantes). Es la alerta que faltaba el día que
  un compañero preguntó qué términos de negocio ofrecía NEXUS sobre su almacén y el dashboard mostraba
  19 flujos de plataforma sin decir que 178 tablas con carga conocida no tenían ninguno (2026-09-02).

**(c) Contadores de una línea** (detalle vía view/drill, NO inline):
- `coverage: documentado <X>% · operational_modeling <X>% · branch <X>%` → 5 dimensiones como cadena de dependencia (CORE §15) en `view=coverage`.
- `knowledge_layer: validate <estado> · fix <estado>` (+ nota `Tier 2 diferido: <N> BRs sin señales detectables` si `tier2_pending>0`; si registry completo y validate nunca corrió → sugerir `/nexus-validate`).
- `debt <score>/<clasif>` → `view=debt` · `code_quality <score>/<clasif>` → `view=quality`.
- `BRs: <N> · del modelo de datos <M>` (M = BRs cuyo flujo de origen tiene `flow_target_kind: data_unit`; omitir la línea si el registry está vacío, y el segundo número si el mapa no tiene `data_units`).
- `captures: <N> activos` (si alguno `active` y `captured_at`>30d → acción `/nexus-capture --promote <name>` en ROUTE) · `architect_verified: <N> BRs` (omitir si 0 — su ausencia no es problema, CORE §4.2) · `test_coverage: covered N · partial N · untested N` (si untested>30% → nota informacional) · `scope parcial: <N> módulos excluidos` (solo si `declared_by: architect_confirmed`; omitir si completo — el denominador no se infla con excluidos, CORE §10.8).
- `índice de máquina: <N> proyectos · actualizado hace <X>` — de
  `python ~/.claude/nexus/tools/indice_consulta.py --proyectos`. **Omitir la línea entera si el
  índice no existe**: su ausencia no es un finding (la app lo construye, y no todas las máquinas la
  tienen). Si existe y este proyecto está en él con `commits_adelante > 0`, agregar
  `· este proyecto va <N> commits adelante de lo indexado`.
- recent activity (`invocations.log`) · **diff since last attach** (M2) · **notifications** (M4) → 1-2 líneas de resumen.

**(d) Punteros:** `Detalle → view=coverage · view=map · view=debt · view=quality · view=decisions · view=graph · --drill-into=<unit> · --impact=<node>`.

**2.3 — Drill views:** `--drill-into=<unit>` muestra el detalle
de un command/flow/path.

**2.3b — Decisions view (`view=decisions`).** Cargar `_decision_log.yaml`. Renderizar como
tabla filtrable: columnas `id — type — at — resumen (primeros 80 chars de note)`. Si
`_decision_log.yaml` ausente pero `_state.yaml#decisions[]` presente — renderizar desde
`_state.yaml` y emitir advertencia: `→ decision_log.yaml ausente — mostrando desde _state.yaml
(legacy). Correr nexus-prepare para migrar.` Soporta `--filter=<type>` (ej.
`--filter=extract_run`) y `--since=<ISO-date>`. Máximo 50 entries en pantalla; el resto con
paginación propuesta (`--offset=N`). **2.4 — Bookmarks (M1):** `--bookmark=<name>` aplica una saved
view de `_state.yaml#entrypoint.saved_views`.

**2.5 — Graph view (`view=graph`).** Si `view=graph` solicitado: cargar
`operational_map.yaml`. Aplicar filtro de criticality (default `threshold=HIGH` —
{critical, high}; si resultado < 3 nodos — ampliar automáticamente al siguiente nivel).
Excluir `disconnected` (a menos que `all_flows=true`). Generar bloque `flowchart TD`:
- Nodos: `ID["nombre — tipo"]` por cada componente en el subset filtrado.
- Aristas: paths y dependencies del mapa como aristas dirigidas (`A --> B`).
- Estilo: `classDef critical fill:#ff6b6b,color:#000` — `classDef high fill:#ffa94d,color:#000`
  aplicados según `criticality_ranking` del nodo.
Emitir inline en el output como bloque Mermaid — **sin escribir a archivo**
(ADR-016 D3: file write es Tanda 3+ con contrato-change explícito). Si
`operational_map.yaml` ausente — informar al architect y proponer `/nexus-map`.

**2.5b — Grafo navegable (HTML, file-level).** Más allá del Mermaid inline, NEXUS puede
generar una vista HTML **navegable** del proyecto — nodos con `file:line`, backlinks
bidireccionales (modelo Obsidian) y edges `governs` (BR↔código) — vía
`~/.claude/nexus/tools/gen_project_graph.py` (`project_graph.contract.md`). Es la escritura a
archivo que ADR-016 D3 reservó para "Tanda 3+ con contrato-change explícito": **ahora habilitada
por ese contrato**. ENTRYPOINT permanece read-only — corre `gen_project_graph.py --project
<repo_root> --check` y, si el grafo está `stale`/`missing`, agrega a ROUTE el comando de regen
`--write` (el file-write lo hace el TOOL bajo la acción del architect, no la skill). Default scope
`command:<id>` para comprensión de un flujo; `all` avisa anti-hairball. Apunta al
`.nexus/project_graph.html` resultante. Comparte el límite de <=50 nodos del objective_check
(filtro de criticidad / scope), igual que el Mermaid inline.

**2.6 — Impact view (`--impact=<node_id>`).** **Fuente canónica de blast radius desde el
2026-08-26**: `nexus-impact` quedó retirada (0 usos en 401 invocaciones frente a 62 de esta
skill — solape S3 resuelto a favor del lado que corrió), así que esta vista deja de ser una
segunda opinión y pasa a ser la respuesta. Aplica el motor de CORE §10.1 (tiering por rango
de línea, propagación lógica declarada). Declarar siempre su granularidad file-level cuando
el resultado se vaya a usar para decidir un cambio, no solo para mirar. Si `impact` provisto:

1. **Normalizar** `node_id`: quitar prefijos de tipo (`HND:`, `PLG:`, `EP:`) para
   comparar contra ambos formatos presentes en el mapa.
2. **Flows afectados**: recorrer `paths.*.sequence`; si el nodo aparece en el paso N,
   registrar ese path como afectado. Para paths con solo `count` (sin secuencia explícita,
   ej. `catalog_command_paths`) → reportar como grupo: "N catalog paths afectados".
3. **Dependientes directos**: pasos N+1, N+2… del mismo path hasta el terminal_outcome.
   Limitado a 1 nivel de profundidad para el Mermaid subgraph (máx 10 nodos; si más —
   nota "y N más"). La lista de texto muestra todos.
4. **Riesgo**: desde `criticality_ranking` del nodo — `critical` — HIGH → `high` — HIGH
   → `medium` — MEDIUM → `low` — LOW. Si el nodo no está en el ranking: MEDIUM.
5. **Archivos clave**: buscar el nodo en `flows.yaml` (stages con `file:line` evidence).
   Si `flows.yaml` ausente — nota "archivos_clave no disponibles — correr `/nexus-extract`".
6. **Emitir**:
   - Texto: `flows_afectados: [lista]`, `dependientes_directos: [lista completa]`,
     `archivos_clave: [lista file:line o nota]`, `riesgo: HIGH/MEDIUM/LOW`.
   - Mermaid subgraph: `flowchart TD` del nodo + dependientes directos (máx 10).
   No invoca SENTINEL. Puede combinarse con `view=graph`.

### Fase 3 — VERIFY

**3.1 — Profile hash.** Recomputar (serialización canónica). Mismatch sin drift
correspondiente — halt `baseline_integrity_failed`. **3.2 — Drift critical.** Invocar
`nexus-sentinel --mode=detect_only`. Drift `critical` — halt `drift_critical_blocks_menu`
(sin menú hasta que el architect resuelva). **3.3 — Pipeline integrity.** Cada skill
`done` tiene su artifact; cada `review_pending` tiene su promotion_request.

**3.4 — Knowledge_layer consistency (H-01).** Si `knowledge_layer.validate` tiene
progreso (`brs_total > 0` o artefactos listados) pero `pipeline.registry.status != done`
-> estado inconsistente: VALIDATE no pudo correr legítimamente sin un registry `done`.
Mostrarlo como gate en el dashboard — no halt: ENTRYPOINT es read-only y la resolución
es del architect: `→ knowledge_layer poblado sin registry done — revisar el origen`.


### Fase 4 — ROUTE (contextual)

Acciones derivadas del estado Y de la intención detectada. NO menú estático.

**Routing por intención — usar la tabla canónica de CORE §24.1 directamente** (CORE ya
está en contexto desde P.1; desde 1.21.0 esta skill NO duplica la tabla — la copia local
ya derivó una vez, G9.4: faltaba la fila de rpe). Si la conversación contiene señales de
intención del architect, mapear contra §24.1 e incluir la skill como primera acción.

**Cuando preguntan por el negocio y el registro no lo tiene.** Si la intención es "qué términos,
reglas o criterios del negocio conoce NEXUS" y el registry no tiene BRs de ese dominio (o no tiene
ninguna del modelo de datos en un proyecto con `data_units`), la respuesta NUNCA termina en "hoy no
están en el registro". Termina en el camino, que son dos y se nombran los dos:

```
  Lo que está en el código y no se ha modelado
    -> /nexus-extract DATA:<unidad con mayor fan-in>   (si hay unidades escritas sin flujo)
    -> /nexus-extract --next                           (si quedan paths sin flujo)
  Lo que NO vive en el código (criterio del negocio, convención, glosario: "cve_ es catálogo, id_ es fuente")
    -> /nexus-capture        una regla, decisión o patrón que el equipo sabe y el repo no dice
    -> /nexus-refine-hu      si llega como historia de usuario
```

Fue la primera pregunta real de un compañero sobre NEXUS (2026-09-02) y su comentario es el criterio:
"se enfoca a desarrollo, y no todos los proyectos tienen las reglas de negocio en el repositorio".
Ambos caminos existían; ninguno se ofrecía.

**Routing por estado del pipeline:**

| Estado | Acciones |
|---|---|
| `.nexus/` ausente | `/nexus-prepare` |
| pipeline incompleto | `/nexus-prepare` (continuar) |
| review_queue con items | `architect resolve <item>` |
| pending_completion con items | `architect address <id>` |
| reconciliation activa | `/nexus-prepare` (CICLO) |
| SENTINEL stale (>48h) o `sentinel_pending` activo | `/nexus-sentinel` |
| grafo del proyecto `stale`/`missing` (`gen_project_graph.py --check`) | `python ~/.claude/nexus/tools/gen_project_graph.py --project <repo_root> --write` |
| unidades de datos escritas sin modelar (alerta de 2.2b) | `/nexus-extract DATA:<mayor fan-in>` |
| READY + 0 review_queue | extract more · activate registry · audit · drill |

Cada acción incluye el comando exacto copiable (M3). Si hay >1 proyecto — mostrar
project switching (M6). Si el architect selecciona una acción — invocar la skill
(registrar en `entrypoint.last_run.architect_selected`); el control pasa a la skill.

### Fase 5 — Tracking + completion

Actualizar `entrypoint.last_run` (timestamp, view, action). Engram. **Read-only — sin
más escrituras.** Liberar lock.

## Lo que ENTRYPOINT NO hace

- No produce conocimiento. No modifica código. No ejecuta git.
- No invoca skills en silencio — solo cuando el architect selecciona una acción.
- No escribe knowledge artifacts (read_only).
- No bypass de gates — un review_queue critical se muestra como gate, no como sugerencia.
- No promueve, no re-corre skills (PREPARE), no invalida (SENTINEL).

## Tarjeta de Skill (CORE §22)

Al terminar — en cualquier outcome — ENTRYPOINT rinde:

```
+- NEXUS-ENTRYPOINT  ·  outcome: <status> -----------------------+
¦ 1. ¿QUÉ HICE?   ATTACH + REPLAY (dashboard) + VERIFY + ROUTE.  ¦
¦ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?  (objective_check)                  ¦
¦    ✓ read_only_invariant       solo tracking metadata escrito  ¦
¦    ✓ state_completeness_shown  pipeline completo (count dinamico)      ¦
¦    ✓ drill_views_valid                                         ¦
¦    ✓ graph_subset_legible      <=50 nodos si view=graph         ¦
¦ 3. ¿QUÉ NO SÉ?   drift no-critical — pending_completion        ¦
¦ 4. EVIDENCIA   dashboard renderizado · _state.yaml             ¦
¦ 5. ¿QUÉ SIGUE?   acción contextual elegida por el architect    ¦
+-----------------------------------------------------------------+
```

## Compliance (CORE §18)

- [x] Rinde la Tarjeta de Skill al architect en todo outcome (CORE §22).
- [x] `nexus_core_version: 1.29.0` + cumple RULES.md. Lock (CORE §13).
- [x] `runtime_mode: read_only` — solo tracking metadata + registry_of_projects.
- [x] `drift_critical_blocks_menu` + `baseline_integrity` gates.
- [x] Dashboard map-centric — el mapa es la cara, no un menú de skills.
- [x] Siempre reconstruye desde `_state.yaml` — el chat nunca es memoria.
- [x] Project Isolation; multi-proyecto vía `registry_of_projects.yaml`.
- [x] `knowledge_debt_score` trend + `test_coverage` summary en dashboard (M5, M4 — CORE §15.3, §15).
- [x] `view=debt` para historial completo de debt score (CORE §15.3).
