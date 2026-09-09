---
name: nexus-sentinel
description: NEXUS Capa 3 — el motor del ciclo vivo. Responde "¿qué cambió desde el último snapshot y qué conocimiento quedó inválido?" comparando content_hash, clasificando el cambio (tipo, intención, severidad) e INVALIDANDO el ledger. Es la única skill autorizada para bajar units a stale. Opera detect_only (solo reporta) o detect_and_invalidate (re-sincroniza). Trigger con "/nexus-sentinel", "detecta drift", "qué cambió". NO produce conocimiento, NO re-extrae.
---

# NEXUS-SENTINEL v1.29.0 (Capa 3 — governance, transversal)

> **Comply with NEXUS-CORE v1.29.0** en `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

SENTINEL responde **una sola pregunta**: *"¿qué cambió desde el último snapshot, y qué
conocimiento quedó inválido?"*

Es el órgano del ciclo vivo: sin SENTINEL, el `.nexus/` se fosiliza. Es la **única skill
con autoridad INVALIDATE** sobre el ledger — esa exclusividad hace el ledger auditable.

## nexus_contract

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-sentinel
layer: 3
runtime_mode: governance
role: executor
requires: [nexus-inventory]
produces:
  - .nexus/drift.yaml
  - coverage_ledger (INVALIDATE)                # ÚNICA skill autorizada
  - _state.yaml#reconciliation[]
inputs:
  mode: {required: false, default: auto}        # auto | detect_only | detect_and_invalidate
  scope: {required: false, default: full_tree}  # full_tree | path:<sub> | since_hash:<hash>
  declare_drift: {required: false}              # M5 — drift manual del architect
exit_gates:
  - inventory_consumed: true
  - content_hashes_compared: true
  - changes_classified: true                    # las 3 clasificaciones
  - impact_derived: true
  - invalidation_executed_or_skipped: true       # según mode
  - downstream_triggers_set: true
  - drift_yaml_updated: true
  - reconciliation_entry_opened: true            # solo si detect_and_invalidate
  - sentinel_last_run_recorded: true              # S-02 — escribe pipeline.sentinel.last_run en _state.yaml
  - logical_dependency_propagation_executed: true # M1 — §15.4 impact_set_logical computado
  - knowledge_debt_score_stored: true             # M5 — §15.3 score en drift_history/
  - atomic_write_succeeded: true
objective_check:
  - rule: impact_set_derivation_consistent
    check: "impact_set recompute from evidence graph == stored impact"
    severity_if_fail: critical
  - rule: invalidation_coverage_complete
    check: "if detect_and_invalidate -> every impact_set unit es stale (changed) o archived (removed)"
    severity_if_fail: critical
  - rule: reconciliation_entry_created
    check: "if detect_and_invalidate -> reconciliation entry with valid pending_steps exists"
    severity_if_fail: critical
  - rule: classification_confidence_sufficient
    check: "every drift_event.classification.confidence >= INFERIDA"
    severity_if_fail: critical
  - rule: changes_classified
    check: "every changed/added/removed file has change_type + change_intent + drift_severity"
    severity_if_fail: critical
  - rule: logical_dependency_graph_traversed
    check: "if registry.business_rules.any(has depends_on) -> impact_set_logical computed and merged"
    severity_if_fail: important
failure_gates:
  - core_unreadable
  - inventory_missing
  - inventory_stale_beyond_repair               # >100 commits — re-INVENTORY full
  - concurrent_invocation_detected
  - classification_indeterminate
  - impact_explosion                            # >50% directly_impacted units (C1: possibly_impacted no cuenta)
  - atomic_write_failed
exhaustiveness_threshold: 1.00                  # compara content_hash de TODOS los archivos
retry_policy:
  enabled: true
  max_retries: 1
  retry_eligible: [atomic_write_failed]
  retry_blocked: [impact_explosion, classification_indeterminate]
scope_limits:
  no_code_modification: true
  no_knowledge_production: true
  unique_ledger_invalidate_authority: true      # SOLO sentinel hace INVALIDATE
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

## Procedimiento

### Pre-fase — Sanity + Lock + Mode + Handoff

**P.0 - Header de ejecucion (CORE 13-HE). Primera instruccion, antes de cualquier tool
call.** Obtener `repo_root` con `git rev-parse --show-toplevel` (si falla: `[sin git]`).
Renderizar inmediatamente:

```
====================================================
  NEXUS-SENTINEL  v1.29.0  |  Capa 3 - governance
  proyecto : <basename(repo_root)>  |  run: iniciando
====================================================
```

**P.1 — CORE check. P.2 — Lock (CORE §13).**

**P.3 — Handoff de INVENTORY.** Cargar `inventory.yaml`. Distancia entre
`last_run_hash` y git HEAD > 100 commits -> halt `inventory_stale_beyond_repair`.

**P.4 — Mode.** `auto`: invocada por ENTRYPOINT -> `detect_only`; por PREPARE o directa
-> `detect_and_invalidate`.

**P.5 — Scope.** `full_tree` | `path:<sub>` | `since_hash:<hash>`. Cargar
`_state.yaml#sentinel_config` (drift_policies, thresholds, external_drift_sources).
Los thresholds (default: 100 commits → re-INVENTORY full · 50% units → `impact_explosion` ·
80% criticality → bump severity · 48h batch window) son redes de seguridad tunables, no
precisión: marcan dónde un cambio deja de ser incremental y pasa a "probablemente masivo".

**P.6 — `sentinel_pending` (integración con CORRECT).** Leer `_state.yaml#sentinel_pending`.
Si existe: los archivos en `sentinel_pending.files_modified` se incluyen en el scope de
detección aunque no aparezcan en el diff de git (el fix fue aplicado al working tree pero
no commiteado — SENTINEL detecta el diff del FS). Al terminar la corrida, limpiar
`sentinel_pending` de `_state.yaml`.

### Fase 1 — Detección de cambios

**1.0 — Scope exclusions (CORE §10.8).** Leer `project_profile.yaml#scope_exclusions[]`.
Filtrar entradas `declared_by: architect_confirmed` con `applies_to: sentinel | all`.
Construir `excluded_set` de módulos y globs. Los archivos que pertenezcan a este set
se detectan normalmente en el diff, pero en Fase 2 se clasifican como `out_of_scope`.

**1.1** — Re-enumerar árbol (mismas exclusiones). **1.2** — Re-computar content_hashes.
**1.3** — Diff vs baseline: `changed` / `added` / `removed`. El baseline es el ancla del
inventario (`repo_hash_at_update` + `ancla_tipo`); `nexus/tools/ancla.py <repo> --cambios` da la
lista por `content_hash` con o sin git. **Sin git (`_state.yaml#repo.vcs: ninguno`):** 1.3a y 1.3b
no aplican — no hay hunks ni commit log: el cambio se clasifica a nivel archivo (overlap vacuamente
verdadero → `directly_impacted`, fail-safe), `raw_commit_log: []`, y la Tarjeta lo declara: «sin
git: cambios a nivel archivo». **1.3a — Hunks (C1, CORE §10.1), solo con git:**
por cada `changed` file, extraer del `git diff` los rangos de línea del lado VIEJO de cada hunk
(`@@ -a,b +c,d @@` → líneas `[a, a+b-1]`) → `changed_lines[file]`. Archivos `added`/`removed`/
binarios: sin hunks (el overlap será vacuamente verdadero → caen a `directly_impacted`, fail-safe).
**1.3b — Commit log.**
`git log --format="%H %s" <baseline_hash>..<HEAD>` -> `raw_commit_log: [{hash, subject}]`.
Sin commits intermedios (diff de working tree) -> lista vacía. Se persiste en el
drift_event como `commit_messages` — campo informacional; no modifica clasificación ni
severidad (G4-A). **1.4 — commands potentially new:** aplicar detection rules a `added` files (excluyendo `excluded_set`);
matches de endpoint/plugin -> `command_candidate` (triggera re-MAP). **1.5 — Drift
externo (M2):** cambios en `external_drift_sources` (lockfiles) -> `change_type: dependency`.

### Fase 2 — Clasificación (3 ejes)

**Regla de scope (aplicar primero).** Si el archivo pertenece a `excluded_set` (Fase 1.0):
- `change_type: out_of_scope`, `drift_severity: none`, no se deriva impact_set para este archivo
- Se registra en el drift_event como `scope_excluded_changes: [<archivos>]` — informational
- No triggera re-MAP, no triggera re-EXTRACT, no triggera re-REGISTRY para esos archivos
- Si todos los cambios son `out_of_scope` -> `drift_severity: none` total; reconciliation entry no se abre

Para el resto: **`change_type`** (behavioral/structural/cosmetic/dependency/configuration/
test_only/out_of_scope) · **`change_intent`** (bugfix/feature/refactor/optimization/
security_patch/unknown — derivado de `raw_commit_log` via prefijo Conventional Commits;
sin prefijo detectado -> `unknown`; **informacional — nunca modifica `drift_severity`**) · **`drift_severity`**
(none/low/medium/high/critical). **Sesgo fail-safe (A-05 elevado a principio general,
CORE 2.6): ante CUALQUIER incertidumbre de clasificacion, sobre-invalidar nunca
sub-invalidar** -- el stale que *parece* sincronizado es el peor estado. Archivos con
`operational_criticality: critical` sin señal clara de intención → `change_type:
structural` por default; ante duda cosmetic-vs-behavioral -> behavioral (falso negativo
más seguro que falso positivo).
Clasificacion que no alcanza confidence >= INFERIDA -> halt `classification_indeterminate`.
**Batching (M3):** > `batch_threshold` cambios mismo type bajo severity -> 1 drift_event
`batch_event`. **Severity calibration (M4):** si >80% de units afectadas son
`operational_criticality: critical` -> bump severity.

### Fase 3 — Impact derivation

`impact_set` derivado de citas `evidence` (CORE §10.1) — incluye flows, BRs, units,
paths, commands.

**Tiering por proximidad de línea (C1 — CORE §10.1, fail-safe §2.6.2).** Particionar el
`impact_set_physical` con `changed_lines[file]` (Fase 1.3a) — sin descartar nada:
- `directly_impacted` — su evidencia §8 solapa un hunk cambiado del mismo archivo →
  `revalidation_reason: physical_change`. Revalida primero.
- `possibly_impacted` — resto del impact_set físico (mismo archivo, sin overlap de línea).
  **NO se descarta** (§2.6 regla 2, fail-safe — coherente con el sesgo ya declarado en Fase 2):
  sigue en el impact_set con `revalidation_reason: same_file_no_line_overlap` (tier blando).
- Sin rangos de línea en la evidencia, o archivo sin hunks (`added`/`removed`/binario): overlap
  vacuamente verdadero → todo cae en `directly_impacted` (= comportamiento previo).

**Gate `impact_explosion`: > 50% de las `directly_impacted` units → halt** (probable bug en
evidence linkage o cambio masivo legítimo — escalar). `possibly_impacted` NO cuenta para el
gate — un archivo que concentra el código deja de disparar el falso pánico sin sub-invalidar.

**3.2 — Logical dependency propagation (CORE §15.4 — M1).** Tras computar
`impact_set_physical`: cargar `registry/business_rules.yaml`. Para cada BR físicamente
impactada B: recorrer todos los BRs B' tales que `B -> B'.depends_on` o `B' -> B.precondition_of`.
Agregar esas BRs al impact_set con `revalidation_reason: logical_dependency_invalidated`.
La propagación es profundidad 1 (no transitiva). Si el registry no existe o no tiene
`depends_on` declarados: skip silencioso (no failure — la mayoría de proyectos nuevos
no tendrán este grafo todavía). Incluir en el drift_event:
`impact.brs_logically_stale: [BR-IDs]` (distinto de `brs_revalidation_pending` físico).

**3.3 — knowledge_debt_score (CORE §15.3 — M5).** Tras derivar el impact_set completo:
computar `knowledge_debt_score` per la fórmula de CORE §15.3. Escribir a
`drift_history/<YYYY-MM-DD>_debt.yaml`:
```yaml
date: <ISO-8601>
repo_hash: <HEAD>
knowledge_debt_score: <int>
classification: healthy | elevated | degrading | critical_debt
  # UMBRALES (CORE 15.3) -- aplicar EXACTO, NO de memoria:
  #   0-10 = healthy . 11-30 = elevated . 31-60 = degrading . >60 = critical_debt
components: {reconciliation_weight, stale_pct_contrib, queue_age_contrib}
```

**Gate de consistencia (anti EP-3).** El `classification` escrito DEBE derivarse de la
tabla de umbrales de arriba aplicada al `knowledge_debt_score`, no de memoria. Un score
con classification incoherente (p.ej. `12 -> healthy` cuando 11-30 = elevated) es un
error de aplicacion -- re-verificar contra la tabla antes del atomic write.

**3.1 — External artifacts (CORE §10.6).** Si `_state.yaml#external_artifacts` existe:
para cada entry, verificar si algún archivo en `source_files` aparece en `changed_files`.
Si match -> marcar `_state.yaml#external_artifacts[id].status = stale` + incluir el id en
la reconciliation entry como `external_artifacts_stale: [<id>]`. No invalida el ledger —
es knowledge táctico fuera del pipeline; el architect decide la actualización.

### Fase 4 — INVALIDATE del ledger (solo detect_and_invalidate)

**Archivos `changed`:** units en impact_set `modeled_*` -> `stale` (conservan contenido
previo). Flows afectados -> `stale` + `revalidation_pending`. Paths del map afectados ?
`stale`. BRs afectadas -> `revalidation_pending` (no se invalidan — REGISTRY decide).

**Intent-BRs fuera de scope (eje B — CORE §10.9).** Los intent-BRs (`origin: bootstrap_intent`,
evidencia `source: validated_rule` SIN `file:line`) **NO entran al impact_set** — éste keyea por
`evidence.file` (§10.1), que ellos no tienen. Su reconciliación inicial intención↔código **NO es de
SENTINEL**: la ejecuta REGISTRY (Intent Reconciliation Pass) al transicionar bootstrap->maintenance.
SENTINEL retoma el tracking normal de un intent-BR recién **después** de que REGISTRY lo promueve a
`EXPLICITA` (ya con `file:line`).

**architect_verified tracking (CORE §4.2).** Antes de stalar BRs: leer
`_state.yaml#knowledge_layer.validate.architect_verified_brs`. Para cada BR en el
impact_set que está en esa lista: agregar el BR-ID a `drift_event.impact.previously_architect_verified_staled: [BR-IDs]`.
Al terminar la Fase 4, limpiar esos IDs de `_state.yaml#knowledge_layer.validate.architect_verified_brs`
— la verificación humana ya no aplica después del drift. El architect verá en el drift report
qué BRs que él/ella había verificado personalmente quedaron stale.

**Archivos `removed`:** la unit del archivo eliminado -> `lifecycle: archived` (Regla 7
— no se borra del ledger, se archiva; `coverage_ledger.contract.md` §5). Los flows,
paths o BRs cuya evidencia citaba ese archivo -> `stale` + `revalidation_pending`: su
evidencia ya no existe, el architect decide si re-extraer sin ese archivo o archivar el
artefacto. `stale` por evidencia-eliminada != `stale` por código-cambiado — ambos
requieren re-sync, pero el segundo puede ser irrecuperable.

**Archivos `added`:** no invalidan nada — los procesa re-INVENTORY (Fase 5). Si un
`added` tiene señal de comando (Fase 1.4) -> triggera `re_map`.

### Fase 5 — Downstream actions setup

Determinar re-runs: `re_inventory` (siempre) · `re_discover` (si structural + módulos
>1; marca `pipeline.discover.status: re_review_required`, M5 de DISCOVER) · `re_map`
(si commands_potentially_new o behavioral con dispatch) · `re_extract` (flows en
impact_set) · `re_registry` (BRs, si no dormant) · `re_audit` (siempre) -
`run_testing: recommended` (siempre que detect_and_invalidate -- recordar al architect
correr `/nexus-testing` sobre los archivos del impact_set) ·
`regen_project_graph: recommended` (si el impact tocó `operational_map` o `registry` -- la
vista derivada `.nexus/project_graph.html` quedó stale; **NO se invalida como conocimiento**:
es una vista regenerable, `project_graph.contract.md` -- recordar
`gen_project_graph.py --project <repo_root> --write`). Crear
`reconciliation` entry con `pending_steps` ordenados.

**Cada `pending_step` de re-extracción lleva su comando literal**, no el nombre de la skill:
`/nexus-extract --lote <slug>,<slug>` con los flujos del `impact_set`, y `DATA:<unidad>` para
las unidades de datos invalidadas. Es el mismo texto que va al punto 5 de la Tarjeta. Un paso
pendiente que dice «re_extract» obliga a quien lo lee a reconstruir la lista de flujos que
SENTINEL ya tenía calculada; escribir el comando cuesta nada y es la diferencia entre un
recordatorio y una acción.

### Fase 5b — Confirmar los steps propuestos por CORRECT (CORE §10.7, v1.27.0)

Recorrer `_state.yaml#reconciliation[]` buscando `pending_steps` con
`status: candidate_resolved`. Cada uno es una propuesta de CORRECT, no un hecho: la skill que
escribió el código dijo que su fix cubría ese step. Confirmarlo o rechazarlo es de SENTINEL,
que es quien tiene autoridad exclusiva sobre el ledger y acaba de derivar el impact_set real.

Por cada step propuesto, contrastar su `scope` y su `candidate_evidence` contra lo que esta
corrida acaba de medir:

- **Confirmado** → `status: resolved`, `resolved_at`, `resolved_by: nexus-sentinel`.
  Criterio: el scope del step no aparece en el impact_set de esta corrida como pendiente de
  re-trabajo, o el re-run que el step pedía ya está reflejado en el ledger.
- **Rechazado** → vuelve a `status: pending`, se limpia `candidate_by`/`candidate_evidence` y
  se registra la razón en el drift_event. **Esto no es un error del fix: es información.**
  Significa que el fix no cubría lo que se creyó, y esa discrepancia vale reportarla
  explícitamente en el Report (§22) — es exactamente el tipo de auto-certificación que la
  separación propone/confirma existe para atrapar (H19).

Si tras confirmar todos los steps de una entrada quedan en `resolved`: cerrarla con
`status: completed`, `closed_at`, `closed_by: nexus-sentinel`, `resolution_summary`.

`knowledge_debt_score` (§15.3) cuenta `candidate_resolved` como deuda **abierta** — proponer
no es saldar, y una propuesta que nadie confirmó no debe verse como progreso.

### Fase 6 — Manual drift + Write + Report

**6.1 — Manual drift (M5):** `--declare-drift "<desc>"` -> drift_event `detected_by:
architect`; architect provee classification + units. **6.2 — Atomic write** `drift.yaml` + `_state.yaml` (backup antes); escribir
`pipeline.sentinel.last_run: <timestamp>` y `pipeline.sentinel.last_run_hash: <git HEAD
hash>` — gate S-02 de freshness para CORRECT. **6.3 — Forecasting (M6):** hot_spots + trending de
`drift_history/` — informational. **6.4** Log + engram. Liberar lock. Report.

## Schema de `drift.yaml` (condensado)

```yaml
drift_events:
  - drift_event_id: DRIFT-<fecha>-NNN
    detected_by: nexus-sentinel | architect
    batch_event: false
    file_drift: {changed: [...], added: [...], removed: [...]}
    commit_messages: [{hash: <short-sha>, subject: <primera línea>}]  # informacional — G4-A; no afecta drift_severity
    classification: {change_type, change_intent, drift_severity, classification_confidence,
                     severity_calibration: {base_severity, bump_reasons, final_severity}}
    impact: {units_invalidated, flows_invalidated, paths_invalidated,
             commands_potentially_new, brs_revalidation_pending,
             previously_architect_verified_staled: [BR-IDs]}  # §4.2 — BRs que el architect había verificado
    downstream_actions_triggered: {re_inventory, re_discover, re_map, re_extract_for, re_registry_for, re_audit}
    reconciliation_entry_id: REC-<fecha>-NNN
forecasting: {hot_spots: [...], trending: [...]}
```

Al crear la reconciliation entry en `_state.yaml#reconciliation[]`, SENTINEL escribe
el schema canónico completo (CORE §10.7):

```yaml
- id: REC-<fecha>-NNN
  drift_event_id: DRIFT-<fecha>-NNN
  opened_at: <ISO-8601>
  opened_by: nexus-sentinel
  status: open
  closed_at: null
  closed_by: null
  resolution_summary: null
  fix_refs: []
  pending_steps:
    - step: re_inventory
      scope: []
      status: pending
      resolved_at: null
      resolved_by: null
    # ... un step por cada downstream_action triggerado
```

## Lo que SENTINEL NO hace

- No produce conocimiento nuevo. No re-extrae (EXTRACT), no re-mapea (MAP).
- No congela reglas (REGISTRY). No modifica código. No ejecuta git.
- En `detect_only`: NO invalida.
- No INVALIDATE units fuera del impact_set derivado. No clasifica sin evidencia.
- **No responde "¿qué tocaría este cambio?" antes de hacerlo** — eso lo cubre la vista
  `--impact=<node>` de `/nexus` (entrypoint), que corre el MISMO motor de CORE §10.1 en modo
  consulta y sin invalidar nada. La frontera es el tiempo verbal, no el algoritmo: SENTINEL
  reacciona a lo que YA cambió (y por eso tiene autoridad para bajar units a stale); la vista
  de consulta planea sobre un cambio hipotético. Compartir motor es deliberado: si dieran
  respuestas distintas sobre el mismo diff, el defecto está en §10.1, no en una de las dos.
  (Hasta 2026-08-26 esto derivaba a `/nexus-impact`, hoy retirada — solape S3.)

## Tarjeta de Skill (CORE §22)

Al terminar — en cualquier outcome — SENTINEL rinde:

```
+- NEXUS-SENTINEL  ·  outcome: <status> -------------------------+
¦ 1. ¿QUÉ HICE?   Detecté drift y derivé el impacto.             ¦
¦ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?  (objective_check)                  ¦
¦    OK impact_set_derivation_consistent  desde evidence graph    ¦
¦    OK invalidation_coverage_complete    stale/archived          ¦
¦    OK reconciliation_entry_created                              ¦
¦    OK classification_confidence_suff.   = INFERIDA              ¦
¦    OK changes_classified                3 ejes                 ¦
¦ 3. ¿QUÉ NO SÉ?   pending_completion · dispatch irresoluble     ¦
¦ 4. EVIDENCIA   drift.yaml + reconciliation entry               ¦
¦ 5. ¿QUÉ SIGUE?   /nexus-extract --lote a,b,c   (3 en duda)     ¦
+-----------------------------------------------------------------+
```

**El punto 5 es un comando que se puede copiar, no el nombre de una etapa.** Con
`detect_and_invalidate`, SENTINEL sabe exactamente qué quedó `stale`: los flujos invalidados
van en un `--lote` con sus slugs reales y las unidades de datos en duda con su `DATA:<unidad>`.
Más de cinco: se nombran los cinco de mayor criticidad y se dice cuántos quedan. Sin nada
invalidado, el punto 5 dice `al día · nada que re-extraer`.

Por qué importa: hasta el 2026-09-07 decía «PREPARE MODO CICLO» y quien leía tenía que
averiguar solo qué correr. En un almacén con 77 commits ajenos y 4 tablas en duda, la
diferencia entre eso y `/nexus-extract --lote DATA:dwh.dim_arma,DATA:dwh.dim_catalogo` es que
lo segundo se ejecuta y lo primero se pospone.

**Y la anexa** (CORE §22.2 regla 5): rendirla en la terminal no basta — lo que la skill
observó se pierde con el scroll. Al cerrar, en cualquier outcome:

```
python nexus/tools/bitacora.py append --skill nexus-sentinel --outcome <outcome> --run-id <run_id> --archivo -
```

## Compliance (CORE §18)

- [x] Rinde la Tarjeta de Skill al architect en todo outcome (CORE §22).
- [x] Anexa esa Tarjeta a `.nexus/bitacora.md` (CORE §22.2 regla 5).
- [x] `nexus_core_version: 1.29.0` + cumple RULES.md. Lock (CORE §13).
- [x] `runtime_mode: governance` — única autoridad INVALIDATE del ledger.
- [x] `change_type`, `change_intent`, `drift_severity` exactamente como CORE §21.2.
- [x] Impact derivation 100% de citas `evidence` (CORE §10.1) — sin índice inverso.
- [x] `impact_explosion` gate. `classification_indeterminate` halt.
- [x] Atomic write; `_state.yaml.backup`; Project Isolation; engram `project:<id>`.
