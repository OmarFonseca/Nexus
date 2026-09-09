---
name: nexus-audit
description: NEXUS Capa 2-rev — el reviewer. Responde "¿dónde están los problemas y de qué tipo?" sobre lo que NEXUS ya entiende, clasificando hallazgos en 5 dimensiones mutuamente excluyentes (incoherencia funcional, riesgo operacional, deuda arquitectónica, fragilidad, drift) vía el protocolo six-hats. Opera standalone (produce audit.yaml) o como Reviewer pass de un shadow antes de promoción. Trigger con "/nexus-audit", "audita el proyecto", "qué problemas hay". NO produce conocimiento nuevo, NO modifica código.
---

# NEXUS-AUDIT v1.29.0 (Capa 2-rev — reviewer)

> **Comply with NEXUS-CORE v1.29.0** en `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

AUDIT responde **una sola pregunta**: *"¿dónde están los problemas — y de qué tipo?"*

Es la única skill cuyo trabajo es revisar el de otras — el escudo contra la
auto-validación. NO produce conocimiento nuevo: evalúa el producido. Opera en dos modos:
**standalone** (produce `audit.yaml`) y **reviewer_pass** (revisa un shadow antes de
promoción, CORE §9). El reviewer_pass es **segunda pasada adversarial estructurada, NO
verificacion independiente** (es LLM-sobre-LLM; CORE 2.6): reduce sesgo, no garantiza
independencia. La unica tierra externa es `architect_verified` (4.2).

## nexus_contract

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-audit
layer: 2-rev
runtime_mode: read_only
role: reviewer
requires: [nexus-extract]                      # posición en la cadena (standalone). reviewer_pass usa target_artifact dinámico, no blocked-derivation
produces:
  - .nexus/audit.yaml                          # standalone — write directo (read_only no genera knowledge nuevo)
  - _state.yaml#promotion_requests[*].reviewer_findings   # reviewer_pass
inputs:
  mode: {required: false, default: auto}       # auto | standalone | reviewer_pass
  target_artifact: {required: false}           # reviewer_pass: qué shadow revisar
  scope: {required: false, default: all_modeled}
exit_gates:
  - mode_determined: true
  - target_scope_resolved: true
  - all_modeled_units_audited: true            # 100% modeled; unknown declarado como gap
  - five_dimensions_evaluated: true
  - six_hats_protocol_executed: true
  - severity_assigned_per_finding: true
  - cross_flow_consistency_checked: true
  - convention_compliance_checked: true
  - false_positive_self_audit_executed: true   # self-audit corrido; survival_rate reportado como informacional (no gate — ADR-020)
  - adversarial_review_executed: true          # Gap-2 — revisión hostil del propio modelo
  - test_coverage_binding_executed: true       # M4 — flows vinculados a test files
  - secrets_scrubbed: true                     # NEXUS-INV-005 — excerpts de findings escaneados/redactados
  - audit_last_run_recorded: true              # G5 — pipeline.audit.last_run escrito en _state.yaml (S-05)
  - atomic_write_succeeded: true
objective_check:
  - rule: artifact_validates_mechanically
    check: "`python ~/.claude/nexus/tools/validar_artefacto.py <ruta>.tmp --tipo audit` devuelve 0 antes del rename; el comando y su primera linea de salida se transcriben en la Tarjeta. Es una regla y no prosa porque, como prosa, spring_rw la omitio 5/5 y react_rw la cumplio 5/5 en la misma version (EVAL_verificacion-correcciones.md VER-spring_rw-002)"
    severity_if_fail: critical
  - rule: finding_evidence_resolvable
    check: "every finding.evidence file:line resolvable"
    severity_if_fail: critical
  - rule: dimension_in_allowed_set
    check: "every finding.dimension en audit_dimension enum (CORE §21.2)"
    severity_if_fail: critical
  - rule: six_hats_complete
    check: "every finding.six_hats_evaluation has all 6 perspectives non-empty"
    severity_if_fail: critical
  - rule: false_positive_survival_rate
    check: "reportar survival = findings_after_self_audit / findings_before — MÉTRICA INFORMACIONAL, no gate (descartar findings propios al revisarlos es disciplina sana, no falla; ADR-020/ADR-019 Permanent Skepticism). Un survival muy bajo es buena autocrítica; un survival ~1.00 puede señalar self-audit que no cuestionó nada."
    severity_if_fail: informational
  - rule: affected_units_exist
    check: "every finding.affected_units exists in ledger"
    severity_if_fail: critical
  - rule: convention_compliance_checked
    check: "every project_convention referenced in audit (compliant or violation)"
    severity_if_fail: important
  - rule: modeled_units_fully_audited
    check: "units_audited == count(ledger modeled_partial + modeled_confident) OR every gap explicitly declared"
    severity_if_fail: important
  - rule: adversarial_review_attempted
    check: "for every flow with modeled_confident: at least 3 adversarial challenges generated + outcome documented"
    severity_if_fail: important
  - rule: test_coverage_bound
    check: "test_coverage section populated for all audited flows (status: covered|partial|untested)"
    severity_if_fail: informational
  - rule: audit_last_run_recorded
    check: "pipeline.audit.last_run escrito en _state.yaml al completar (S-05 — freshness tracking)"
    severity_if_fail: important
failure_gates:
  - core_unreadable
  - mode_ambiguous
  - concurrent_invocation_detected
  - no_modeled_units_to_audit
  - target_artifact_missing
  - cross_flow_inconsistency_blocking
  - six_hats_protocol_violated
  - atomic_write_failed
exhaustiveness_threshold: 1.00                 # 100% de units modeladas auditadas
retry_policy:
  enabled: true
  max_retries: 1
  retry_eligible: [atomic_write_failed]
  retry_blocked: [six_hats_protocol_violated, cross_flow_inconsistency_blocking]
scope_limits:
  no_code_modification: true
  no_knowledge_production: true                # evalúa, no genera knowledge
  no_silent_unknowns_audit: true               # nunca inventa hallazgos sobre units unknown
  no_dimension_mixing: true                    # un finding cae en 1 de las 5 dimensiones
  no_architect_verified_self_assignment: true  # CORE §4.2 — solo VALIDATE asigna via [v]
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
gate_class:
  finding_blocker_critical: detencion   # cae al final de la cadena: se rinde sin costo
  six_hats_protocol_violated: detencion
```

## Procedimiento

### Pre-fase — Sanity + Lock + Mode + Scope

**P.0 - Header de ejecucion (CORE 13-HE). Primera instruccion, antes de cualquier tool
call.** Obtener `repo_root` con `git rev-parse --show-toplevel` (si falla: `[sin git]`).
Renderizar inmediatamente:

```
====================================================
  NEXUS-AUDIT  v1.29.0  |  Capa 2-rev - reviewer
  proyecto : <basename(repo_root)>  |  run: iniciando
====================================================
```

**P.1 — CORE check. P.2 — Lock (CORE §13).**

**P.3 — Determinar modo.** `auto`: invocada por PREPARE con `target_artifact` ?
`reviewer_pass`; invocada directa sin `target_artifact` -> `standalone`. Ambiguo -> halt
`mode_ambiguous`.

**P.4 — Resolver scope.** Standalone: `all_modeled` (units `modeled_partial`/
`modeled_confident` del ledger) o `flows: [...]` o `dimension: <single>`. 0 units -> halt
`no_modeled_units_to_audit`. Reviewer_pass: el `target_artifact` shadow.

**P.5 — Suppressions check (M4).** Cargar `_state.yaml#audit_suppressions[]`. Incrementar
`runs_since_declaration`. Expiradas -> finding re-aparece. Aplicar activas como filtro.
Supresiones con `runs_since_declaration > 5` -> emitir warning informational: "suppression
<id> lleva N corridas — considera resolverla o extender explícitamente".

**Deuda asumida, declarada (§2.6):** una supresión sin `expires_at` **no vence sola** — el
warning se repite indefinidamente y nada la escala a bloqueante. Es deliberado (expirar
supresiones a la fuerza reintroduce findings en medio de otro trabajo), pero tiene un costo
real: una supresión vieja convierte un hallazgo activo en ruido de fondo aceptado. Por eso el
reporte lista las supresiones con `runs_since_declaration` alto **con su antigüedad visible**,
en vez de solo mencionarlas: que la deuda se vea es lo único que impide que se naturalice.

**P.6 — Inicializar six-hats** (cargar `evaluation_protocol.md`).

### Fase 1 — Cargar contexto operacional

`operational_map.yaml` (criticality, fan_in, blast_radius por unit), `flows.yaml`,
`architecture.yaml` (`pattern_confidence` — informa la calibración del sombrero negro),
`registry/` si existe, `_state.yaml#project_conventions[]` (convenciones del cliente —
input, no criterio que AUDIT redefine).

**Pre-check de sombrero negro (kill-check).** Antes de evaluar findings individuales: si
`architecture.yaml#pattern_confidence == HIPOTESIS` -> emitir finding global de dimensión
`fragilidad` severity `important`: "la topología entera se construyó sobre un patrón
HIPOTESIS — todos los findings estructurales heredan esa incertidumbre". Este finding
precede a los de Fase 2 y lleva `cascade: true` en el output; el architect lo ve antes
de cualquier finding de dimensión.

### Fase 2 — Análisis por las 5 dimensiones (mutuamente excluyentes)

Por cada unit del scope, evaluar: **`incoherencia_funcional`** (el sistema se
contradice) · **`riesgo_operacional`** (puede romper en runtime) · **`deuda_arquitectonica`**
(diseño subóptimo, no roto) · **`fragilidad`** (propenso a romperse al tocarlo) ·
**`drift`** (doc y código divergen). Asignar a la PRIMERA dimensión que matchea — un
finding cae en 1, nunca en varias. Para auditar map: `drift` (comandos vs código),
`fragilidad` (criticality ranking confiable). Para registry: `drift` (evidence válida),
`incoherencia_funcional` (INVs vs BRs).

### Fase 3 — Six-hats por finding

Por cada finding: blanco (hechos `file:line`) -> rojo (intuición `HIPOTESIS`) -> negro
(qué falla) -> amarillo (qué sale bien — obligatorio) -> verde (alternativas) -> azul
(síntesis). Sombrero saltado -> halt `six_hats_protocol_violated`.

### Fase 4 — Cross-flow consistency check

Reglas `shared` entre flows: comparar formulaciones. Inconsistencias `critical` -> halt
`cross_flow_inconsistency_blocking`. Menores -> finding `incoherencia_funcional`.

### Fase 5 — Convention compliance

Verificar units contra `project_conventions[]`. Violations -> findings.

### Fase 5.5 — Environment Topology Check (CORE §2.7)

Verificación del principio "el ambiente es configuración". Read-only. Si el repo no es
git o no hay señales -> sin findings (silencio, no ruido). Los nombres de ambiente son
heurística (env/*, dev/develop, staging, qa, uat, demo, prod/production y variantes del
proyecto), no lista cerrada.

1. **Branch-by-Environment:** `git branch -r` + `git rev-list --left-right --count A...B`
   sobre pares de ramas de larga vida con nombre de ambiente. Divergencia en ambos
   sentidos -> finding `riesgo_operacional` severity base `critical`, nombrado
   "Branch-by-Environment", evidencia = ramas + conteos ahead/behind.
2. **Condicionales de ambiente en lógica:** comparaciones contra nombres de ambiente
   (`== "prod"`, variable ENV/STAGE/ENVIRONMENT contra literal) fuera de la capa de
   carga de config -> finding `riesgo_operacional` severity base `important`,
   evidencia file:line.
3. **Valores por ambiente hardcodeados:** endpoints, hosts, credenciales o nombres de
   recurso que varían por ambiente escritos en código (mismo símbolo, literal distinto
   por rama o por condicional de ambiente) -> `riesgo_operacional` `important`.

Cada finding incluye la remediación canónica apuntando a CORE §2.7 (trunk único +
contratos de config externos + flags que nacen apagadas + build-once). La severity se
modula en Fase 6 como cualquier finding.

### Fase 6 — Severity assignment

Severity base por dimensión, modulada por `operational_criticality` del map (unit
`critical` -> bump up; `minimal` -> bump down). `severity -> {blocker, critical, important,
informational}` (CORE §21.1).

### Fase 6.5 — Test Coverage Binding (M4)

Para cada flow auditado, intentar vincular test files:

1. Buscar en el repo directorios `tests/`, `test/`, `__tests__/`, `spec/` y archivos
   `*_test.py`, `*_spec.js`, `test_*.py`, `*.test.ts`, etc.
2. Para cada flow F: verificar si algún test file importa o referencia los módulos del
   `entry_point.file` de F (análisis de imports vía grep del file name, no ejecución).
3. Clasificar: `covered` (=1 test file con referencia directa) · `partial` (referencias
   indirectas o test files del directorio padre) · `untested` (0 referencias encontradas)
   · `not_analyzed` (directorio de tests ausente).
4. Registrar en `audit.yaml#coverage.test_coverage[]`:
   ```yaml
   test_coverage:
     - flow: <slug>
       status: covered | partial | untested | not_analyzed
       test_files: [<archivos vinculados>]
       method: import_analysis | directory_heuristic | absent
   ```

Esta fase es **informacional** — no genera findings, no bloquea el pipeline. Si el
directorio de tests no existe: registrar todos los flows como `not_analyzed` y emitir
1 finding `informational` de dimensión `deuda_arquitectonica`: "sin cobertura de tests
detectada". Solo una vez por audit_id, no por flow.

### Fase 7 — False positive check (self-audit del audit)

Por cada finding: ¿la evidencia prueba lo afirmado? ¿hay contraevidencia? ¿six-hats
completo? Findings que fallan -> drop o downgrade. < 80% sobreviven -> escalar review del
motor.

### Fase 7.5 — Adversarial review (Gap-2)

Esta fase es la respuesta al gap de auto-certificación: AUDIT explícitamente asume el
rol de adversario del propio modelo de conocimiento.

Para cada flow con `modeled_confident` (el mayor nivel de confianza — el más susceptible
a falsa confianza): generar **al menos 3 desafíos adversariales (o hasta agotar los ángulos
de ataque relevantes)** del tipo:

1. **Desafío de completitud**: "¿hay branches del código que el modelo NO captura?
   Revisar: ¿el flow tiene manejadores de error no modelados? ¿branches condicionales
   sin trazar? ¿race conditions implícitas?"
2. **Desafío de evidencia**: "¿alguna evidencia citada podría ser interpretada
   diferente? ¿el `line_start`-`line_end` realmente establece lo que el modelo dice?
   Revisar la evidencia con ojos de escéptico."
3. **Desafío de suposición oculta**: "¿el modelo asume algo que el código no garantiza
   explícitamente? ¿hay pre-condiciones implícitas no declaradas en ningún BR?"

Por cada desafío: documentar el outcome — `refuted` (el modelo aguanta) · `confirmed`
(se encontró un gap real -> generar finding) · `inconclusive` (evidencia insuficiente
-> downgrade la unit a `modeled_partial`).

Findings generados por adversarial review se marcan `source: adversarial_review` en
`audit.yaml`. Los outcomes se almacenan en `adversarial_review_log[]` en `audit.yaml`.

**Alcance**: solo flows `modeled_confident`. No aplica a `modeled_partial` (ya es
parcial honestamente) ni a `unknown` (no se audita). Informar en la Tarjeta: "N flows
desafiados · M gaps confirmados · K refutados".

### Fase 8 — Write + Report

**8.1 — Findings dedup (M1):** findings recurrentes -> `history.times_recurring`,
`first_seen_audit_id`. **8.2 — recommendation_owner (M2)** por finding. **8.3 — Secret
scrubbing (NEXUS-INV-005):** todo `finding.evidence[].excerpt` se escanea y redacta
antes del atomic write — AUDIT cita fragmentos de código, aplica el scrubbing de CORE
§14. **8.4 — Atomic write:** standalone -> `.nexus/audit.yaml` (+ corrida previa a
`audit_history/`); reviewer_pass -> append a `promotion_requests[].reviewer_findings`.
**8.5 — Delta block (M5)** vs audit previo. **8.6 — _state.yaml:** escribir
`pipeline.audit.last_run: <timestamp>` + `pipeline.audit.last_run_hash: <git HEAD hash>`
— gate S-05 de freshness para ENTRYPOINT (CORE §6.4). Backup antes de escribir. Log +
engram. Liberar lock.

**Validación mecánica del artefacto (obligatoria, antes del `rename`; es la regla
`artifact_validates_mechanically` del `objective_check`, con su fila en la Tarjeta).**
El paso «validar» de arriba **se ejecuta**, no se lee:

```
python ~/.claude/nexus/tools/validar_artefacto.py <ruta>.tmp --tipo audit
```

Código distinto de 0 → **halt**, con la línea del error en la Tarjeta. El comando y su salida
van en el `objective_check`. Nació el 2026-09-05: el `inventory.yaml` de crewAI-examples salió
con una lista separada de su clave, YAML inválido, y dejó el proyecto entero ilegible para el
índice sin que ninguna verificación declarada lo notara (EVAL_cobertura-universal.md C6).


## Schema de `audit.yaml` (condensado)

```yaml
audit_id: AUDIT-<fecha>-NNN
audit_metadata: {mode, scope, units_audited, units_skipped_unknown, six_hats_protocol_executed}
findings:
  - finding_id: AF-NNN
    dimension: <audit_dimension>
    severity: <severity>
    title: <>  description: <>
    evidence: [{file, line_start, line_end, excerpt}]
    affected_units: [...]  affected_flows: [...]  map_criticality_context: <>
    six_hats_evaluation: {white, red, black, yellow, green, blue}
    history: {first_seen_audit_id, times_recurring, consecutive_audits_unresolved}
    recommendation_owner: {kind, reasoning}
    severity_calibration: {current_severity, historical_acceptance_rate, suggestion}
statistics: {by_dimension, by_severity, cross_flow_consistency, convention_compliance}
coverage: {units_modeled, units_modeled_audited, units_unknown_declared, audit_completeness,
           units_skipped_suppressed, suppression_staleness_warnings, pattern_confidence_cascade,
           test_coverage: [{flow, status, test_files, method}]}
adversarial_review_log: [{flow, challenge_type, outcome, finding_id_if_any}]
delta_vs_previous: {...}
```

## Lo que AUDIT NO hace

- No produce conocimiento nuevo (read_only). No modifica código.
- No congela reglas (REGISTRY). No extrae behavior (EXTRACT).
- No audita units `unknown` — las declara como gap.
- No inventa findings sin evidencia. No mezcla las 5 dimensiones.
- No salta sombreros. No propone refactor (eso es FORGE — diferida).
- No redefine las convenciones del proyecto — las respeta como input.

## Tarjeta de Skill (CORE §22)

Al terminar — en cualquier outcome — AUDIT rinde:

```
+- NEXUS-AUDIT  ·  outcome: <status> ----------------------------+
¦ 1. ¿QUÉ HICE?   Audité las units modeladas — N hallazgos.      ¦
¦ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?  (objective_check)                  ¦
¦    OK finding_evidence_resolvable      file:line por finding    ¦
¦    OK dimension_in_allowed_set         las 5 dimensiones        ¦
¦    OK six_hats_complete                6 perspectivas/finding   ¦
¦    OK false_positive_survival_rate    >= 0.80                   ¦
¦    OK affected_units_exist                                      ¦
¦    OK convention_compliance_checked                             ¦
¦    OK modeled_units_fully_audited       <N>/<N> modeladas       ¦
¦    OK artifact_validates_mech  validar_artefacto.py -> 0      ¦
¦ 3. ¿QUÉ NO SÉ?   units unknown (gap) · <N>% coverage ·        ¦
¦    supresiones con >5 runs (stale) · dispatch HIPOTESIS cascade¦
¦ 4. EVIDENCIA   audit.yaml                                      ¦
¦ 5. ¿QUÉ SIGUE?   findings blocker/critical -> architect         ¦
+-----------------------------------------------------------------+
```

## Bloque "Siguiente acción" (post-Tarjeta)

Inmediatamente después de la Tarjeta, renderizar calculando el estado real
desde `_state.yaml` y los findings de `audit.yaml`:

```
--- Siguiente acción ----------------------------------------------
Findings: <N> critical · <N> important · <N> informational

[CASO A — hay findings blocker o critical sin decisión]
  <N> finding(s) crítico(s) requieren decisión del architect antes
  de continuar. Revisar audit.yaml.
  Opciones por finding: fix · defer · accept_risk "<razón>"
  -> Después de decidir: /nexus-extract  (si operational_modeling < 1.00)
  ->                     /nexus-registry --activate  (si extract completo)

[CASO B — sin findings críticos pendientes]
  Sin bloqueantes. Pipeline puede continuar.
  -> /nexus-extract  (si operational_modeling < 1.00)
  -> /nexus-registry --activate  (si todos los flows están extraídos)
-------------------------------------------------------------------
```

**Y la anexa** (CORE §22.2 regla 5): rendirla en la terminal no basta — lo que la skill
observó se pierde con el scroll. Al cerrar, en cualquier outcome:

```
python nexus/tools/bitacora.py append --skill nexus-audit --outcome <outcome> --run-id <run_id> --archivo -
```

## Compliance (CORE §18)

- [x] Rinde la Tarjeta de Skill al architect en todo outcome (CORE §22).
- [x] Anexa esa Tarjeta a `.nexus/bitacora.md` (CORE §22.2 regla 5).
- [x] `nexus_core_version: 1.29.0` + cumple RULES.md. Lock (CORE §13).
- [x] `runtime_mode: read_only` — no genera knowledge.
- [x] `audit_dimension` y `severity` exactamente como CORE §21.
- [x] Six-hats vía `evaluation_protocol.md` — gate `six_hats_complete`.
- [x] Solo audita units modeladas; `unknown` declarado como gap (NEXUS-PRINCIPLE-001).
- [x] Reviewer pass = pasada adversarial estructurada, NO independencia (CORE §9 + 2.6).
- [x] Atomic write; `_state.yaml.backup`; Project Isolation; engram `project:<id>`.
