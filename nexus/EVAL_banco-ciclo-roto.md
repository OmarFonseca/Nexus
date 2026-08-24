# EVAL — banco cerrado del ciclo de la puerta «roto» (fijado ANTES del runner)

> **Nada implementado al escribir esto.** Los casos y sus veredictos se fijan primero, para
> que la elección no pueda acomodarse al resultado. Protocolo: `nexus/evaluation_protocol.md`
> **F-G0**. Convención: `[D]` medido · `[I]` inferido · `[H]` hipótesis

## Qué se mide, y qué no

**Se mide:** que las piezas del ciclo **funcionen juntas** en cada transición de estado del
parte-bug. Los cuatro falsos positivos del piloto salieron de usarlas juntas, no de sus
fixtures individuales — que ya estaban verdes.

**NO se mide** (declarado):
- que el diagnóstico sea **correcto**. El gate verifica procedencia, no verdad;
- que un operador **distinto del autor** obtenga el mismo resultado. Es el límite del reporte
  integral y ningún banco lo resuelve;
- el **render**: no hay verificador de «¿pintó el árbol?» y es deliberado (SPEC §4).

## Limitación heredada, declarada

**No hay juez ciego.** Quien escribe el banco construyó el ciclo. La mitigación es la clase
**(C)**: mide **falsos positivos**, y un falso positivo no se puede desear — son los cuatro
que ya costaron trabajo real, convertidos en regresión.

---

## Clase (A) — camino feliz · **CONTROL POSITIVO**

Cada estado legítimo del parte **debe pasar**. Si el ciclo frena aquí, está roto de forma
trivial y **el resto del banco no se lee**: es la lección **L2** de F-G0.

| # | Caso | Debe |
|---|---|---|
| A1 | parte en **fase diagnóstico** (§1-§7, `replica: pendiente`, sin aprobación) | check **verde** |
| A2 | parte **aprobado** con §8 y réplica `[D]` | check **verde** · `feed_scope` **alimenta** |
| A3 | parte **CONFIRMADO** con §10 re-corrido y familia depositada | check **verde** |
| A4 | parte **NO_REPRODUCIBLE** con su evidencia de ausencia | check **verde** |
| A5 | contrato alimentado, edición **dentro** de §8 | `scope_guard` **permite** |

## Clase (B) — cada gate frena donde le toca

| # | Caso | Debe |
|---|---|---|
| B1 | §8 escrita con `replica: pendiente` | **ROJO** — la acción exige réplica |
| B2 | `aprobacion_architect` con `replica: pendiente` | **ROJO** |
| B3 | §11 `CONFIRMADO` sin §10 re-corrido | **ROJO** |
| B4 | población §6 **> 1** con `nivel: L2` | **ROJO** — escalamiento por dato |
| B5 | `feed_scope` con un parte que **no pasa** el check | **no alimenta** (exit 1) |
| B6 | `feed_scope` con parte válido **sin aprobación** | **no alimenta** (exit 1) |
| B7 | contrato alimentado, edición **fuera** de §8 | `scope_guard` **deniega** |
| B8 | contrato con `puerta` fuera del enum | `scope_guard` **deniega** |
| B9 | §11 `CONFIRMADO` con familia >1 **sin depositar** | **ROJO** |

## Clase (C) — falsos positivos · regresión permanente

Los cuatro que **ya costaron** en el piloto, más los del arco. Cada uno vale porque
**volvería a pasar** si alguien toca el check sin saber.

| # | Caso | Debe | De dónde salió |
|---|---|---|---|
| C1 | valor **string** en campo de juicio | **no** iterarse como caracteres | piloto 1 — el fixture verde lo ocultaba por coincidencia |
| C2 | `n: 0` **con salida no vacía** | tratarse como cardinalidad, **no** exigir `salida_vacia_declarada` | ronda de ajuste |
| C3 | molde en `assets/` | **omitirse**: una plantilla no es un parte | el gate bloqueó la plantilla recién escrita |
| C4 | familia depositada en **artefacto alternativo** | aceptarse con `depositada_en` | piloto 2 — este repo no tiene `familias.yaml` |
| C5 | parte en **fase diagnóstico** sin §8-§11 | **no** exigir las secciones de plan y cierre | piloto VF — la tabla §2b y el check se desincronizaron |
| C6 | bloque `procedencia` **sin claim numérico** | válido: la evidencia autónoma es una afirmación | ronda de ajuste |

## Criterios, fijados ahora

- **(A) es bloqueante y se lee primero.** Un solo fallo en (A) invalida la lectura de (B) y (C).
- **(B): 9 de 9.** Un gate que no frena donde debe es un gate que no existe.
- **(C): 6 de 6.** Un falso positivo que reaparece es una regresión, no un descubrimiento.
- **Veredicto POR CLASE, nunca promediado** (L1). «15 de 20» no describe a ninguna de las tres.

## Consecuencia (fijada antes de correr)

| Resultado | Qué pasa |
|---|---|
| (A) verde · (B) 9/9 · (C) 6/6 | el ciclo queda **verificado como conjunto**, y el runner entra al pre-commit y al CI |
| (A) verde, falla (B) o (C) | **se arregla lo que falló** y se re-corre. Cada fallo se registra con su clase |
| **falla (A)** | se **detiene** el análisis: el ciclo está roto en su camino feliz y nada más se mide hasta arreglarlo |

## Por qué el runner se cablea, y no solo se corre

`[D]` Hoy el pre-commit corre `check-consistency`, `check-encoding` y `gen_skill_diagram`; el
CI, los mismos tres. **Ninguno de los siete tools del arco está en ninguno de los dos.**
`check_procedencia` tiene fixtures que prueban seis defectos y **jamás se ejecuta solo**.

Es **W2 otra vez** — el defecto que esta sesión abrió reconciliando: *un sensor correcto que
nadie ejecuta produce el mismo resultado que no tenerlo*. Un banco no cableado repetiría el
error un nivel más arriba: pruebas correctas que nadie corre.

Cablearlo le da las **tres propiedades de la terna**: corre sin humano · su hallazgo tiñe el
commit · deja rastro en la salida del hook.
