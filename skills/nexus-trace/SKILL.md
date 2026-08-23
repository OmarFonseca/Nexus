---
name: nexus-trace
description: NEXUS Capa K — trazabilidad BR ↔ código ↔ test, read-only. Responde "¿dónde está implementado BR-144 y qué tests lo cubren?" ensamblando una vista de la evidencia §8 (file:line), la cobertura de tests §21.2 (covered/partial/untested/not_analyzed) y las dependencias semánticas §15.4 (depends_on/precondition_of) que hoy están dispersas en registry/flows/coverage_ledger. NO crea datos — los hace consultables. Granularidad file-level. Trigger con "/nexus-trace", "¿dónde está BR-XXX?", "¿qué tests cubren este flujo?", "traza esta regla al código". Requiere registry (para BRs) o flows. Read-only.
---

# NEXUS-TRACE v1.28.0 · Capa K — Trazabilidad BR ↔ Código ↔ Test

> **Comply with NEXUS-CORE v1.28.0** en `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

TRACE responde: *"¿dónde está implementado esto y qué lo cubre?"* — ensambla en una vista la
**evidencia §8** (file:line), la **cobertura de tests §21.2** y las **dependencias semánticas §15.4**
que hoy viven dispersas en `registry/`, `flows.yaml` y `coverage_ledger.yaml`. **No crea datos: los
hace consultables.** Operacionaliza la trazabilidad que B2 pedía. Granularidad file-level.

## nexus_contract (Capa K — CORE §7.1)

```yaml
nexus_core_version: 1.28.0
skill_name: nexus-trace
layer: K
runtime_mode: interactive          # read-only: ensambla una vista, NO escribe
requires: []
produces:
  - vista de trazabilidad (efímera por default)
inputs:
  target: {required: true}          # BR-id | flow-slug | archivo
preconditions:
  - registry_present                 # para trazar un BR; para flow/archivo basta flows.yaml
scope_limits:
  no_code_modification: true
  no_canonical_write: true
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

Capa K §7.1: NO declara `objective_check`/`exit_gates`. Integridad = precondición + verificación del architect + Tarjeta §22.

## Procedimiento

### P.0 — Header de ejecución (CORE §13-HE). Primera instrucción, antes de cualquier tool call.

```
====================================================
  NEXUS-TRACE  v1.28.0  |  Capa K - trazabilidad BR-codigo-test
  proyecto : <basename(repo_root)>  |  run: iniciando
====================================================
```

### Pre-fase
**P.1** CORE check (session-cache §13 P.1). **P.2** verificar `registry_present` si el `target` es un BR
(si es flow/archivo, basta flows.yaml); sin la fuente → halt `no_knowledge_source`. Sparse-load del
registry (§15.2) si aplica.

### Fase 1 — Implementación (§8)
Para el `target`:
- BR-id → su `evidence: [{file, line_start, line_end}]` (§8) = la implementación; su `flow_refs` → flows.
- flow-slug → sus reglas/branches con sus `evidence` file:line.
- archivo → los flows/BRs cuya evidencia lo cita (inverso).

### Fase 2 — Tests (§21.2)
Cobertura del/los flow(s) o BR involucrados. **Fuentes, en orden de autoridad:**
1. `coverage_ledger.yaml` campo `test_coverage_status` (§21.2: covered | partial | untested | not_analyzed)
   + sus test files vinculados, **si el ledger lo trae**.
2. **Fallback** si el ledger NO tiene §21.2 (proyecto que registra el vínculo test↔regla en otro lado):
   `registry/acceptance_criteria.yaml` campo `tests:` de los AC `derived_from_br`/`derived_from_flow` del
   target. `tests: []` ⇒ **untested** (no `covered`); `tests:[{...}]` poblado ⇒ **covered/partial** según
   cubra todo el comportamiento o solo parte (la nota del AC suele decir qué lado queda sin test).
3. Sin ninguna de las dos fuentes → `not_analyzed`.

**Guard anti-fabricación (§2.6 — OBLIGATORIO):** todo test que se reporte (nombre + file:line) debe
**existir verificablemente** en ese file:line (leelo/grepéalo antes de afirmarlo). Si no puedes confirmar que
existe → **NO lo reportes**; degradá a `not_analyzed`/gap. Prohibido inferir un nombre de test "plausible"
desde la narrativa del BR. `branch_coverage`/`understanding` del ledger es cobertura de **modelado**, NO de
tests: no la presentes como cobertura de tests. Ante duda, `not_analyzed` honesto gana a `covered` inventado.

### Fase 3 — Contexto semántico (§15.4)
Para BRs: `depends_on` / `precondition_of` — qué otras reglas asume o condiciona (profundidad 1).

### Fase 4 — Vista + Tarjeta
Ensamblar la vista (efímera). **NO escribe `.nexus/` ni código.** Tarjeta §22.

## Output

```yaml
trace:
  target: <BR-id | flow | archivo>
  implementation: [{file, line_start, line_end}]              # evidencia §8
  flows: [flow-slug]
  tests: {status: covered|partial|untested|not_analyzed, files: [...]}   # §21.2
  semantic_deps: {depends_on: [BR...], precondition_of: [BR...]}          # §15.4 (solo BRs)
  gaps: [evidencia incompleta | coverage not_analyzed | flujo no extraído]  # declarados, no inventados
  granularity: file_level
```

## Lo que TRACE NO hace
- NO crea datos: ensambla evidencia/cobertura/deps **ya existentes**. NO escribe `.nexus/` ni código.
- NO valida intención (eso es `nexus-validate`). NO juzga calidad (eso es code-review).
- NO sigue call-chains (granularidad file-level — el call-level del grafo se archivó).

**No es el único que ensambla esta vista (solape S7).** Hoy conviven tres ensambladores de
BR↔código↔test: esta skill, el andamiaje P.1 de `nexus-design` (que lo arma ad-hoc para su
área) y el `--drill-into` de `nexus-entrypoint`. **TRACE es la fuente canónica** — es la única
que verifica que cada test citado exista de verdad antes de reportarlo cubierto (P.2), y por
eso puede decir `not_analyzed` en vez de inventar cobertura. Los otros dos son vistas de
conveniencia; ante discrepancia, gana ésta.

## Tarjeta de Skill (CORE §22)

```
┌─ NEXUS-TRACE  ·  outcome: <status>  ·  <run_id> ──────────────┐
│ 1. ¿QUÉ HICE?   Tracé <target> a código + tests + deps.       │
│ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?                                    │
│    impl: <N> file:line (§8) · tests: <status> (§21.2) ·       │
│    deps: depends_on <N> / precondition_of <N> (§15.4)         │
│ 3. ¿QUÉ NO SÉ?   gaps: <evidencia incompleta / not_analyzed>; │
│    granularidad file-level (no call-level)                    │
│ 4. EVIDENCIA   vista de trazabilidad (efímera)                │
│ 5. ¿QUÉ SIGUE?   usar la traza (revisar impl/tests del target)│
└─────────────────────────────────────────────────────────────────┘
```

## Compliance (CORE §18)
- [x] Rinde la Tarjeta de Skill en todo outcome (§22).
- [x] `nexus_core_version: 1.28.0` · `layer: K` · `runtime_mode: interactive` (§7.1).
- [x] Reusa §8 (evidencia) + §21.2 (test_coverage) + §15.4 (deps); NO crea datos.
- [x] Read-only: NO escribe `.nexus/`, NO toca código (§3, §18.1).
- [x] Gaps **declarados** (§2.6 — evidencia incompleta / not_analyzed no se inventan).
- [x] Cobertura de tests: fuente autoritativa (ledger §21.2 → fallback `acceptance_criteria.yaml.tests`);
      todo test reportado verificado en su file:line (guard anti-fabricación §2.6); `tests:[]` ⇒ untested.
- [x] `deletion: propose_only` · `git_actions: {commit: gated, push: forbidden}` (§18.1).
