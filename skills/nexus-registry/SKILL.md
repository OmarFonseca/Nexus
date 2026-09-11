---
name: nexus-registry
description: NEXUS Capa 2 — congela las reglas del sistema como contrato vinculante. Responde "¿qué reglas son contrato?" promoviendo lo que EXTRACT documentó (descriptivo) a Business Rules, Acceptance Criteria, Invariants y Technical Contracts (prescriptivo). Estado DORMANT por default — solo corre con --activate explícito. Trigger con "/nexus-registry --activate", "congela las reglas". NO extrae comportamiento (EXTRACT), NO verifica runtime. Shadow Mode.
---

# NEXUS-REGISTRY v1.29.0 (Capa 2 — cognitiva)

> **Comply with NEXUS-CORE v1.29.0** en `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

REGISTRY responde **una sola pregunta**: *"¿qué reglas son contrato vinculante del
sistema?"*

EXTRACT documenta lo que el código **hace** (descriptivo); REGISTRY congela lo que el
sistema **debe hacer** (prescriptivo). No es mapeo 1:1.

**Estado DORMANT por default.** La directiva del proyecto difiere REGISTRY:
congelar antes de comprender es prematuro. Solo se activa con `--activate` explícito —
estructuralmente impedimos congelar antes de tener comprensión suficiente.

## nexus_contract

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-registry
layer: 2
runtime_mode: cognitive
role: executor
default_pipeline_status: dormant               # no corre sin activación explícita
requires: [nexus-extract, nexus-audit]
preconditions:
  - architect_activation_explicit: true
  - target_flows_extraction: complete
  - target_flows_audit: validated
produces:
  - .nexus_preview/registry/business_rules.yaml
  - .nexus_preview/registry/acceptance_criteria.yaml
  - .nexus_preview/registry/invariants.yaml
  - .nexus_preview/registry/technical_contracts.yaml
  - coverage_ledger (read — registry_frozen se computa, no se almacena)
inputs:
  activate: {required: true, default: false}   # sin esto -> halt registry_dormant
  target_flows: {required: false, default: all_complete}
  inheritance_integrity_mode: {required: false, default: strict}
  bypass_readiness: {required: false, default: false}
exit_gates:
  - extract_consumed: true
  - audit_consumed: true
  - promotion_classification_complete: true
  - rule_ownership_validated: true
  - inheritance_integrity_validated: true
  - ac_source_hierarchy_respected: true
  - ac_dependency_gate_respected: true
  - shared_rules_promoted_to_invariants: true
  - tcs_for_outcomes_generated: true
  - rule_versioning_consistent: true
  - secrets_scrubbed: true
  - atomic_write_succeeded: true
objective_check:
  # Acoplamiento declarado (§2.6): estos 12 checks son la mayor superficie de dependencia
  # con CORE del framework — cada uno cita una seccion (§8 evidencia, §15.4 deps, §21.2
  # enums, §10.9 intent). Es deliberado: REGISTRY convierte lo descriptivo en contrato, y
  # un contrato sin verificacion es prosa. El costo asumido es que un cambio de esquema en
  # CORE rompe aca primero — por eso framework_coupling B8 exige revisar esta skill al tocar
  # cualquier *.contract.md, y por eso NO se reducen "para simplificar": la deuda esta en el
  # acoplamiento con CORE, no en la cantidad de checks.
  - rule: br_evidence_chain_valid
    check: "every BR.evidence file:line resolvable"
    severity_if_fail: critical
  - rule: inheritance_integrity_clean
    check: "re-execute inheritance integrity gate -> 0 violations"
    severity_if_fail: critical
  - rule: ac_derived_from_existing_br
    check: "every AC.derived_from_br exists in business_rules.yaml"
    severity_if_fail: critical
  - rule: inv_promotion_consistency
    check: "every INV.promoted_from_shared_rules[] exists as BR"
    severity_if_fail: critical
  - rule: tc_outcome_linkage
    check: "every TC.derived_from_outcome exists in operational_map.outcomes[]"
    severity_if_fail: critical
  - rule: no_hypothesis_rules_frozen
    check: "no BR has confidence: HIPOTESIS (HIPOTESIS is not promotable to canon)"
    severity_if_fail: critical
  - rule: pending_brs_have_no_derived_acs
    check: "no AC.derived_from_br where that BR.verification_status == pending (AC Dependency Gate)"
    severity_if_fail: critical
  - rule: rule_enums_in_vocabulary
    check: "every BR.severity and BR.blast_radius estan en CORE §21.1 enums"
    severity_if_fail: important
  - rule: semver_consistency
    check: "rule_version increments coherent with semantic_version bumps"
    severity_if_fail: important
  - rule: br_dependency_graph_valid
    check: "every BR.depends_on[] references existing br_id in this registry; every BR.precondition_of[] is consistent (bidirectional check)"
    severity_if_fail: important
  - rule: evidence_schema_compliant
    check: "every BR.evidence is a YAML list (sequence), not a mapping (CORE §8 — M3)"
    severity_if_fail: critical
  - rule: history_updated_on_change
    check: "every BR whose description or evidence changed vs previous registry has a new history[] entry"
    severity_if_fail: important
failure_gates:
  - registry_dormant                           # invoke sin --activate (estado correcto, no falla)
  - registry_not_ready                         # readiness check falla
  - core_unreadable
  - extract_or_audit_not_done
  - prerequisites_stale
  - concurrent_invocation_detected
  - rule_origin_unrelated_detected
  - inheritance_integrity_violation
  - ac_dependency_gate_violation
  - shared_rule_conflict
  - tc_outcome_unmappable
  - description_significant_drift              # M3 — diff >30% tokens cross-corrida
  - atomic_write_failed
exhaustiveness_threshold: all_target_flows     # procesa todos los flows target en una corrida
retry_policy:
  enabled: true
  max_retries: 1
  retry_eligible: [atomic_write_failed]
  retry_blocked: [inheritance_integrity_violation, rule_origin_unrelated_detected, shared_rule_conflict]
scope_limits:
  no_code_modification: true
  no_silent_promotion: true                    # promotion requires architect approval
  no_dormant_bypass: true
  no_architect_verified_self_assignment: true  # CORE §4.2 — solo VALIDATE asigna via [v]
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
gate_class:
  registry_promotion_review: pregunta   # 9.6 — ademas registry esta dormido por defecto
  registry_dormant: detencion
  shared_rule_conflict: detencion
```

## Procedimiento

### Pre-fase — Sanity + Lock + Dormancy + Readiness + Handoff

**P.0 - Header de ejecucion (CORE 13-HE). Primera instruccion, antes de cualquier tool
call.** Obtener `repo_root` con `git rev-parse --show-toplevel` (si falla: `[sin git]`).
Renderizar inmediatamente:

```
====================================================
  NEXUS-REGISTRY  v1.29.0  |  Capa 2 - cognitiva
  proyecto : <basename(repo_root)>  |  run: iniciando
====================================================
```

**P.1 — CORE check. P.2 — Lock (CORE §13).**

**P.3 — Dormancy check.** `inputs.activate == false` -> halt `registry_dormant` (estado
correcto por diseño, no es failure). Mensaje explica precondiciones.

**P.4 — Readiness check (M1).** Si `activate == true`: verificar (a) >=5 flows
`complete`, (b) cada target flow tiene audit validado, (c) `operational_skeleton_coverage
>= 0.85`, (d) 0 flows en `re_review_required`, (e) 0 `pending_completion` críticos.
Falla -> halt `registry_not_ready` con lista. Architect puede `--bypass-readiness`
(override registrado en `decisions[]`). **Las BRs congeladas via `--bypass-readiness`
quedan `verification_status: pending` hasta cumplir el readiness completo (G5.4, alineado
a ADR-005): el bypass acelera el trabajo, pero NO produce contrato firme. Documentar el
readiness no cumplido en `pending_reasons`. (Regla forward; no re-clasifica BRs ya activas.)**

**P.5 — Handoff.** `pipeline.extract.status == done`. Target flows: `all_complete` o
lista. Cada uno con audit validado o -> halt `extract_or_audit_not_done`.

**P.6 — Cargar audit.yaml (si existe).** Leer `.nexus/audit.yaml`. Si no existe ?
continuar sin índice (no es prerequisito — es contexto enriquecedor).

Filtrar findings con `severity en {blocker, critical}` y construir **dos índices**:

- `audit_critical_by_flow: {flow_slug: [{finding_id, severity, title}]}` — extraer
  flow slugs de `affected_units[]` donde el valor tenga prefijo `FLOW:` (strip el
  prefijo para obtener el slug limpio). Prefijos desconocidos -> ignorar sin error.

- `audit_critical_by_file: {filepath: [{finding_id, severity, title}]}` — extraer
  `finding.evidence[].file` de cada finding crítico/blocker.

Lookup en Fase 2 (C1-bis — line-overlap fail-safe, CORE §10.1): una BR matchea por
`flow_slug in audit_critical_by_flow` O por archivo+línea. Para el match by_file, comparar
los rangos §8 de la BR contra los del finding en el MISMO archivo:
- **overlap de línea** (`br.evidence[].[line_start,line_end]` solapa el rango de
  `finding.evidence[]` del mismo file) → match fuerte → `audit_finding_refs` (bloquea, `pending`).
- **mismo archivo, sin overlap** → NO bloquea → `audit_advisory_refs` (no-bloqueante,
  visible en la Promotion Review §9.6). Fail-safe vía visibilidad, no vía bloqueo inútil:
  un archivo que concentra el código deja de marcar 29/31 pending sin perder señal.
- **sin rangos de línea** en alguna evidencia → fallback file-level a `audit_finding_refs`
  (comportamiento previo; degradación grácil — nunca se pierde un match).
Recolectar los `finding_id` únicos fuertes -> `audit_finding_refs`; los del mismo-archivo-
sin-overlap -> `audit_advisory_refs`.

### Fase 1 — Cargar candidatos

Reglas `business_logic[]` de los target flows + `inherited_brs[]` +
`cross_flow_presence`. Outcomes del map -> candidatos a TCs. Flows con
`map_linkage.dispatch_confidence: HIPOTESIS` -> BRs candidatas a
`pending_reason: dispatch_unconfirmed` (modelo unificado, Fase 2).

### Fase 2 — Promotion classification

**Gate del ancla (v1.27.0) — obligatorio ANTES de aplicar esta tabla.** Por cada regla a
promover, verificar mecánicamente que su evidencia sigue viva: (a) el `file:line` **resuelve**
en el árbol actual, y (b) el `excerpt` citado **sigue coincidiendo** con lo que hay en esa
posición. No es re-hacer el juicio de EXTRACT —eso sería duplicar trabajo caro y REGISTRY no
tiene mejor información para juzgar— es comprobar que el punto de apoyo del juicio no se
movió.

- Ancla íntegra → seguir con la tabla de abajo, con la confianza heredada tal cual.
- Ancla podrida (no resuelve, o el excerpt ya no coincide) → **NO congelar con confianza
  heredada**: promover a `verification_status: pending` con
  `pending_reasons: [evidence_anchor_rotted]` y registrar qué se esperaba vs qué hay.

*Por qué existe este gate:* REGISTRY convierte lo descriptivo en contrato confiando en la
etiqueta `[E]/[I]` que puso EXTRACT, y esa confianza estaba mitigada **solo** por
`architect_verified` — que hasta v1.27.0 era opcional para todo. Las dos puntas del mismo
hueco. Congelar una BR cuya evidencia ya no existe es peor que no congelarla: le da estatus
de contrato a una afirmación que nadie puede verificar contra el código.

| Origen | Acción |
|---|---|
| `EXPLICITA` / `INFERIDA` | promover -> BR con `verification_status: active` |
| `CONDICIONAL` | promover -> BR con `verification_status: pending, pending_reasons: [condicional_flag]` |
| `HIPOTESIS` | NO se congela |
| `_superseded_by != null` | NO — rama muerta |
| `rule_origin: unrelated` | halt `rule_origin_unrelated_detected` |
| `rule_origin: inherited` | NO duplicar — variation referencia vía `inherited_brs` |

**Modelo unificado de `verification_status: pending`.** Una BR queda `pending` por
cualquiera de estas 4 fuentes (acumulativas — `pending_reasons` es una lista):

- `condicional_flag` — la regla era `CONDICIONAL` en EXTRACT (tabla de clasificación).
- `audit_finding` — lookup dual (by_flow + by_file, P.6) matchea =1 finding blocker/critical.
  Aplica incluso a BRs `EXPLICITA` — el audit detectó un riesgo que el architect debe
  revisar antes de que los ACs derivados puedan generarse. Requiere índice audit.yaml.
  **C1-bis:** el match by_file requiere overlap de línea; el mismo-archivo-sin-overlap va a
  `audit_advisory_refs` (no bloquea, se revisa en §9.6), no a `pending`.
- `dispatch_unconfirmed` — el flow tiene `map_linkage.dispatch_confidence: HIPOTESIS`.
  La regla depende de un dispatch no confirmado en runtime.
- `coverage_insufficient` — la evidencia de la BR cubre < 60% de los paths del flow
  (umbral configurable en `_state.yaml#registry_config.coverage_threshold`).

Si `pending_reasons` es no vacía -> `verification_status: pending`. El architect revisa
y promueve a `active` (o descarta) en la Registry Promotion Review (§9.6).

### Fase 2.5 — Intent Reconciliation Pass (eje B — CORE §10.9)

**Condicional.** Corre SOLO si `_state.yaml#project_mode == maintenance` **y** el `registry/` tiene
intent-BRs (`origin: bootstrap_intent`, típicamente `CONDICIONAL`/`pending`, evidencia `source:
validated_rule` sin `file:line`). Es el **ejecutor** de la entrada `RECONCILE-bootstrap-intent-001`
que agendó INVENTORY al transicionar bootstrap->maintenance (P.4 de inventory). Si no hay intent-BRs
o el modo es otro -> skip (no aplica).

REGISTRY es el dueño (CORE §10.9): es la única skill que escribe `registry/` (conserva el ID) y posee
la promoción `CONDICIONAL->EXPLICITA`. **No es SENTINEL** (su impact_set keyea por `evidence.file`,
ausente en una intent-BR). EXTRACT **alimenta** esta pass: sus candidatas (Fase 1) traen evidencia de
código y, si las anotó, `business_logic[].reconciles{br,verdict}` (hint, no contrato).

**Por cada intent-BR `origin: bootstrap_intent` con `verification_status: pending`:**
1. **Match por cobertura semántica** contra las candidatas cargadas (Fase 1): guiarse por el `covers:`
   del flow (flow->BR), la anotación `reconciles.br` de EXTRACT, y la comparación del enunciado de la
   intent-BR vs el comportamiento extraído. Es **Inferencia** (HVP §2.3) -> gate completo,
   `confidence_level`, Phase C (§2.5) si severity >= HIGH.
2. **Verdicto** (`intent_reconciliation_verdict`, CORE §21.2):

| verdicto | condición | efecto sobre el intent-BR |
|---|---|---|
| `confirmed` | la candidata confirma el enunciado | **conserva su `BR-NNN`**; añade `evidence` `file:line` de la candidata; `confidence: CONDICIONAL->EXPLICITA`; `verification_status: pending->active` (sujeto a los demás `pending_reasons`); `reconciled_from: bootstrap_intent`; entry en `history[]` (motivo: drift reconciliation / intent confirmation) |
| `confirmed_partial` | confirma parte; resto sin código | conserva `BR-NNN`, `EXPLICITA` en lo cubierto; `pending_reasons += intent_unimplemented` por el resto |
| `drift` | la candidata **contradice** el enunciado | **NO promueve**: queda `pending`, `pending_reasons += intent_code_drift`; la regla **real del código entra como BR candidata SEPARADA** (ID nuevo) con `conflicts_with: BR-NNN`; se reporta en §9.6 para decisión del architect (corregir código o reescribir la intent-BR) |
| `not_implemented` | sin código que la realice | conserva `BR-NNN`, sigue `CONDICIONAL/pending`, `pending_reasons += intent_unimplemented` (deuda visible). NO se borra (Regla 7) |
| `no_intent` | candidata sin intent-BR correspondiente | flujo normal de Fase 2/3: BR nueva |

**Anti-duplicación (cierra ADR-021 R5 — garantía de contrato):** una candidata `confirmed`/`confirmed_partial`
**actualiza el intent-BR in-place conservando su ID** — NUNCA crea un BR paralelo para la misma regla.
Solo `drift` (regla realmente distinta) y `no_intent` crean IDs nuevos. **Honestidad (§2.6 fail-safe):**
`confirmed`/`confirmed_partial` **exigen evidencia `file:line`**; un match ambiguo sesga a
`not_implemented`/escala, **nunca** a `confirmed`. Al cerrar todos los targets de la entrada ->
marcar `RECONCILE-bootstrap-intent-001` resuelta (CORE §10.7, step `reconcile_intent_brs`).

### Fase 3 — BRs (Business Rules)

`br_id` estable (`BR-NNN`). Versionado: `rule_version` (int) + `semantic_version`
(MAJOR invalida ACs · MINOR agrega · PATCH clarifica). Metadata: `ownership`,
`severity` (CORE §21.1), `blast_radius`, evidencia. Reglas con `cross_flow_presence`
>=2 -> candidatas a INV.

Campos de estado por BR: `confidence` (EXPLICITA|INFERIDA|CONDICIONAL — heredado de
EXTRACT, no modificar) · `verification_status` (active|pending) · `pending_reasons`
(lista — vacía si active; valores: condicional_flag · audit_finding · dispatch_unconfirmed
· coverage_insufficient · intent_code_drift · intent_unimplemented [§2.5 intent-BR, CORE §10.9])
· `audit_finding_refs` (AF-NNN lista — presentes si
audit_finding -> `pending_reasons`) · `audit_advisory_refs` (AF-NNN lista, C1-bis —
findings en el mismo archivo SIN overlap de línea; NO bloquea promoción, se revisa en §9.6).

**Campos de dependencia lógica (M1 — CORE §15.4).** Opcionalmente por BR:
```yaml
depends_on: [BR-017, BR-042]    # BRs cuya semántica este BR asume como válida
precondition_of: [BR-098]       # BRs cuya validez depende de este BR
```
REGISTRY sugiere estos campos para BRs con `blast_radius: system_wide` o BRs que
referencian los mismos archivos que otras BRs de alto blast_radius — el architect
los confirma o ajusta en la Registry Promotion Review. La sugerencia se genera
comparando los rangos §8 (`evidence[].[line_start,line_end]`) y buscando overlap de línea
con otras BRs en el mismo archivo (C1-bis — no por mera coincidencia de archivo; sin rangos
de línea -> fallback a `evidence[].file`).
Consistency check: si B declara `depends_on: [A]`, verificar que `A.precondition_of` -> `[B]`
(o al menos no contradiga). Inconsistencia -> warning, no halt.

**Historia de versiones (M2 — CORE §15.4).** En cada re-REGISTRY, si un BR existente
cambió (descripción, confidence, evidence, blast_radius): generar entry en `history[]`:
```yaml
history:
  - version: "<prev_semantic_version>"
    rule_version: <prev_rule_version>
    changed_at: "<ISO-8601>"
    repo_hash: "<HEAD al momento del cambio>"
    changed_by: "nexus-registry (<motivo: R2 update | drift reconciliation | architect edit>)"
    prev_description: "<primeros 200 chars de la descripción anterior>"
    prev_confidence: <EXPLICITA|INFERIDA|CONDICIONAL>
```
REGISTRY no modifica `history[]` de BRs que no cambiaron. `history[]` es append-only:
nunca se edita, solo se agrega. Si el BR es nuevo: `history: []` (lista vacía).

BRs con `audit_finding_refs` deben incluir en el reporte de Registry Promotion Review
(§9.6) una sección "BRs con riesgo audit pendiente" — listadas por finding_id, título y
severity — para que el architect las revise con contexto antes de aprobar la promoción.

### Fase 4 — ACs (Acceptance Criteria)

**AC Source Hierarchy:** `validations` > `branches` > `explicit_return_contracts` >
NUNCA `br_description`. **AC Dependency Gate:** BR con `verification_status: pending` ?
NO generar ACs derivados. Cada AC linkea tests validados (de EXTRACT M5).

### Fase 5 — INVs (Invariants)

Detectar candidates: BRs `candidate_for_invariant_promotion`. Formulación inconsistente
across flows -> halt `shared_rule_conflict`. Architect aprueba la promoción (blast_radius
system_wide). INV con `promoted_from_shared_rules: [BR-…]`; las BRs originales quedan
`active` con `enforced_by_invariant`.

### Fase 6 — TCs (Technical Contracts)

External contracts del flow -> TC. Outcomes del map -> TC `kind: outcome_schema` con
`derived_from_outcome`. Schemas Pydantic cross-flow -> TC `kind: internal_schema`.
Outcome no mapeable -> halt `tc_outcome_unmappable`.

### Fase 7 — Inheritance Integrity Gate

`missing_parent` · `duplicated_parent` · `orphan_variation_rule` ·
`parent_version_mismatch` -> halt `inheritance_integrity_violation`. Con suggestions
(M5): `did_you_mean` / `create_chassis` / `reject_variation`. Modo `permissive` ?
architect puede aceptar con justificación.

### Fase 8 — Versioning consistency + conflict detection (M3)

Re-procesar BRs existentes: cambio de evidencia -> PATCH; cambio que invalida ACs ?
MAJOR (requiere architect approval). Diff `description`/`evidence` > umbral (default 30% tokens,
configurable en `_state.yaml#registry_config.drift_threshold`) -> halt
`description_significant_drift` con comparación side-by-side. El 30% no es precisión: es el
punto a partir del cual un cambio de redacción probablemente cambió el *significado* de la BR.

**Regla huérfana.** Antes de escribir, verificar que cada BR tiene >=1 `evidence[].file`
que existe en `inventory.yaml`. BR sin evidencia viva -> `lifecycle_status:
orphan_candidate` + warning al architect en la Registry Promotion Review (§9.6). No
bloquea la corrida.

### Fase 9 — Lifecycle + Write + Report

**9.0 — Auto-deprecation (M2).** BRs `superseded` >=10 sentinel runs sin reactivación ?
`archive_candidate: true`. **9.1 — Secret scrubbing.** **9.2 — Atomic write** a
`.nexus_preview/registry/*.yaml`. **9.3 — Diff report** (vs corrida previa). **9.4 —
Health metrics (M4):** BRs activas/deprecated/pending (desglose de `pending_reasons`:
condicional_flag · audit_finding · dispatch_unconfirmed · coverage_insufficient), ACs sin
test, INVs sin coverage, TCs sin consumers, deuda. Si `dispatch_unconfirmed > 0` -> nota
HVP: "N BRs dependen de dispatch no confirmado — correlacionar con MAP pending_completion".

**9.4b — Declaración de esterilidad (D2 — §2.6 deuda visible).** Computar
`extract_coverage = flows_con_extract_done / flows_en_operational_map` (de `coverage_ledger`
+ map). Si < 1.0 (extract parcial), declarar EXPLÍCITAMENTE — en el report y en
`_state.yaml#pipeline.registry.sterility` — que la escasez de output es por COBERTURA, no por
ausencia de reglas: *"N BRs · M ACs · K INVs reflejan solo X/Y flujos extraídos; los Y-X
flujos sin extraer NO contribuyeron — su aporte es DESCONOCIDO, no cero."* Un registry con 0
ACs sobre extract 1/7 se reporta como **estéril por cobertura parcial**, nunca como "sistema
sin reglas" (formulación prohibida §2.5). Si `extract_coverage == 1.0`: sin nota de esterilidad.
**9.5 — _state.yaml** -> `pipeline.registry.status =
review_pending`; backup antes. Log + engram. Liberar lock.

**9.6 — STOP — Registry Promotion Review.** Architect: `approve` · `reject_with_feedback`
· `request_changes` · `approve_partial` (subconjunto cerrado: toda AC de una BR aprobada
solo puede referenciar BRs también aprobadas en este parcial — no se acepta una AC que
dependa de una BR `pending` del mismo batch).

## Lo que REGISTRY NO hace

- No extrae behavior (EXTRACT). No mapea topología (MAP). No verifica runtime.
- No modifica código. No promueve automáticamente. No corre sin `--activate`.
- No congela `HIPOTESIS`. No duplica reglas `inherited`.

## Tarjeta de Skill (CORE §22)

Al terminar — en cualquier outcome — REGISTRY rinde:

```
+- NEXUS-REGISTRY  ·  outcome: <status> -------------------------+
¦ 1. ¿QUÉ HICE?   Congelé reglas: BRs, ACs, INVs, TCs.           ¦
¦ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?  (objective_check)                  ¦
¦    OK br_evidence_chain_valid          evidence resoluble       ¦
¦    OK inheritance_integrity_clean      0 violaciones            ¦
¦    OK ac_derived_from_existing_br                               ¦
¦    OK inv_promotion_consistency                                 ¦
¦    OK tc_outcome_linkage               outcomes del map         ¦
¦    OK semver_consistency                                        ¦
¦ 3. ¿QUÉ NO SÉ?   BRs verification_status:pending · deuda       ¦
¦    OK esterilidad: <X/Y flujos extraídos> (§2.6 deuda visible)  ¦
¦ 4. EVIDENCIA   registry/{business_rules,acceptance,inv,tc}.yaml¦
¦ 5. ¿QUÉ SIGUE?   Registry Promotion Review                     ¦
+-----------------------------------------------------------------+
```

## Bloque "Siguiente acción" (post-Tarjeta)

Inmediatamente después de la Tarjeta, si `outcome: done` (registry promovido a canon),
renderizar calculando el estado real desde `_state.yaml`:

```
--- Siguiente acción ----------------------------------------------
registry_frozen: <valor>  ·  BRs activas: <N>  ·  INVs: <N>

[CASO A — registry_frozen < 1.00]
  ~<X>% del sistema pendiente de modelar.
  -> /nexus-extract  (extraer flows restantes de la cola)
  Cuando termines todos los flows:
  -> /nexus-registry --activate  (incorporar nuevas BRs al canon)

[CASO B — registry_frozen == 1.00]
  Sistema completamente documentado y congelado.
  -> /nexus-sentinel  (monitoreo de drift, opcional)
  -> No hay más acción requerida en el pipeline de comprensión.
-------------------------------------------------------------------
```

Si `outcome: review_pending` (INV candidate pendiente de aprobación), NO renderizar
este bloque — el Architect Review Session ya indica las opciones.

**Y la anexa** (CORE §22.2 regla 5): rendirla en la terminal no basta — lo que la skill
observó se pierde con el scroll. Al cerrar, en cualquier outcome:

```
python nexus/tools/bitacora.py append --skill nexus-registry --outcome <outcome> --run-id <run_id> --archivo -
```

## Compliance (CORE §18)

- [x] Anexa esa Tarjeta a `.nexus/bitacora.md` (CORE §22.2 regla 5).
- [x] Rinde la Tarjeta de Skill al architect en todo outcome (CORE §22).
- [x] `nexus_core_version: 1.29.0` + cumple RULES.md. Lock (CORE §13).
- [x] `default_pipeline_status: dormant` — opt-in con `--activate`.
- [x] `requires: [nexus-extract, nexus-audit]` — congelación post-revisión.
- [x] `severity`, `blast_radius`, `lifecycle_status` exactamente como CORE §21.1.
- [x] `registry_frozen` se computa, NO se almacena en el ledger — REGISTRY no escribe units.
- [x] Secret scrubbing (NEXUS-INV-005). Shadow Mode; atomic write; `_state.yaml.backup`.
