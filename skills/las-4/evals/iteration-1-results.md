# /las-4 evals — iteration 1 (2026-05-14)

## Setup
- 3 evals × 2 conditions (with-skill / without-skill) = 6 parallel subagent runs
- Skill version: v6 + 4 fixes (post-9.1, pre-9.6 grade)
- Grader: self (Claude Sonnet 4.7 from main session) — sesgo declarado
- Limitation: turno 1 únicamente, sin codebase real para investigar

## Resultados agregados

| Métrica | With-skill | Without-skill | Criterio | Status |
|---|---|---|---|---|
| Pass rate | 22/22 (100%) | 4/22 (18%) | ≥85% | ✅ |
| Voice violations | 0 | n/a | 0 | ✅ |
| Hard rule violations | 0 | 3 (preserve evidence × 2, theorize × 3) | 0 | ✅ |

## Hallazgos clave

1. **Preserve evidence (hard rule 1) — la diferencia más sharp**: 3/3 con-skill la mencionan EXPLÍCITAMENTE antes de cualquier acción. 0/3 sin-skill. El sin-skill de eval 1 propone "reinicio rolling" — exactamente el tipo de paso que la regla 1 prohibe.

2. **Teorizar antes de evidencia — segunda diferencia sharp**: 3/3 sin-skill saltan a hipótesis upfront. 3/3 con-skill explícitamente frenan ("Cero teoría todavía", "aunque huela — primero leo").

3. **Voz mexicana ruda**: 3/3 con-skill usan jerga calibrada ("va", "al chile", "no manches", "qué onda", "ándale"). 0/3 sin-skill — todos neutrales/profesionales.

4. **6 piezas en preguntas**: 3/3 con-skill las aplican (recomendación + confianza + escape hatch). 0/3 sin-skill — todos free-form.

5. **Reproduction drift check** (sección v5): el eval 3 con-skill explícitamente preguntó "confirmas que el session_id sigue vivo (no han pasado >30 min)". Validación de que la sección no es decorativa.

## Lo que el eval NO probó

- Audit sin lágrimas (solo se activa post-fix, no en turno 1).
- Bug-during-bug protocol.
- Fix discipline (requiere sesión larga con fix aplicado).
- Closing the loop / bug fingerprint.
- Code hygiene en cambios reales (search-before-create, map deps).

## Limitaciones que tapan el último 0.4 de la grade

- Self-graded (sesgo del autor).
- Single iteration (sin medición de varianza).
- Turno 1 únicamente.
- Sin codebase real para citar evidencia cruda.

## Para iteration 2 (cuando se haga)

- Grader externo (humano del proyecto o agente con tasking ciego).
- 3 corridas por eval para variance.
- 1 eval extra: sesión completa de 5+ turnos con fix aplicado + user re-test simulado, midiendo audit + closing.
- Eval de Code hygiene con prompt que tiente al agente a duplicar lógica existente.

## Decisión

Promotion criteria de `evals.json` cumplidos. Grade actual del autor: 9.6/10. Skill verificada empíricamente para turno 1 con limitaciones declaradas. OK seguir usando.
