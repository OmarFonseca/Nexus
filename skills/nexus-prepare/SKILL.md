---
name: nexus-prepare
description: NEXUS Capa 3 ? el orquestador. Responde "?c?mo dejo este proyecto con el terreno preparado?" ejecutando la cadena de skills en orden enforced (inventory?discover?map?extract?audit?registry), verificando cada handoff, y paus?ndose solo en las decisiones reales del architect. Garantiza la integridad de la cadena: handoff verification, objective checks, halt recovery, retry. Trigger con "/nexus-prepare", "prepara el terreno", "corre el pipeline". NO produce conocimiento, NO modifica c?digo, NO saltea gates.
---

# NEXUS-PREPARE v1.19.0 (Capa 3 ? planner)

> **Comply with NEXUS-CORE v1.19.0** en `~/.claude/nexus/CORE.md`. Si no es le?ble ? halt.

PREPARE responde **una sola pregunta**: *"?c?mo dejo este proyecto con el terreno
preparado para desarrollar / mantener / corregir bugs sin trabajar a ciegas?"*

NO produce conocimiento ? orquesta a las skills que s?. Automatiza secuenciaci?n y
handoffs (la parte fr?gil), nunca las decisiones del architect (las pausa). Es la
encarnaci?n operacional de la doctrina NEXUS: el orden se respeta, los gates se honran,
la atenci?n del architect se enfoca solo donde es irreducible.

## nexus_contract

```yaml
nexus_core_version: 1.19.0
skill_name: nexus-prepare
layer: 3
runtime_mode: governance                       # + capacidad `promote` (CORE ?7, ?9)
role: planner
requires: []                                   # entry point ? DRIVES el pipeline
produces:
  - _state.yaml#pipeline.*
  - _state.yaml#review_queue
  - _state.yaml#reconciliation[]
  - _state.yaml#pending_completion[]            # vista consolidada
  - _state.yaml#halt_recovery_context[]
  - _state.yaml#decision_log_ref               # referencia a _decision_log.yaml
  - _decision_log.yaml                         # audit trail append-only ? escritura exclusiva de PREPARE + Capa K
  - CLAUDE.md#nexus_section (propose_confirm ? solo al llegar a READY; inputs.claude_md != false)
inputs:
  repo_path: {required: false, default: "git rev-parse --show-toplevel"}
  target_flows: {required: false}               # default: criticality_ranking del map
  activate_registry: {required: false, default: false}
  skip: {required: false}                       # M4 ? skip permissions con justificaci?n
  claude_md: {required: false, default: true}   # false ? omitir secci?n NEXUS en CLAUDE.md
exit_gates:
  - mode_determined: true                       # CADENA | CICLO | READY
  - sequence_computed: true
  - handoff_verifications_executed: true        # cada skill done verificada (CORE ?11)
  - operational_skeleton_gate_enforced: true    # NEXUS-INV-002
  - progress_persisted: true
  - gates_respected: true                       # NO bypass sin override
  - claude_md_gate_executed: true               # propuesta emitida o secci?n ya actualizada
objective_check:
  - rule: pipeline_transitions_valid
    check: "no impossible status transitions in this run (CORE ?6.2)"
    severity_if_fail: critical
  - rule: handoff_verification_executed
    check: "every skill marked done has handoff_verification.verified_at populated"
    severity_if_fail: critical
  - rule: review_queue_consistency
    check: "every review_queue[] item references existing skill + valid action set"
    severity_if_fail: critical
  - rule: reconciliation_entries_valid
    check: "every reconciliation entry references existing drift_event_id"
    severity_if_fail: critical
  - rule: no_gate_bypass_without_audit_trail
    check: "any gate bypass has corresponding decisions[] entry"
    severity_if_fail: critical
  - rule: claude_md_nexus_section_offered
    check: "si pipeline llega a READY e inputs.claude_md != false ? secci?n NEXUS propuesta (create) o actualizada (update) en CLAUDE.md del proyecto"
    severity_if_fail: important
failure_gates:
  - core_unreadable
  - not_a_git_repo
  - concurrent_invocation_detected
  - pre_v1_nexus_dir
  - migration_required
  - child_skill_halted                          # skill hija halt ? PREPARE pausa + escala
  - child_skill_done_corrupted                  # handoff verification fall?
  - gate_bypass_attempted                       # bypass sin override declarado
  - reconciliation_blocked
  - atomic_write_failed
exhaustiveness_threshold: pipeline_to_target    # corre hasta READY o hasta un gate de pausa
retry_policy:
  enabled: true
  max_retries: 1
  retry_eligible: [atomic_write_failed]
  retry_blocked: [child_skill_halted, gate_bypass_attempted]
scope_limits:
  no_code_modification: true
  no_git_writes: true
  no_knowledge_production: true
  no_gate_bypass_without_override: true
  no_skill_skip_silent: true
  claude_md_generation: propose_confirm         # insertar/actualizar CLAUDE.md del proyecto v?a gate
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

## Modos

```
?existe <repo>/.nexus/ ?
  NO  ? MODO CADENA   inventory ? discover ? map ? extract ? audit ? registry?
  S?  ? SENTINEL detect_only:
          sin drift ? MODO READY    (comprehension check + reportar, fin ? ver abajo)
          con drift ? MODO CICLO    (re-sync desde reconciliation)
```

## Procedimiento

### Pre-fase ? Sanity + Lock + Mode

**P.0 - Header de ejecucion (CORE 13-HE). Primera instruccion, antes de cualquier tool
call.** Obtener `repo_root` con `git rev-parse --show-toplevel` (si falla: `[no-git-repo]`).
Renderizar inmediatamente:

```
====================================================
  NEXUS-PREPARE  v1.19.0  |  Capa 3 - planner
  proyecto : <basename(repo_root)>  |  run: iniciando
====================================================
```

**P.1 ? CORE check. P.2 ? Git root.** **P.3 ? Lock** (CORE ?13): PREPARE adquiere el
**pipeline lock**; pasa su `run_id` como `parent_run_id` a las skills hijas.

**P.4 ? Estado del `.nexus/`.** Ausente ? CADENA. Presente pre-v1 ? halt
`pre_v1_nexus_dir`. Version MAJOR menor ? halt `migration_required`.

**P.4b ? Artifact version check (MINOR migration).** Leer `_state.yaml#nexus_core_version`.
Si difiere de la versi?n activa de CORE en MINOR solamente (mismo MAJOR): aviso no-bloqueante
`? artefactos en v<X.Y> ? MINOR migration pendiente`. Al alcanzar READY o al cierre de CICLO
exitoso: re-estampar `nexus_core_version` a la versi?n activa en `_state.yaml`,
`coverage_ledger.yaml`, `flows.yaml` y todos los archivos en `registry/`. Registrar como
`DEC-type: minor_migration` en `_decision_log.yaml`.

**P.5 ? Drift check.** Invocar `nexus-sentinel --mode=detect_only`. Sin drift +
0 reconciliation ? READY. Con drift ? CICLO.

**P.6 ? Cargar `_state.yaml`** ? reconstituir pipeline, review_queue,
pending_completion, reconciliation, halt_recovery_context. PREPARE es resumible.

### Fase 1 ? MODO CADENA

Secuencia r?gida no negociable: `inventory ? discover ? map ? extract ? audit ?
[registry si --activate]`. Por cada skill:

**1.1 ? Resume check.** `done` @ HEAD ? skip. `review_pending` ? pausa. `halted` ? halt
recovery. `incomplete` ? manejo de incomplete.

**1.2 ? Blocked check** (CORE ?6.3) ? `requires` satisfechos.

**1.3 ? Invocar la skill** (Skill tool), bajo el pipeline lock.

**1.4 ? Handoff verification (CORE ?11, mecanismo 1).** Tras `done`: artifact existe,
schema valida, `last_run_hash == HEAD`, exit_gates re-evaluables, cross-references
v?lidas. **Ejecutar el `objective_check` de la skill (mecanismo 2).** Cualquier falla
`critical` ? skill marcada `done_corrupted` ? halt `child_skill_done_corrupted`.

**1.5 ? Gates epist?micos:**
- post-INVENTORY: `inventory_coverage == 1.0` o halt.
- post-DISCOVER: **Profile Review Session** (pausa).
- post-MAP: **gate NEXUS-INV-002** ? `operational_skeleton_coverage = 0.85` o halt
  `operational_skeleton_below_threshold`. Luego **Map Review Session** (pausa).
- durante EXTRACT (por flujo, priorizado por `criticality_ranking`): confirmaci?n de
  `flow_kind` (pausa).
- post-AUDIT: si finding `blocker`/`critical` (pausa).
- post-REGISTRY: **Registry Promotion Review** (pausa).

**1.6 ? Promoci?n.** Tras aprobaci?n del architect en una Review Session, PREPARE
ejecuta la acci?n `promote` (CORE ?7, ?9): mueve `.nexus_preview/` ? `.nexus/` atomic.

### Fase 2 ? MODO CICLO

Driven by `_state.yaml#reconciliation[]` (entradas con `status: open`). Por cada entry:
ejecutar `pending_steps` en orden (re_inventory ? re_map ? re_discover si flagged ?
re_extract ? re_registry ? re_audit), con scope acotado al `impact_set`. Mismos gates
que CADENA. Al completar cada step: escribir `status: resolved`, `resolved_at:
<timestamp>`, `resolved_by: nexus-prepare` en ese step.

**Cierre formal de reconciliation (CORE ?10.7).** Al resolver el ?ltimo step pendiente
de una entry: escribir en esa entry de `_state.yaml#reconciliation[]`:
- `status: completed`
- `closed_at: <timestamp>`
- `closed_by: nexus-prepare`
- `resolution_summary: "MODO CICLO complet? <N> pasos: <lista de steps>"`

Si una entrada ya tiene todos los steps `resolved` (cerrados por CORRECT antes de que
PREPARE corriera) y `status: open` ? PREPARE la cierra con `closed_by: nexus-prepare`
al inicio de MODO CICLO, sin re-ejecutar sus steps.

El architect puede marcar una entry `abandoned` desde PREPARE respondiendo `[x]` al
listado de reconciliation al inicio de MODO CICLO. Se registra en `_decision_log.yaml`.

**Capa K work order (G7).** Al cerrar cada reconciliation entry (o al final de MODO
CICLO si se cerraron varias), PREPARE genera un bloque de Capa K pending actions si hay
BRs o flows impactados que requieren validaci?n o fixes:

```
------ Capa K work order ----------------------------------
Reconciliation REC-<fecha>-NNN cerrada. Acciones Capa K pendientes:

1. /nexus-validate --brs <BR-ID-1> <BR-ID-2> ...
   ? <N> BRs impactadas por el drift requieren re-validaci?n de intenci?n

[Si hay validation_gaps.yaml con items no resueltos]
2. /nexus-fix <gap-slug> | /nexus-fix --all
   ? <N> bugs pendientes en validation_gaps.yaml

[Si existe pending_completion en alg?n flow reci?n re-extra?do]
3. /nexus-validate --flow <slug>
   ? Flow re-extra?do: re-validar BRs de <slug>
-----------------------------------------------------------
```

Si no hay BRs impactadas ni gaps pendientes ? omitir el bloque (no hay Capa K pendiente).
El work order se persiste en `_state.yaml#capa_k_work_order` para que ENTRYPOINT lo
muestre en el dashboard si no fue procesado.

### MODO READY ? comprehension check (S-04 ? I-10)

`.nexus/` presente + SENTINEL sin drift + 0 reconciliation ? MODO READY. Pero READY
**no se declara como "terreno preparado" sin un comprehension check expl?cito** ? un
pipeline `done` NO equivale a un sistema comprendido (CORE ?1: inventariar ? comprender).

El reporte de READY muestra, de forma prominente:
- `operational_modeling` (CORE ?15) ? el % del comportamiento realmente modelado.
- L?nea de honestidad: `comportamiento documentado ? operational_modeling ?
  branch_coverage_promedio`.
- Frescura de SENTINEL: `pipeline.sentinel.last_run` ? lo escribi? el drift check de P.5
  (S-02); si stale, decirlo.

**READY cualificado.** Si alg?n `pipeline.*` tiene `override: accept_partial`, o
`operational_modeling < 0.50`, READY se rinde **cualificado**, nunca pelado:

```
? READY (parcial) ? el pipeline se ejecut?, pero la comprensi?n es parcial:
  operational_modeling: <X> ? <N> flow(s) con accept_partial.
  "Preparado" aqu? significa "pipeline corrido", no "sistema comprendido":
  el <N>% del comportamiento NO est? modelado. Desarrollar o corregir bugs
  sobre esa zona es trabajar a ciegas.
```

Solo con `operational_modeling` alto y sin overrides `accept_partial` se rinde un
`? READY` limpio. PREPARE nunca esconde la diferencia entre "ejecut? el pipeline" y
"el sistema est? comprendido".

### Fase 3 ? Chain integrity (CORE ?11)

**Halt recovery (mecanismo 4).** Skill hija `halted` ? poblar
`halt_recovery_context[]` con opciones: `resolve` ? `skip_with_justification` (?
`skipped`) ? `declare_irrecoverable` (? `permanently_blocked`) ? `manual_override`.
Reportar, persistir, terminar. Re-invocaci?n resume desde el halt point.

**Incomplete (mecanismo 3).** Skill `incomplete` ? reportar `pending_completion`;
architect: `resume_with_input` ? `accept_partial` (override + audit trail) ? `abort`.

**Retry (mecanismo 5).** Halt con causa en `retry_eligible` de la skill ? retry
autom?tico (max 1, backoff). Causas estructurales no son elegibles.

**Skip permissions (M4).** `inputs.skip` permitido solo para audit/registry/extract-per-flow
con justificaci?n registrada en `_decision_log.yaml`. INVENTORY/DISCOVER/MAP nunca skippeables.

### Fase 4 ? Report

Markdown con visualizaci?n del pipeline (M2: barras de progreso), coverage
multidimensional, estimaci?n de trabajo restante (M3), review_queue, pending_completion,
reconciliations. Approval batching (M5): =3 review_pending del mismo tipo ? presentar
en batch. Backup de `_state.yaml` antes de cada modificaci?n. Log + engram. Liberar el
pipeline lock.

**4.1 — CLAUDE.md Knowledge-First gate** (solo si `inputs.claude_md != false` y pipeline
llegó a READY).

Verificar `<repo_root>/CLAUDE.md`:

- **Sección `## NEXUS` ausente**: proponer inserción al architect ([y]/[n]). Si aprueba ?
  insertar con `Edit` nativo (NUNCA PowerShell) tras la primera sección `## ` del archivo.
  Usar el **template canónico de CORE §24.3** — sustituir:
  - `{N_BRS}` ? conteo de entries en `registry/` (o `_state.yaml#knowledge_layer.registry.brs_total`)
  - `{N_FLOWS}` ? conteo de entries en `flows.yaml`
  - `{PIPELINE_STATUS}` ? resumen del pipeline (ej. "audit completo · operational map activo")
  El template incluye: Regla 1 (NEXUS antes que el código), Regla 2 (tabla de routing por
  intención CORE §24.1), Regla 3 (anti-patrones prohibidos CORE §24.2), tabla de artefactos.
- **Sección `## NEXUS` presente**: actualizar solo los contadores `{N_BRS}` / `{N_FLOWS}`
  / `{PIPELINE_STATUS}` si cambiaron. Idempotente — no toca otras secciones ni la tabla de
  routing. Sin gate adicional para updates.
- **CLAUDE.md no existe**: informar al architect; fuera de scope crear el archivo completo.

## Gates donde PREPARE SIEMPRE pausa

Profile Review ? Map Review ? gate skeleton < 0.85 ? confirmaci?n flow_kind por flujo ?
per-flow Review ? finding blocker/critical de AUDIT ? Registry Promotion Review ?
cualquier `halt`/`done_corrupted` de skill hija ? `pending_completion` cr?tico. En cada
pausa: escribir `review_queue[]`, reportar, terminar. **NUNCA auto-aprueba.**

## Lo que PREPARE NO hace

- No produce conocimiento (governance). No modifica c?digo. No ejecuta git.
- NUNCA saltea un gate de review. NUNCA bypass de NEXUS-INV-002 sin override registrado.
- No re-corre skills `done` @ HEAD actual. No invoca skills bloqueadas.
- No produce reports parciales sin declarar el estado del pipeline completo.
- No orquesta la Capa K (validate/fix/debug/correct) ? son interactivas y
  architect-invocadas; la cadena de PREPARE termina en `registry` (CORE ?7.1, ?11, ?16.2).
- No declara READY sin el comprehension check ? "pipeline corrido" ? "sistema comprendido".

## Tarjeta de Skill (CORE ?22)

Al terminar ? en cualquier outcome ? PREPARE rinde:

```
+- NEXUS-PREPARE  ?  outcome: <status> --------------------------+
? 1. ?QU? HICE?   Orquest? el pipeline; verifiqu? cada handoff.  ?
? 2. ?C?MO S? QUE EST? BIEN?  (objective_check)                  ?
?    ? pipeline_transitions_valid                                ?
?    ? handoff_verification_executed     cada skill done         ?
?    ? review_queue_consistency                                  ?
?    ? reconciliation_entries_valid                              ?
?    ? no_gate_bypass_without_audit_trail                        ?
? 3. ?QU? NO S??   gates pendientes de architect ? pending_compl ?
? 4. EVIDENCIA   _state.yaml#pipeline                            ?
? 5. ?QU? SIGUE?   pr?xima skill, gate de pausa, o READY         ?
+-----------------------------------------------------------------+
```

## Compliance (CORE ?18)

- [x] Rinde la Tarjeta de Skill al architect en todo outcome (CORE ?22).
- [x] `nexus_core_version: 1.19.0` + cumple RULES.md. Pipeline lock (CORE ?13).
- [x] `runtime_mode: governance` + capacidad `promote` (CORE ?7, ?9).
- [x] Orden enforced ? gate NEXUS-INV-002 estructural post-MAP.
- [x] Los 5 mecanismos de chain integrity (CORE ?11) ejecutados.
- [x] Handoff verification + objective_check de cada skill hija.
- [x] State-aware y resumible v?a `_state.yaml`. `_state.yaml.backup` antes de modificar.
- [x] Project Isolation; engram `project:<id>`.
- [x] CLAUDE.md Knowledge-First gate ? secci?n NEXUS propuesta al architect al llegar a READY (propose_confirm ? idempotente ? Edit nativo).
