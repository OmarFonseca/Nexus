---
name: nexus-code-review
description: NEXUS Capa K — revisión técnica adversarial de código CONTRA EL CONOCIMIENTO NEXUS. Su aporte que ninguna revisión genérica da: detectar código que CONTRADICE las BRs y flows documentados del proyecto (Fase 3.2) y comprensión inversa contra el registry (Fase 10). Requiere INVOCACIÓN EXPLÍCITA: "/nexus-code-review", "contrasta el código contra las BRs", "¿esto contradice alguna regla documentada?", o un barrido completo de 12 dimensiones pre-PR pedido a propósito. NO se auto-activa con "revisa este código" ni "¿está bien escrito?" — para revisión genérica de calidad el análisis nativo alcanza y es mucho más barato (REDISEÑO-K Fase 0). NO valida comportamiento — eso es /nexus-testing. Produce fix_packages accionables para /nexus-fix.
---

# NEXUS-CODE-REVIEW v1.27.0 (Capa K — revisión técnica adversarial)

> **Comply with NEXUS-CORE v1.29.0** en `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

CODE-REVIEW responde **una sola pregunta**: *"¿está bien escrito este código?"*

Actúa como **enemigo del código** — intenta demostrar que está mal diseñado, que tiene
deuda oculta, que va a romperse mañana. Solo si falla en encontrar problemas puede elevar
la confianza en la calidad.

> **Fase 0 de REDISEÑO-K (decisión 1.1, ejecutada 2026-08-18).** Lo medido en EXP-0.1:
> ~85% de estas 12 fases es análisis estático que Claude Code hace igual sin NEXUS, y
> auto-activarse ante cualquier "revisa este código" competía por activación contra esa
> capacidad nativa por 2-4x el costo. **Lo deprecado es la superficie de activación
> automática, no la capacidad**: las 12 fases siguen completas y corren igual cuando se
> invoca a propósito. **Lo protegido es el cross-ref**: la Fase 3.2 (código que contradice
> BRs documentadas) y la Fase 10 (comprensión inversa contra el registry) son el aporte
> que ninguna revisión genérica da — no se adelgazan ni se saltean. Deprecación
> REVERSIBLE: revertir el commit restituye el trigger amplio. Pasar al modo-lean por
> default es Fase 2, condicional a validar antes el [H] de Fase 1.

**Distinción crítica con nexus-testing:**

| | nexus-testing | nexus-code-review |
|---|---|---|
| Pregunta | ¿este cambio rompió algo? | ¿está bien escrito este código? |
| Trigger | post-cambio, reactivo | on-demand, proactivo |
| Scope | archivos modificados (diff) | configurable: full/module/file |
| Output | decisión de seguridad | decisión de calidad + fix_packages |

Secuencia natural: `/nexus-code-review` → `/nexus-fix` o `/nexus-correct` → `/nexus-testing`

## nexus_contract

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-code-review
layer: K
runtime_mode: interactive
requires: [nexus-inventory]
produces:
  - .nexus/code_review_reports/<ISO-8601>_code_review.yaml
  # Pérdida declarada: serie temporal en .nexus/ (borrable con git clean). Perderla degrada la TENDENCIA, no decisiones — nada aquí se asume persistente.
inputs:
  scope:        {required: false, default: full}   # full | diff | module:<path> | file:<path>
  mode:         {required: false, default: full}   # full | quick
  max_findings: {required: false, default: 15}     # cap de output al architect (full: 15, quick: 5)
  hostile:      {required: false, default: true}
preconditions:
  - inventory_present: true
  - codebase_readable: true
scope_limits:
  no_code_modification: true
  no_knowledge_production: true
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

**Modo `--quick`**: solo Fases 1 + 2 + 5 (correctitud + código muerto + SOLID). Rápido,
ideal pre-commit. `max_findings` default: 5.

**Modo `--full`**: las 12 fases. Ideal pre-PR, auditoría periódica. `max_findings` default: 15.

## Principio central

Código que funciona no implica código correcto.
Código correcto no implica código mantenible.
Código mantenible no implica código seguro.
Código seguro no implica código escalable.

No asumir que el código es correcto porque compile, porque pase tests, o porque el
architect lo diga. Intentar activamente demostrar que está mal.

Todo hallazgo se clasifica epistemológicamente (CORE §4):
- **[E] Evidencia** — observado directamente en código
- **[I] Inferencia** — derivado lógicamente de evidencia
- **[H] Hipótesis** — posible pero no verificado

Nunca promover `[H] → [E]` sin evidencia verificable.

## Schema de hallazgo

```yaml
finding:
  id: CR-<N>
  phase: correctness | dead_code | duplicate | overlap | oop_risk | solid |
         architecture | performance | concurrency | security | complexity |
         maintainability | contradiction | inverse_comprehension
  severity: CRITICAL | HIGH | MEDIUM | LOW | INFO
  confidence: "[E|I|H]"
  location: <file:line>
  description: <qué está mal y por qué importa>
  fix_package:
    description: <qué hacer>
    before: |
      <snippet actual>
    after: |
      <snippet sugerido>
    target_skill: nexus-fix     # TODO fix_package entra por /nexus-fix (R.1b clasifica);
                                # CORRECT solo recibe fixes `confirmed` de fix --confirm (1.21.0)
```

## Procedimiento

### Pre-fase — Contexto + Scope

**P.0 — Header de ejecución (CORE §13-HE). Primera instrucción, antes de cualquier tool
call.** Obtener `repo_root` con `git rev-parse --show-toplevel` (si falla: `[sin git]`).
Renderizar inmediatamente:

```
====================================================
  NEXUS-CODE-REVIEW  v1.28.0  |  Capa K - revision tecnica
  proyecto : <basename(repo_root)>  |  run: iniciando
====================================================
```

**P.1 — CORE check.** **P.2 — Verificar `.nexus/`**: si no existe → halt.

**P.3 — Cargar contexto:**
- `inventory.yaml` — unidades del codebase
- `operational_map.yaml` — boundaries declarados
- `flows.yaml` — comportamiento modelado
- `coverage_ledger.yaml` — BRs con evidencia
- `_state.yaml` — reconciliación activa + scope_exclusions

**P.4 — Determinar scope:**
- `full` → todo el codebase (filtrado por scope_exclusions)
- `diff` → `git diff HEAD~1..HEAD` (archivos modificados)
- `module:<path>` → directorio específico
- `file:<path>` → archivo específico

Si `--mode quick` → saltar a Fase 1, luego Fase 2, luego Fase 5, luego Fase 11.

---

### Fase 1 — Correctitud

Objetivo: **encontrar comportamiento incorrecto antes de analizar estructura**.

Buscar en los archivos del scope:
- **Errores lógicos**: condiciones incorrectas (`>` en lugar de `>=`), inversiones de
  boolean, comparaciones defectuosas
- **Null / None handling**: acceso a atributos sin guard, retornos implícitos de None
  usados como valores válidos
- **Edge cases ignorados**: funciones que no manejan lista vacía, zero, string vacío,
  valor máximo/mínimo
- **Excepciones no controladas**: llamadas a externos (IO, red, DB) sin `try/except`
- **Validaciones faltantes**: entradas de usuario o de red usadas sin sanitización
- **Comportamiento inesperado**: código que hace algo distinto a lo que su nombre indica

Preguntas obligatorias por función analizada:
1. ¿Qué pasa si el input es vacío/null/cero?
2. ¿Qué pasa en el peor caso?
3. ¿El nombre de la función coincide con lo que hace?

```yaml
correctness_issue:
  kind: logic_error | null_handling | missing_edge_case | unhandled_exception |
        missing_validation | misleading_name
  location: <file:line>
  description: <descripción>
  confidence: "[E|I|H]"
  severity: CRITICAL | HIGH | MEDIUM | LOW
```

Output: `correctness_report`.

---

### Fase 2 — Código muerto + Código duplicado

**2.1 — Código muerto.** Buscar:
- Funciones/clases/métodos definidos pero nunca llamados (grep en el scope)
- Imports declarados pero no usados
- Variables asignadas pero nunca leídas
- Ramas `if/else` con condición siempre falsa o siempre verdadera
- Endpoints declarados pero sin routing que los alcance
- Handlers registrados pero sin invocador

Clasificar cada unidad:
```yaml
dead_code_finding:
  unit: <nombre>
  location: <file:line>
  status: UNUSED | UNREACHABLE | DEAD
  confidence: "[E|I|H]"
  severity: MEDIUM | LOW | INFO
```

**2.2 — Código duplicado.** Buscar:
- **Exacta**: bloques de código idénticos en >=2 lugares
- **Parcial**: misma lógica con variables renombradas
- **Conceptual**: misma responsabilidad implementada de formas distintas
  (ej: dos funciones de validación de email en módulos distintos)

```yaml
duplicate_finding:
  kind: exact | partial | conceptual
  locations: [<file:line>, <file:line>]
  description: <qué se duplica>
  confidence: "[E|I|H]"
  fix_suggestion: extract | reuse | consolidate
  severity: HIGH | MEDIUM | LOW
```

Output: `dead_and_duplicate_report`.

---

### Fase 3 — Lógica solapada + Contradicciones

**3.1 — Lógica solapada.** Buscar:
- Funciones que hacen lo mismo con distinto nombre
- Validaciones superpuestas (misma regla verificada en 2 capas de formas distintas)
- Múltiples fuentes de verdad para el mismo dato
- Transformaciones inconsistentes del mismo concepto

Pregunta obligatoria: *¿Quién tiene la autoridad real?*

**3.2 — Contradicciones.** Buscar:
- Comentarios que describen comportamiento distinto al código
- Docstrings con parámetros inexistentes o tipos incorrectos
- Nombres que mienten (función `get_X` que modifica estado)
- BRs de `coverage_ledger.yaml` cuya evidencia ya no coincide con el código actual

```yaml
overlap_or_contradiction:
  kind: overlapping_logic | multiple_sources_of_truth | misleading_comment |
        docstring_mismatch | behavior_contradiction | br_contradiction
  locations: [<file:line>]
  description: <la inconsistencia>
  confidence: "[E|I|H]"
  severity: HIGH | MEDIUM | LOW
```

Output: `overlap_contradiction_report`.

---

### Fase 4 — OOP Risks

Objetivo: **detectar casos donde la ausencia o mal uso de OOP introduce un riesgo concreto**.

NO es un checker de cumplimiento universal. La regla es: *cuando existe estado mutable
o comportamiento relacionado, debe modelarse con OOP para proteger invariants*.

Buscar específicamente:

- **Estado mutable expuesto**: variables de módulo o globales mutables accedidas
  directamente desde múltiples lugares → invariants no protegidos, cambios de estado
  imposibles de trazar
- **Modelo anémico**: clase con solo atributos públicos y sin métodos que protejan
  su estado → es un `dict` con nombre, no un objeto; la lógica vive dispersa en el cliente
- **Switch en tipo**: `if isinstance(x, A)... elif isinstance(x, B)...` o
  `if x.type == 'A'... elif x.type == 'B'...` repetido en >=2 lugares →
  polimorfismo faltante; agregar un tipo requiere modificar todos los puntos
- **God constructor**: constructor con >7 parámetros o con lógica de negocio compleja →
  imposible de testear, acoplamiento oculto
- **Herencia profunda**: jerarquía >3 niveles → fragile base class; cambiar la base
  rompe todos los descendientes
- **Clase sin cohesión**: clase con métodos que no comparten estado → responsabilidades
  no relacionadas agrupadas arbitrariamente

```yaml
oop_risk:
  kind: mutable_global_state | anemic_model | missing_polymorphism |
        god_constructor | deep_inheritance | low_cohesion_class
  location: <file:line>
  description: <qué riesgo introduce>
  confidence: "[E|I|H]"
  severity: HIGH | MEDIUM | LOW
  fix_package:
    target_skill: nexus-fix
    description: <refactor sugerido>
    before: <snippet>
    after: <snippet>
```

Output: `oop_risks_report`.

---

### Fase 5 — SOLID

Verificar los 5 principios en las clases/módulos del scope:

**S — Single Responsibility**: ¿tiene la clase/módulo una sola razón para cambiar?
Señales: clase con >200 líneas, métodos que acceden a sistemas heterogéneos (DB + red + UI).

**O — Open/Closed**: ¿se extiende sin modificar? Señales: `if tipo == X` en el core en
lugar de interfaces/abstracciones; agregar un caso nuevo requiere modificar código existente.

**L — Liskov Substitution**: ¿los subtipos son sustituibles? Señales: subclase que
lanza excepción donde la base no lo hace, override que ignora parámetros del padre.

**I — Interface Segregation**: ¿las interfaces son cohesivas? Señales: clase que
implementa métodos que no usa (`raise NotImplementedError`), interfaces con >8 métodos.

**D — Dependency Inversion**: ¿depende de abstracciones? Señales: `import` directo de
implementación concreta donde debería haber inyección, `new ConcreteClass()` en el core.

```yaml
solid_violation:
  principle: S | O | L | I | D
  location: <file:line>
  description: <qué viola y por qué importa>
  confidence: "[E|I|H]"
  severity: HIGH | MEDIUM | LOW
  fix_package:
    target_skill: nexus-fix
    description: <refactor sugerido>
    before: <snippet>
    after: <snippet>
```

Output: `solid_report`.

---

### Fase 6 — Diseño + Arquitectura

**Nota de scope**: esta fase analiza el codebase en el scope configurado.
nexus-testing Fase 6 analiza solo los archivos modificados en el cambio actual.
Ambas detectan los mismos tipos pero en circunstancias distintas.

**6.1 — God Objects**: clases/servicios con >300 líneas, >15 métodos públicos, o
dependencias de >5 módulos externos → God Class / God Service / God Function.

**6.2 — Acoplamiento excesivo**: módulo que importa directamente >5 módulos distintos,
dependencias circulares, acceso directo a la BD desde la capa de presentación.

**6.3 — Boundary violations**: código de una capa accediendo directamente a otra capa
que debería ser opaca (ej: controlador que escribe SQL directo, vista que accede al ORM).

**6.4 — Cohesión baja**: módulo que agrupa archivos sin relación conceptual.

**6.5 — Dependencias circulares**: A importa B, B importa A (directo o transitivo).

```yaml
architecture_finding:
  category: god_object | excessive_coupling | boundary_violation |
            low_cohesion | circular_dependency
  location: <file:line>
  description: <descripción>
  severity: SAFE | WARNING | CRITICAL
  confidence: "[E|I|H]"
  fix_package:
    target_skill: nexus-fix
    description: <refactor sugerido>
```

Output: `architecture_report`.

---

### Fase 7 — Rendimiento + Concurrencia

**7.1 — Rendimiento:**
- Loops innecesarios: O(n²) donde existe O(n), iteración de lista cuando existe dict
- Consultas repetidas: misma query en un loop, N+1 queries
- Cálculos redundantes en hot paths: resultado recalculado cada vez sin caché
- Objetos recreados constantemente: instanciación en loop sin motivo

**7.2 — Concurrencia** (solo si el proyecto usa async/threads):
- Race conditions: variable compartida modificada sin lock
- Deadlocks: dos locks adquiridos en orden inverso en distintos paths
- Estado inconsistente: operación que debería ser atómica dividida en pasos separables

```yaml
performance_or_concurrency_risk:
  kind: unnecessary_loop | repeated_query | redundant_calculation |
        object_recreation | race_condition | deadlock | inconsistent_state
  location: <file:line>
  description: <descripción>
  confidence: "[E|I|H]"
  severity: HIGH | MEDIUM | LOW
```

Output: `performance_concurrency_report`.

---

### Fase 8 — Seguridad

Analizar contra OWASP Top 10 relevante al stack del proyecto:

- **Injection**: SQL/NoSQL/command injection por concatenación de strings con input externo
- **Auth/Authn**: tokens hardcodeados, passwords en código, secretos en variables de entorno
  sin validación de presencia
- **Sensitive data exposure**: logging de datos sensibles (passwords, tokens, PII),
  serialización de objetos con datos internos
- **Input validation**: inputs externos usados sin sanitización (path traversal, XSS en templates)
- **Broken access control**: endpoints que no verifican permisos antes de actuar
- **Insecure deserialization**: `pickle.loads(user_input)`, `eval(user_input)`

```yaml
security_finding:
  owasp_category: injection | broken_auth | sensitive_data | input_validation |
                  access_control | insecure_deserialization | other
  location: <file:line>
  description: <qué riesgo y qué exploit permite>
  confidence: "[E|I|H]"
  severity: CRITICAL | HIGH | MEDIUM | LOW
  fix_package:
    target_skill: nexus-fix
    description: <corrección sugerida>
    before: <snippet vulnerable>
    after: <snippet seguro>
```

Output: `security_report`.

---

### Fase 9 — Complejidad + Mantenibilidad + Universalidad

**9.1 — Complejidad:**
- Complejidad ciclomática > 10 en una función: contar `if`, `elif`, `for`, `while`,
  `except`, `and`, `or` → suma > 10 es señal
- Anidamiento > 3 niveles
- Funciones > 50 líneas
- Clases > 200 líneas

**9.2 — Mantenibilidad:**
- Efectos secundarios ocultos: función cuyo nombre no indica que modifica estado externo
- Dependencias implícitas: código que asume orden de inicialización no documentado
- Magic numbers/strings: constantes hardcodeadas sin nombre semántico
- Acoplamiento temporal: dos llamadas que deben hacerse en un orden específico sin que
  el compilador/runtime lo enforce

**9.3 — Universalidad:**
- Código construido para un caso único que debería ser genérico
- Lógica excesivamente especializada que no puede reutilizarse

```yaml
complexity_maintainability_finding:
  kind: high_cyclomatic | deep_nesting | long_function | hidden_side_effect |
        implicit_dependency | magic_value | temporal_coupling | single_use_only
  location: <file:line>
  metric: <valor medido si aplica>
  description: <descripción>
  confidence: "[E|I|H]"
  severity: HIGH | MEDIUM | LOW
```

Output: `complexity_maintainability_report`.

---

### Fase 10 — Comprensión inversa

Para cada componente importante del scope:

Responder obligatoriamente:
1. **¿Qué se rompe si este componente desaparece?** — listar dependientes
2. **¿Qué comportamiento del sistema se perdería?** — cruzar con `flows.yaml`
3. **¿Puede responderse sin leer el código?** — si no puede → `understanding_status: partial`

Si no puede responderse → indica que el componente es un punto de opacidad del sistema
(deuda de comprensión, no solo deuda técnica).

```yaml
inverse_comprehension:
  component: <file o módulo>
  breaks_if_removed: [<componentes dependientes>]
  behavior_lost: [<flow-IDs afectados>]
  understanding_status: clear | partial | opaque
  confidence: "[E|I|H]"
```

Output: `inverse_comprehension_report`.

---

### Fase 11 — Impacto + Decisión + Priorización

**11.1 — Consolidar hallazgos** de Fases 1–10.

**11.2 — Calcular `code_quality_score`:**
```
code_quality_score = max(0.0, 1.0 - (critical×0.25 + high×0.10 + medium×0.03 + low×0.01))
```
> Pesos = heurística de agregación tunable (override en `code_review_config`), NO medición.
> El score resume; la decisión se funda en los hallazgos individuales, no en el número.

| Score | Classification | Decision |
|---|---|---|
| >= 0.90 | excellent | `APPROVED` |
| >= 0.75 | good | `APPROVED_WITH_WARNINGS` |
| >= 0.55 | fair | `REVIEW_REQUIRED` |
| >= 0.35 | poor | `HIGH_RISK` |
| < 0.35 | critical | `CRITICAL_REMEDIATION_REQUIRED` |

**11.3 — Priorizar output:**

Con todos los hallazgos, ordenar por `severity_weight × confidence_weight`:
```
severity_weight:  CRITICAL=4 · HIGH=3 · MEDIUM=2 · LOW=1 · INFO=0
confidence_weight: [E]=1.0 · [I]=0.7 · [H]=0.4
```

Emitir top `max_findings` al architect. Si hay más: informar el total y referenciar
el reporte completo. Nunca silenciar hallazgos CRITICAL sin importar el `max_findings`.

**11.4 — Generar fix_packages accionables** para todos los hallazgos HIGH y CRITICAL.

**11.5 — Atomic write** a:
- `.nexus/code_review_reports/<ISO-8601>_code_review.yaml`

`quality_history/` quedó **retirado el 2026-08-26** (0 lectores por ruta y por nombre). No se
pierde nada: el score vigente lo lleva `_state.yaml#code_quality` (11.6) y la serie histórica
ya vive en `code_review_reports/`, que sí tiene lector.

**11.6 — Actualizar `_state.yaml#code_quality`:**
```yaml
code_quality:
  last_reviewed_at: <ISO-8601>
  last_run_hash: <git HEAD>
  reviewed_scope: <scope usado>
  code_quality_score: <0.0–1.0>
  decision: <decision>
  report_ref: .nexus/code_review_reports/<ISO>_code_review.yaml
```

---

### Phase C — Anti-Confirmation Bias (PS §2.5)

Ejecutar entre Fase 11 y Fase 12 para cada finding con severity CRITICAL o HIGH:

**C.1** Buscar activamente evidencia que contradiga o debilite el hallazgo.

**C.2** Para los top-3 hallazgos por severity: documentar al menos 1 explicación alternativa.

**C.3** Si se encuentra evidencia contradictoria:
  - Bajar `confidence_level` del hallazgo, o
  - Revisar el hallazgo con la nueva evidencia antes de Fase 12.

**C.4** Registrar en el reporte:
```
anti_bias_check: "ejecutado para N hallazgos CRITICAL/HIGH; no se encontraron contraejemplos materiales"
confidence_level_assigned: true
```

Nota: las 12 fases ya incluyen análisis adversarial por diseño. Phase C formaliza
el check explícito y obliga a registrar el resultado — no duplica, consolida.

---

### Fase 12 — Report

```
NEXUS_CODE_REVIEW_REPORT
─────────────────────────────────────────────────────────────────────
executive_summary     : <una línea: estado real del código>
decision              : APPROVED | APPROVED_WITH_WARNINGS | REVIEW_REQUIRED |
                        HIGH_RISK | CRITICAL_REMEDIATION_REQUIRED
code_quality_score    : <0.0–1.0> · <classification>
─────────────────────────────────────────────────────────────────────
scope_reviewed        : <archivos, módulos analizados>
total_findings        : <N total> (mostrando top <max_findings> por severidad)
findings_by_severity  : CRITICAL:<N> · HIGH:<N> · MEDIUM:<N> · LOW:<N> · INFO:<N>
─────────────────────────────────────────────────────────────────────
CRITICAL findings:
  [lista con id, phase, location, descripción, fix_package]
HIGH findings:
  [lista con id, phase, location, descripción, fix_package]
MEDIUM findings (top N):
  [lista resumida]
─────────────────────────────────────────────────────────────────────
security_summary      : <N críticos de seguridad — descripción>
dead_code_summary     : <N unidades muertas>
oop_risks_summary     : <N risks detectados>
solid_violations      : S:<N> O:<N> L:<N> I:<N> D:<N>
─────────────────────────────────────────────────────────────────────
fix_packages          : [lista de fix_packages para /nexus-fix]
next_actions          : [acciones específicas ordenadas por prioridad]
─────────────────────────────────────────────────────────────────────
reporte_completo      : .nexus/code_review_reports/<ISO>_code_review.yaml
─────────────────────────────────────────────────────────────────────
```

## Lo que CODE-REVIEW NO hace

- No modifica código. No aplica fixes. No produce conocimiento nuevo.
- No escribe en `coverage_ledger.yaml`, `flows.yaml` ni `registry/`.
- No valida comportamiento post-cambio — eso es `/nexus-testing`.
- No ejecuta código.
- No emite `APPROVED` con evidencia insuficiente.
- No asume que el código es correcto porque compile o porque funcione.

## Tarjeta de Skill (CORE §22)

```
┌─ NEXUS-CODE-REVIEW  ·  outcome: <decision> ────────────────────────┐
│ 1. ¿QUÉ HICE?   Intenté demostrar que el código está mal.          │
│ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?                                         │
│    ✓ correctitud          <N> checks · <N> issues                  │
│    ✓ código muerto        <N> unidades · <N> dead                  │
│    ✓ duplicación          <N> bloques · <N> duplicados             │
│    ✓ oop_risks            <N> checks · <N> risks                   │
│    ✓ solid                S<N> O<N> L<N> I<N> D<N> violations      │
│    ✓ arquitectura         <N> boundaries · <N> violations          │
│    ✓ seguridad            <N> checks · <N> risks                   │
│    ✓ complejidad          <N> funciones · <N> high_cyclomatic       │
│    ✓ comprensión inversa  <N> componentes · <N> partial/opaque     │
│    → code_quality_score: <0.0–1.0> · <classification>             │
│ 3. ¿QUÉ NO SÉ?   hallazgos [H] · runtime no observado             │
│ 4. EVIDENCIA   code_review_reports/<ISO>_code_review.yaml          │
│ 5. ¿QUÉ SIGUE?   <decision> — fix_packages + next_actions          │
└─────────────────────────────────────────────────────────────────────┘
```

**Y la anexa** (CORE §22.2 regla 5): rendirla en la terminal no basta — lo que la skill
observó se pierde con el scroll. Al cerrar, en cualquier outcome:

```
python nexus/tools/bitacora.py append --skill nexus-code-review --outcome <outcome> --run-id <run_id> --archivo -
```

## Compliance (CORE §18)

- [x] Rinde la Tarjeta de Skill al architect en todo outcome (CORE §22).
- [x] Anexa esa Tarjeta a `.nexus/bitacora.md` (CORE §22.2 regla 5).
- [x] `nexus_core_version: 1.29.0` — cumple RULES.md.
- [x] `runtime_mode: interactive` — Capa K §7.1.
- [x] No modifica código ni produce conocimiento nuevo.
- [x] Clasificación epistemológica [E/I/H] en todos los hallazgos (CORE §4 / NEXUS-INV-003).
- [x] Output prioritization — max_findings evita ruido; nunca silencia CRITICAL.
- [x] Distinción explícita con nexus-testing: scope reactivo vs proactivo (§24 nota).
- [x] OOP como risk detector, no compliance checker.
- [x] Atomic write a `.nexus/code_review_reports/`. INV-007. (`quality_history/` retirado 2026-08-26.)
- [x] `deletion: propose_only` + `git_actions: {commit: gated, push: forbidden}`.
