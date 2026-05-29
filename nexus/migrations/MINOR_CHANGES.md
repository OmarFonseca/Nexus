# NEXUS CORE — Historial de cambios MINOR

Append-only. Cada entrada documenta qué cambió en los artefactos de proyecto
al migrar a esa versión MINOR. Usado por PREPARE P.4b para el re-stamp.

---

## v1.17.0 — 2026-05-29

### Permanent Skepticism — extensión operacional del HVP (ADR-019)
- §2.3 HVP extendido: Q6 (explicación alternativa) + Q7 (zonas ciegas) para outputs de tipo Inferencia
- §2.5 nuevo: PS completo — modo Observación/Inferencia, segunda pasada adversarial,
  Phase C anti-bias, Cognitive Risk Indicators (8 señales), formulación lingüística prohibida/obligatoria
- `confidence_level` nuevo en §21.1: UNKNOWN · LOW · MEDIUM · HIGH — dimensión ortogonal
  a §4 (confidence = tipo de evidencia); obligatorio en outputs de tipo Inferencia
- §18: nueva prohibición de veredictos absolutos + omisión de Phase C en findings ≥ HIGH
- §24.2 prohibición #8: no formulación absoluta en veredictos de análisis
- §24.3 Regla 3: nueva ítem sobre formulación de veredictos

### Phase C en skills Capa K
- **nexus-fix**: Phase C antes de P.6 (Registro) — para hipótesis con severity ≥ HIGH
- **nexus-validate**: Phase C antes de Tarjeta — para hallazgos con severity ≥ HIGH
- **nexus-debug**: Phase C antes de P.2 (Cierre) — cuando outcome: confirmed y severity ≥ HIGH
- **nexus-code-review**: Phase C antes de Fase 12 (Report) — para findings CRITICAL/HIGH

### Re-stamp universal
- Actualizar `nexus_core_version: 1.17.0` en: `_state.yaml`, `coverage_ledger.yaml`,
  `flows.yaml`, todos los archivos en `registry/`

---

## v1.16.0 — 2026-05-29

### Skill nueva: nexus-rpe (Capa K, ADR-018)
- Fix Dependency Graph (FDG) — DAG donde los nodos son fixes y las aristas son precedencias
- Sort topológico → niveles de ejecución paralelos; Critical Path = subgrafo mínimo ≥40%
- 6 heurísticas con grado epistémico explícito: H1 [E] referencia, H2 [I] contención
  estructural, H3 [I] raíz→síntoma, H4 [I] cadenas de categoría, H5 [H] reconciliación,
  H6 [H] impacto en test
- Gates de valor: WARN_TRIVIAL (<3 findings) · WARN_LOW_VALUE_OVERHEAD (<8 findings)
- Scope formal: planificación técnica únicamente — no emergencias operacionales
- Reconciliación con fix_log.yaml al arrancar (re-ejecución siempre fresca)
- D9 documentado: `finding_id` en fix_log.yaml requerido para reconciliación [E/I];
  sin él → match fuzzy [H]

### Artefacto nuevo
- `.nexus/remediation_plans/<YYYYMMDD-HHmm>_plan.yaml` — plan topológico de remediación

### Cambios en skills existentes
- **nexus-fix**: campo opcional `finding_id: null` en fix_log schema (para nexus-rpe)
- **nexus-correct**: campo opcional `finding_id: null` en fix_log schema (para nexus-rpe)

### Re-stamp universal
- Actualizar `nexus_core_version: 1.16.0` en: `_state.yaml`, `coverage_ledger.yaml`,
  `flows.yaml`, todos los archivos en `registry/`

---

## v1.15.0 — 2026-05-28

### Skill nueva: nexus-code-review (Capa K, ADR-017)
- Revisión técnica adversarial — 12 fases: correctitud, código muerto/duplicado,
  lógica solapada, OOP risks, SOLID, arquitectura, rendimiento/concurrencia,
  seguridad, complejidad/mantenibilidad, comprensión inversa
- OOP risks: risk detector (no compliance checker) — detecta estado mutable expuesto,
  modelo anémico, polimorfismo faltante, constructores God, herencia profunda
- `code_quality_score` 0.0–1.0 con clasificación excellent/good/fair/poor/critical
- Output prioritization: `max_findings` (default 15/full, 5/quick) — nunca silencia CRITICAL
- Modos: `--full` (12 fases) y `--quick` (Fases 1+2+5)
- `fix_packages` accionables para `/nexus-fix` (bugs/security) y `/nexus-correct` (arquitectura/SOLID/OOP)
- Decisiones: APPROVED / APPROVED_WITH_WARNINGS / REVIEW_REQUIRED / HIGH_RISK / CRITICAL_REMEDIATION_REQUIRED
- Distinción explícita con nexus-testing: testing = reactivo post-cambio; code-review = proactivo on-demand

### Artefactos nuevos
- `.nexus/code_review_reports/<ISO>_code_review.yaml` — reporte completo por corrida
- `.nexus/quality_history/<YYYY-MM-DD>_quality.yaml` — trending de code_quality_score

### Campo nuevo en _state.yaml
- `code_quality:` — last_reviewed_at, last_run_hash, reviewed_scope, code_quality_score,
  decision, report_ref. Escrito por nexus-code-review al completar.

### Re-stamp universal
- Actualizar `nexus_core_version: 1.15.0` en: `_state.yaml`, `coverage_ledger.yaml`,
  `flows.yaml`, todos los archivos en `registry/`

### Comportamiento nuevo en skills
- **ENTRYPOINT**: muestra `code_quality_score` + trend ASCII; `⚠ code_quality stale`
  si `last_run_hash ≠ HEAD`; `view=quality` para historial; routing row code-review
- **PREPARE**: §4.1 template CLAUDE.md Regla 2 incluye code-review; Regla 3 incluye
  "No declares código como revisado sin /nexus-code-review"

### Nota operacional
- No hay cambios de schema en artefactos existentes (code_quality es sección nueva).
- Los directorios `code_review_reports/` y `quality_history/` se crean automáticamente
  en la primera ejecución de nexus-code-review.
- Proyectos existentes: el CLAUDE.md se actualizará en el próximo `/nexus-prepare`
  que llegue a READY.

---

## v1.14.0 — 2026-05-28

### Skill nueva: nexus-testing (Capa K)
- Validación adversarial post-cambio de código — 6 modos: estructural, conductual,
  regresión, contradicción, runtime, arquitectónica
- Produce `.nexus/testing_reports/<ISO>_testing.yaml`
- Decisions posibles: APPROVED / APPROVED_WITH_WARNINGS / NEEDS_REVIEW / UNSAFE /
  ROLLBACK_RECOMMENDED / INSUFFICIENT_EVIDENCE

### Re-stamp universal
- Actualizar `nexus_core_version: 1.14.0` en: `_state.yaml`, `coverage_ledger.yaml`,
  `flows.yaml`, todos los archivos en `registry/`

### Comportamiento nuevo en skills
- **ENTRYPOINT**: Fase 4 ROUTE agrega fila de routing para "fix aplicado · cambio
  terminado → /nexus-testing"
- **SENTINEL**: Fase 5 downstream_actions agrega `run_testing: recommended` cuando
  `detect_and_invalidate` — recuerda al architect correr testing post-reconciliation
- **PREPARE**: §4.1 template CLAUDE.md actualizado — Regla 2 incluye testing, Regla 3
  incluye "No declares un fix completo sin /nexus-testing"

### Nota operacional
- No hay cambios de schema en artefactos de proyecto existentes.
- La nueva skill nexus-testing escribe en `.nexus/testing_reports/` (directorio nuevo,
  se crea automáticamente en la primera ejecución).
- Proyectos existentes: el CLAUDE.md se actualizará en el próximo `/nexus-prepare`
  que llegue a READY.

---

## v1.13.0 — 2026-05-27

### Comportamiento nuevo en skills
- **PREPARE**: §4.1 genera el template CLAUDE.md canónico de CORE §24.3 — incluye tabla
  de routing por intención (§24.1) y reglas prohibidas (§24.2). Proyectos existentes
  recibirán el template actualizado en el próximo PREPARE que llegue a READY.
- **ENTRYPOINT**: Fase 4 ROUTE ahora tiene dos dimensiones — routing por intención
  (detectada de la conversación, §24.1) + routing por estado del pipeline.

### Re-stamp universal
- Actualizar `nexus_core_version: 1.13.0` en: `_state.yaml`, `coverage_ledger.yaml`,
  `flows.yaml`, todos los archivos en `registry/`

### Nota operacional
- No hay cambios de schema en artefactos de proyecto.
- Para proyectos que ya tienen `## NEXUS` en CLAUDE.md: PREPARE actualizará solo los
  contadores en la próxima ejecución — no reemplaza la sección completa.

---

## v1.12.0 — 2026-05-27

### Campo nuevo en inventory.yaml
- `totals.structural_units: N` — campo derivado computado por INVENTORY al final de cada
  corrida: `endpoint + handler + validator + plugin + feature_flag` del `totals.by_kind`.
  Es el denominador canónico para `operational_skeleton`, `operational_modeling`,
  `registry_frozen`, `audit_validated` y `stale_units_pct` (CORE §15, G1).
  No se puede desincronizar con `totals.by_kind` — es siempre un campo derivado.

### Re-stamp universal
- Actualizar `nexus_core_version: 1.12.0` en: `_state.yaml`, `coverage_ledger.yaml`,
  `flows.yaml`, todos los archivos en `registry/`

### Nota operacional
- No requiere migración de datos en proyectos existentes. INVENTORY produce el campo
  automáticamente en su próxima corrida. Hasta entonces, `structural_units` puede
  calcularse sumando `totals.by_kind` con los 5 kinds operativos.

---

## v1.11.0 — 2026-05-27

### Campo nuevo en _state.yaml
- `capa_k_work_order: []` — work orders generados por PREPARE post-CICLO; cada entry:
  `{generated_at, reconciliation_id, commands: [{cmd, description, br_ids: []}], executed: false}`
  ENTRYPOINT los muestra si `executed: false`; el architect los marca `executed: true` al correrlos.

### Re-stamp universal
- Actualizar `nexus_core_version: 1.11.0` en: `_state.yaml`, `coverage_ledger.yaml`,
  `flows.yaml`, todos los archivos en `registry/`

### Comportamiento nuevo en skills
- **VALIDATE**: nuevo modo `--brs BR-001 BR-002 ...` — valida exactamente esa lista de BRs;
  salta pre-clasificación completa; ideal para work orders post-CICLO; persiste en validation.yaml
- **PREPARE**: al cerrar una reconciliation entry en MODO CICLO, genera un bloque
  "Capa K work order" con comandos exactos (`/nexus-validate --brs ...`) si hay BRs impactadas;
  persiste en `_state.yaml#capa_k_work_order`
- **ENTRYPOINT**: si existe `_state.yaml#capa_k_work_order` con items `executed: false` →
  muestra bloque prominente con los comandos pendientes; los agrega como acciones en ROUTE

---

## v1.10.0 — 2026-05-27

### Campo nuevo en project_profile.yaml
- `scope_exclusions: []` — lista de módulos excluidos del modelado (CORE §10.8)
  - Cada entry: `id, path_patterns | modules, reason, declared_by, confirmed_at, applies_to, note`
  - `declared_by: discover_proposal` → propuesta sin confirmar; `architect_confirmed` → efectiva
  - Solo entradas `architect_confirmed` son respetadas por MAP y SENTINEL

### Campo nuevo en operational_map.yaml
- `scope_excluded: [{unit_id, module, reason: <excl_id>}]` — endpoints excluidos del scope
  (distintos de `disconnected` — son exclusiones conscientes)
- `endpoint_reconciliation[]` ahora acepta `scope_excluded` como bucket válido

### Re-stamp universal
- Actualizar `nexus_core_version: 1.11.0` en: `_state.yaml`, `coverage_ledger.yaml`,
  `flows.yaml`, todos los archivos en `registry/`

### Comportamiento nuevo en skills
- **DISCOVER**: Fase 5b propone exclusiones automáticas (100% support/test, generated, deprecated);
  Profile Review Session incluye revisión de scope; al approve → `declared_by: architect_confirmed`
- **MAP**: P.3b carga exclusiones; Fase 1 filtra unidades excluidas; Fase 4.1b las cuenta
  como `scope_excluded` (no `disconnected`); denominadores de coverage excluyen estas unidades
- **SENTINEL**: Fase 1.0 carga exclusiones; Fase 2 clasifica cambios en módulos excluidos
  como `change_type: out_of_scope` sin derivar impact_set; si todos los cambios son
  out_of_scope → no se abre reconciliation entry
- **ENTRYPOINT**: muestra `⚙ Scope parcial: N módulos excluidos` si existen exclusiones
  confirmadas; nota de cobertura explica denominador honesto

---

## v1.9.0 — 2026-05-27

### Campos nuevos en _state.yaml (bajo reconciliation[])

Cada entrada de reconciliación ahora tiene el schema completo (CORE §10.7):
- `status: open | completed | abandoned` — ciclo de vida formal
- `opened_at: ISO-8601` — timestamp de apertura (retroactivo: si falta, PREPARE lo infiere)
- `opened_by: nexus-sentinel` — quién abrió la entry
- `closed_at: ISO-8601 | null`
- `closed_by: nexus-prepare | nexus-correct | architect | null`
- `resolution_summary: string | null`
- `fix_refs: [FIX-IDs]` — fixes que contribuyeron al cierre
- Cada entry de `pending_steps[]` ahora incluye:
  - `status: pending | resolved`
  - `resolved_at: ISO-8601 | null`
  - `resolved_by: nexus-prepare | nexus-correct | null`

### Campo nuevo en fix_log.yaml (por fix)
- `reconciliation_refs: [REC-IDs]` — entradas de reconciliación que este fix contribuyó a cerrar

### Re-stamp universal
- Actualizar `nexus_core_version: 1.9.0` en: `_state.yaml`, `coverage_ledger.yaml`,
  `flows.yaml`, todos los archivos en `registry/`
- Migración de entradas en `_state.yaml#reconciliation[]`: PREPARE P.4b agrega los campos
  faltantes del schema §10.7 con valores inferidos o null en la primera ejecución.

### Comportamiento nuevo en skills
- **PREPARE**: MODO CICLO marca cada step `resolved` al completarlo; cierra formalmente
  la entry con `status: completed + closed_at + closed_by + resolution_summary` al
  resolver el último step
- **CORRECT**: P.4b — tras validación exitosa, busca entradas `open` cuyo step-scope
  cubre el fix; marca esos steps `resolved`; cierra la entry si todos quedan resolved;
  registra `reconciliation_refs` en fix_log.yaml
- **ENTRYPOINT**: `knowledge_debt_score` filtra solo `status: open`; muestra
  `✓ N reconciliaciones cerradas (last 7d)` como señal positiva de progreso

---

## v1.8.0 — 2026-05-26

### Campo nuevo en validation.yaml (por BR)
- `architect_verified: bool` — solo `true` si el architect eligió `[v]` en VALIDATE
- `architect_verified_at: ISO-8601` — timestamp de la verificación
- `architect_verified_note: string` — contra qué evidencia se verificó

### Campo nuevo en _state.yaml (bajo knowledge_layer.validate)
- `architect_verified_brs: [BR-IDs]` — índice de BRs con verificación humana activa.
  Escrito por VALIDATE. Limpiado por SENTINEL cuando esos BRs quedan stale.

### Campo nuevo en _state.yaml (bajo pipeline.audit)
- `pipeline.audit.last_run: ISO-8601` — escrito por AUDIT al completar (S-05)
- `pipeline.audit.last_run_hash: string` — git HEAD hash en el momento del AUDIT

### Re-stamp universal
- Actualizar `nexus_core_version: 1.8.0` en: `_state.yaml`, `coverage_ledger.yaml`,
  `flows.yaml`, todos los archivos en `registry/`

### Comportamiento nuevo en skills
- **VALIDATE**: nueva opción `[v] verificado` en P.3.2 + `--verify <BR-ID>` shortcut;
  escribe `architect_verified: true` en validation.yaml + actualiza `architect_verified_brs`
- **SENTINEL**: al stalar BRs, registra `previously_architect_verified_staled` en el
  drift_event; limpia el índice `architect_verified_brs` de _state.yaml
- **AUDIT**: escribe `pipeline.audit.last_run` al completar (S-05)
- **ENTRYPOINT**: muestra `⚠ AUDIT stale` si `audit.last_run` null o >14 días (S-05);
  muestra count de BRs `architect_verified` si > 0

---

## v1.7.0 — 2026-05-26

### Cambios en registry/business_rules.yaml
- Cada BR puede declarar campos nuevos (opcionales):
  ```yaml
  depends_on: []           # [BR-IDs] cuya semántica este BR asume como válida
  precondition_of: []      # [BR-IDs] cuya validez depende de este BR
  history: []              # registro append-only de versiones anteriores
  ```
- Cuando un BR se modifica: REGISTRY agrega automáticamente entrada `history[]`:
  ```yaml
  history:
    - version: "<prev_semantic_version>"
      rule_version: <prev_rule_version>
      changed_at: "<ISO-8601>"
      repo_hash: "<HEAD>"
      changed_by: "nexus-registry (<motivo>)"
      prev_description: "<primeros 200 chars>"
      prev_confidence: <level>
  ```

### Cambios en coverage_ledger.yaml (BRs con evidence)
- `evidence` debe ser **lista YAML** (sequence), nunca mapping directo:
  - Correcto: `evidence: [{file: path/to/file.py, line_start: 10, line_end: 20}]`
  - No-compliant: `evidence: {file: path/to/file.py, line_start: 10}` (CORE §8 M3)
- HEALTH detecta BRs con evidence como mapping y los reporta como `evidence_schema_non_compliant` (critical)

### Artefacto nuevo
- `drift_history/<YYYY-MM-DD>_debt.yaml`: creado por SENTINEL en cada corrida
  ```yaml
  date: <ISO-8601>
  repo_hash: <HEAD>
  knowledge_debt_score: <int>
  classification: healthy | elevated | degrading | critical_debt
  components: {reconciliation_weight, stale_pct_contrib, queue_age_contrib}
  ```

### Re-stamp universal
- Actualizar `nexus_core_version: 1.7.0` en: `_state.yaml`, `coverage_ledger.yaml`,
  `flows.yaml`, todos los archivos en `registry/`

### Comportamiento nuevo en skills
- **SENTINEL**: computa `impact_set_logical` via `depends_on`/`precondition_of` (depth-1); almacena `knowledge_debt_score` en `drift_history/`
- **REGISTRY**: sugiere `depends_on`/`precondition_of` para BRs con blast_radius:system_wide; registra `history[]` al modificar BRs
- **AUDIT**: Fase 6.5 — test coverage binding (clasifica flows como covered/partial/untested); Fase 7.5 — adversarial review para flows modeled_confident
- **ENTRYPOINT**: muestra `knowledge_debt_score` + trend ASCII en dashboard; `view=debt` para historial completo; `test_coverage` summary en la sección de coverage
- **HEALTH**: verifica evidence schema conformance (CORE §8)

---

## v1.6.0 — 2026-05-26

### Cambios en _state.yaml
- `decisions:` → reemplazar por `decision_log_ref: .nexus/_decision_log.yaml`
- Agregar sección `external_artifacts: []` (inicialmente vacía si no hay artefactos extra-pipeline)

### Artefacto nuevo
- `_decision_log.yaml`: crear con las decisions existentes de `_state.yaml`. Schema:
  ```yaml
  schema_version: 1
  artifact_type: decision_log
  nexus_core_version: 1.6.0
  project_id: <project_id de _state.yaml>
  last_updated: <timestamp de migración>
  repo_hash_at_update: <HEAD hash>
  decisions: <copiar decisions[] de _state.yaml>
  ```

### Cambios en coverage_ledger.yaml
- Re-stamp `nexus_core_version` a 1.6.0
- Agregar comentario operacional sobre el ciclo de vida de `understanding` (opcional)

### Re-stamp universal
- Actualizar `nexus_core_version: 1.6.0` en: `_state.yaml`, `coverage_ledger.yaml`,
  `flows.yaml`, todos los archivos en `registry/`

### Comportamiento nuevo en skills
- **SENTINEL**: detecta `external_artifacts` stale cuando sus `source_files` cambian
- **ENTRYPOINT**: muestra `--view=decisions` desde `_decision_log.yaml`
- **ENTRYPOINT**: muestra aviso MINOR migration si version mismatch detectado
- **VALIDATE / FIX**: aplican sparse loading del registry (blast_radius:system_wide primero)

---

## v1.5.0 — 2026-05-19

### Cambios en nexus-entrypoint
- Nuevas vistas: `view=graph` (Mermaid inline) e `--impact=<node_id>` (análisis de impacto)
- Nuevos inputs: `threshold`, `all_flows`

### Cambios en nexus-prepare
- Gate §4.1: CLAUDE.md Knowledge-First (propose_confirm al llegar a READY)

### Re-stamp universal
- Actualizar `nexus_core_version: 1.5.0` en todos los artefactos del proyecto

---

## v1.4.0 — 2026-05-19

### Cambios en _state.yaml
- Agregar `deletion_proposals: []` si no existe

### Re-stamp universal
- Actualizar `nexus_core_version: 1.4.0`

---

## v1.3.0 — 2026-05-19

### Cambios en _state.yaml
- Agregar `resolution: null` si no existe

### Re-stamp universal
- Actualizar `nexus_core_version: 1.3.0`

---

## v1.2.0 — 2026-05-19

### Cambios en _state.yaml
- Agregar `knowledge_layer: null` si no existe
- Agregar `sentinel_pending: null` si no existe

### Re-stamp universal
- Actualizar `nexus_core_version: 1.2.0`

---

## v1.1.0 — 2026-05-19

### Cambios en project_profile.yaml
- Agregar `stack_profiles: []` si no existe

### Re-stamp universal
- Actualizar `nexus_core_version: 1.1.0`
