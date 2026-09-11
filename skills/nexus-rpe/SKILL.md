---
name: nexus-rpe
description: >
  NEXUS Capa K — planificacion de remediacion. Dado un conjunto de hallazgos (code review,
  reconciliaciones, testing), construye el Fix Dependency Graph, lo ordena topologicamente
  y produce un plan con niveles de ejecucion y Critical Path — responde "en que orden
  ejecutar los fixes para que ninguno invalide el trabajo de otro", no "cual es el mas
  urgente". Trigger: "en que orden aplico los fixes?", "tengo muchos hallazgos",
  "planifica la remediacion", planning pre-sprint.
---

# NEXUS-RPE v1.29.0 (Capa K — planificación de remediación)

> **Comply with NEXUS-CORE v1.29.0** en `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

RPE responde **una sola pregunta**: *"¿en qué orden óptimo ejecutar los fixes para que
ninguno invalide o duplique el trabajo del otro?"*

Cuando hay >=8 hallazgos, la ordenación naïve por severidad genera retrabajo: un fix
CRITICAL puede invalidar 3 fixes HIGH aplicados en paralelo. RPE modela las dependencias
entre fixes como un DAG (Fix Dependency Graph) y resuelve el orden por sort topológico.

El output de mayor valor es la **Critical Path**: el subgrafo mínimo que desbloquea
todos los demás fixes. Siempre presente en el plan, siempre el primer elemento.

**Salvedad de modelo (B3 — punto ciego conocido).** RPE modela `fix→fix` (un fix bloquea a
otro), NO `decisión→información` (readiness). Si el verdadero primer paso es una
**decisión/bifurcación** —no un fix— queda **invisible** en el orden topológico. Usar RPE con
esa salvedad: para secuenciar decisiones (no fixes), RPE no es la herramienta.

## nexus_contract

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-rpe
layer: K
runtime_mode: interactive
requires: []                  # Capa K: precondicion real en P.1 (>=1 fuente: code_review O reconciliation)
produces:
  - .nexus/remediation_plans/<YYYYMMDD-HHmm>_plan.yaml
inputs:
  scope:     {required: false, default: all}        # all | cr_only | reconciliation_only
  quickplan: {required: false, default: false}      # true → solo Critical Path, sin niveles
  hostile:   {required: false, default: true}       # revisar aristas con adversarial lens
preconditions:
  - sources_present: true       # al menos una fuente materializada — gate P.1
  - findings_above_trivial: true  # total_findings >= 3 — gate P.0
scope_limits:
  no_code_modification: true
  no_registry_modification: true
  no_knowledge_production: true
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

## Scope formal

**In-scope:** planificación de orden de ejecución de fixes derivados de artefactos NEXUS
materializados — `code_review_reports/`, `_state.yaml#reconciliation`,
`testing_reports/`.

**Out-of-scope explícito:**
- Incidentes de producción activos o emergencias operacionales
- Hallazgos sin representación en un artefacto materializado
- Priorización de deuda técnica sin hallazgos formales
- Ejecución de los fixes (eso es nexus-fix + nexus-correct)

## Procedimiento

### Pre-fase — Sanity + Gates de valor

**P.0 — Header de ejecución (CORE §13-HE) + CORE check.** Obtener `repo_root` con
`git rev-parse --show-toplevel` (si falla: `[sin git]`) y renderizar inmediatamente:

```
====================================================
  NEXUS-RPE  v1.29.0  |  Capa K - planificacion remediacion
  proyecto : <basename(repo_root)>  |  run: iniciando
====================================================
```

Luego: leer `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

**P.1 — Verificar fuentes:**

```
Fuentes obligatorias (al menos una):
  ① code_review_reports/<latest>.yaml   ← primaria
  ② _state.yaml#reconciliation          ← BRs stale

Fuentes opcionales:
  ③ testing_reports/<latest>.yaml       ← impacto en tests
  ④ remediation_plans/<prev>.yaml       ← baseline para reconciliar con fix_log

Si ① y ② están ausentes → halt ERROR_NO_SOURCES:
  "No hay hallazgos materializados. Correr /nexus-code-review o verificar
   _state.yaml#reconciliation antes de planificar."
```

**P.1b — Selección de reporte más reciente:**
Para cada tipo de fuente: ordenar por `generated_at` o timestamp en filename → tomar el
más reciente. Si dos reportes del mismo tipo tienen <=24h de diferencia → emitir
`WARNING_STALE_CONFLICT` y presentar al architect para que elija cuál usar antes de
continuar.

**P.2 — Gates de valor:**

| Condición | Acción |
|---|---|
| `total_findings < 3` | halt — `WARN_TRIVIAL`: "Sólo N hallazgos. Usar /nexus-fix directamente es más eficiente." |
| `3 <= total_findings < 8` | Continuar + emitir `WARN_LOW_VALUE_OVERHEAD`: "RPE agrega valor cuando hay dependencias cross-fix; con N hallazgos la ordenación por severidad puede ser suficiente." |
| `total_findings >= 8` | Ejecución completa, sin advertencias de overhead |

> Los cortes 3/8 (y la ventana de 24h de `WARNING_STALE_CONFLICT` en P.1b) son umbrales
> tunables (override en `rpe_config`), no precisión: marcan dónde el overhead de planificar
> deja de pagar contra ordenar por severidad a mano.

**P.3 — Reconciliar con fix_log.yaml:**
Leer `.nexus/fix_log.yaml`. Para cada entry con `status: applied`:
- Si tiene `finding_id: CR-N` → marcar ese hallazgo como ya resuelto; excluir del FDG
- Si no tiene `finding_id` → intentar match fuzzy por `{file, line_range, category}`;
  si hay candidato único → proponer reconciliación [H] al architect antes de excluir

Resultados: `resolved_count`, `unresolved_count = total_findings - resolved_count`.
Si `unresolved_count < 3` → re-aplicar gate P.2 y posiblemente halt.

---

### Fase 1 — Materialización de nodos del FDG

Por cada hallazgo no resuelto de las fuentes:

```yaml
node:
  finding_id: CR-N              # o RECONCILE-N para BRs stale, TEST-N para testing
  source: code_review | reconciliation | testing
  severity: CRITICAL | HIGH | MEDIUM | LOW
  category: <categoría del hallazgo>
  location: {file: "...", line_start: N, line_end: N}
  status: pending
  depends_on: []                # se completa en Fase 2
  blocks: []                    # derivado en Fase 2
  on_critical_path: false       # derivado en Fase 5
  heuristic_basis: []           # qué heurísticas fundaron las aristas
  confidence: E | I | H
```

Conteo: `N_nodes = len(nodos materializados)`.

---

### Fase 2 — Inferencia de aristas del FDG

Aplicar las 6 heurísticas en orden de grado epistémico:

#### [E] H1 — Referencia explícita
El campo `suggested_fix.description` o `depends_on` del fix_package contiene una
referencia explícita a otro finding_id. Arista directa, grado [E]. No requiere
confirmación del architect.

**Ejemplo:** `CR-5.suggested_fix.description = "…después de aplicar CR-2…"` →
arista CR-2 → CR-5, grado [E].

#### [I] H2 — Contención estructural
Fix A modifica líneas L₁..L₂ en archivo F; fix B modifica una función o clase que
contiene estructuralmente L₁..L₂ en el mismo archivo (B cubre un rango que incluye
L₁..L₂). A debe preceder a B. Agnóstico de lenguaje — opera sobre rangos de líneas.

**Condición exacta:** `B.line_start <= A.line_start` AND `B.line_end >= A.line_end`.

#### [I] H3 — Raíz → síntoma en el mismo módulo
Fix A es CRITICAL o HIGH, categoría `correctness` o `security`. Fix B es MEDIUM o LOW,
categoría `refactor`, `style`, `duplication`, o `naming`, en el mismo módulo (mismo
directorio o mismo archivo). A precede a B. Premisa: refactorizar encima de un bug o
inyección duplica trabajo.

#### [I] H4 — Cadenas de categoría conocidas
Relaciones de precedencia documentadas, agnósticas de stack:

| A precede a | En condición |
|---|---|
| `dead_code` → `duplication` | mismo archivo o módulo |
| `security` (OWASP) → `refactor` | mismo handler o ruta |
| `architecture/god_class` → `solid/srp` | misma clase |
| `error_handling` → `logic` | mismo flujo o función |
| `correctness` (null/bounds) → `performance` | misma función |

#### [H] H5 — Dependencia de reconciliación
Fix A toca el mismo módulo donde una BR stale existe en `_state.yaml#reconciliation`.
Fix A debería preceder a la reconciliación de esa BR. Marcado [H] porque la
reconciliación puede ser temáticamente independiente del fix. Presentar al architect.

#### [H] H6 — Impacto en test
Fix A toca una función o clase referenciada en `testing_reports/` con un hallazgo
activo. Nodo A recibe flag `requires_test_review: true`. No genera arista automática
— el architect decide si el test debe actualizarse antes o después del fix.

**Política de materialización:**
- Aristas [E] e [I] → entran al FDG directamente
- Aristas [H] y flags [H] → se acumulan como `pending_proposals` para Fase 3

---

### Fase 3 — Confirmación de aristas [H] por el architect

Si `pending_proposals` no está vacío:

```
── Propuestas de dependencia [H] ───────────────────────────────
  Se encontraron N aristas hipotéticas que requieren tu confirmación:

  [H1] CR-4 → RECONCILE-BR-007
       Razón: CR-4 toca auth.service donde BR-007 está stale (H5)
       [s] sí, agregar esta dependencia
       [n] no, son independientes

  [H2] CR-9 (flag): requires_test_review
       Razón: CR-9 toca UserService.validate(), referenciada en testing_reports/
       [s] sí, marcar como test-sensitive
       [n] no es relevante

  [a] aceptar todas  [r] rechazar todas  [v] revisar una por una
```

Las propuestas aceptadas se convierten en aristas [I] (confirmación del architect eleva
de [H] a [I]). Las rechazadas se descartan. Si ninguna se confirma → plan sigue sin
ellas.

---

### Fase 4 — Detección de ciclos

Ejecutar DFS sobre el FDG. Si se detecta un ciclo:

```
⚠ CYCLE_DETECTED — el FDG tiene un ciclo que impide el sort topológico.

  Ciclo identificado: CR-3 → CR-7 → CR-11 → CR-3

  Opciones:
    [r] romper el ciclo: elegir una arista para eliminar
    [i] investigar: ver el detalle de cada arista del ciclo
    [m] el plan no puede generarse hasta resolver el ciclo
```

El architect rompe el ciclo manualmente. RPE no rompe ciclos autónomamente — una arista
que creó el ciclo podría ser la más importante del plan.

Mostrar para cada arista del ciclo: qué heurística la produjo y con qué grado [E/I/H].
Las aristas [H] son las primeras candidatas a romper.

Si el ciclo no se resuelve → halt `CYCLE_UNRESOLVED`.

---

### Fase 5 — Sort topológico + Critical Path

**Sort topológico:** Algoritmo de Kahn (basado en in-degree). Asignar `level` a cada
nodo: nivel 0 = sin dependencias; nivel N = dependencias máximas. Nodos en el mismo
nivel pueden ejecutarse en paralelo.

**Critical Path:** Subgrafo mínimo de nodos tal que su eliminación desconecte el mayor
número de nodos del resto. Algoritmo:
1. Calcular `descendants(v)` para cada nodo v
2. `threshold = N_total × 0.4` (en grafos profundos un nodo del CP desbloquea >=40%)
3. `critical_path = nodos con |descendants| >= threshold`. **Si menos de 1 nodo califica**
   — típico en grafos anchos-y-chatos: muchas raíces independientes, ningún nodo con 40%
   de descendientes — bajar el threshold al `|descendants|` del 3er nodo más conectado, de
   modo que el CP toma el top-3 por descendientes y **el camino primario siempre dispara**.
   Calibrado en el dogfood retrospectivo (2026-06-01, `nexus/_historia/dogfood_rpe/`): con N=24 el
   40% fijo nunca disparaba y caía siempre al fallback.

El CP es el primer elemento del plan. Si `--quickplan`, emitir solo el CP y terminar.

---

### Fase 6 — Reconciliación con fix_log.yaml

Recargar `fix_log.yaml` (estado actual, no el cargado en P.3 — puede haber cambiado
durante la sesión). Re-aplicar la reconciliación sobre los nodos del plan resultante.

Si algún nodo ahora tiene status `applied` → recalcular niveles y Critical Path.
Emitir: `"N items ya aplicados según fix_log.yaml — plan recalculado."`.

---

### Fase 7 — Escritura del artefacto y presentación

**Schema del plan:**

```yaml
plan_id: rpe-<YYYYMMDD-HHmm>
generated_at: <ISO-8601>
generated_from:
  - code_review_reports/<filename>
  - _state.yaml#reconciliation       # si se usó
sources_optional_used:
  testing_reports: true | false
status: active                        # active | completed | stale

summary:
  total_findings: N
  findings_resolved_before_plan: N
  findings_in_plan: N
  levels: N
  critical_path_length: N
  pending_proposals_unconfirmed: N    # aristas [H] no confirmadas
  value_overhead_warning: true | false

critical_path:
  finding_ids: [CR-N, ...]
  rationale: "<por qué este subgrafo desbloquea el resto>"

levels:
  - level: 0
    items:
      - finding_id: CR-2
        source: code_review
        severity: CRITICAL
        category: security
        status: pending
        depends_on: []
        blocks: [CR-5, CR-7, CR-9]
        on_critical_path: true
        requires_test_review: false
        heuristic_basis: [H3, H4]
        confidence: I
  - level: 1
    items: [...]

pending_proposals:
  - type: H5
    description: "..."
    proposed_edge: "CR-4 → RECONCILE-BR-007"
    awaiting_architect: true    # no confirmada
```

**Escribir** a `.nexus/remediation_plans/<YYYYMMDD-HHmm>_plan.yaml`.

**Presentar al architect:**

```
── NEXUS-RPE ─ Plan de Remediación ────────────────────────────────────────
  Hallazgos en plan: N  ·  Resueltos previo al plan: N  ·  Niveles: N

  ★ CRITICAL PATH  (ejecutar primero — desbloquean N fixes)
    [0] CR-2  CRITICAL · security         → blocks: CR-5, CR-7, CR-9
    [0] CR-7  HIGH     · architecture     → blocks: CR-11, CR-14
    [1] CR-11 HIGH     · solid/srp        → blocks: CR-13

  NIVEL 0  (N fixes — paralelos entre sí)
    CR-2  CRITICAL · security     ★CP
    CR-8  HIGH     · correctness
    CR-3  MEDIUM   · dead_code

  NIVEL 1  (N fixes — ejecutar después del nivel 0)
    CR-5  HIGH   · refactor      [depende de: CR-2]
    CR-7  HIGH   · architecture  ★CP  [depende de: CR-2]
    ...

  NIVEL 2 ...
  ...

  ⚠ Propuestas [H] sin confirmar: N  (ver remediation_plans/<plan>.yaml#pending_proposals)
  ⚠ WARN_LOW_VALUE_OVERHEAD activo  (si aplica)
  Plan guardado en: .nexus/remediation_plans/<YYYYMMDD-HHmm>_plan.yaml
──────────────────────────────────────────────────────────────────────────
```

---

## Tarjeta de Skill (CORE §22)

```
┌─ NEXUS-RPE  ·  outcome: <status> ──────────────────────────────────────┐
│ 1. ¿QUÉ HICE?   Construí el Fix Dependency Graph y produje el plan     │
│                 de remediación con Critical Path y niveles de           │
│                 ejecución topológicos.                                  │
│ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?                                             │
│    ✓ Fuentes verificadas y reporte más reciente seleccionado            │
│    ✓ Gates de valor aplicados (trivial / low_value)                     │
│    ✓ Aristas [E] e [I] derivadas de heurísticas H1-H4 especificadas    │
│    ✓ Aristas [H] presentadas al architect — no materializadas solas     │
│    ✓ Ciclos verificados — ninguno en el FDG final                       │
│    ✓ Sort topológico correcto — niveles asignados                       │
│    ✓ Critical Path identificado (subgrafo mínimo >=40% descendants)     │
│    ✓ Reconciliación con fix_log.yaml ejecutada                          │
│    ✓ Plan artifact escrito en .nexus/remediation_plans/                 │
│ 3. ¿QUÉ NO SÉ?   Heurísticas H5-H6 son [H] — pueden ser incorrectas   │
│                  si architect no las revisó. D9: si fix_log no tiene    │
│                  finding_id, la reconciliación es [H] (match fuzzy).   │
│                  El plan no se ha ejecutado — es planificación.        │
│ 4. EVIDENCIA   .nexus/remediation_plans/<plan_id>.yaml                 │
│ 5. ¿QUÉ SIGUE?   /nexus-fix <finding_id> comenzando por el Critical   │
│                  Path · /nexus-correct para fixes ya confirmados        │
└─────────────────────────────────────────────────────────────────────────┘
```

**Y la anexa** (CORE §22.2 regla 5): rendirla en la terminal no basta — lo que la skill
observó se pierde con el scroll. Al cerrar, en cualquier outcome:

```
python nexus/tools/bitacora.py append --skill nexus-rpe --outcome <outcome> --run-id <run_id> --archivo -
```

## Compliance (CORE §18)

- [x] Anexa esa Tarjeta a `.nexus/bitacora.md` (CORE §22.2 regla 5).
- [x] Rinde la Tarjeta de Skill al architect en todo outcome (CORE §22).
- [x] `nexus_core_version: 1.29.0` + cumple RULES.md.
- [x] `runtime_mode: interactive`, `layer: K`.
- [x] Scope formal documentado — no planifica emergencias operacionales.
- [x] [E/I/H] explícito por arista del FDG — heurísticas H1-H4 generan [I]; H5-H6 generan [H] con confirmación obligatoria del architect.
- [x] No modifica código, registry, ni artefactos NEXUS de comprensión.
- [x] Gates de valor activos: WARN_TRIVIAL (<3), WARN_LOW_VALUE_OVERHEAD (<8).
- [x] Ciclos detectados y escalados al architect — RPE no los rompe autónomamente.
- [x] `deletion: propose_only` + `git_actions: {commit: gated, push: forbidden}` (NEXUS-INV-007).
- [x] Project Isolation — opera sobre `.nexus/` del proyecto activo (NEXUS-INV-001).
- [x] D9 documentado: reconciliación completa requiere `finding_id` en fix_log entries; degradación a match fuzzy [H] si ausente.
- [x] **El dogfood retrospectivo es auto-validación, NO validación independiente (§2.6 regla 5, B3).** Corrió rpe SOBRE rpe (2026-06-01, `nexus/_historia/dogfood_rpe/`): reprodujo el orden de remediación e identificó ADR-020 como Critical Path — pero acreditar valor exige un baseline independiente, no la propia salida. Tómese como **coherencia interna, no eficacia probada**. Limitaciones conocidas: (L1) modela fix→fix, no decisión→información readiness — el primer paso real, si es una decisión/bifurcación, queda invisible en el orden topológico; (L2) threshold de Critical Path (40%) muy alto para grafos anchos → revisar en Bucket 2.
