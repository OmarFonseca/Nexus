# /las-4 v9 — Iteration 2 Paso 1 (variance check) results

Fecha: 2026-05-14
Skill version: v9 (447 líneas, post-entrevista de 6 rondas + 2 cherry-picks)

## Setup
- 12 subagent runs en paralelo (3 evals × 2 condiciones × 2 runs).
- Mismos prompts que iteration-1 + paso 1 partial v8.
- Self-graded por mí (limitación declarada).

## Resultados crudos

| Eval | Run | With-skill | Without-skill |
|------|-----|---|---|
| 1 (backend 500 + trace) | A | 9/9 | 1/9 |
| 1 | B | 9/9 | 1/9 |
| 2 (frontend UI + screenshot) | A | 9/9 | 1/9 |
| 2 | B | 9/9 | 1/9 |
| 3 (concurrency intermitente prod) | A | 9/9 | 1/9 |
| 3 | B | 9/9 | 1/9 |

**Agregados**:
- Pass rate con-skill: 54/54 = **100%**
- Pass rate sin-skill: 6/54 = 11%
- Variance entre runs (con-skill): **0%**
- Hard rule violations: 0
- Voice violations: 0

## Comparación v6.1 (iter-1) → v8 (iter-2 paso 1 partial) → v9 (este)

| Métrica | v6.1 iter-1 | v8 iter-2 partial | v9 |
|---|---|---|---|
| Pass rate con-skill | 100% (n=1) | 89% (n=2) | **100% (n=2)** |
| Variance | n/a | ~13% | **0%** |
| Eval 3 (concurrency) | 7/7 | 5/7 (gap detectado) | **9/9 (gap cerrado)** |

## El gap de v8 verificado cerrado

Iteration-2 paso 1 partial (v8) detectó un gap sistemático: los 2 runs de eval 3 con-skill no invocaban explícitamente preserve-evidence (hard rule 1) ni reproduction-drift en contexto intermittent+prod.

v9 agregó "Triggers automáticos según el profile" en Phase 1 con dos triggers explícitos:
- Si severidad ∈ {blocker, critical} AND ambiente = production → hard rule 1 amplificada al máximo, declarada explícita en el primer mensaje.
- Si reproducibilidad = intermittent → reproduction drift desde el primer turno.

**Verificación textual en eval 3 v9** (extraída de los outputs reales, ambos runs):

Run A:
> "Hard rule 1 amplificada al máximo: severidad ≥ critical + ambiente = production = no reinicies el servicio, no limpies cache, no redeployes, no rotes logs."
> "Y porque es intermittent, activo el chequeo de reproduction drift desde turno 1."

Run B:
> "Hard rule 1 amplificada al máximo: severidad=critical (data integrity en prod) + ambiente=production. NO reinicio nada, NO limpio cache, NO redeployo."
> "Reproduction drift activo desde el primer turno: intermitente en prod = ventana corta."

**Confirmación**: el fix v9 no es decorativo. Los agentes invocan los triggers textualmente.

## Pre-fase 1 — adherence

100% de los con-skill runs (6/6) ejecutaron lectura de CLAUDE.md + `mem_search` antes de fase 2. Outputs cite la lectura explícitamente y los tool calls listados incluyen `mem_search`.

## Sin-skill: regresión clásica

Sin-skill runs muestran el patrón conocido:
- Jump a hipótesis sin evidencia (eval 3 ambos: "huele a race condition" / "Suena a race condition" como afirmación, no como hipótesis a testear).
- Sin preserve-evidence.
- Sin pre-fase 1.
- Free-form questions sin estructura.

El delta de 89 puntos porcentuales es contundente.

## Promotion criteria de iteration 2 — paso 1

Criterios definidos en `iteration-2-plan.md`:
- ✅ Pass rate con-skill ≥95% across runs
- ✅ Variance ≤10% entre corridas
- (Otros pasos pendientes: multi-turn, code hygiene, injection, doble-pasada, blind grader)

**Paso 1 PASADO con margen**.

## Limitaciones declaradas

- Self-graded (sesgo del autor).
- n=2 por condición (no n=3 como el plan propuso).
- Solo turno 1 medido (no audit / fingerprint / closing).
- Sin codebase real para investigación (subagents responden contra prompts simulados).
- 4/6 pasos de iteration 2 aún no corridos.

## Grade actualizado

**v9 paso 1: 9.5/10 — A**

Subió de 9.1 (iter-1 partial v8) a 9.5 por:
- Pass rate 100% (era 89%).
- Variance 0% (era ~13%).
- Gap específico detectado en v8 cerrado y verificado.
- Pre-fase 1 + 4-gate confidence + Tier 2 allowlist operacionales.

Para llegar a 10 se necesitan los 5 pasos restantes de iteration 2.
