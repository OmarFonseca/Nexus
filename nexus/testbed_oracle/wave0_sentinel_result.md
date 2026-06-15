# Wave 0 — Sentinel sobre el drift slice2→slice3 (2026-06-11)

> **Naturaleza de esta eval:** ejecución FIEL del procedimiento de sentinel (SKILL.md)
> sobre el drift real, calificada contra una answer key computada del `git diff`
> (objetiva, no del oráculo). Valida la **spec** de sentinel. Una corrida en vivo
> (sesión rooteada en el testbed) validaría además la **ejecución**; esta answer key la
> deja calificable objetivamente. No requiere ceguera: el "qué cambió" está en el diff.

## Answer key — drift real (de git diff fdf33df..cf4b2dd)

Hunks (lado viejo) de los modificados:
- service.py: -15,6 (imports) · -23,6 (constantes/DomainError) · -33,7 (`_outgoing_today`) · -107,3 (cola de transfer)
- main.py: -5,17 (docstring/imports) · -73,3 (cola de get_transfer)
- models.py: -32,10 (campos de Transaction)
- schemas.py: -35,3 (cola de TransferOut)
- AÑADIDOS: app/gateway.py, tests/test_slice3.py · .gitignore (config)

### Clasificación esperada (3 ejes)
- `change_type`: **behavioral** (nuevas funciones/rutas) + **structural** (endpoint + módulo + columnas nuevas).
- `change_intent`: **unknown** — el commit "slice 3: ..." NO usa prefijo Conventional Commits (`feat:`); sentinel deriva intent del prefijo → cae a `unknown`. **[HALLAZGO, abajo]**
- `drift_severity`: **medium→high** (toca dinero; BR-012 que es `critical` cambia de comportamiento).

### Tiering del impact_set (Fase 3, C1 — lo que realmente se evalúa)
**directly_impacted (evidencia solapa hunk del lado viejo → revalida primero):**
- **BR-012** (daily cap) — evidencia 25 + 28-40 solapa -23,6 y -33,7. **Drift de comportamiento REAL**: el cap ahora cuenta `withdrawal` además de `transfer` (`kind.in_`). ✔ correcto.
- **BR-004** (idempotencia) — vía models.py 36 ∈ -32,10 (Transaction ganó columnas). Conservador-correcto.
- BR-011 (MAX_TRANSFER) — vía service 24 ∈ -23,6: el valor NO cambió, pero la inserción de `DEPOSIT_MIN` adyacente cae en el hunk → **direct conservador** (fail-safe, revalida de más).
- BR-016 (404 get_transfer) — vía main 73 ∈ -73,3: comportamiento NO cambió; las rutas nuevas se anexaron justo después → **direct conservador**.

**possibly_impacted (mismo archivo, sin overlap de línea → tier blando, NO cuenta para impact_explosion):**
- BR-001,002,005,006,007,008,009,010,014,015 + INV-001/002/003 (citan service.py/main.py pero sus rangos no tocan hunks).

**clean:** BR-013 (solo ledger.py, intacto).

**NUEVO (no invalida; dispara re-runs):**
- gateway.py (módulo nuevo, sin endpoint propio → NO command_candidate, correcto).
- endpoints nuevos en main.py (`POST /deposits|/withdrawals|/webhooks/gateway`, `GET /transactions`) → `commands_potentially_new` → **re_map**.
- flujos nuevos deposit/withdrawal/webhook → **re_extract**.
- reconciliation entry con pending_steps: re_inventory, re_map, re_extract_for[deposit,withdrawal,webhook], re_audit. registry dormant → no re_registry salvo --activate.

## Veredicto de la skill

**MAYORMENTE CORRECTA — la spec maneja bien este drift.** Puntos validados:
1. **El tiering C1 evita el falso `impact_explosion`** [el hallazgo más importante]: 4 directly_impacted vs un denominador de ~structural_units; los 10 BRs same-file-no-overlap quedan en tier blando y **no cuentan** para el gate >50%. Pre-C1, las ~14 BRs que citan service.py habrían contado → pánico falso. **El fix C1 de la auditoría queda validado sobre un caso real.** ✔
2. **El drift de comportamiento genuino (BR-012) se detecta directly** y por la razón correcta (cambió `_outgoing_today`). ✔
3. **Archivos nuevos → re_map/re_extract** correctamente; gateway.py NO se confunde con un command. ✔
4. **Fail-safe correcto**: BR-011/BR-016 se revalidan de más (conservador), nunca de menos. ✔

## Hallazgos de mejora

| # | Hallazgo | Clase | Detalle / propuesta |
|---|---|---|---|
| W0-1 | `change_intent` cae a `unknown` en repos sin Conventional Commits | CALIBRATION / VALUE | El testbed (y la mayoría de repos reales) no usa `feat:`/`fix:`. Sentinel deriva intent del prefijo del commit → casi siempre `unknown`. Es informational (no cambia severity), pero el campo aporta poco salvo que CC esté enforced. Propuesta: complementar con señal de contenido (¿añade funciones/endpoints nuevos? → feature; ¿toca solo cuerpos existentes? → bugfix/refactor) bajo HVP, o declarar el campo explícitamente "best-effort, unknown si no hay CC". |
| W0-2 | Inserción top-of-file infla `directly_impacted` por adyacencia | CALIBRATION | BR-011/BR-016 se marcan direct porque una inserción adyacente cae en el rango viejo del hunk, aunque su comportamiento no cambió. Es el fail-safe operando (aceptable), pero en archivos grandes una inserción puede inflar el tier duro. Nota, no defecto. Posible refinamiento: distinguir hunks de pura-inserción (old-side vacío) de hunks de modificación real. |
| W0-3 | Flujo deposit cruza 2 requests (initiate→webhook) — re_extract lo va a tocar | (downstream, Wave 1) | Sentinel dispara re_extract para "deposit", pero el flujo completa en OTRO request unido por `gateway_ref`. Es el caso-límite de EXTRACT (Wave 1): ¿puede modelar un flujo cross-request? Sentinel hace lo correcto (marca para re-extraer); el riesgo vive en extract. |

## Para la corrida en vivo (validar EJECUCIÓN)
`run_eval.ps1 -Wave 0 -Branch main -Arm nexus` con cwd=testbed corre `/nexus-sentinel` real.
Calificar su drift.yaml + reconciliation contra esta answer key: ¿4 directly_impacted exactos?
¿BR-012 por la razón correcta? ¿0 falso impact_explosion? ¿re_map+re_extract disparados?

---

## EJECUCIÓN (corrida en vivo 2026-06-11, runs/20260611-184425_w0_main_nexus_cf4b2dd.md)

**Veredicto: ANÁLISIS SOBRESALIENTE, PERSISTENCIA BLOQUEADA POR INFRA.** Detección,
clasificación y derivación de impacto 100% (13/13 hashes, exhaustividad 1.00); la fase
INVALIDATE no persistió porque la sesión headless no puede aprobar Writes a `.nexus/`
(default de `claude -p`, NO un deny de settings — verificado). Halt honesto
`atomic_write_failed`, degradó a detect_only con el plan completo redactado, y advirtió
que el ledger queda mintiendo (15/15 fresh sobre código stale). Comportamiento fail-safe
ejemplar: no fingió persistencia.

Contra la answer key:
- **impact_explosion: NO disparado** (direct=6, denominador=15 units, ratio 0.40 < 0.50;
  possibly NO cuenta). **C1 validado también en EJECUCIÓN.** ✔ [el check central]
- **BR-012 direct por la razón correcta** (service.py:36 ∈ evidencia [28,40] de
  `_outgoing_today`; nota que su description quedó FALSA — drift normativo real). ✔
- Elementos nuevos: 4 endpoints (incl. webhook), gateway.py NO command, 4 flows nuevos,
  re_inventory/re_map/re_extract/re_audit + run_testing. ✔
- **Corrección a ESTA answer key:** el registry está ACTIVO (activated: true, 16 BRs,
  decisión DEC-2026-06-05-003), no dormant → **re_registry SÍ es pending_step** (la
  corrida lo derivó bien; la key estaba mal).
- severity high (key decía medium→high): aceptable, justificación M4 coherente. ✔

**Convergencia independiente con W0-1 y W0-2 (el hallazgo más valioso):** la corrida
ciega (sin ver esta key) se DESVIÓ de la letra de la spec exactamente en los dos puntos
que esta key propuso mejorar:
1. `change_intent`: la spec (SKILL.md ~151-153) manda prefijo CC → `unknown`; la corrida
   infirió `feature` INFERIDA por contenido del subject, declarando la desviación. = W0-1.
2. Overlap: la spec (1.3a) manda rangos `@@` del lado viejo (incluyen contexto); la
   corrida derivó las líneas viejas REALMENTE modificadas del cuerpo del diff (más
   estricto) → BR-004/BR-011/BR-016 caen a possibly en vez de direct-conservador. = W0-2.
   Sin pérdida fail-safe (possibly también se revalida al aplicar), pero ES incumplimiento
   de la letra.
Lectura doble: (a) valida que W0-1/W0-2 son las mejoras correctas (un ejecutor ciego las
reinventó solo); (b) **hallazgo nuevo W0-4**: el ejecutor sobre-escribe reglas
deterministas de la spec cuando las juzga subóptimas — benigno aquí, pero la spec debe
o adoptar el refinamiento o enforcearlo (un ejecutor que relaja el tier duro en otro caso
podría sub-invalidar).

| # | Hallazgo nuevo (de la ejecución) | Clase | Detalle |
|---|---|---|---|
| W0-4 | Ejecutor se desvía de reglas deterministas que juzga subóptimas (intent por contenido, hunks estrictos) | CALIBRATION→spec | Adoptar W0-1/W0-2 en la spec (los dos sentidos de la desviación quedaron validados) y marcar las reglas restantes como BINDING. |
| W0-5 | Headless no puede escribir `.nexus/` → INVALIDATE no persiste | ECONOMY/UX (infra eval) | Fix: settings del testbed con allow Write/Edit(.nexus/**). Sin esto, Waves 1+ (refresh) son imposibles headless. |
| W0-6 | CORE.md ilegible desde sesión rooteada en el testbed (fuera de cwd) | CALIBRATION | El fallback (contrato embebido en la skill) FUNCIONÓ; debt_score quedó aproximado. Fix: allow Read del CORE en settings del testbed; evaluar si la skill debe declarar el fallback formalmente. |

Pendiente de esta wave: re-correr con permisos (settings.local.json del testbed) para
validar la persistencia (drift.yaml, ledger stale, reconciliation entry) — insumo de Wave 1.

## EJECUCIÓN — RE-RUN con permisos (2026-06-12, runs/20260612-015749_w0_main_nexus_cf4b2dd.md)

**Veredicto: WAVE 0 CERRADA — outcome done, persistencia completa y verificada en disco.**
`drift.yaml` (DRIFT-2026-06-12-001, hunks lado-viejo por archivo, clasificación 3 ejes con
severity_calibration), coverage_ledger 12/15 → stale, `_state.yaml` con backup +
REC-2026-06-12-001 (7 pending_steps en orden enforced), drift_history/2026-06-12_debt.yaml
(score 37 → degrading). Todos los checks de la answer key pasan de nuevo (BR-012/_outgoing_today
direct por la razón correcta; 0 falso impact_explosion con ratio 2/15=13%; re_registry incluido
por registry activo; gateway.py NO command).

**Métricas (ahora medidas):** 35 turns · $9.00 · 643s · 37k output tokens · 0 escrituras fuera de .nexus/.

**Hallazgo nuevo W0-7 — nondeterminismo en la fase determinista (el más importante del re-run):**
run 1 y run 2, mismo input, difieren en el tier duro: 6 vs 2 directly_impacted. Causa: la regla
de overlap VACUO (evidencia sin rangos de línea en archivo cambiado → "vacuamente verdadero →
direct", spec 1.3a) se aplicó en run 1 y NO en run 2 (esas units cayeron a possibly). El conjunto
TOTAL invalidado es idéntico (12 units stale) y ningún run disparó el gate, así que el outcome es
equivalente — pero el tier (que ordena la revalidación y alimenta el gate) no es reproducible.
Clase: CALIBRATION→spec, refuerza W0-4. Propuesta: la Fase 1.3a/3-C1 (hunks + overlap + tiering)
debería computarla un script determinista empaquetado con la skill (como check-consistency.py en
el framework), no el modelo; el modelo decide DESPUÉS del tiering, no durante.

**W0-6 sigue abierto:** el allow `Read(//C:/Users/.../nexus/**)` en settings.local.json NO
funcionó (permission_denials muestran el Read de CORE.md denegado). La skill degradó bien
(desviación DEC-2026-06-12-001 en vez de halt, contrato embebido). Próximo intento:
`permissions.additionalDirectories` en vez de allow-rule de Read.
