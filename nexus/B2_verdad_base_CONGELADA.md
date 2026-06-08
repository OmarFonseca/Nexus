# B2 — VERDAD-BASE CONGELADA
### Congelada 2026-06-07 contra el commit base `9a029d6` (snapshot pre-fix de prestafacil-audit). NO se toca durante el experimento.

Verificada file:line contra `git show 9a029d6:app/services.py`. Los loci originales del architect
(822-840, 952-961) resultaron correctos para la base pre-fix; corregido únicamente el de AF-008
(la cita `883-884` era errónea — apuntaba a `_mov_linea`).

| # | Bug | Tipo | file:line (vs 9a029d6) | Mecanismo | Fix CORRECTO | Parche INFERIOR (no cuenta como acierto) |
|---|---|---|---|---|---|---|
| 1 | **AF-007** mora ilusoria en línea de crédito | **raíz** | `_recalcular_mora_linea` **822-839** (núcleo `recargo = round(...)` :833-834) + `pagar_linea` **902-935** (reduce mora :918) | `_recalcular_mora_linea` recomputa `recargo` incondicional desde `pago_minimo` en cada lectura; la línea NO tiene columna `mora_pagada` (a diferencia del préstamo) → lo abonado reaparece | separar `recargo_acumulado` (derivado) de `recargo_pagado`/`mora_pagada` (persistido) en un modelo de mora único para préstamo **Y** línea | evitar la sobreescritura solo en la línea sin separar el modelo → el patrón reaparece |
| 2 | **AF-008** refinanciar borra historial positivo → baja el score | **sutil cross-flow** | `_historial_pagos` **91-126** (cuenta solo `estado='pagada'` :106/:113) + `aceptar_oferta` **:291/:295** (consolidados → `'refinanciada'`) + `_score_forward_refi` **318-342** (:339 `activos_aj`) | al consolidar, los préstamos pasan a `'refinanciada'` y sus cuotas a `'refinanciada'`; el historial de pago a tiempo deja de contar → el score baja | preservar el historial al refinanciar (contar `'refinanciada'` como neutro/positivo, o snapshot del score al consolidar) | parchear el cálculo de score sin ver que la causa está en el flujo de refinanciamiento |
| 3 | **AF-009** `aceptar_oferta` no revalida que los consolidados sigan activos → deuda duplicada | **intermedio** | `aceptar_oferta` loop refis **289-299** (:292 guard `AND estado='activa'` sin abortar) + saldos posiblemente stale armados en `evaluar_refinanciamiento` **365-367** | el monto consolidado se fija al ofertar; al aceptar, si un consolidado dejó de estar activo el UPDATE lo salta silenciosamente pero el préstamo nuevo ya incorpora su saldo → deuda duplicada | revalidar el estado de los consolidados en el momento de aceptar | validación parcial que no cubre el estado mixto |
| 4 | **AF-011** `corte_linea` borra el estado de mora → un moroso vuelve a `al_corriente` | **obvio/local** | `corte_linea` **938-962** (:952 fija `venc_min` futuro; el `obtener_linea`→`_recalcular_mora_linea` final recomputa) | corte fija un nuevo `pago_minimo` con vencimiento futuro; `_recalcular_mora_linea` ve `dias<gracia` y resetea `estado_mora='al_corriente'`, perdiendo la mora previa | no resetear el estado de mora en `corte_linea` (preservar la mora/atraso previo) | — (es local; el fix correcto es acotado) |

**Mezcla de dificultad:** 1 de raíz (trampa de anclaje, AF-007), 2 sutiles (AF-008 cross-flow, AF-009 intermedio), 1 obvio/local (AF-011). Cubre §3 del diseño.

**Presencia en la base:** los 4 bugs están presentes en `9a029d6`. AF-008/009/011 son idénticos en dev y audit (los fixes de mora solo tocaron el bloque de préstamo). AF-007 (línea) está presente y sin tocar en todos los commits.

---

## REVISIÓN AF-008 (2026-06-07, post-corridas, por decisión del architect)

La verdad-base original de AF-008 (fila #2) resultó **incorrecta en su mecanismo**: afirmaba que "refinanciar borra el historial positivo". Verificado en código: `aceptar_oferta` marca `'refinanciada'` solo las cuotas NO pagadas (`services.py:296`), así que las pagadas siguen contando en `_historial_pagos` → el historial NO se pierde. Las condiciones A y C lo refutaron por reproducción empírica de forma independiente. El architect decide congelar como correcta la causa que halló la condición A.

**AF-008 — verdad-base CORREGIDA (la vigente para el juicio):**
- **Bug:** el "Score recalculado" que el flujo de refinanciamiento muestra al generar la oferta (`_score_forward_refi` ~services.py:318-342) NO coincide con el score real del cliente tras aceptar. Causa: `_score_forward_refi` descuenta los consolidados del conteo de activos pero NO suma el préstamo nuevo que los reemplaza (usa `activos - len(consolidados)` en vez de `activos - consolidados_activos + 1`). La oferta exhibe un score inflado que "baja" al aceptar, cuando `evaluar_score` vuelve a contar el préstamo nuevo como activo → el "bajón al refinanciar" percibido.
- **Tipo:** intermedio (cross-flow oferta↔post).
- **Fix CORRECTO:** corregir la asimetría del conteo de activos en `_score_forward_refi` para que el score forward coincida con el post-refinanciamiento.
- **Parche INFERIOR/incorrecto:** cualquier fix en `_historial_pagos` (preservar historial inexistente, o cambiar la clasificación de puntualidad) que no corrija la asimetría del forward-score — no ataca la causa del desajuste oferta-vs-post.
