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


## Changelog historico del frontmatter de CORE (movido en v1.21.0 - anti-acrecion)

- minor_1_1_0: "Stack Profiles + NEXUS-INV-006 (agnosticismo de stack) + §10.5 re-ejecución mínima"
- minor_1_2_0: "Capa K formalizada — §1 (capa K), §7.1 (contrato de skill interactiva), §11 (Capa K fuera de orquestación), §16.2 (las 4 skills), §6.4 (knowledge_layer, sentinel_pending); enums §21: verification_status, pending_reason, runtime_mode:interactive; bloque endpoint_reconciliation en operational_map (§S-03); artefactos de la Capa K en §5"
- minor_1_3_0: "Ciclo cerrado de corrección (ADR-013) — flujo MODO RESOLUCIÓN ejecutado por FIX, modo apply de CORRECT; §6.4 resolution, §7.1 executes + code_modification, §11 revisado, §21.2 request_kind + delivery_mode"
- minor_1_4_0: "Política de acciones destructivas (ADR-015) — §18.1 contrato de acciones destructivas, NEXUS-INV-007 (no_autonomous_destruction), scope_limits[deletion+git_actions] en §7/§7.1, §6.4 deletion_proposals, §21.2 enums commit_actor+deletion_proposal_status; RULES.md normativo de reglas"
- minor_1_5_0: "Vista de grafo + impacto (ADR-016) — nexus-entrypoint: §2.5 view=graph (Mermaid inline, inputs threshold/all_flows), §2.6 --impact algorithm (6 pasos: normalizar/flows/dependientes/riesgo/archivos/emitir); nexus-prepare: §4.1 CLAUDE.md Knowledge-First gate (propose_confirm, idempotente); CORE §5 docs category cubre CLAUDE.md"
- minor_1_6_0: "5 correcciones estructurales — §5 _decision_log.yaml (P-005); §6.4 decision_log_ref + external_artifacts (P-004, P-005); §15 ciclo de vida de understanding por EXTRACT (P-003); §15.1 Sparse Registry Loading Protocol (P-002); §19 re-stamp de artefactos en migración MINOR (P-001); §21.1 external_artifact_kind"
- minor_1_7_0: "6 mejoras arquitectónicas — §8 evidence schema enforced como lista (M3); §10.1 impact_set lógico vía depends_on/precondition_of (M1); §15 dimensión test_coverage informacional (M4); §15.3 knowledge_debt_score fórmula (M5); §15.4 BR dependency graph + history protocol (M1+M2); §21.2 br_dependency_status + test_coverage_status"
- minor_1_8_0: "2 mejoras de integridad — §4.2 architect_verified: capa de confianza humana fuera del LLM (G2); §6.4 pipeline.audit.last_run + S-05 freshness warning en ENTRYPOINT (G5)"
- minor_1_9_0: "Reconciliation closed-loop (G6) — §10.7 lifecycle formal de entradas (open/completed/abandoned + step schema); PREPARE cierra entries con status/closed_at/resolution_summary; CORRECT linkea fixes a reconciliation vía reconciliation_refs; §15.3 knowledge_debt_score filtra solo status: open; §21.2 reconciliation_status enum"
- minor_1_10_0: "Scope boundaries (G3) — §10.8 scope_exclusions formales en project_profile (declared_by: discover_proposal | architect_confirmed); DISCOVER Fase 5b propone exclusiones; MAP cuenta excluidos como scope_excluded (no disconnected); SENTINEL clasifica out_of_scope sin impact derivation; ENTRYPOINT denominator honesto; §21.2 scope_exclusion_reason enum"
- minor_1_11_0: "Batch Capa K (G7) — VALIDATE --brs <list> para validar BRs específicas post-CICLO; PREPARE genera Capa K work order al cerrar reconciliation; work order persiste en _state.yaml#capa_k_work_order; ENTRYPOINT muestra work orders pendientes en dashboard"
- minor_1_12_0: "Coverage denominator explícito (G1) — §15 denominator canónico por dimensión; §15.3 stale_units_pct usa inventory.yaml#totals.structural_units; coverage_ledger.contract §7 tabla de denominadores; inventory.yaml#totals.structural_units campo derivado"
- minor_1_13_0: "NEXUS en conversación activa (§24) — routing normativo por intención; PREPARE §4.1 template CLAUDE.md explícito y directivo; ENTRYPOINT ROUTE intent-based; tabla §24.1 canonical skill triggers"
- minor_1_14_0: "NEXUS-TESTING (Capa K) — validación adversarial post-cambio; 6 modos de validación (estructural, conductual, regresión, contradicción, runtime, arquitectónica); decision: APPROVED/APPROVED_WITH_WARNINGS/NEEDS_REVIEW/UNSAFE/ROLLBACK_RECOMMENDED/INSUFFICIENT_EVIDENCE; §24.1/§24.2/§24.3 actualizados para forzar /nexus-testing después de cambios de código; testing_reports/ en §5"
- minor_1_15_0: "NEXUS-CODE-REVIEW (Capa K, ADR-017) — revisión técnica adversarial; 12 fases (correctitud, código muerto/duplicado, lógica solapada, OOP risks, SOLID, arquitectura, rendimiento/concurrencia, seguridad, complejidad/mantenibilidad, comprensión inversa); code_quality_score 0.0–1.0; output prioritization max_findings; fix_packages para /nexus-fix y /nexus-correct; decision: APPROVED/APPROVED_WITH_WARNINGS/REVIEW_REQUIRED/HIGH_RISK/CRITICAL_REMEDIATION_REQUIRED; code_review_reports/ + quality_history/ en §5; _state.yaml#code_quality en §6.4; §24.1/§24.2/§24.3 actualizados"
- minor_1_16_0: "NEXUS-RPE (Capa K, ADR-018) — Fix Dependency Graph (FDG) + sort topológico; 6 heurísticas H1-H6 con grado epistémico [E/I/H] explícito; Critical Path = subgrafo mínimo que desbloquea ≥40% de fixes; gates de valor WARN_TRIVIAL (<3) + WARN_LOW_VALUE_OVERHEAD (<8); reconciliación con fix_log.yaml; remediation_plans/ en §5; §16.2 actualizado (18 skills, 8 Capa K); §24.1 fila RPE; nexus-fix + nexus-correct: campo finding_id opcional en fix_log schema (D9)"
- minor_1_17_0: "Permanent Skepticism (ADR-019) — extensión operacional del HVP: §2.3 gate extendido con Q6+Q7; §2.5 nuevo (modo Observación/Inferencia, segunda pasada adversarial, Phase C anti-bias, Cognitive Risk Indicators, formulación lingüística prohibida); §21.1 confidence_level (UNKNOWN·LOW·MEDIUM·HIGH) como dimensión ortogonal a §4; §18 prohibición de veredictos absolutos; Phase C en nexus-fix + nexus-validate + nexus-debug + nexus-code-review"
- minor_1_18_0: "Garantía Honesta (ADR-020) — §2.6 tres grados de garantía (mecánica·cognitiva·externa) + §3 carve-out de test efímero; D1 MAP/EXTRACT honestos · D2 AUDIT reviewer=adversarial-no-independencia · D3 SENTINEL fail-safe · D4 check post-apply Capa K + autoridad test efímero · D5 HEALTH efficacy probe; encoding_utf8_clean=informational (mojibake lossy)"

## v1.21.0 - Consolidacion post-auditoria F5 (2026-06-10)

Ver entrada minor_1_21_0 en CORE.md. Items: F1 SS7/SS11, F2 enumeraciones Capa K,
F4 Q6/Q7 gateados, F5 changelog, F6 template §24.3->prepare, F8 §24.2.6, F9 SS2.6.5->ADR-020,
F10 lock staleness, F11/F16/F17/F18 menores, T1 restauracion mojibake X2 + regla ASCII §19,
T5 sesion-cache, ruta fix_packages->nexus-fix, firma mojibake HEALTH ampliada,
anti-fabricacion IDs §8, senales S1-S6 en §10.3. Los items con experimento pendiente
(six-hats condicional en AUDIT, reviewer_pass condicional SS9, nucleo TESTING, consulta
read-only §24.2.5) NO entraron - esperan E1/E2/E3/E4.

## v1.22.0 - Eje B: modo bootstrap greenfield (2026-06-15)

ADR-021. NEXUS gana la direccion inversa (reglas->arquitectura->codigo) para proyectos
greenfield, donde no hay codigo del cual derivar. 3 skills Capa K nuevas, encadenadas
(fuera del pipeline orquestado, §11):

- nexus-refine-hu  - intake greenfield: toma una HU (Jira o texto) y extrae reglas
  candidatas (HIPOTESIS, BR-cand-NNN), ACs, glosario, gaps. Raiz (requires: []). Su valor
  unico es detectar ambiguedad/huecos, no extraer. Shadow -> .nexus_preview/bootstrap/refined/.
- nexus-rule-validator - el gate adversarial: juzga los candidatos con six-hats
  (evaluation_protocol.md) - ambiguedad, no-testeabilidad, contradiccion, huecos, conflicto
  canonico. Verdicto pass|reject|needs_architect. Hogar concreto del aparato adversarial
  siempre-activo del bootstrap (resuelve el "Fase C mal archivada": sin codigo-verdad, §2.5
  no se gatea, esta siempre activo). requires: [nexus-refine-hu].
- nexus-bootstrap  - genesis del .nexus/: siembra el SEED (registry de intent-BRs, glosario,
  ADRs, arquitectura propuesta, flows de dominio) desde el set validado. requires:
  [nexus-rule-validator]. Escribe SOLO a .nexus_preview/bootstrap/seed/ (Capa K interactiva,
  §7 no escribe canonico); PREPARE promueve el seed a la raiz .nexus/ (§9).

Cambios de CORE (contrato):
- §8 - segunda excepcion a file:line: intent-BRs de bootstrap citan source: validated_rule +
  origin: bootstrap_intent, son CONDICIONAL + verification_status: pending (intencion, no verdad,
  §2.6). El loop de mantenimiento (inventory->extract->SENTINEL) las reconcilia contra el codigo.
- §6.4 + §21.1 - enum framework-wide project_mode: bootstrap | maintenance. nexus-bootstrap lo
  siembra; nexus-inventory transiciona a maintenance al detectar codigo real.
- §16.1 desambiguado: inventory "crea el *directorio* .nexus/" (no el bootstrap semantico que
  ADR-004 absorbio - ese era un mkdir; nexus-bootstrap es genesis semantico, distinto).
- §1/§5/§11/§15.2/§16.2/§24.1 + routing en nexus-prepare: conteos 10->13 Capa K, 20->23
  canonical, familia 22->25 SKILL.md; fila bootstrap; cadena de routing greenfield.

Infra de sesion (no-skill):
- tools/gen_skill_diagram.py - genera un diagrama de flujo HTML estatico (sin Mermaid/JS/CDN)
  desde el inventario de skills, determinista, con firma embebida. HEALTH lo audita
  (skill_diagram_current, detect-and-propose, read-only); el pre-commit lo auto-regenera y
  stagea cuando el inventario cambia (check-consistency C6).
- tools/token_audit.py - medicion read-only de tokens sobre los transcripts JSONL
  (input/output/cache, atribucion por skill/MCP/hook). Hallazgo: el costo es contexto-por-turno,
  no generacion; NEXUS no es el driver de tokens -> nexus-context-budget descartado con evidencia.

Preguntas abiertas (ADR-021, a resolver en el primer greenfield real): R5 ciclo de vida del
ID intent-BR vs extract; R6 schema-compat del seed con flows.yaml/architecture.yaml del pipeline.

## v1.23.0 - nexus-impact + nexus-trace (file-level) (2026-06-15)

2 skills Capa K nuevas, read-only, file-level. NO agregan conocimiento: son queries/vistas on-demand
sobre datos que NEXUS ya tiene. Capa K 13->15, canonical 23->25 (familia 25->27 SKILL.md).

- nexus-impact - blast radius on-demand. Reusa el motor §10.1 (impact_set_physical + logical + tiering
  por rango de linea) - el MISMO que SENTINEL - pero read-only, sobre un cambio hipotetico/propuesto,
  SIN invalidar el ledger. Hermano de planeamiento del SENTINEL reactivo. Declara gaps (E1 §10.5.1) y
  granularidad file-level.
- nexus-trace - trazabilidad BR<->codigo<->test. Ensambla evidencia §8 (file:line) + test_coverage §21.2
  + deps §15.4 (depends_on/precondition_of) en una vista. Operacionaliza la trazabilidad de B2.

CORE sync: §1 tabla, §5 conteo, §11 lista Capa K, §15.2, §16.2 (2 filas), §24.1 routing (impact + trace);
+ prepare routing + health conteos. Sin enums ni cambios de contrato (aditivo puro).

Decision #1 (analizada): impact como (a) skill propia, NO (b) modo de SENTINEL. (b) ensuciaba el
contrato de SENTINEL (runtime_mode governance != read_only; role executor != reviewer; layer 3 != K;
intencion reactiva != proactiva) y su 'ahorro de duplicacion' era ilusorio (el motor §10.1 es de CORE,
ambas skills lo citan, no es codigo privado de SENTINEL).

CONTEXTO - grafo call-level ARCHIVADO con evidencia: se evaluo CodeGraphContext (CGC) como keystone
para impact/trace call-level. Smoke-test: CGC instala+indexa, pero la atribucion de call-edges es
incompleta/incorrecta (calls al scope <module>) y SCIP no engancha ni instalando scip-python. Sumado a
que el frente de tokens del grafo ya estaba muerto (medicion del token-audit), el grafo no es base
confiable para impact (falso-safe) -> archivado (ver DESIGN_grafo-keystone.md §0). impact/trace
file-level es el pivot honesto: menos preciso que call-level pero sin falso-safe ni dependencia externa.

---

## v1.24.0 - Reconciliacion intent-BR <-> codigo (eje B, cierre ADR-021 R5/R6) (2026-06-16)

Formaliza el mecanismo que Wave 7 (testbed_oracle, transicion bootstrap->maintenance) hallo
NO-especificado: la reconciliacion de intent-BRs sembradas contra el codigo real corria por
Knowledge-First cognitivo, sin dueno ni contrato. Aditivo puro - sin skill nueva (REGISTRY es el
dueno natural del ciclo de vida del BR), catalogo 25/27 intacto.

- Dueno = REGISTRY: nueva fase 'Intent Reconciliation Pass' (§10.9). Corre al activarse REGISTRY en un
  proyecto project_mode: maintenance con intent-BRs (origin: bootstrap_intent) presentes. Es el ejecutor
  real de RECONCILE-bootstrap-intent-001 que agenda INVENTORY. Matchea cada intent-BR por cobertura
  semantica contra las candidatas de EXTRACT (Inferencia -> gate HVP, confidence_level, Phase C).
- Verdicto intent_reconciliation_verdict (enum nuevo §21.2): confirmed (conserva BR-NNN, +evidence
  file:line, CONDICIONAL->EXPLICITA in-place) · confirmed_partial · drift (NO promueve, pending_reasons
  += intent_code_drift, regla real -> candidata separada con conflicts_with) · not_implemented
  (pending_reasons += intent_unimplemented, deuda visible, no se borra Regla 7) · no_intent.
- Anti-duplicacion garantizada por contrato (cierra R5): confirmed actualiza el ID existente; solo
  drift/no_intent crean IDs nuevos. Honestidad fail-safe (§2.6): confirmed exige file:line; match
  ambiguo -> not_implemented/escala, nunca confirmed.
- SENTINEL: aclarado fuera de scope de la reconciliacion inicial (su impact_set keyea por evidence.file;
  los intent-BRs no lo tienen). Retoma tracking recien post-promocion a EXPLICITA.
- flows.yaml dos generaciones (cierra R6): seccion canonica intent_flows (lista, verbatim del seed) +
  flows.<slug>.reconciles_intent_flow + intent_flows[].reconciliation_status. EXTRACT mueve los
  flujos-lista del seed ahi en la 1ra corrida maintenance (formaliza la extension ad-hoc de Wave 7).
  DISCOVER reconcilia architecture.yaml por supersesion semantica (proposed_* como hipotesis), no merge.
- Enums: intent_reconciliation_verdict (nuevo); pending_reason += intent_code_drift, intent_unimplemented;
  reconciliation_step += reconcile_intent_brs (owner += registry).

CORE sync: §8 (owner REGISTRY + exige file:line), §2.6 (corolario fail-safe), §10.7 (step), §10.9 (nuevo),
§21.2 (3 enums), §5 (nota intent_flows). Skills: registry (Intent Reconciliation Pass), inventory (P.4
referencia corregida), extract (intent_flows contractual), sentinel (aclaracion), bootstrap (nota
downstream). Verificado re-corriendo el loop de Wave 7 sobre salas-greenfield.

### Re-stamp universal
- Actualizar nexus_core_version: 1.24.0 en: _state.yaml, coverage_ledger.yaml, flows.yaml, todos los
  archivos en registry/.

---

## v1.25.0 - El ambiente es configuracion (NEXUS-PRINCIPLE-002) (2026-07-15)

Eleva al framework el principio anti Branch-by-Environment que hasta ahora vivia atrapado en el
CLAUDE.md de un proyecto (caso real: 3 ramas por ambiente sincronizadas a mano + config sin fuente
unica -> deploys divergentes). Aditivo puro - sin skill nueva, sin cambio de schema en audit.yaml,
catalogo de skills intacto.

- Canonico = CORE §2.7 (NEXUS-PRINCIPLE-002): el ambiente es configuracion, no una rama ni una
  bifurcacion de codigo. Un trunk; variacion por ambiente en contratos de config externos + flags
  que nacen apagadas; build-once deploy-many; la divergencia de ambiente se detecta y se adopta por
  decision explicita. Limite honesto declarado: NEXUS ve el repo, no lo desplegado.
- Deteccion = AUDIT Fase 5.5 (Environment Topology Check): (1) ramas env-like divergentes via
  git branch -r + rev-list -> finding riesgo_operacional critical "Branch-by-Environment";
  (2) condicionales de ambiente en logica -> important; (3) valores por ambiente hardcodeados ->
  important. Read-only; sin senales = silencio. Sin cambio de schema (dimension existente).
- Herencia = CORE §24.2 item 9 + bullet en Regla 3 del template (prepare §4.1, sync B4): prohibido
  introducir variacion por ambiente en ramas o condicionales de codigo.
- Vocabulario: "divergencia de ambiente" en el Glosario de CORE - explicitamente distinguida de
  drift (SENTINEL: conocimiento vs codigo) y de la dimension drift de audit (doc vs codigo).
- Vigilancia: fila candidata en hooks/PROMOTION.md (futuro leak guard PreToolUse).
- framework_coupling.md: fila B11 nueva - el enunciado §2.7 tiene 4 puntos de operacionalizacion
  acoplados (audit 5.5, §24.2.9, template Regla 3, PROMOTION).

Fuentes canonicas (verificadas 2026-07-15): trunkbaseddevelopment.com · 12factor.net/config
(factor III) · Kapelonis, "Stop Using Branches for Deploying to Different GitOps Environments".

CORE sync: §1.1 (puntero en fila Configuracion del UOM), §2.7 (nuevo), §24.2 (item 9), Glosario
(divergencia de ambiente). Skills: audit (Fase 5.5), prepare (template Regla 3).

### Re-stamp universal
- Actualizar nexus_core_version: 1.25.0 en: _state.yaml, coverage_ledger.yaml, flows.yaml, todos los
  archivos en registry/ (lo ejecuta PREPARE P.4b al alcanzar READY en cada proyecto).

## v1.26.0 — la cadena de confianza deja de apoyarse en promesas opcionales

Tres decisiones del architect (2026-08-18) sobre hallazgos abiertos desde AUDIT-2026-06-05.
Las tres son aditivas y backward compatible: los artefactos existentes siguen parseando y las
obligaciones aplican de aca en adelante.

### 1. architect_verified obligatorio para blast_radius: system_wide (H11 / decision 0.2)
CORE §4.2 declaraba este flag "la unica tierra externa" del sistema — lo unico que no es un
LLM validando a otro LLM — pero era opcional: un proyecto podia llegar a READY con CERO reglas
verificadas por un humano. Ahora es obligatorio para las `system_wide`, no para todas.
Acotado a proposito: exigirlo en todas frenaria cualquier registry grande, y el costo de
equivocarse no es parejo — §15.2 carga las `system_wide` SIEMPRE en toda skill de Capa K, asi
que una mal inferida contamina cada analisis posterior que la use como ancla.
NO bloquea el pipeline (REGISTRY no puede asignar el flag); CALIFICA el READY.
CORE sync: §4.2. Skills: validate (Tier 0 nuevo, separado y primero), prepare (segunda
cualificacion del READY).

### 2. REGISTRY verifica el ancla antes de congelar (confianza heredada)
REGISTRY promovia a contrato confiando en la etiqueta [E]/[I] de EXTRACT, y esa confianza
estaba mitigada SOLO por architect_verified — el flag que era opcional. Las dos puntas del
mismo hueco, por eso se cierran juntas. Ahora, antes de aplicar la tabla de promocion,
verifica mecanicamente que la evidencia siga viva: el file:line resuelve y el excerpt
coincide. No re-hace el juicio de EXTRACT (seria duplicar trabajo caro sin mejor informacion);
comprueba que el punto de apoyo no se movio. Ancla podrida -> pending con
`evidence_anchor_rotted`, no active.
CORE sync: §21.2 (pending_reason nuevo). Skills: registry (gate del ancla).

### 3. CORRECT propone, SENTINEL confirma (H19)
CORRECT es Capa K y queda fuera de los cinco mecanismos de integridad de cadena (§11) por
diseno, pero marcaba `resolved` los pending_steps y cerraba entradas de reconciliacion con
`closed_by: nexus-correct`: la misma skill que escribe el codigo declaraba saldada la deuda de
conocimiento que ese codigo genero. Juez y parte sobre un artefacto de gobernanza del pipeline.
Ahora CORRECT marca `candidate_resolved` con `candidate_evidence`, y SENTINEL —que ya corre
despues, ya tiene autoridad exclusiva sobre el ledger y ya derivo el impact_set— confirma o
devuelve a pending. No agrega un paso al flujo; le quita a CORRECT la ultima palabra sobre su
propio trabajo. Un rechazo NO es un error del fix: es informacion de que no cubria lo que se creyo.
`knowledge_debt_score` cuenta `candidate_resolved` como deuda ABIERTA — proponer no es saldar.
CORE sync: §10.7 (reglas 2 y 3). Contrato: reconciliation.contract.md (estado nuevo, closed_by
sin nexus-correct, tabla de consumidores). Skills: correct (P.4b), sentinel (Fase 5b nueva).

### Re-stamp universal
- Actualizar nexus_core_version: 1.26.0 en: _state.yaml, coverage_ledger.yaml, flows.yaml, todos los
  archivos en registry/ (lo ejecuta PREPARE P.4b al alcanzar READY en cada proyecto).

## v1.27.0 — el conocimiento sale del .gitignore

INV-004 se REFORMULA (no se deroga). Pedido del architect al preparar la adopcion por el
equipo: "si el objetivo es que el equipo lo adopte, como retomara alguien el proyecto si
nexus esta en ignore?".

El invariante obligaba a poner `.nexus/` COMPLETO en el .gitignore de todo repo cliente. El
efecto medido contra el proposito del framework: el conocimiento se quedaba en la maquina de
quien corrio el pipeline, `git clean -fd` lo borraba, y quien clonaba el repo arrancaba de
cero — re-corriendo la corrida mas cara para producir una version potencialmente divergente.
Un equipo no puede compartir lo que esta en .gitignore. La presentacion escrita para el
equipo afirmaba "el conocimiento se revisa en un PR como cualquier archivo": era FALSO.

Ahora son DOS reglas:
- SE VERSIONA (el producto): flows, registry, operational_map, project/architecture/profile,
  audit, validation (incl. architect_verified), coverage_ledger, captures, designs, builds,
  fix_log, structural_debts, drift, _state.yaml, _decision_log.yaml, reportes,
  invocations_archive/.
- SE IGNORA (estado de una persona en una sesion): .lock, _task_contract.json,
  _anchor_counter.json, _handoff.md, _plan-*.md, _parte-*.yaml, invocations.log, *.backup.

Regla mental para clasificar cualquier artefacto futuro: ¿responde "que sabemos del sistema"
o "que esta haciendo esta persona ahora"?

Asimetria deliberada: `.dockerignore` sigue excluyendo `.nexus/` COMPLETO — el conocimiento
viaja en git, nunca en la imagen. La inocuidad respecto del BUILD queda intacta.

MIGRACION NO AUTOMATICA: un repo con `.nexus/` a secas en su .gitignore (instalacion previa)
NO se migra en silencio. inventory lo reporta como decision pendiente del architect y explica
la consecuencia — cambiar que se publica en el repo de otro no es decision de una skill.

RIESGO DECLARADO: los artefactos citan codigo con file:line y llevan excerpts. En repo privado
es lo esperado; en repo publico hay que decirlo antes del primer commit. INV-005 (secret
scrubbing) pasa a ser MAS importante, no menos.

Sync: framework_invariants (INV-004), CORE §5, inventory P.5, health (check bidireccional:
un `.nexus/` a secas ahora es HALLAZGO, no cumplimiento), template de prepare §4.1,
CLAUDE.md del architect, framework_coupling B20.

### Re-stamp universal
- Actualizar nexus_core_version: 1.27.0 en: _state.yaml, coverage_ledger.yaml, flows.yaml, todos los
  archivos en registry/ (lo ejecuta PREPARE P.4b al alcanzar READY en cada proyecto).

## v1.28.0 -- INV-004 sin excepciones de caso por caso

Mismo dia que v1.27.0. El architect, al migrar el primer proyecto real, corrigio dos
excepciones que yo habia introducido en v1.27.0 por juicio propio: los respaldos de
edicion (*.bak*, *.pre_*, *.prepromo, *.orig, *.tmp) y el .nexus_preview/ shadow-mode
seguian ignorados "porque no eran señal". Instruccion literal: "todo nexus va a git,
todo nexus se quita de ignore".

Confirmado el alcance via pregunta explicita (la alternativa era revertir tambien el
estado de sesion -- .lock, task_contract, handoff, planes -- lo cual el architect
descarto: eso SIGUE ignorado, son 7 items cerrados, no una lista abierta a interpretacion).

Ahora la lista de lo ignorado es CERRADA: los 7 items de estado de sesion, punto. Todo
lo demas en .nexus/ se versiona sin excepcion, incluyendo CLAUDE.md del proyecto si
un repo lo tenia ignorado por politica propia (ajena a NEXUS).

Consecuencia practica: los 2 proyectos ya migrados bajo v1.27.0 (agents-template, adv)
quedan con un .gitignore mas estricto de lo que la doctrina actual pide -- hay que
re-aplicarles el esquema v1.28.0, no solo usarlo para los 6 restantes.

Sync: framework_invariants (INV-004), CORE §5, inventory P.5, health, CLAUDE.md del
architect, framework_coupling B25.

## v1.29.0 — el framework se mide a sí mismo

Capa de control de skills (SPEC-CONTROL-DE-SKILLS v1 + v2). Hasta aquí las 33 filas de
skills.yaml declaraban `disparos: no_computable`; NEXUS exigía evidencia y no podía
responder "¿esto se usa?" sobre sí mismo.

Lo que entra:
- `nexus/tools/skill_metrics.py`: uso real por skill leído del campo `attributionSkill`
  de los transcripts de Claude Code (sesiones, proyectos, carga en tokens; ventana de 30
  días). El hueco H-14 era de lector, no de sensor.
- `nexus/tools/verificador_runner.py`: corre el `verificador:` que las fichas de
  docs/bugs/ ya declaraban y nadie ejecutaba. Tres estados que no se colapsan: PASA /
  FALLA / NO_VERIFICABLE (rc 0 sin salida es NO_VERIFICABLE). Mata el árbol de procesos
  en el timeout; `smoke_timeout.py` lo prueba en cada máquina antes de cablearlo.
- `nexus/tools/progreso.py`: avance de una iniciativa ejecutando los verificadores de su
  plan; ningún porcentaje se escribe a mano. Plantilla `plantillas/plan-iniciativa`.
- `nexus/tools/cruce_solapes.py`: solapes declarados cruzados con uso real (activo /
  teórico).
- Hooks: `yaml_guard` (ningún pilar deja un YAML que no parsea), `iniciativa_gate` (un
  plan de nivel iniciativa no ejecuta sin L1-L3), `verificador_sessionstart` (runner
  desprendido al abrir sesión). WIRING del instalador: 12 filas.
- Parte de guardia: fichas sin verificar, huecos abiertos, skills sin uso, solapes
  activos, progreso de iniciativas, regresiones.
- Doctrina C5: un verificador se acepta con su prueba en las dos direcciones — pasa
  contra lo real y falla contra su ausencia. check-consistency C7a/C7b/C7c.
- Fichas HUECO-* con ciclo detectado → registrado → cubierto → verificado → cerrado
  (cierre por ventana de sesiones observadas, no por declaración).
- GUIA-PLAN-VIVO con dos niveles (tarea / iniciativa) y umbral vinculante.
- Retiro de `nexus-impact` y `nexus-trace` (0 usos en 401 invocaciones); la fila queda en
  skills.yaml con condición de reapertura. `nexus-rpe` NO se retira: el sensor la refutó.
- INV-004: el estado de sesión ignorado pasa de 7 a 8 items (`_verificacion.json`).

Sync: CORE, 27 SKILL.md, artefactos de gobernanza con `nexus_core_version`, skills.yaml,
framework_coupling, instaladores (WIRING + smoke), INSTALL.md, README.
