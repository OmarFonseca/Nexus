---
name: nexus-testing
description: NEXUS Capa K — motor de validación adversarial post-cambio. Se ejecuta siempre después de cambios de código para determinar si el cambio es seguro. NO corrige — intenta romper el sistema con 6 modos de validación (estructural, conductual, regresión, contradicción, runtime, arquitectónica) y genera evidencia para /nexus-fix o /nexus-correct. Trigger: "prueba esto", "¿se rompió algo?", "valida el cambio", fix aplicado, refactor terminado. Actúa como enemigo del cambio: un cambio no es seguro porque compile.
---

# NEXUS-TESTING v1.29.0 (Capa K — validación adversarial)

> **Comply with NEXUS-CORE v1.29.0** en `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

TESTING responde **una sola pregunta**: *"¿este cambio de código es seguro o rompió algo?"*

Actúa como **enemigo del cambio** — intenta demostrar que está roto. Solo si falla en
romperlo puede elevar la confianza. La ausencia de errores observados NO equivale a
correctitud.

## nexus_contract

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-testing
layer: K
runtime_mode: interactive
requires: [nexus-inventory]
produces:
  - .nexus/testing_reports/<ISO-8601>_testing.yaml
inputs:
  scope: {required: false, default: full}      # full | since_hash:<hash> | flows:<ids>
  mode:  {required: false, default: all}       # all | structural | behavioral | regression | contradiction | runtime | architectural
  hostile: {required: false, default: true}    # modo adversarial activo
preconditions:
  - inventory_present: true                    # requiere .nexus/inventory.yaml
  - codebase_readable: true
scope_limits:
  no_code_modification: true
  ephemeral_test_execution: permitted          # CORE 3 (ADR-020/G16.5): F5 corre tests existentes con gate del architect
  no_knowledge_production: true               # valida, no produce conocimiento nuevo
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

## Principio central

NEXUS-TESTING no intenta demostrar que el sistema funciona.

Intenta demostrar que **está roto**.

La ausencia de errores observados NO equivale a correctitud. Un cambio no es seguro
porque compile. Un cambio no es seguro porque pase tests básicos.

Todo hallazgo se clasifica epistemológicamente (CORE §4):
- **[E] Evidencia** — observado directamente en código o runtime
- **[I] Inferencia** — derivado lógicamente de evidencia
- **[H] Hipótesis** — posible pero no verificado

Nunca promover `[H] → [E]` sin evidencia verificable (NEXUS-INV-003).

## Núcleo irreducible vs overlap (ADR-020 — Garantía Honesta)

TESTING comparte maquinaria con otras skills de Capa K y **no lo oculta**:

- validación estructural / regresión → solapa con **nexus-debug**
- validación conductual / contradicción → solapa con **nexus-sentinel** (drift de conocimiento)
- validación arquitectónica → solapa con **nexus-code-review** y **nexus-audit**

Lo que **ninguna otra skill cubre** — el núcleo que justifica la existencia de TESTING —
es la **detección de false_fix** (F3.5): un cambio que aparenta corregir pero (a) no altera
el comportamiento (cosmético: renombre, whitespace), (b) silencia el error (`except: pass`,
default sin manejo, logger suppress), o (c) contradice una BR del impact_set. Eso, bajo
postura adversarial reactiva inmediatamente post-cambio, es el territorio propio de TESTING.

**El test más barato de false_fix es el ejemplo ANTES/DESPUÉS de la hipótesis** (fix P.5,
si existe en `fix_log#hypothesis`): entrada concreta con salida esperada antes y después.
Ejecutarlo primero — si la salida sigue siendo la de ANTES, es false_fix del tipo (a) sin
importar qué diga el resto de la suite; y si nunca fue la de ANTES, el defecto reportado no
era el que se corrigió. Es la única aserción que el propio análisis se comprometió a que
cambiara, así que refutarla es barato y concluyente. Ausencia del ejemplo NO es hallazgo de
TESTING (es deuda del análisis) — se reporta como cobertura no disponible, sin inventarlo.

**Salvedad de honestidad (B4 — §2.6 regla 5).** TESTING corre **reactivamente post-cambio**:
conoce el fix y el contexto que el pipeline ya produjo. Por eso cazar un false_fix es
**confirmación informada por el pipeline, NO descubrimiento independiente** — acreditar valor
de *descubrimiento* exigiría un escenario ciego (el false_fix no pre-señalado por otra skill).
Presentar la detección como descubrimiento independiente sería sobre-atribución (la misma
trampa que §2.6 regla 5 / B2). Lo que TESTING sí prueba sin reservas: que su veredicto no es
vacío (un `PASSED` falso lo invalidaría) y que el false_fix declarado resiste su postura
adversarial. El valor de descubrimiento independiente queda **por medir** (escenario ciego —
tarea del architect).

**Regla de dueño único** cuando varias skills apliquen: false_fix → TESTING · drift de
conocimiento → SENTINEL · confirmación de hipótesis de bug → DEBUG · calidad pre-PR →
CODE-REVIEW. Las demás fases de TESTING (estructural, conductual, regresión, contradicción,
runtime, arquitectónica) son red de seguridad reactiva, no reclamo de exclusividad.

## Procedimiento

### Pre-fase — Sanity + Carga de contexto

**P.0 — Header de ejecución (CORE §13-HE). Primera instrucción, antes de cualquier tool
call.** Obtener `repo_root` con `git rev-parse --show-toplevel` (si falla: `[sin git]`).
Renderizar inmediatamente:

```
====================================================
  NEXUS-TESTING  v1.29.0  |  Capa K - validacion adversarial
  proyecto : <basename(repo_root)>  |  run: iniciando
====================================================
```

**P.1 — CORE check.** **P.2 — Verificar `.nexus/`**: si no existe → halt "Correr
`/nexus-prepare` primero."

**P.3 — Cargar contexto del proyecto:**
- `drift.yaml` — cambios detectados por SENTINEL (qué archivos cambiaron)
- `coverage_ledger.yaml` — BRs y su evidencia
- `flows.yaml` — flows modelados
- `operational_map.yaml` — mapa de comandos y paths
- `validation.yaml` — estado previo de validación
- `_state.yaml` — reconciliation activa + impact_set
- `git diff HEAD~1..HEAD` — diff del cambio en scope

Si no hay `drift.yaml` reciente (<24h) y no hay diff de git → preguntar al architect:
`"No se detectaron cambios recientes. ¿Ejecutar igual? [s/n]"`

**P.4 — Determinar scope:** si `_state.yaml#reconciliation` tiene entry `open` →
cargar `impact_set` como scope primario. Si no → derivar del diff git.

### Fase 1 — Validación Estructural

Objetivo: **romper la estructura antes de analizar comportamiento**.

Verificar en los archivos del scope:
- **Imports rotos**: referencias a módulos que fueron movidos, renombrados o eliminados
- **Firmas incompatibles**: funciones/clases modificadas con callers que usan firma anterior
- **Contratos rotos**: exports removidos que otros archivos importan
- **Referencias inexistentes**: variables, constantes, tipos que ya no existen
- **Ciclos de dependencia**: nuevas dependencias circulares introducidas

Mapear cada archivo modificado contra `operational_map.yaml` — ¿algún `handler` o
`endpoint` apunta a código que ya no existe?

```yaml
structural_issue:
  file: <path>
  line: <N>
  kind: broken_import | missing_reference | signature_change | circular_dep | contract_break
  confidence: "[E|I|H]"
  impact: <descripción>
```

Output: `structural_validation_report` (lista de issues o `CLEAN`).

### Fase 2 — Validación Conductual

Objetivo: **verificar que los flows del `flows.yaml` siguen siendo coherentes con el
código actual**.

Para cada flow en el scope (priorizar: `status: stale`, flows en el impact_set):
- Trazar el path desde el flow hasta el código via `evidence[].file:line`
- Leer esas líneas en el estado actual del código
- Comparar contra la descripción del flow: ¿el código hace lo que el flow predice?
- Detectar: ¿el flow mencionaba una condición que ya no existe? ¿Un branch que cambió?

Preguntas obligatorias por flow:
1. ¿El comportamiento sigue siendo el mismo? [E/I/H]
2. ¿Qué cambió?
3. ¿Qué dejó de ocurrir?
4. ¿Qué apareció nuevo?

```yaml
behavioral_finding:
  flow_id: <id>
  status: coherent | drift_detected | partially_broken | broken
  confidence: "[E|I|H]"
  detail: <descripción>
  evidence: [{file: <path>, line_start: <N>, line_end: <N>}]
```

Output: `behavioral_validation_report`.

### Fase 3 — Validación de Regresión

Objetivo: **detectar comportamiento roto por cambios aparentemente seguros**.

Estrategia adversarial — asumir que el cambio rompió algo no obvio:

**3.1 — Regresión directa:** ¿el archivo modificado tiene tests relacionados?
(`_test`, `test_`, `.spec.`). Si existen → analizar si el código bajo test cambió de
forma incompatible con los tests (sin ejecutarlos todavía — análisis estático primero).

**3.2 — Regresión indirecta:** ¿qué otros archivos llaman a las funciones/clases
modificadas? Grep en el codebase por nombre de función/clase. Para cada caller:
¿el cambio en la firma o comportamiento rompe el caller?

**3.3 — Regresión en cascade:** ¿alguna BR del impact_set tiene `depends_on` o
`precondition_of`? → esas BRs también pueden estar rotas aunque no estén en el diff.

**3.4 — Happy path vs edge cases:** ¿el cambio solo maneja el caso feliz?
Buscar condiciones (`if/else`, `try/except`, `switch`) que el cambio podría haber
ignorado o roto.

**3.5 — Detección de falso fix:** buscar activamente:
- Fix cosmético: cambio que no altera comportamiento (renombre, whitespace)
- Silenciamiento de errores: `try/except: pass`, logger suppress, retorno de default
  sin manejar el error real
- Fix que contradice una BR: comparar el cambio con las BRs del impact_set
- Fix basado en hipótesis débil: buscar BRs con `confidence: HIPOTESIS` relacionadas

```yaml
regression:
  type: direct | indirect | cascade | hidden | partial | false_fix
  location: <file:line>
  trigger: <qué causó la regresión>
  confidence: "[E|I|H]"
  severity: low | medium | high | critical
```

Output: `regression_report` (incluye `false_fix_candidates`).

### Fase 4 — Validación de Contradicción

Objetivo: **detectar inconsistencias entre el conocimiento de NEXUS y el código real**.

Comparar:
- BRs del `coverage_ledger.yaml` en el impact_set → leer las líneas de `evidence`:
  ¿el código en `file:line` aún implementa la BR tal como está documentada?
- `validation.yaml` → BRs con `status: validated` cuya evidencia cambió → contradicción
- `operational_map.yaml` paths → ¿los paths de ejecución modelados aún existen en código?
- Flows vs código actual → ¿flows que predicen comportamiento que el código ya no implementa?
- `architect_verified_brs` → BRs verificadas por el architect que pudieron ser
  invalidadas por el cambio (SENTINEL las habrá staleado, pero TESTING verifica el código)

```yaml
contradiction:
  source_a: <qué predice NEXUS — BR-ID/flow-ID/map-path>
  source_b: <qué dice el código ahora>
  delta: <la discrepancia>
  confidence: "[E|I|H]"
  severity: informational | warning | critical
```

Output: `contradiction_report`.

### Fase 5 — Validación de Runtime

Objetivo: **observar el comportamiento real si es posible**.

**5.1 — Tests existentes:** buscar suite de tests (`pytest`, `jest`, `go test`, etc.)
via el `stack_profile` del proyecto.
- Identificar tests relacionados al scope del cambio
- Reportar: `"Encontré N tests relacionados. ¿Ejecutarlos? [s/n]"`
- Si el architect confirma → ejecutar con timeout 60s; capturar output completo
  (passed/failed, errores, stack traces)

**5.2 — Análisis estático de risks de runtime** (complemento o si no hay tests):
- **Race conditions**: código async/concurrent modificado — ¿locks correctos?
- **Memory leaks**: recursos abiertos sin cierre, loops sin condición de salida
- **Error silencing**: `except: pass`, catch vacío, retorno silencioso de None/null
- **Retries infinitos**: loops sin condición de corte segura
- **Inconsistencias de estado**: operaciones que deberían ser atómicas pero no lo son

```yaml
runtime_risk:
  kind: test_failure | race_condition | memory_leak | error_silencing | infinite_retry | state_inconsistency
  location: <file:line>
  description: <descripción>
  confidence: "[E|I|H]"
  severity: low | medium | high | critical
```

Output: `runtime_validation_report`.

### Fase 6 — Validación Arquitectónica

Objetivo: **detectar degradación de la arquitectura**.

Analizar archivos modificados contra los boundaries declarados en `flows.yaml` y
`project_profile.yaml` (si existe):
- **Acoplamiento**: ¿el cambio introdujo dependencias entre módulos que deberían
  estar desacoplados?
- **Boundary violations**: ¿código de una capa accede directamente a otra capa opaca?
- **Duplicación**: ¿se replicó lógica que ya existía en otro módulo?
- **Complejidad**: funciones >50 líneas, anidamiento >3 niveles
- **SOLID violations**: SRP (clase con múltiples responsabilidades), OCP (modificación
  de clase base), DIP (dependencia directa de implementación sin abstracción)

```yaml
architectural_finding:
  category: coupling | boundary_violation | duplication | complexity | solid_violation
  location: <file:line>
  description: <descripción>
  severity: SAFE | WARNING | CRITICAL
  confidence: "[E|I|H]"
```

Output: `architectural_validation_report`.

### Fase 7 — Análisis de impacto + Decisión

**7.1 — Consolidar todos los hallazgos** de Fases 1–6.

**7.2 — Calcular `confidence_score`:**
```
confidence_score = (validaciones_OK / total_validaciones) - severity_penalty
severity_penalty  = critical_count × 0.30 + high_count × 0.15 + medium_count × 0.05
```
Rango 0.0 (completamente inseguro) — 1.0 (máxima confianza posible).

> Los pesos de penalización (0.30/0.15/0.05) y los cortes de `operational_safety`
> (0.85/0.65/0.5) son una heurística de agregación tunable, NO una medición: ordenan la
> severidad relativa de los hallazgos para resumirlos en un número, pero la decisión real
> se funda en los hallazgos `[E/I/H]` individuales, no en el score. Override en `testing_config`.

**7.3 — Determinar `operational_safety`:**
- `SAFE`: 0 critical + 0 high, score >= 0.85
- `SAFE_WITH_RISKS`: 0 critical, <=2 high, score >= 0.65
- `UNSAFE`: >=1 critical O score < 0.5
- `UNKNOWN`: evidencia insuficiente

**7.4 — Emitir `decision`:**

| Condición | Decision |
|---|---|
| 0 findings críticos/altos + score >= 0.85 | `APPROVED` |
| 0 críticos + warnings + score >= 0.65 | `APPROVED_WITH_WARNINGS` |
| >=1 alto + sin críticos | `NEEDS_REVIEW` |
| >=1 crítico | `UNSAFE` |
| regresión crítica en flows principales | `ROLLBACK_RECOMMENDED` |
| scope incompleto o context insuficiente | `INSUFFICIENT_EVIDENCE` |

**7.5 — Si hay hallazgos accionables** → generar paquete de evidencia para FIX/CORRECT:
```yaml
evidence_for_fix:
  flows_affected: [<flow-IDs>]
  brs_affected: [<BR-IDs>]
  components_affected: [<file:line>]
  reproduction_paths: [<descripción de cómo reproducir>]
  contradictions: [<lista>]
  runtime_impact: <descripción>
```

**7.6 — Atomic write** a `.nexus/testing_reports/<ISO-8601>_testing.yaml`.

### Fase 8 — Report

```
NEXUS_TESTING_REPORT
─────────────────────────────────────────────────────────
executive_summary     : <una línea: qué pasó>
decision              : APPROVED | APPROVED_WITH_WARNINGS | NEEDS_REVIEW | UNSAFE |
                        ROLLBACK_RECOMMENDED | INSUFFICIENT_EVIDENCE
confidence_score      : <0.0–1.0>
operational_safety    : SAFE | SAFE_WITH_RISKS | UNSAFE | UNKNOWN
─────────────────────────────────────────────────────────
validation_scope      : <archivos, flows, BRs evaluados>
successful_validations: N de N validaciones OK
failed_validations    : [lista con severidad, tipo y evidencia [E/I/H]]
─────────────────────────────────────────────────────────
false_fix_candidates    : [lista]   ← NÚCLEO: va primero a propósito. Es lo único que
                                      esta skill cubre y ninguna otra; si hay uno, es
                                      EL hallazgo, no un ítem más de la lista
─────────────────────────────────────────────────────────
contradictions_detected : [lista]   ← territorio compartido (sentinel)
regressions_detected    : [lista]   ← territorio compartido (debug)
runtime_risks           : [lista]
architectural_risks     : [lista]   ← territorio compartido (code-review, audit)
unresolved_hypotheses   : [lo que quedó como [H] sin verificar]
─────────────────────────────────────────────────────────
rollback_recommendation : NONE | RECOMMENDED — <razón>
next_actions            : [acciones específicas — /nexus-fix con evidencia, etc.]
─────────────────────────────────────────────────────────
```

## Lo que TESTING NO hace

- No modifica código. No aplica fixes. No produce conocimiento nuevo.
- No escribe en `coverage_ledger.yaml`, `flows.yaml` ni `registry/`.
- No ejecuta código sin confirmación del architect.
- No emite `APPROVED` con evidencia insuficiente — usa `INSUFFICIENT_EVIDENCE`.
- No asume que el cambio es correcto porque compile o porque el architect lo diga.

## Tarjeta de Skill (CORE §22)

```
┌─ NEXUS-TESTING  ·  outcome: <decision> ────────────────────────┐
│ 1. ¿QUÉ HICE?   Intenté romper el cambio. Fallé (o no).        │
│ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?                                     │
│    ✓ structural_validation    <N> checks · <N> issues          │
│    ✓ behavioral_validation    <N> flows · <N> drift            │
│    ✓ regression_validation    <N> callers · <N> regressions    │
│    ✓ contradiction_validation <N> BRs · <N> contradicciones    │
│    ✓ runtime_validation       <N> risks detectados             │
│    ✓ architectural_validation <N> findings                     │
│    → confidence_score: <0.0–1.0>                              │
│ 3. ¿QUÉ NO SÉ?   hipótesis no verificadas · runtime no obs.   │
│ 4. EVIDENCIA   testing_reports/<ISO>_testing.yaml             │
│ 5. ¿QUÉ SIGUE?   <decision> — ver next_actions               │
└─────────────────────────────────────────────────────────────────┘
```

**Y la anexa** (CORE §22.2 regla 5): rendirla en la terminal no basta — lo que la skill
observó se pierde con el scroll. Al cerrar, en cualquier outcome:

```
python nexus/tools/bitacora.py append --skill nexus-testing --outcome <outcome> --run-id <run_id> --archivo -
```

## Compliance (CORE §18)

- [x] Rinde la Tarjeta de Skill al architect en todo outcome (CORE §22).
- [x] Anexa esa Tarjeta a `.nexus/bitacora.md` (CORE §22.2 regla 5).
- [x] `nexus_core_version: 1.29.0` — cumple RULES.md.
- [x] `runtime_mode: interactive` — Capa K §7.1.
- [x] No modifica código ni produce conocimiento nuevo.
- [x] Clasificación epistemológica [E/I/H] en todos los hallazgos (CORE §4 / NEXUS-INV-003).
- [x] Atomic write a `.nexus/testing_reports/`. Project Isolation. INV-007.
