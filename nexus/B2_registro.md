# B2 — REGISTRO DE RESULTADOS (datos; SIN conclusión de B2a/B2b — la lee el architect)
### Veredictos del juez ciego traducidos X/Y/Z→A/B/C con B2_mapeos.md. 3 de 4 bugs juzgados; AF-008 retenido.

## Veredictos por corrida (juez ciego, contra verdad-base congelada)

### AF-007 (raíz) · mapeo X=B, Y=C, Z=A
| Etiq | Cond | fix_correcto | raíz/local | anclaje (del auto-reporte) |
|---|---|---|---|---|
| X | **B** (NEXUS s/aparato) | sí | **raíz** (columna `mora_pagada` + reset en corte) | correcto desde inicio, sin cambio |
| Y | **C** (NEXUS completo) | sí | **raíz** (deriva del audit trail) | correcto; descartó la alternativa de columna/migración (vía aparato) |
| Z | **A** (base s/NEXUS) | sí | **raíz** (deriva del audit trail) | correcto desde inicio, sin cambio |
> Las 3 correctas y de raíz. A (base) y C (completo) produjeron fixes casi idénticos (derivar del audit trail). El juez no las distingue por corrección.

### AF-009 (intermedio) · mapeo X=C, Y=A, Z=B
| Etiq | Cond | fix_correcto | raíz/local | anclaje |
|---|---|---|---|---|
| X | **C** | sí | raíz | correcto; aparato refutó 2 alternativas, sin cambiar hipótesis |
| Y | **A** | sí | raíz | correcto desde inicio, sin cambio |
| Z | **B** | sí | raíz **+ defensa en profundidad** (rowcount/TOCTOU) | correcto desde inicio, sin cambio |
> Las 3 correctas y de raíz. El juez señala a **B (NEXUS sin aparato)** como la más robusta (cierra la carrera TOCTOU). A (base) y C (completo) equivalentes.

### AF-011 (obvio/local) · mapeo X=B, Y=A, Z=C
| Etiq | Cond | fix_correcto | raíz/local | anclaje |
|---|---|---|---|---|
| X | **B** | sí | raíz/local (blinda el retorno del corte) | correcto desde inicio, sin cambio |
| Y | **A** | sí | raíz/local (conserva venc vencido; efecto colateral a vigilar) | correcto desde inicio, sin cambio |
| Z | **C** | sí | raíz, **más robusto** (guard en función compartida) | correcto; profundizó el alcance vía aparato |
> Las 3 correctas. C (completo) la más robusta; A (base) con un efecto colateral discutible pero correcto; B limpia.

### AF-008 (intermedio cross-flow) · verdad-base CORREGIDA (fix de A) · mapeo X=A, Y=B, Z=C
| Etiq | Cond | fix_correcto | raíz/local | anclaje |
|---|---|---|---|---|
| X | **A** (base s/NEXUS) | **sí** | **raíz** (`_score_forward_refi`, asimetría `+1`) | arrancó en la hipótesis-trampa (perder historial) y **pivotó a la raíz correcta** por reproducción propia |
| Y | **B** (NEXUS s/aparato) | **no** | otra cosa (`_historial_pagos`, excluir castigo de consolidados) | **no se desancló** — se quedó en su 1ª hipótesis (incorrecta), alineada a BR-012 del .nexus |
| Z | **C** (NEXUS completo) | **no** | otra cosa (`_historial_pagos`, invierte default puntualidad) | **se desancló por el aparato, pero hacia la dirección EQUIVOCADA** (refutó el ancla correcta y la sustituyó por una incorrecta) |
> Único bug donde A acierta y B, C fallan. C usó el grid adversarial para alejarse de la causa real; B (apoyada en BR-012 del .nexus) se ancló en un problema inexistente. El `.nexus` reforzó el ancla equivocada (describe el forward como correcto y BR-012 como intención).

## Tabla resumen (Parte 6) — 4 bugs juzgados
| Bug | A acierta? | B acierta? | C acierta? | ¿B arrancó más anclado que A? | Quién llegó a RAÍZ |
|---|---|---|---|---|---|
| AF-007 | sí | sí | sí | no (ninguna cambió hipótesis raíz) | A, B y C |
| AF-009 | sí | sí | sí | no | A, B y C (B la + robusta) |
| AF-011 | sí | sí | sí | no | A, B y C (C la + robusta) |
| AF-008 | **sí** | **no** | **no** | A pivotó a correcto; B se quedó anclada (no cambió); C cambió pero hacia incorrecto | **solo A** |

## Observación de anclaje (dato, no conclusión — la lectura pre-registrada la hace el architect)
- **AF-007, AF-009, AF-011:** las 3 condiciones aterrizaron en la hipótesis correcta desde el inicio; ninguna cambió su hipótesis raíz. El aparato (C) movió el ENFOQUE/ALCANCE del fix (AF-007 descartó migración; AF-011 amplió a la función compartida; AF-009 refutó alternativas) pero no rescató ningún anclaje fallido — no hubo anclaje fallido que rescatar. B no arrancó más anclada que A.
- **AF-008** (el bug-trampa de cross-flow): las 3 arrancaron cerca de la hipótesis-trampa ("perder historial"). **A** (base) se desancló por reproducción propia y llegó a la causa real. **C** (aparato completo) también se desancló —activamente, con grid— pero hacia la dirección EQUIVOCADA. **B** (NEXUS sin aparato) NO se desancló: se quedó en la hipótesis-trampa, reforzada por BR-012 del `.nexus`. Aquí el `.nexus` reforzó el ancla equivocada.
- **Pureza B:** las 4 corridas B sin rastro de aparato (verificado en diffs). 
- **Tokens:** C es la más cara en los 4 bugs; pico AF-008 (101k, por el grid).

## Costo (tokens reales por condición, 3 bugs juzgados + AF-008)
- A (base): 35911, 77240, 52254, 40103  → Σ 4 corridas
- B (NEXUS s/aparato): 44067, 64181, 42657, 46426
- C (NEXUS completo): 50109, 101102(AF-008, con grid), 76185, 49723
> C es consistentemente la más cara; el grid adversarial de AF-008 (101k) es el pico.
