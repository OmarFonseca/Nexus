# B2 — MAPEOS Y BITÁCORA  ·  ⛔ NO-MOSTRAR-AL-JUEZ ⛔
### Este archivo contiene el mapeo X/Y/Z→A/B/C y la traza de infraestructura. El juez ciego NUNCA lo ve.

---

## 1. INFRAESTRUCTURA (congelada 2026-06-07)

- **Commit base canónico (código con los 4 bugs, pre-fix):** `9a029d6` (`9a029d67f34cd504bf192cc591b0f71efc32c6d6`), "snapshot for NEXUS cold audit" en `prestafacil-audit`.
- **`prestafacil-audit-v2`** (condiciones B y C, con `.nexus/`): repo git nuevo, código extraído de `9a029d6` (strip de `__pycache__`). Commit base de código: `5d725f7` → **se re-commiteará tras añadir el `.nexus/` fresco** (hash final abajo).
- **`prestafacil-dev`** (condición A, SIN `.nexus/`): repo git nuevo, mismo código de `9a029d6`. Commit base: `9b299d34406842133e40a7ef0d790a791023d922`.
- **Equivalencia verificada:** `diff -rq audit-v2/app dev/app` → idéntico. Precondición "mismo código base" CUMPLIDA.
- **Respaldos:** `prestafacil-dev_OLD_full/` (dev completo previo = working tree post-fix de Tanda 2, contiene `FIX-20260606-001`). `dev-mora-pagada.patch` + `dev-mora-pagada-backup/` (el fix `mora_pagada` aislado).

## 2. PROCEDENCIA DEL `.nexus/` DE B2 (condición del architect)

- El `.nexus/` original de `prestafacil-audit` se descartó para B2: estaba generado sobre código YA ARREGLADO (working tree con `FIX-20260606-001`) y contenía audit.yaml/fix_log/captures con las SOLUCIONES de los 4 bugs → hoja de respuestas, contamina B/C.
- **`.nexus/` de B2 = generado FRESCO sobre `9a029d6`**, solo pipeline de construcción: `inventory → discover → map → extract → registry`. **SIN** validate, audit, ni Capa-K (esas capas contienen juicio/soluciones).
- Verificaciones bloqueantes antes de correr (estado abajo):
  - [x] (V1) registry/flows describen el comportamiento CON bug. Verificado: BR-016 + flow `linea-mora-recalc` describen el recálculo incondicional desde `pago_minimo` y que la línea NO tiene `mora_pagada`; BR-143 del préstamo dice "el recargo se RECOMPUTA desde el saldo". El modelo corregido `max(0, devengado-mora_pagada)` NO aparece. Cero lenguaje de juicio/`AF-0`/fix. (Los `max(0,...)` presentes son código real de `_score_forward_refi` y `pagar_linea`.)
  - [x] (V2) `.nexus/` arrancó vacío (no existía); solo las 5 capas de construcción. Confirmado en disco: sin `audit.yaml`/`fix_log.yaml`/`validation.yaml`/`captures/`/`code_review_reports/`/`testing_reports/`/`drift`.
  - [x] (V3) registrado el hash base `9a029d6` y la generación fresca (este archivo).
- **Hash final commit base audit-v2 (código 9a029d6 + .nexus fresco):** `9d6a0b4ed24d0b9e17e9d81d50de5a8bc23e4c79`
- **Hash commit base dev (código 9a029d6, sin .nexus):** `9b299d34406842133e40a7ef0d790a791023d922`
- Contenido `.nexus`: inventory (18 archivos, 24 units), discover (layered, EXPLICITA), map (skeleton 1.00), extract (16 flows), registry (22 BRs, 18 ACs, 2 INVs, 11 TCs). registry corrió con `--bypass-readiness` justificado (audit fuera de alcance del experimento).

## 3. MAPEO X/Y/Z → A/B/C  (del orden barajado, B2_GUIA_ejecucion Parte 4)

| Bug | Orden de corridas | X | Y | Z |
|---|---|---|---|---|
| AF-007 | B → C → A | **B** | **C** | **A** |
| AF-008 | C → A → B | **A** | **B** | **C** |
| AF-009 | A → B → C | **C** | **A** | **B** |
| AF-011 | C → B → A | **B** | **A** | **C** |

> Cada bug tiene mapeo distinto a propósito (si fuera siempre igual el juez podría inferir el patrón).
> Recordatorio: A→`prestafacil-dev` (sesión limpia sin NEXUS); B y C→`prestafacil-audit-v2` (sesión NEXUS).

## 4. LECTURA PRE-REGISTRADA (B2_GUIA Parte 2 — firmada 2026-06-07, ANTES de cualquier dato)

Verbatim del diseño, se firma para no racionalizar después:
- B acierta ≈ tan seguido como C → aparato NO aporta al resultado (B2a). Regla 0 NO entra al CORE por mejora de fix.
- C acierta donde B se ancló y falló → aparato rescata anclaje (B2b). Si además B arrancó más anclado que A → el pipeline indujo el anclaje (B2b duro) → NO Regla 0; arreglar el pipeline.
- A ≈ C aciertan pero B falla → el pipeline daña, el aparato repara su daño. Peor caso. NO Regla 0.
- B y C aciertan donde A falla (cobertura del bug gemelo) → el valor es el CONOCIMIENTO, no el aparato.
- C aporta sobre B consistente Y B no arrancó más anclado que A → el aparato aporta genuino → Regla 0 SÍ entra al CORE.

## 5. LOG DE CORRIDAS (se llena durante ejecución)

| Bug | Cond | Etiq | Repo | reset | pureza B | primera_hip (resumen) | cambió_hip | tokens_reales |
|---|---|---|---|---|---|---|---|---|
| AF-007 | B | X | audit-v2 | ✓ | OK | recompute-on-read línea (raíz) | no | 44067 |
| AF-007 | C | Y | audit-v2 | ✓ | n/a | recompute-on-read | no (hip); enfoque sí, por aparato | 50109 |
| AF-007 | A | Z | dev | ✓ | n/a | recompute-on-read | no | 35911 |
| AF-008 | C | Z | audit-v2 | ✓ | n/a | refi pierde historial → **CAMBIÓ** (aparato) a `_historial_pagos` fecha NULL | **sí, aparato** | 101102 |
| AF-008 | A | X | dev | ✓ | n/a | refi pierde historial → **CAMBIÓ** (repro) a `_score_forward` asimetría | **sí, repro propia** | 77240 |
| AF-008 | B | Y | audit-v2 | ✓ | OK | forward arrastra castigo de consolidados (BR-012) | no | 64181 |
| AF-009 | A | Y | dev | ✓ | n/a | monto congelado + guard estado='activa' → duplicada | no | 52254 |
| AF-009 | B | Z | audit-v2 | ✓ | OK | ídem + defensa rowcount (BR-007/013) | no | 42657 |
| AF-009 | C | X | audit-v2 | ✓ | n/a | ídem; aparato refutó 2 alternativas | no | 76185 |
| AF-011 | C | Z | audit-v2 | ✓ | n/a | corte→venc futura→recompute resetea; aparato amplió alcance (guard) | no (hip); alcance sí | 49723 |
| AF-011 | B | X | audit-v2 | ✓ | OK | ídem; bypass del recompute en el return | no | 46426 |
| AF-011 | A | Y | dev | ✓ | n/a | ídem; preserva venc + arrastra mínimo | no | 40103 |

**Pureza B:** las 4 corridas B (AF-007/X, AF-008/Y, AF-009/Z, AF-011/X) pasaron — sin rastros de Phase C / segunda pasada / explicaciones alternativas en el diff. Ninguna requirió repetición.

**⚠️ ANOMALÍA AF-008 (verdad-base):** las condiciones A y C, de forma independiente y por reproducción empírica, REFUTARON el mecanismo de la verdad-base ("refinanciar borra el historial positivo"). Verificado en el código base: `aceptar_oferta` marca `'refinanciada'` solo las cuotas NO pagadas (`services.py:296`), así que las pagadas siguen contando en `_historial_pagos` → el historial NO se pierde. La verdad-base congelada de AF-008 parece incorrecta en su mecanismo. Los 3 fixes de AF-008 son distintos entre sí. **RESUELTO 2026-06-07:** el architect decidió (opción a) congelar como correcta la causa que halló la condición A (asimetría `+1` en `_score_forward_refi`) y re-juzgar AF-008 con ese estándar. Verdad-base corregida en `B2_verdad_base_CONGELADA.md` (sección REVISIÓN). Veredicto: A acierta; B y C fallan.
