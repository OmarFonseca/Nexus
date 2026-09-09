---
name: nexus-health
description: NEXUS meta — valida el framework mismo. Responde "¿está sano NEXUS, y opera consistente cross-stack?" verificando archivos del framework, inventario de skills, consistencia de vocabulario, Project Isolation, contratos de skills y cumplimiento de los 7 invariantes. Opera local (salud del framework instalado) o cross_project (detecta sobreajuste al piloto). Trigger con "/nexus-health", "está sano nexus", "valida el framework". Read-only — NO modifica el framework, NO escribe en proyectos.
---

# NEXUS-HEALTH v1.29.0 (meta — reviewer del framework)

> **Comply with NEXUS-CORE v1.29.0** en `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

HEALTH responde **una sola pregunta**: *"¿está sano NEXUS — y es universal?"*

Es la única skill cuyo target es **el framework mismo**, no un proyecto. Fusiona lo que
sería doctor (salud) + probe (universalidad). Es el contrato de honestidad del
framework: si HEALTH dice HEALTHY, puedes confiar que NEXUS no miente en sus propios
checks. Su read-only-ness es lo que la hace confiable.

## nexus_contract

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-health
layer: meta
runtime_mode: read_only
role: meta
requires: []                                   # meta — no depende del pipeline de proyecto
produces:
  - ~/.claude/nexus/health_reports/health-<run_id>.yaml      # modo local
  - ~/.claude/nexus/probe_history/probe-<run_id>.yaml        # modo cross_project
inputs:
  mode: {required: false, default: local}      # local | cross_project | both
  target_project: {required: false}            # cross_project: repo no-piloto como banco
  fix_suggestions: {required: false, default: true}
  efficacy_probe: {required: false}            # D5-b1 — {flows: [...], ground_truth: ...} provisto por el architect
exit_gates:
  - mode_determined: true
  - framework_files_checked: true
  - core_self_consistency_checked: true          # A1 — HEALTH audita CORE contra sí mismo (BOM, versión interna, secciones canónicas)
  - skills_inventory_checked: true
  - skill_diagram_checked: true                  # el diagrama de flujo (HTML) refleja el inventario de skills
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
    check: "skills block has an entry for each skill found via ls ~/.claude/skills/nexus-*/SKILL.md (count dinámico)"
    severity_if_fail: critical
  - rule: core_skills_inventory_consistent
    check: "CORE.md conoce TODAS las skills instaladas (Knowledge-First §2.2 — CORE es la fuente, HEALTH audita). (a) El conteo de §5 (`~/.claude/skills/nexus-*/`) == |found_skills| total (canonical + companion). (b) §16.1+§16.2 == |found_skills ∖ companion|; cada skill de layer K aparece como fila en §16.2; cada artefacto `produces` (designs/, builds/, etc.) está enumerado en §5. (c) la tabla de CORE §16.3 == el set companion encontrado: cada companion de §16.3 existe en ~/.claude/skills/, y ninguna skill NEXUS-aware instalada sin `nexus_contract` queda fuera de §16.3 (companion sin clasificar → finding important). Las companion NO cuentan en §16.1+§16.2 ni en missing_skills, pero SÍ deben estar en §16.3. Cierra el blind spot: instalar una skill (de cualquier categoría) sin integrarla en CORE pasaba HEALTHY porque ningún check cruzaba CORE↔skills (defecto real: design/build se instalaron en una minor previa sin que CORE las conociera; nexus-anclaje vivía sólo en HEALTH hasta §16.3)."
    severity_if_fail: important
  - rule: skill_diagram_current
    check: "el diagrama de flujo `nexus/NEXUS_diagrama_flujo.html` refleja el inventario actual de skills. Check MECANICO (garantia mecanica, CORE §2.6): la firma embebida `nexus-skill-signature` del HTML == la recomputada desde `skills/nexus*/SKILL.md` (name|kind|layer|runtime_mode|role|requires). HEALTH corre `python nexus/tools/gen_skill_diagram.py --check` (exit 0=current, 3=stale, 2=missing) y reporta el resultado. Stale/missing -> finding important + PROPONE regenerar con `python nexus/tools/gen_skill_diagram.py --write`. HEALTH NO escribe el HTML (read_only, scope_limits.no_framework_modification): detecta y propone; el architect (o el gate C6 de check-consistency) regenera. Cierra el blind spot: crear/quitar/renombrar/editar (layer/role/requires) una skill dejaba el diagrama desincronizado sin que nada lo detectara."
    severity_if_fail: important
  - rule: all_invariants_validated
    check: "invariants_compliance block has an entry for each of the 7 NEXUS-INVs"
    severity_if_fail: critical
  - rule: pipeline_skills_declare_destruction_contract
    check: "every SKILL.md (pipeline + Capa K) scope_limits declara deletion: propose_only + git_actions: {commit: gated, push: forbidden} (NEXUS-INV-007)"
    severity_if_fail: critical
  - rule: rules_document_consistent
    check: "RULES.md existe en ~/.claude/nexus/ y sus reglas R-01..R-11 son consistentes con CORE.md §18 + §18.1"
    severity_if_fail: important
  - rule: no_language_hardcoding_in_skills
    check: "ningún nexus-*.SKILL.md contiene patrones de detección de un lenguaje hardcodeados (NEXUS-INV-006)"
    severity_if_fail: important
  - rule: pipeline_skills_declare_objective_check
    check: "every pipeline SKILL.md (layer ∈ {1,2,2-rev,3,meta}) has an objective_check block with >= 3 rules"
    severity_if_fail: critical
  - rule: capa_k_skills_declare_7_1_contract
    check: "every Capa K SKILL.md (layer: K) declara el contrato §7.1: runtime_mode interactive + preconditions auto-enforced; NO se le exige objective_check"
    severity_if_fail: important
  - rule: companion_skills_recognized
    check: "las companion_skills (declaradas en CORE §16.3 — skills de Claude Code standalone NEXUS-aware; frontmatter sólo name+description, SIN nexus_contract; p.ej. nexus-anclaje) se RECONOCEN como legítimas: NO se reportan como `extra` rogue ni gatillan missing_skills/version_mismatch. Se les aplica SÓLO higiene universal: encoding limpio (§19) + Project Isolation (§4, sin paths hardcoded). Quedan EXENTAS por diseño de: nexus_core_version/layer/runtime_mode, header P.0 §13-HE, Tarjeta §22, objective_check, contrato §7/§7.1 — no son skills de fase ni del pipeline; exigírselos sería falso negativo (§2.6). Cada companion de §16.3 debe EXISTIR en ~/.claude/skills/ (ausente → important); y ninguna skill instalada sin nexus_contract debe quedar fuera de §16.3 (sin clasificar → important). **Excepción a la exención (2026-08-18):** si una companion PROVEE UN MECANISMO EJECUTABLE (hooks propios con su instalador — hoy sólo `nexus-anclaje`), ese mecanismo SÍ se verifica vía Fase 2b: la exención cubre el contrato de skill, no el cableado de lo que la companion promete enforcar."
    severity_if_fail: important
  - rule: declared_mechanism_is_installed
    check: "todo hook declarado en un WIRING de instalador existe en disco, está cableado en settings.json de esta máquina, y no quedan residuos huérfanos bajo eventos que su WIRING ya no declara. Verificado mecánicamente por `nexus/tools/check_wiring.py` (W1/W2/W3). NO verifica que el evento dispare — eso exige observación con las precondiciones del hook satisfechas (ver Fase 2b)."
    severity_if_fail: important
  - rule: every_skill_renders_report_card
    check: "every nexus-*.SKILL.md DE FRAMEWORK (pipeline + Capa K; EXCLUYE companion_skills) tiene fase de Report conforme a la Tarjeta de Skill (CORE §22). Las companion_skills no rinden Tarjeta §22 (no son skills de fase) -> exentas."
    severity_if_fail: important
  - rule: every_skill_persists_report_card
    check: "toda SKILL.md DE FRAMEWORK que produce conocimiento trae su `bitacora.py append` (CORE §22.2 regla 5) entre la Tarjeta y `## Compliance`. Rendirla no es persistirla: es el gemelo de `every_skill_renders_report_card`, que solo miraba §22.1. Exentas las companion_skills y las que no escriben en `.nexus/` del proyecto."
    severity_if_fail: important
  - rule: evidence_schema_conformant
    check: "ningún SKILL.md de pipeline acepta evidence como mapping directo {file, line_start} → debe ser lista [{file, line_start, line_end}] (CORE §8 M3)"
    severity_if_fail: critical
  - rule: architect_verified_not_self_assigned
    check: "ningún SKILL.md de pipeline declara que puede asignar architect_verified: true → solo VALIDATE vía [v] explícito (CORE §4.2); scope_limits debe declarar no_architect_verified_self_assignment: true en skills que producen BRs (registry, audit)"
    severity_if_fail: critical
  - rule: execution_header_present
    check: "every nexus-*.SKILL.md DE FRAMEWORK (pipeline + Capa K; EXCLUYE companion_skills) tiene una seccion P.0 que renderiza un box de header de ejecucion ANTES de P.1 (CORE 13-HE). Deteccion por ESTRUCTURA (existe '## P.0' o '### Pre-fase' con un box de header antes de P.1/Fase 1), NO por la cita textual '13-HE' -- buscar el literal daba falsos 'missing' en headers presentes pero no-canonicos (H-047-03). Skills de framework sin seccion P.0 == fail. Las companion_skills NO renderizan header de fase (no son skills de fase) -> exentas."
    severity_if_fail: important
  - rule: inline_version_consistent
    check: "ningun SKILL.md DE FRAMEWORK (pipeline + Capa K; EXCLUYE companion_skills, que no declaran nexus_core_version) tiene version embebida en el cuerpo (header P.0, CORE check, footer Compliance) distinta del nexus_core_version del frontmatter. version_mismatch solo mira frontmatter; este mira el CUERPO"
    severity_if_fail: important
  - rule: encoding_utf8_clean
    check: "ningun archivo OPERACIONAL del framework (skills nexus-*/SKILL.md + CORE.md + la lista de framework_files_no_bom) contiene U+FFFD, BOM, ni firmas mojibake (`Ã`/`Â`/`â`+caracter no-ASCII (cubre `â€`, `â‰`, `â†` — F5/T1: la firma corta dejaba vivo el mayor-igual corrompido) = UTF-8 leido como latin1; CORE §19). EXCLUIDOS: docs de meta-trabajo que documentan corrupcion como ejemplo (audit_ledger.yaml, _decision_log.yaml, NEXUS_*.md, B2_*.md, MEJORA_*.md, EXPERIMENTO_*) + backups *.bak-*. Tampoco cuentan las firmas DENTRO de inline-code/code-fence (backticks): son ejemplos del patron (este SKILL + CORE §19), no corrupcion real. El `?`-lossy NO se detecta (ambiguo con signos de pregunta) -> lo cubre el contrato CORE §19 + disciplina, no este check. Subio de informational a important: el encoding roto es deuda que se arrastra (A1/A1-bis)."
    severity_if_fail: important
  - rule: phase_c_complete_not_just_present
    check: "cada Capa K que declara Phase C (fix/validate/debug/code-review) la tiene COMPLETA: sin placeholders vacios (inline-code colgante, code-fence vacio tras C.4). Presencia del encabezado NO basta"
    severity_if_fail: critical
  - rule: core_no_bom
    check: "~/.claude/nexus/CORE.md NO empieza con BOM (U+FEFF). Deteccion: primer byte != EF BB BF. El CORE stale instalado lo tenia; ninguna skill lo detectaba (A1)"
    severity_if_fail: important
  - rule: core_internal_version_consistent
    check: "el stamp `nexus_core_version:` del CUERPO de CORE.md (campo, ~linea 493) coincide con el `version:` declarado en su cabecera (~linea 5). Ningun header/footer interno lleva version distinta. EXENTO de match (no son version activa de CORE): el bloque changelog `minor_*` de la cabecera (historial legitimo: minor_1_6_0..minor_1_19_0), las referencias a §-secciones y ADRs, y el ejemplo BR `version: 1.0.0` de §15.4. NO usar grep de texto `1.6.0` -> falso positivo sobre el changelog. Cierra H28 (A1)"
    severity_if_fail: important
  - rule: core_canonical_sections_present
    check: "CORE.md contiene las secciones canonicas reales de v1.21.0: '## 13. Pre-fase de skill' (padre) con '### 13.1' (Header de Ejecucion, §13-HE) + '### 13.2' (Concurrency Model, §13-CM); '### 24.3 Template CLAUDE.md canonico' presente como seccion de REFERENCIA (desde 1.21.0 el template vive en nexus-prepare §4.1; la tabla canonica de routing es §24.1 — 'Regla 0' NO debe existir); y el landmark '### 2.6 Principio de Garantia Honesta' (ADR-020). Ausencia de cualquiera = CORE stale/truncado. §13 se CONSOLIDO (antes eran dos '## 13' separados Header+Concurrency); por eso las anclas viejas '## 13. Header de Ejecucion'/'## 13. Concurrency Model' ahora FALLAN = el check discrimina hacia la version consolidada (A1 + reajuste post-consolidacion §13)"
    severity_if_fail: important
  - rule: framework_files_no_bom
    check: "ningun archivo de ~/.claude/nexus/ (los 4 contratos .md, framework_invariants.yaml, evaluation_protocol.md, error_templates.yaml, RULES.md, architecture_decisions.md, INSTALL.md, stack_profiles/*.yaml) empieza con BOM (EF BB BF). Los backups *.bak-* (gitignored) quedan FUERA del scan. Extiende core_no_bom a los no-CORE: el drift de A1 era framework-wide — 10/14 archivos tenian BOM (A1-bis)"
    severity_if_fail: important
  - rule: framework_version_not_silently_stale
    check: "todo archivo del framework que declara `nexus_core_version` coincide con CORE.md, o se REPORTA como deuda visible. Stamps viejos (contratos 1.3.0, error_templates 1.5.0, framework_invariants 1.6.0, etc.) NO se auto-bumpean (auto-bump = falsa garantia de cumplimiento sin revisar el archivo, §2.6) — se surfacean como nota informacional; el re-stamp real exige revision de migracion por-archivo. `schema_version`/`version:` propios del artefacto NO cuentan (A1-bis)"
    severity_if_fail: informational
failure_gates:
  - core_unreadable
  - missing_framework_files
  - missing_skills                              # falta en ~/.claude/skills/ alguna canonical de CORE 16.1+16.2 (companion NO cuentan). Sin cifra: se cuenta en la corrida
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
  # los findings informativos se listan como NOTAS — nunca cambian el verdict.
  # solo critical/important degradan. esto evita el falso DEGRADED perpetuo.
  HEALTHY:   0 critical findings + 0 important findings  +  anti_acretion <= 0 "Fix N"
  DEGRADED:  >=1 important finding  OR  1-10 "Fix N"   # warning, no halt
  UNHEALTHY: >=1 critical finding   OR  >10 "Fix N"     # halt
verdict_notes:
  - informational findings se reportan como notas en la Tarjeta; NUNCA degradan (H-047-04: el clause '>5 informational' en DEGRADED contradecia esta nota y se elimino).
  - un framework recien instalado y consistente debe alcanzar HEALTHY.
```

## Procedimiento

### Pre-fase — Sanity + Mode

**P.0 — Header de ejecución (CORE §13-HE). Primera instrucción — antes de cualquier
tool call.** Obtener `repo_root` con `git rev-parse --show-toplevel` (si falla:
`[sin git]`). HEALTH es meta (opera sobre el framework), pero §13-HE no admite
excepción — renderizar inmediatamente:

```
====================================================
  NEXUS-HEALTH  v1.29.0  |  meta - reviewer del framework
  proyecto : <basename(repo_root)> o [framework]  |  run: iniciando
====================================================
```

**P.1 — CORE check. P.2 — Determinar modo** (`local` | `cross_project` | `both`).
**P.3 — Cross_project:** `target_project` provisto y válido, o halt.

### Fase 1 — Framework files + Stack Profiles

Por cada archivo de `~/.claude/nexus/` — CORE.md, los 4 contratos
(`coverage_ledger.contract.md`, `operational_map.contract.md`, `stack_profile.contract.md`,
`reconciliation.contract.md`),
`framework_invariants.yaml`, `evaluation_protocol.md`, `error_templates.yaml`,
`architecture_decisions.md`, `INSTALL.md` — verificar existencia + parseabilidad +
version. CORE structure: secciones core presentes (incl. §1.1 UOM, §20 Stack Profiles).
Faltante → halt `missing_framework_files`.

**CORE self-consistency (A1 — checks `core_*`).** P.1 *lee* CORE para cumplirlo; esta
fase lo *audita contra sí mismo* (el CORE instalado se desincronizó del corregido — BOM,
stamp de versión stale, sin que ninguna skill lo detectara). Sobre `~/.claude/nexus/CORE.md`
aplicar los 3 checks del `objective_check`:
1. **`core_no_bom`** — primer byte != `EF BB BF`. BOM presente → finding `important`.
2. **`core_internal_version_consistent`** — el stamp `nexus_core_version:` del cuerpo
   (~L493) == `version:` de la cabecera (~L5). Distinto → finding `important`. **EXENTO**
   del match: el bloque changelog `minor_*` (historial), refs a §/ADR, y el BR
   `version: 1.0.0` de §15.4. Comparar campos, NO grep de la cadena `1.6.0` (falso
   positivo sobre el changelog). Cierra H28.
3. **`core_canonical_sections_present`** — presentes `## 13. Pre-fase de skill` (con
   `### 13.1` Header §13-HE + `### 13.2` Concurrency §13-CM), `### 24.3 Template CLAUDE.md`
   (como referencia — el template vive en nexus-prepare §4.1 desde 1.21.0) y `### 2.6 Principio de Garantía Honesta`. Ausencia de
   cualquiera → finding `important`. (§13 consolidado: las anclas `## 13. Header`/`## 13.
   Concurrency` viejas ahora fallan = discrimina hacia el consolidado.)

Los 3 fallan a `important` (no halt: el CORE parsea — la inconsistencia es degradación,
no ausencia). Tras correrlos, marcar el exit_gate `core_self_consistency_checked: true`.

**Framework-wide self-consistency (A1-bis — extiende A1 a los no-CORE).** El drift de A1 era
framework-wide: 10/14 archivos tenían BOM y todos los no-CORE estaban stale (los checks A1 solo
miraban CORE.md). Sobre cada archivo de `~/.claude/nexus/` (los 4 contratos,
`framework_invariants`, `evaluation_protocol`, `error_templates`, `RULES`,
`architecture_decisions`, `INSTALL`, y `stack_profiles/*.yaml` — los backups `*.bak-*` gitignored quedan fuera):
1. **BOM** (`framework_files_no_bom`): primer byte != `EF BB BF`. Presente → finding `important`.
2. **Versión** (`framework_version_not_silently_stale`): si el archivo declara `nexus_core_version`,
   comparar con CORE.md. Distinto → finding `informational` — **deuda visible, NO halt y NO
   auto-bump**: estampar 1.21.0 sin revisar el archivo sería falsa garantía (§2.6); el re-stamp
   real exige revisión de migración por-archivo (architect). `schema_version` / `version:` propios
   del artefacto NO cuentan (solo `nexus_core_version`).
3. **Mojibake** (`encoding_utf8_clean`, parte framework — CORE §19): el archivo no contiene firmas
   `Ã`/`Â`/`â`+caracter no-ASCII (cubre `â€`, `â‰`, `â†` — F5/T1: la firma corta dejaba vivo el mayor-igual corrompido) (UTF-8 leído como latin1) ni `U+FFFD` → presente = finding `important`. Solo la
   lista de arriba; los docs de meta-trabajo (`audit_ledger`, `_decision_log`, `NEXUS_*`, `B2_*`,
   `MEJORA_*`, `EXPERIMENTO_*`) quedan FUERA — documentan corrupción pasada como ejemplo (falso
   positivo). Tampoco cuentan firmas dentro de backticks (ejemplos del patrón, p.ej. este SKILL /
   CORE §19). El `?`-lossy NO se detecta (ambiguo con signos de pregunta) → lo cubre el contrato.

**Stack Profiles registry.** Verificar `~/.claude/nexus/stack_profiles/`: >=3 perfiles,
cada uno parsea y cumple `stack_profile.contract.md` (schema, `inventory_rules`,
`detection`). Registry ausente o vacío → finding (no halt — la degradación cognitiva de
DISCOVER cubre, CORE §20.5, pero un registry vacío es señal).

### Fase 2 — Skills inventory

Lista canónica del framework: **derivarla de CORE §16.1 + §16.2** (las filas de las dos
tablas — CORE ya está leído en P.1). CORE es la fuente única del catálogo (Knowledge-First
§2.2, mismo patrón que companions/§16.3); HEALTH la audita contra el filesystem, no la
define. El alias `nexus` figura en §16.3 y queda exento como las companion.

**El conteo se cuenta en la corrida — acá NO va una cifra.** Hasta el 2026-08-27 esta línea
decía "25 canonical (10 pipeline + 15 Capa K)" mientras §16.2 ya tenía 17 y el total era 27:
la Capa K creció y el número quedó viejo en silencio. Es el MISMO defecto que los dos párrafos
de abajo documentan para la lista de companions, repetido en el conteo — una cifra de ejemplo
dentro de algo que se declara "leído de otra fuente" es una segunda fuente de verdad esperando
divergir, y da igual que sea una lista o un número. Si hace falta un orden de magnitud para
detectar un parseo absurdo, el rango honesto es "decenas, no centenas"; el número exacto sale
de contar las filas.

**Companion skills (NEXUS-aware, fuera del pipeline).** Skills de Claude Code standalone
que cooperan con NEXUS pero NO son del pipeline ni de la Capa K formal: frontmatter sólo
`name`+`description`, sin `nexus_contract`. Se reconocen como legítimas y se eximen del
contrato (ver regla `companion_skills_recognized`). **La fuente canónica de esta lista es
CORE §16.3** (Knowledge-First §2.2) — HEALTH la lee de ahí y la audita contra el filesystem,
NO la define unilateralmente. **Leer la tabla de CORE §16.3 en la corrida y derivar la lista
de ahí — no de este archivo.** Acá había un ejemplo con una sola entrada (`nexus-anclaje`) que
quedó desactualizado en silencio mientras §16.3 crecía a siete companions; un corredor que lo
tomara por fuente clasificaría seis skills legítimas como rogue. Un ejemplo hardcodeado de algo
que se declara "leído de otra fuente" es una segunda fuente de verdad esperando divergir.

`ls ~/.claude/skills/*/SKILL.md` → `found_skills`. **Ojo con el glob:** `nexus-*` deja fuera a
`atlas` y `las-4`, que son companions declaradas en §16.3 sin ese prefijo — el mismo patrón
que las excluía del `.gitignore` hasta 2026-08-18.

Comparar contra `canonical_skills` **y** `companion_skills`:
- `missing = canonical_skills - found_skills` → si no vacío → halt `missing_skills`
  listando exactamente qué falta. (Las companion NO entran en este conteo — su ausencia
  es deuda, no halt: ver abajo.)
- `companion_missing = companion_skills - found_skills` → si no vacío → finding `important`
  "companion declarada pero ausente: <lista>" (no halt — no rompe el pipeline).
- `extra = found_skills - canonical_skills - companion_skills` → si no vacío → finding
  `informational` "skills no registradas en el framework canónico: <lista>" (no halt —
  pueden ser skills de usuario o en desarrollo). **Las companion ya NO caen acá.**

Por cada SKILL.md encontrado, **según su categoría**:
- **companion_skills** → SÓLO higiene universal: encoding limpio (§19) + Project Isolation
  (§4). NO se valida `nexus_core_version`/`layer`/contrato/Tarjeta §22/header P.0 — no los
  tiene por diseño; exigirlos sería falso negativo (§2.6). No gatilla `version_mismatch`.
- **canonical (pipeline + Capa K)** → frontmatter parsea, declara `nexus_core_version`,
  `layer`/`runtime_mode`/`requires` válidos. Version distinta de CORE → halt
  `version_mismatch`. El **contrato se valida según la capa**:
  - `layer ∈ {1,2,2-rev,3,meta}` (skills del pipeline) → `nexus_contract` completo de CORE
    §7: `exit_gates`, `objective_check`, `failure_gates`, `role`, `scope_limits`.
  - `layer: K` (skills interactivas — §16.2: validate/fix/debug/correct) → contrato ligero
    de CORE §7.1: `requires`, `produces`, `inputs`, `preconditions` auto-enforced. NO se
    exige `objective_check`/`exit_gates`/`role` — PREPARE no orquesta la Capa K; exigirlos
    sería un falso negativo. Sí se exige `runtime_mode: interactive` y la Tarjeta §22.

Reportar en la Tarjeta: `<N>/<N_canonical> skills · faltantes: <N> · extra: <N> · companion: <N>`.

**Skill diagram freshness (check `skill_diagram_current`).** El diagrama de flujo
`nexus/NEXUS_diagrama_flujo.html` se GENERA desde este mismo inventario
(`nexus/tools/gen_skill_diagram.py`), así que crear/quitar/renombrar/editar una skill lo
desfasa. HEALTH lo verifica de forma **mecánica** (no cognitiva — CORE §2.6): corre
`python nexus/tools/gen_skill_diagram.py --check`, que recomputa la firma del set de skills
y la compara contra la `nexus-skill-signature` embebida en el HTML:
- exit `0` (CURRENT) → diagrama al día.
- exit `3` (STALE) → finding `important` "diagrama de skills desfasado del inventario" +
  **propone** `python nexus/tools/gen_skill_diagram.py --write` (HEALTH NO lo regenera —
  read-only).
- exit `2` (MISSING) → finding `important` "diagrama no existe" + misma propuesta.
Marcar el exit_gate `skill_diagram_checked: true` tras correrlo. Esto es detect-and-propose:
la escritura del HTML queda fuera del scope de HEALTH (§ "Lo que HEALTH NO hace").

**Evidence schema check (M3 — CORE §8).** Para cada SKILL.md de pipeline (layer ∈
{1,2,2-rev,3,meta}) que declare BRs o evidence en su esquema: verificar que el schema
documente `evidence` como lista YAML (sequence), nunca como mapping directo. Si la skill
acepta o produce evidence en forma `{file: ..., line_start: ...}` sin el envoltorio de
lista → finding `evidence_schema_non_compliant` (severity: critical). Este check protege
la integridad del contract entre REGISTRY, AUDIT y SENTINEL (CORE §8).

**Integridad de cuerpo por SKILL.md (G10.4 — los 3 cross-cutting).** Por cada
nexus-*/SKILL.md, además del frontmatter:
- **Header §13-HE:** existe un bloque P.0 que renderiza el header de ejecución ANTES de
  P.1. Ausente → finding `execution_header_missing` (important) — CORE §13-HE "no admite excepción".
- **Versión inline:** ninguna versión embebida en el cuerpo (header P.0, CORE check P.1,
  footer Compliance) difiere del `nexus_core_version` del frontmatter → finding
  `inline_version_skew` (important). El failure_gate `version_mismatch` solo mira el
  frontmatter; **este mira el CUERPO** (atrapa el skew que dejó pasar la corrida 046).
- **Encoding (contrato CORE §19):** el SKILL.md no contiene U+FFFD, BOM ni firmas mojibake
  (`Ã`/`Â`/`â`+caracter no-ASCII (cubre `â€`, `â‰`, `â†` — F5/T1: la firma corta dejaba vivo el mayor-igual corrompido)) → finding `encoding_corrupted` (**important** — el encoding roto es deuda que
  se arrastra, no cosmético; subió de informational tras A1/A1-bis). Las firmas dentro de backticks
  son ejemplos del patrón (p.ej. nexus-health) → no cuentan. **El `?`-lossy SÍ es detectable
  (corregido 2026-08-18):** esta skill declaraba que no lo era "por ambiguo con signos de
  pregunta", y esa creencia dejó vivir 3 corrupciones reales (nexus-correct 148/186/249,
  nexus-extract 159/169, nexus-validate 302) a través de dos auditorías completas. Medido:
  con umbral de **3 o más `?` consecutivos** hay CERO falsos positivos en todo el repo — la
  prosa no encadena tres signos de pregunta, las cajas degradadas sí. Lo implementa
  `hooks/check-encoding.py`, que además escanea el texto COMPLETO y no `strip_code()`:
  esta corrupción vive dentro de code fences (plantillas de salida), justo lo que el
  escaneo descartaba. Lección general: "no es detectable de forma fiable" es una hipótesis
  medible, no un axioma — medirla costó una corrida de grep.

### Fase 2b — Mecanismo declarado vs mecanismo instalado

Cierra el punto ciego que el re-audit 2026-08-17 marcó como el más serio de esta skill:
ninguna de sus fases miraba `settings.json`, cableado ni ejecución, de modo que HEALTH
podía reportar HEALTHY con el enforcement desenchufado. `framework_coupling` B14 ya lo
enuncia — *mecanismo versionado NO implica mecanismo activo* — pero nadie lo verificaba.

Ejecutar `python nexus/tools/check_wiring.py` y absorber su salida:

- **W1** todo script declarado en un `WIRING` existe en disco → finding
  `wiring_script_missing` (**important**: el instalador cablearía a la nada).
- **W2** todo `(evento, script)` declarado está presente en `settings.json` de esta
  máquina → finding `wiring_not_installed` (**informational**: `settings.json` es local y
  gitignored, así que su ausencia describe el estado de ESTA máquina, no un defecto del
  framework; la acción es correr el instalador).
- **W3** ningún script propio quedó cableado bajo un evento que su `WIRING` ya no declara
  → finding `wiring_orphan_residue` (**important**: residuo de migración de evento, el
  defecto real que dejaba el bug de purga B16).

**Lo que esta fase NO puede afirmar, y debe decirlo en el reporte (§2.6):** que el evento
*dispare*. El cableado es condición necesaria, no suficiente. Probar el disparo exige
observación con las precondiciones del hook satisfechas — y confundir ambas cosas ya
produjo un diagnóstico falso: H-02 declaró un hook "muerto 10 semanas" leyendo su contador
congelado, cuando el hook salía temprano porque su contrato de tarea estaba inactivo; al
activarlo, el contador se movió +1 por tool. **Un contador quieto no prueba un evento
muerto.** Si hace falta ese grado de garantía, el método es activar la precondición y medir,
no inferirlo del cableado.

### Fase 3 — Vocabulary consistency

Por cada enum framework-wide (CORE §21.1) y skill-specific (§21.2): verificar que cada
SKILL.md use exactamente esos valores. Valor fuera del registro → inconsistency.
`critical` → halt `vocabulary_inconsistency_critical`.

### Fase 4 — Project Isolation

Escanear framework files + SKILL.md por paths hardcoded a proyectos específicos
(cross-referenciar `registry_of_projects.yaml`). Verificar que cada SKILL.md use
`git rev-parse --show-toplevel`. Leaks > 0 → halt `project_isolation_leak_detected`.

### Fase 5 — Anti-acreción

Buscar patrón `Fix \d+` en CORE.md. 0 → ok; 1-10 → DEGRADED; > 10 → UNHEALTHY
(coherente con `verdict_rules`).

### Fase 6 — Cross-skill contracts + objective_check + Tarjeta de Skill

Por cada SKILL.md **canonical** (las `companion_skills` están exentas de esta fase — sin
`nexus_contract` ni Tarjeta §22 por diseño): `nexus_contract` con los campos de **su capa**
(§7 pipeline / §7.1 Capa K — ver Fase 2); `requires` apunta a skills o artefactos
existentes; `produces` coincide con artefactos del CORE §5; **rinde la Tarjeta de Skill conforme a CORE §22**
— su fase final de Report es una Tarjeta de 5 partes (¿qué hice? · ¿cómo sé que está
bien? · ¿qué no sé? · evidencia · ¿qué sigue?). Una skill cuyo Report no sea una Tarjeta
conforme → finding `report_card_non_compliant`.

**Y que la PERSISTA, no solo que la rinda (§22.2 regla 5).** La regla existe en CORE desde el
2026-09-02 y esta fase no la miraba: verificaba §22.1, la forma de la Tarjeta, y daba verde
igual. Medido el 2026-09-08: la cumplia **una skill de 24**, `nexus-prepare`, y ninguno de los
proyectos reales de la maquina tenia `.nexus/bitacora.md` — el trabajo se rendia en la terminal
y moria con el scroll, sin llegar a la vista Corridas de NEXUS Desktop. Por cada skill de
framework que escribe conocimiento en `.nexus/`, `grep -c "bitacora.py append"` debe dar >0 →
si no, finding `report_card_not_persisted` (important). **Solo para skills del pipeline:**
`objective_check` declarado con >=3 rules — las skills de la Capa K no lo declaran por
diseño (§7.1: no las orquesta PREPARE, no hay tercero que lo ejecute).

**Phase C completa, no solo presente (G10.4).** Para cada Capa K que declara Phase C
(fix · validate · debug · code-review): verificar que el bloque NO tenga placeholders
vacíos — referencias inline-code colgantes (ej. "Bajar ⎵ y registrar en ⎵"), code-fence
vacío tras C.4, o condicionales sin variable (ej. "Si ⎵ → máx: MEDIUM"). Bloque
incompleto → finding `phase_c_incomplete` (critical). La presencia del encabezado
`### Phase C` NO basta: la corrida 046 reportó `phase_c: true` sobre la Phase C **rota**
de nexus-fix. Este check mide **correctitud, no presencia**.

### Fase 7 — Invariants compliance

Verificar los 7 NEXUS-INVs: INV-001 (Project Isolation — Fase 4), INV-002 (extract
`requires: map` + precondition skeleton >= 0.85 + gate en prepare), INV-003 (HVP en CORE
§2.3 + confidence en todas las skills que producen afirmaciones — pipeline + Capa K), INV-004 (inventory escribe el bloque de ignore. Desde v1.27.0 el check es BIDIRECCIONAL: (a) el estado de sesion esta ignorado, y (b) el CONOCIMIENTO **no** lo esta — un `.nexus/` a secas en el .gitignore del proyecto es un HALLAZGO, no un cumplimiento: significa que el conocimiento no viaja y quien clone arranca de cero. Desde v1.28.0 la lista de lo ignorado es cerrada a 8 items de sesion (el 8.o, `_verificacion.json`, entro el 2026-08-27: cache que el runner de verificadores reescribe en cada arranque): si el .gitignore excluye ademas respaldos (`*.bak*`, `*.pre_*`, etc.) o `.nexus_preview/`, tambien es HALLAZGO — ese conocimiento tampoco esta viajando),
INV-005 (scrubbing en extract/audit + exclusiones en inventory), INV-006 (Agnosticismo
de Stack — reglas de detección en perfiles, no hardcodeadas: escanear cada SKILL.md por
patrones de sintaxis de un lenguaje — `@app.get`, `__init__.py`, `BaseModel` y similares
— fuera de un perfil; el check `no_language_hardcoding_in_skills` es el gate),
INV-007 (No Autonomous Destruction — scope_limits de cada SKILL.md declara
`deletion: propose_only` + `git_actions: {commit: gated, push: forbidden}`;
el check `pipeline_skills_declare_destruction_contract` es el gate).

### Fase 8 — Cross_project (si aplica)

Sobre `target_project` (NO modificar su `.nexus/`): pilot overfit detection, domain
gaps, cross-project isolation real, skill behavior parity. El veredicto distingue las
**dos capas** de NEXUS (CORE §1.2) — confundirlas es el error a evitar:

- `architecture_universality`: `UNIVERSAL` | `PILOT_COUPLED` — ¿el núcleo (CORE, INVs,
  comprensión) tiene refs hardcoded al piloto? Un acoplamiento aquí es un **defecto**.
- `adapter_coverage`: `COVERED` | `PROFILE_MISSING` — ¿existe un Stack Profile para el
  stack del `target_project`? Un perfil faltante es **alcance declarado, no defecto**.

Verdict cross_project combinado: `UNIVERSAL` (núcleo universal + perfil disponible) ·
`PROFILE_GAP` (núcleo universal, falta el perfil del stack — se resuelve agregando un
perfil, NO es overfit) · `PILOT_SPECIFIC` (núcleo acoplado al piloto — defecto real) ·
`UNCERTAIN`. La degradación cognitiva (CORE §20.5) significa que `PROFILE_MISSING` nunca
bloquea el modelado — solo lo abarata tenerlo.

### Fase 8b — Efficacy probe (ground-truth) — D5-b1 / G10.3

F1-F8 validan COHERENCIA; esta fase valida **EFICACIA** — la única que pregunta si el
modelo de NEXUS es CORRECTO, no solo consistente. Opt-in (`inputs.efficacy_probe`) y
architect-asistida (la verdad externa la provee el architect; garantía EXTERNA, CORE §2.6).

Por cada flow en `efficacy_probe.flows` (o el más crítico del map si no se especifica):
1. El architect provee la **verdad externa**: dado un input concreto, el outcome real
   observado (tests verdes, log de producción, comportamiento en vivo — §4.1 niveles 1-3).
2. HEALTH lee el modelo de NEXUS del flow (`flows.yaml#<slug>` + BRs del registry) y
   **predice** el outcome SIN mirar la verdad externa.
3. Comparar predicción vs verdad:
   - `match` → eficacia confirmada en esa muestra.
   - `mismatch` → finding `efficacy_gap` (critical): el modelo es coherente pero
     INCORRECTO (drift no detectado o extracción errónea) — el hallazgo más valioso que
     HEALTH puede dar.
   - `insufficient` → el modelo no cubre lo necesario para predecir → gap honesto declarado.
4. Registrar `efficacy: {flows_probed, matches, mismatches, coverage}` en el reporte.

**HEALTHY sin efficacy probe** declara explícitamente: *"coherencia verificada, eficacia
no medida"* — nunca presenta coherencia como si fuera eficacia (CORE §2.6, deuda visible).

### Fase 9 — Performance + Regression + Write

**First-run guard.** Si `health_reports/` (o `probe_history/` en cross_project) está
vacío — primera corrida tras instalar — M2/M3/M4 (delta, baseline, trend) NO tienen
con qué comparar: **establecen baseline, no comparan, y NO generan findings**. La
ausencia de historial nunca es un finding — es el estado esperado de un framework
recién instalado.

**9.1 — Performance baseline (M3):** tiempo por skill vs baseline; > 30% → warning;
> 100% → critical. Sin baseline previo → solo registra, no compara. **9.2 — Regression
(M5):** si CORE bumpeó, skills lagging version, schemas no migrados. **9.3 — Auto-fix suggestions** (si `fix_suggestions: true`) —
propuestas, nunca aplicadas. **9.4 — Delta vs previous run (M2).** **9.5 — Trend (M4)**
ASCII de las últimas 30 corridas. **9.6 — Atomic write** a `health_reports/` o
`probe_history/`. Report con verdict.

## Lo que HEALTH NO hace

- No modifica framework files (read-only). No escribe en `.nexus/` de proyectos.
- No invoca skills con side effects. No corrige issues (suggestions only).
- No promueve nada. No depende del pipeline state de proyecto alguno.

## Tarjeta de Skill (CORE §22)

Al terminar — en cualquier outcome — HEALTH rinde:

```
┌─ NEXUS-HEALTH  ·  outcome: <status> ───────────────────────────┐
│ 1. ¿QUÉ HICE?   Verifiqué la salud del framework NEXUS.        │
│ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?  (objective_check)                  │
│    ✓ verdict_derivable_from_rules                              │
│    ✓ every_skill_checked              <N>/<N> (dinámico)       │
│    ✓ all_invariants_validated         7/7 NEXUS-INVs           │
│    ✓ destruc_contract_declared        <N>/<N> INV-007 clean    │
│    ✓ rules_document_consistent        RULES.md OK              │
│    ✓ no_language_hardcoding           <N>/<N> skills limpias   │
│    ✓ pipeline_skills_declare_obj_check <N>/<N> >=3 rules         │
│    ✓ every_skill_renders_report_card  <N>/<N> Tarjeta conforme │
│    ✓ companion_skills_recognized      <N> companion · higiene  │
│    ✓ skill_diagram_current            firma <hash> · CURRENT   │
│ 3. ¿QUÉ NO SÉ?   findings informativos · cross_project pend.   │
│ 4. EVIDENCIA   health_reports/health-<run_id>.yaml             │
│ 5. ¿QUÉ SIGUE?   verdict HEALTHY / DEGRADED / UNHEALTHY        │
└─────────────────────────────────────────────────────────────────┘
```

## Compliance (CORE §18)

- [x] Rinde la Tarjeta de Skill al architect en todo outcome (CORE §22).
- [x] `nexus_core_version: 1.29.0` + cumple RULES.md.
- [x] `runtime_mode: read_only`, `role: meta`, `layer: meta`.
- [x] Verifica los 7 NEXUS-INVs (incl. INV-006 — sin hardcoding de stack · INV-007 — no autonomous destruction)
  + vocabulario §21 + RULES.md R-10/R-11 + anti-acreción §19.
- [x] Verdict explícito (HEALTHY/DEGRADED/UNHEALTHY) — sin falsa positividad.
- [x] No escribe en proyectos ni modifica el framework.
- [x] Atomic write a `~/.claude/nexus/health_reports/` o `probe_history/`.
