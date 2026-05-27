---
name: nexus-health
description: NEXUS meta â€” valida el framework mismo. Responde "Â¿estÃ¡ sano NEXUS, y opera consistente cross-stack?" verificando archivos del framework, inventario de skills, consistencia de vocabulario, Project Isolation, contratos de skills y cumplimiento de los 7 invariantes. Opera local (salud del framework instalado) o cross_project (detecta sobreajuste al piloto). Trigger con "/nexus-health", "estÃ¡ sano nexus", "valida el framework". Read-only â€” NO modifica el framework, NO escribe en proyectos.
---

# NEXUS-HEALTH v1.10.0 (meta â€” reviewer del framework)

> **Comply with NEXUS-CORE v1.10.0** en `~/.claude/nexus/CORE.md`. Si no es leÃ­ble â†’ halt.

HEALTH responde **una sola pregunta**: *"Â¿estÃ¡ sano NEXUS â€” y es universal?"*

Es la Ãºnica skill cuyo target es **el framework mismo**, no un proyecto. Fusiona lo que
serÃ­a doctor (salud) + probe (universalidad). Es el contrato de honestidad del
framework: si HEALTH dice HEALTHY, podÃ©s confiar que NEXUS no miente en sus propios
checks. Su read-only-ness es lo que la hace confiable.

## nexus_contract

```yaml
nexus_core_version: 1.10.0
skill_name: nexus-health
layer: meta
runtime_mode: read_only
role: meta
requires: []                                   # meta â€” no depende del pipeline de proyecto
produces:
  - ~/.claude/nexus/health_reports/health-<run_id>.yaml      # modo local
  - ~/.claude/nexus/probe_history/probe-<run_id>.yaml        # modo cross_project
inputs:
  mode: {required: false, default: local}      # local | cross_project | both
  target_project: {required: false}            # cross_project: repo no-piloto como banco
  fix_suggestions: {required: false, default: true}
exit_gates:
  - mode_determined: true
  - framework_files_checked: true
  - skills_inventory_checked: true
  - vocabulary_consistency_verified: true
  - project_isolation_verified: true
  - anti_acretion_check_passed: true
  - cross_skill_contract_validated: true
  - stack_profiles_validated: true              # registry de perfiles parsea + cumple contrato
  - invariants_compliance_checked: true
  - rules_document_verified: true
  - atomic_write_succeeded: true
objective_check:
  - rule: verdict_derivable_from_rules
    check: "verdict matches verdict_rules thresholds applied to issue counts"
    severity_if_fail: critical
  - rule: every_skill_checked
    check: "skills block has an entry for each skill found via ls ~/.claude/skills/nexus-*/SKILL.md (count dinÃ¡mico)"
    severity_if_fail: critical
  - rule: all_invariants_validated
    check: "invariants_compliance block has an entry for each of the 7 NEXUS-INVs"
    severity_if_fail: critical
  - rule: pipeline_skills_declare_destruction_contract
    check: "every SKILL.md (pipeline + Capa K) scope_limits declara deletion: propose_only + git_actions: {commit: gated, push: forbidden} (NEXUS-INV-007)"
    severity_if_fail: critical
  - rule: rules_document_consistent
    check: "RULES.md existe en ~/.claude/nexus/ y sus reglas R-01..R-11 son consistentes con CORE.md Â§18 + Â§18.1"
    severity_if_fail: important
  - rule: no_language_hardcoding_in_skills
    check: "ningÃºn nexus-*.SKILL.md contiene patrones de detecciÃ³n de un lenguaje hardcodeados (NEXUS-INV-006)"
    severity_if_fail: important
  - rule: pipeline_skills_declare_objective_check
    check: "every pipeline SKILL.md (layer âˆˆ {1,2,2-rev,3,meta}) has an objective_check block with >= 3 rules"
    severity_if_fail: critical
  - rule: capa_k_skills_declare_7_1_contract
    check: "every Capa K SKILL.md (layer: K) declara el contrato Â§7.1: runtime_mode interactive + preconditions auto-enforced; NO se le exige objective_check"
    severity_if_fail: important
  - rule: every_skill_renders_report_card
    check: "every nexus-*.SKILL.md tiene fase de Report conforme a la Tarjeta de Skill (CORE Â§22)"
    severity_if_fail: important
  - rule: evidence_schema_conformant
    check: "ningÃºn SKILL.md de pipeline acepta evidence como mapping directo {file, line_start} â€" debe ser lista [{file, line_start, line_end}] (CORE Â§8 M3)"
    severity_if_fail: critical
  - rule: architect_verified_not_self_assigned
    check: "ningÃºn SKILL.md de pipeline declara que puede asignar architect_verified: true â€" solo VALIDATE vÃ­a [v] explÃ­cito (CORE Â§4.2); scope_limits debe declarar no_architect_verified_self_assignment: true en skills que producen BRs (registry, audit)"
    severity_if_fail: critical
failure_gates:
  - core_unreadable
  - missing_framework_files
  - missing_skills                              # < 15 skills en ~/.claude/skills/nexus-*/
  - version_mismatch
  - vocabulary_inconsistency_critical
  - project_isolation_leak_detected
  - cross_project_overfit_detected              # solo cross_project
  - atomic_write_failed
exhaustiveness_threshold: all_checks            # los 8 grupos de checks se ejecutan
retry_policy:
  enabled: true
  max_retries: 1
  retry_eligible: [atomic_write_failed]
  retry_blocked: [missing_framework_files, missing_skills, version_mismatch]
scope_limits:
  no_code_modification: true
  no_framework_modification: true               # read-only del framework
  no_project_writes: true                       # NO escribe en .nexus/ de proyectos
  no_skill_invocation_with_side_effects: true
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

## Verdict

```yaml
verdict_rules:
  # los findings informativos se listan como NOTAS â€” nunca cambian el verdict.
  # solo critical/important degradan. esto evita el falso DEGRADED perpetuo.
  HEALTHY:   0 critical findings + 0 important findings  +  anti_acretion <= 0 "Fix N"
  DEGRADED:  >=1 important finding  OR  >5 informational  OR  1-10 "Fix N"   # warning, no halt
  UNHEALTHY: >=1 critical finding   OR                       >10 "Fix N"     # halt
verdict_notes:
  - informational findings se reportan como notas en la Tarjeta; no degradan.
  - un framework recien instalado y consistente debe alcanzar HEALTHY.
```

## Procedimiento

### Pre-fase â€” Sanity + Mode

**P.1 â€” CORE check. P.2 â€” Determinar modo** (`local` | `cross_project` | `both`).
**P.3 â€” Cross_project:** `target_project` provisto y vÃ¡lido, o halt.

### Fase 1 â€” Framework files + Stack Profiles

Por cada archivo de `~/.claude/nexus/` â€” CORE.md, los 3 contratos
(`coverage_ledger.contract.md`, `operational_map.contract.md`, `stack_profile.contract.md`),
`framework_invariants.yaml`, `evaluation_protocol.md`, `error_templates.yaml`,
`architecture_decisions.md`, `INSTALL.md` â€” verificar existencia + parseabilidad +
version. CORE structure: secciones core presentes (incl. Â§1.1 UOM, Â§20 Stack Profiles).
Faltante â†’ halt `missing_framework_files`.

**Stack Profiles registry.** Verificar `~/.claude/nexus/stack_profiles/`: â‰¥3 perfiles,
cada uno parsea y cumple `stack_profile.contract.md` (schema, `inventory_rules`,
`detection`). Registry ausente o vacÃ­o â†’ finding (no halt â€” la degradaciÃ³n cognitiva de
DISCOVER cubre, CORE Â§20.5, pero un registry vacÃ­o es seÃ±al).

### Fase 2 â€” Skills inventory

Lista canÃ³nica del framework (actualizar aquÃ­ cuando se agregue una skill oficial):
```
canonical_skills:
  - nexus-inventory   - nexus-discover    - nexus-map
  - nexus-extract     - nexus-audit       - nexus-registry
  - nexus-validate    - nexus-fix         - nexus-debug
  - nexus-correct     - nexus-sentinel    - nexus-entrypoint
  - nexus-prepare     - nexus-health      - nexus-capture
```

`ls ~/.claude/skills/nexus-*/SKILL.md` â†’ `found_skills` (set de nombres encontrados).

Comparar contra `canonical_skills`:
- `missing = canonical_skills - found_skills` â†’ si no vacÃ­o â†’ halt `missing_skills`
  listando exactamente quÃ© falta.
- `extra = found_skills - canonical_skills` â†’ si no vacÃ­o â†’ finding `informational`
  "skills no registradas en el framework canÃ³nico: <lista>" (no halt â€” pueden ser
  skills de usuario o en desarrollo).

Por cada SKILL.md encontrado: frontmatter parsea, declara `nexus_core_version`,
`layer`/`runtime_mode`/`requires` vÃ¡lidos. Version distinta de CORE â†’ halt
`version_mismatch`. El **contrato se valida segÃºn la capa**:
- `layer âˆˆ {1,2,2-rev,3,meta}` (skills del pipeline) â†’ `nexus_contract` completo de CORE
  Â§7: `exit_gates`, `objective_check`, `failure_gates`, `role`, `scope_limits`.
- `layer: K` (skills interactivas â€” Â§16.2: validate/fix/debug/correct) â†’ contrato ligero
  de CORE Â§7.1: `requires`, `produces`, `inputs`, `preconditions` auto-enforced. NO se
  exige `objective_check`/`exit_gates`/`role` â€” PREPARE no orquesta la Capa K; exigirlos
  serÃ­a un falso negativo. SÃ­ se exige `runtime_mode: interactive` y la Tarjeta Â§22.

Reportar en la Tarjeta: `<N>/<N_canonical> skills Â· faltantes: <N> Â· extra: <N>`.

**Evidence schema check (M3 â€" CORE Â§8).** Para cada SKILL.md de pipeline (layer âˆˆ
{1,2,2-rev,3,meta}) que declare BRs o evidence en su esquema: verificar que el schema
documente `evidence` como lista YAML (sequence), nunca como mapping directo. Si la skill
acepta o produce evidence en forma `{file: ..., line_start: ...}` sin el envoltorio de
lista â†' finding `evidence_schema_non_compliant` (severity: critical). Este check protege
la integridad del contract entre REGISTRY, AUDIT y SENTINEL (CORE Â§8).

### Fase 3 â€” Vocabulary consistency

Por cada enum framework-wide (CORE Â§21.1) y skill-specific (Â§21.2): verificar que cada
SKILL.md use exactamente esos valores. Valor fuera del registro â†’ inconsistency.
`critical` â†’ halt `vocabulary_inconsistency_critical`.

### Fase 4 â€” Project Isolation

Escanear framework files + SKILL.md por paths hardcoded a proyectos especÃ­ficos
(cross-referenciar `registry_of_projects.yaml`). Verificar que cada SKILL.md use
`git rev-parse --show-toplevel`. Leaks > 0 â†’ halt `project_isolation_leak_detected`.

### Fase 5 â€” Anti-acreciÃ³n

Buscar patrÃ³n `Fix \d+` en CORE.md. 0 â†’ ok; 1-10 â†’ DEGRADED; > 10 â†’ UNHEALTHY
(coherente con `verdict_rules`).

### Fase 6 â€” Cross-skill contracts + objective_check + Tarjeta de Skill

Por cada SKILL.md: `nexus_contract` con los campos de **su capa** (Â§7 pipeline / Â§7.1
Capa K â€” ver Fase 2); `requires` apunta a skills o artefactos existentes; `produces`
coincide con artefactos del CORE Â§5; **rinde la Tarjeta de Skill conforme a CORE Â§22**
â€” su fase final de Report es una Tarjeta de 5 partes (Â¿quÃ© hice? Â· Â¿cÃ³mo sÃ© que estÃ¡
bien? Â· Â¿quÃ© no sÃ©? Â· evidencia Â· Â¿quÃ© sigue?). Una skill cuyo Report no sea una Tarjeta
conforme â†’ finding `report_card_non_compliant`. **Solo para skills del pipeline:**
`objective_check` declarado con â‰¥3 rules â€” las skills de la Capa K no lo declaran por
diseÃ±o (Â§7.1: no las orquesta PREPARE, no hay tercero que lo ejecute).

### Fase 7 â€” Invariants compliance

Verificar los 7 NEXUS-INVs: INV-001 (Project Isolation â€” Fase 4), INV-002 (extract
`requires: map` + precondition skeleton â‰¥ 0.85 + gate en prepare), INV-003 (HVP en CORE
Â§2.3 + confidence en todas las skills que producen afirmaciones â€” pipeline + Capa K), INV-004 (inventory enforces gitignore/dockerignore),
INV-005 (scrubbing en extract/audit + exclusiones en inventory), INV-006 (Agnosticismo
de Stack â€” reglas de detecciÃ³n en perfiles, no hardcodeadas: escanear cada SKILL.md por
patrones de sintaxis de un lenguaje â€” `@app.get`, `__init__.py`, `BaseModel` y similares
â€” fuera de un perfil; el check `no_language_hardcoding_in_skills` es el gate),
INV-007 (No Autonomous Destruction â€” scope_limits de cada SKILL.md declara
`deletion: propose_only` + `git_actions: {commit: gated, push: forbidden}`;
el check `pipeline_skills_declare_destruction_contract` es el gate).

### Fase 8 â€” Cross_project (si aplica)

Sobre `target_project` (NO modificar su `.nexus/`): pilot overfit detection, domain
gaps, cross-project isolation real, skill behavior parity. El veredicto distingue las
**dos capas** de NEXUS (CORE Â§1.2) â€” confundirlas es el error a evitar:

- `architecture_universality`: `UNIVERSAL` | `PILOT_COUPLED` â€” Â¿el nÃºcleo (CORE, INVs,
  comprensiÃ³n) tiene refs hardcoded al piloto? Un acoplamiento aquÃ­ es un **defecto**.
- `adapter_coverage`: `COVERED` | `PROFILE_MISSING` â€” Â¿existe un Stack Profile para el
  stack del `target_project`? Un perfil faltante es **alcance declarado, no defecto**.

Verdict cross_project combinado: `UNIVERSAL` (nÃºcleo universal + perfil disponible) Â·
`PROFILE_GAP` (nÃºcleo universal, falta el perfil del stack â€” se resuelve agregando un
perfil, NO es overfit) Â· `PILOT_SPECIFIC` (nÃºcleo acoplado al piloto â€” defecto real) Â·
`UNCERTAIN`. La degradaciÃ³n cognitiva (CORE Â§20.5) significa que `PROFILE_MISSING` nunca
bloquea el modelado â€” solo lo abarata tenerlo.

### Fase 9 â€” Performance + Regression + Write

**First-run guard.** Si `health_reports/` (o `probe_history/` en cross_project) estÃ¡
vacÃ­o â€” primera corrida tras instalar â€” M2/M3/M4 (delta, baseline, trend) NO tienen
con quÃ© comparar: **establecen baseline, no comparan, y NO generan findings**. La
ausencia de historial nunca es un finding â€” es el estado esperado de un framework
reciÃ©n instalado.

**9.1 â€” Performance baseline (M3):** tiempo por skill vs baseline; > 30% â†’ warning;
> 100% â†’ critical. Sin baseline previo â†’ solo registra, no compara. **9.2 â€” Regression
(M5):** si CORE bumpeÃ³, skills lagging version, schemas no migrados. **9.3 â€” Auto-fix suggestions** (si `fix_suggestions: true`) â€”
propuestas, nunca aplicadas. **9.4 â€” Delta vs previous run (M2).** **9.5 â€” Trend (M4)**
ASCII de las Ãºltimas 30 corridas. **9.6 â€” Atomic write** a `health_reports/` o
`probe_history/`. Report con verdict.

## Lo que HEALTH NO hace

- No modifica framework files (read-only). No escribe en `.nexus/` de proyectos.
- No invoca skills con side effects. No corrige issues (suggestions only).
- No promueve nada. No depende del pipeline state de proyecto alguno.

## Tarjeta de Skill (CORE Â§22)

Al terminar â€” en cualquier outcome â€” HEALTH rinde:

```
â”Œâ”€ NEXUS-HEALTH  Â·  outcome: <status> â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
â”‚ 1. Â¿QUÃ‰ HICE?   VerifiquÃ© la salud del framework NEXUS.        â”‚
â”‚ 2. Â¿CÃ“MO SÃ‰ QUE ESTÃ BIEN?  (objective_check)                  â”‚
â”‚    âœ“ verdict_derivable_from_rules                              â”‚
â”‚    âœ“ every_skill_checked              <N>/<N> (dinÃ¡mico)       â”‚
â”‚    âœ“ all_invariants_validated         7/7 NEXUS-INVs           â”‚
â”‚    âœ“ destruc_contract_declared        <N>/<N> INV-007 clean    â”‚
â”‚    âœ“ rules_document_consistent        RULES.md OK              â”‚
â”‚    âœ“ no_language_hardcoding           <N>/<N> skills limpias   â”‚
â”‚    âœ“ pipeline_skills_declare_obj_check <N>/<N> â‰¥3 rules         â”‚
â”‚    âœ“ every_skill_renders_report_card  <N>/<N> Tarjeta conforme â”‚
â”‚ 3. Â¿QUÃ‰ NO SÃ‰?   findings informativos Â· cross_project pend.   â”‚
â”‚ 4. EVIDENCIA   health_reports/health-<run_id>.yaml             â”‚
â”‚ 5. Â¿QUÃ‰ SIGUE?   verdict HEALTHY / DEGRADED / UNHEALTHY        â”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
```

## Compliance (CORE Â§18)

- [x] Rinde la Tarjeta de Skill al architect en todo outcome (CORE Â§22).
- [x] `nexus_core_version: 1.7.0` + cumple RULES.md.
- [x] `runtime_mode: read_only`, `role: meta`, `layer: meta`.
- [x] Verifica los 7 NEXUS-INVs (incl. INV-006 â€” sin hardcoding de stack Â· INV-007 â€” no autonomous destruction)
  + vocabulario Â§21 + RULES.md R-10/R-11 + anti-acreciÃ³n Â§19.
- [x] Verdict explÃ­cito (HEALTHY/DEGRADED/UNHEALTHY) â€” sin falsa positividad.
- [x] No escribe en proyectos ni modifica el framework.
- [x] Atomic write a `~/.claude/nexus/health_reports/` o `probe_history/`.
