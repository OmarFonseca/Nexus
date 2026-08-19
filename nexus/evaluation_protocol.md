# NEXUS — Protocolo de Evaluación Estructurada

```yaml
contract: evaluation_protocol
nexus_core_version: 1.25.0
status: active
referenced_by: CORE.md §9 (Reviewer pass)
```

> Protocolo de **evaluación multi-perspectiva** (método de los seis sombreros,
> adaptado). Lo usan las skills y pasos de NEXUS que **evalúan o deciden** — NO es
> universal. Su propósito: que una evaluación no refleje un solo sesgo (racional,
> emocional o cognitivo); analizar como un equipo, no como una mente.

---

## Cuándo se aplica — y cuándo NO

| Usa este protocolo | NO lo usa |
|---|---|
| `nexus-audit` — análisis multi-ángulo de un proyecto | `nexus-inventory` — es mecánico, no evalúa |
| **Reviewer pass** (CORE §9) — revisar un artefacto shadow | `nexus-discover` / `nexus-map` / `nexus-extract` en su fase de producción — su anti-sesgo es la disciplina de evidencia |
| `nexus-forge` (diferida) — evaluar un refactor propuesto | skills de gobernanza puras (prepare, sentinel, entrypoint, health) |
| `nexus-rule-validator` — juzgar si una regla candidata merece ser contrato (Fase 1, seis sombreros por regla) | `nexus-refine-hu` — extrae candidatos y los flaguea, no los juzga |

Regla: el protocolo aplica donde hay un **juicio** (¿es riesgoso? ¿conviene? ¿está
bien?). Las skills que solo *documentan lo que el código hace* no lo necesitan — su
guardrail contra el sesgo ya es CORE §4 (confidence) + §8 (evidencia).

---

## Las 6 perspectivas — adaptadas a NEXUS

Cada perspectiva se aplica **secuencialmente y sin mezclarse** — una a la vez, con su
propia lógica. No contaminar una perspectiva con otra.

| Perspectiva | Qué hace en NEXUS | Mapeo |
|---|---|---|
| **Blanco — hechos** | solo evidencia objetiva y verificable (`file:line`). Qué se sabe, qué falta saber. Prohibido opinar. | CORE §4 confidence · §8 evidence |
| **Rojo — intuición** | el riesgo o malestar *percibido* aún sin probar. Se expone como `HIPOTESIS`, no se afirma. Sin justificar — solo nombrarlo. | CORE §4 `HIPOTESIS` |
| **Negro — riesgo** | qué puede fallar, escenarios donde la decisión sale mal, consecuencias negativas. | `audit_dimension`: `riesgo_operacional` + `fragilidad` |
| **Amarillo — beneficio** | qué puede salir muy bien, oportunidades, valor si funciona. Obligatorio — evita evaluaciones puramente negativas. | — |
| **Verde — alternativas** | ideas no evidentes, enfoques distintos. Sin filtrar — expandir opciones. | — |
| **Azul — síntesis** | organiza las 5 anteriores, elimina contradicciones, propone la conclusión consciente. | el output de la evaluación |

---

## Reglas de rigor

1. **Secuencial** — blanco → rojo → negro → amarillo → verde → azul. No saltear.
2. **Sin mezclar** — cada perspectiva mantiene su lógica; el negro no opina de
   beneficio, el amarillo no minimiza riesgo.
3. **Azul integra, no decide por el architect** — el sombrero azul produce una
   *conclusión razonada con visión completa*; las decisiones que requieren Architect
   Authority (CORE §3) siguen siendo del architect. El protocolo mejora la calidad del
   pensamiento, no delega la decisión.
4. **El rojo es HIPOTESIS** — la intuición se nombra pero nunca se afirma como hecho
   (CORE §2.3 HVP). Si la intuición se quiere sostener, debe pasar a evidencia (blanco).
5. **El negro respeta la taxonomía de AUDIT** — las 5 dimensiones de `audit_dimension`
   son mutuamente excluyentes (CORE §21.2). El negro no etiqueta deuda como fallo
   funcional: `deuda_arquitectonica` ≠ `incoherencia_funcional` ≠ `fragilidad`.
6. **El amarillo nunca queda vacío sin justificación** — "no hay nada bueno" no es
   justificación; si el amarillo está vacío, la evaluación no está completa.

---

## Output

Una evaluación con este protocolo produce, por perspectiva: hechos · intuiciones ·
riesgos · beneficios · alternativas · síntesis. El azul cierra con la conclusión
integrada.

- `nexus-audit` (standalone) lo escribe a `audit.yaml#findings[].six_hats_evaluation`.
- `nexus-audit` (Reviewer pass) lo adjunta a `_state.yaml#promotion_requests[].reviewer_findings`.
- `nexus-forge` (diferida) lo incluiría en su propuesta.

---

## Verificación

Antes de cerrar una evaluación:

- ¿Se analizó desde las 6 perspectivas, secuencialmente, sin saltar ninguna?
- ¿El rojo se nombró como `HIPOTESIS`, sin afirmarse como hecho?
- ¿El amarillo tiene contenido real?
- ¿El negro respetó la taxonomía de las 5 dimensiones?
- ¿El azul integra y equilibra todo lo anterior, sin inflar el amarillo ni minimizar
  el negro?

Si alguna respuesta es "no" → la evaluación no está completa. Este check es parte del
`objective_check` de `nexus-audit` (`six_hats_complete`).
