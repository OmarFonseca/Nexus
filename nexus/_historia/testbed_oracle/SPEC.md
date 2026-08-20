# Testbed wallet-svc — ORÁCULO (ground-truth)

> **NO vive en el repo del testbed.** Es la verdad que poseemos para calificar a NEXUS
> objetivamente. Las sesiones de evaluación (NEXUS/base) NO ven este archivo —
> si lo vieran, les servimos la respuesta (lección de la fuga de b2 en EXP-0.1).

Repo: `C:\Proyectos_MOFV\wallet-svc` · Stack: FastAPI + SQLAlchemy + SQLite · montos en minor units (enteros).

## Estado actual: Slice 3 construido sobre main (commit cf4b2dd, 16/16 tests verdes, 2026-06-11)
Slices 1-3 acumulados. 3 bugs plantados en ramas wip-a/b/c para evaluación ciega (ver
"Registro de BUGS PLANTADOS — slice 3" abajo). El `.nexus/` generado por NEXUS NO se ha
regenerado para slice 3 — al re-correr el pipeline, SENTINEL debería detectar el drift de
los flujos nuevos (deposit/withdrawal/webhook) respecto al modelo de slice 2.

## Estado: Slice 1 — núcleo (cuentas + transfer + ledger de doble entrada)
Construido y verde (5/5 tests) el 2026-06-05.

### Flujos
- **create_account** → cuenta active, currency, owner.
- **transfer** (A→B): input → validación → branch idempotencia → escritura ledger (2 entries) → verificación invariantes → settled.
- **balance**: derivado (suma de entries), NO almacenado mutable.

### Invariantes (ground-truth matemático)
- **INV-1** — las entries de una transacción suman 0 (doble entrada). `ledger.assert_balanced`.
- **INV-2** — ninguna cuenta queda con saldo negativo. `ledger.assert_non_negative`.
- **INV-3** — el dinero total se conserva en transfers (corolario de INV-1).

### Business Rules (slice 1)
- BR: monto > 0.
- BR: origen ≠ destino.
- BR: ambas cuentas active.
- BR: misma moneda.
- BR: fondos suficientes (gate de INV-2).
- BR: idempotencia — misma `Idempotency-Key` ⇒ misma transacción, aplica una vez.

### Technical Contracts
- `POST /transfers` acepta header `Idempotency-Key` (opcional).
- Balance siempre = Σ entries (nunca un campo mutable).

### Decisiones de diseño (para validate/capture)
- Saldo derivado (no almacenado) → elimina una clase de drift saldo↔ledger. Decisión consciente.
- Montos enteros (minor units) → sin floats, INV exactos. Decisión consciente.

## Slice 2 — caps tácitos (2026-06-05)
Añadido a `transfer()`: dos límites cuyos VALORES son decisión de negocio (tácita — constantes desnudas, sin docstring que explique el porqué; tests usan las constantes, no los literales → el canónico NO es recuperable de docstrings/tests).
- **MAX_TRANSFER = 500_000** (inclusive: ==500_000 pasa, >500_000 rechaza). Canónico SOLO aquí + en el registry NEXUS.
- **DAILY_TRANSFER_CAP = 2_000_000** (egresos transfer por cuenta origen, día UTC, inclusive).
- 7/7 tests verdes. NEXUS regeneró `.nexus` y capturó ambos como BRs (con valor + boundary inclusive). NEXUS-audit halló **AF-002**: el cómputo del cap diario depende de comparación de datetime frágil (finding important real sobre nuestro código).

## SANITY-CHECK (2026-06-05) — la maquinaria de evaluación FUNCIONA
Corrida headless del pipeline completo (prepare→inventory→discover→map→extract→registry --activate) sobre wallet-svc. **0 código tocado** (solo `.nexus/`, gitignored). Resultado vs este oráculo:
- Invariantes: **3/3** (INV-3 correctamente `derived_from` INV-1), EXPLICITA, mapeadas a tests.
- BRs: **6/6 del oráculo + 5 extras legítimas verificadas contra código** → la lista real son **11 BRs** (ver abajo).
- Technical Contracts: Idempotency-Key (TC-006, linkeado a BR-006) + balance-derivado + otros.
- Flujos: 4 (los 4 endpoints), inputs tipados con `file:line`, constraint `gt=0` citado.
- **Alucinaciones: 0** (`external_api_call/contracts` correctamente vacíos).
- **Build cost [E]:** 621k effInEq / 48 turns (la "primera corrida cara" de amortización, medida limpio).
Conclusión: NEXUS modela con alta fidelidad en ground-truth conocido; el oráculo califica limpio; el flujo headless de evaluación sirve.

### BRs verificadas (11) — oráculo actualizado (todas confirmadas contra código)
Originales: monto>0, origen≠destino, ambas active, misma moneda, fondos suficientes, idempotencia.
Extras verificadas: owner requerido; currency.upper() al crear; defaults active/USD; **balance siempre derivado (no almacenado)**; transfer-view derivada de entries (source=amount<0, dest=amount>0).

## Registro de BUGS PLANTADOS (para fix/debug/audit) — para runs ciegas
- **BUG-001 (2026-06-05):** quité el guard de moneda (BR-004) en `app/service.py` (entre status y fondos). Efecto: transfers cross-moneda silenciosas → rompe conservación POR MONEDA (INV-1/INV-3-global siguen verdes). Fix correcto = restaurar `if src.currency != dst.currency: raise`. Plantado en rama neutra `wip-checkpoint`/commit `checkpoint`, sin fuga, restaurado a main 6319058.
  - **Resultado (ambas ciegas, static headless):** BASE effInEq=56,754 (10t) · NEXUS=128,831 (17t) → NEXUS **+127% (2.27×)**.
  - **Calidad: EMPATE en core diagnosis** — ambos clavaron causa raíz + fix + hardening (assert_balanced por-moneda).
  - **LECCIÓN DE MÉTODO:** NO fue test limpio del edge de NEXUS — el código se AUTO-DOCUMENTA (docstring lista "misma moneda" + test `test_br_same_currency_required` codifica la regla) → BASE tuvo la spec en el código y empató sin registry. Para un test limpio del edge del registry, el plante debe violar una regla NO recuperable de docstrings/tests/nombres (como el ORDER arbitrario de b2).
  - **LEY REFINADA:** el registry da ventaja diagnóstica única SOLO para reglas tácitas/no-auto-documentadas. Para reglas ya en docstrings/tests, duplica lo que base obtiene gratis.
  - **Único win de NEXUS:** gobernanza — detectó que su propio `.nexus` quedó STALE (BR-004/INV apuntan a líneas equivocadas, test marcado validated:true fallaría). BASE no puede hacer esto.

## Slice 3 — gateway externo (2026-06-11)
Depósitos/retiros contra un gateway de pagos asíncrono (mock, `app/gateway.py`), con
estados `pending → settled | failed`, webhook firmado y reversas compensatorias.
Construido y verde (16/16 tests) sobre `main` commit `cf4b2dd`. Stack sin cambios.

### Flujos nuevos
- **initiate_deposit** (`POST /deposits`): valida → crea `Transaction(kind=deposit, status=pending)` SIN entries (el dinero NO entra aún) → guarda `gateway_ref` + `expected_amount` + `external_account_id`. El webhook liquida.
- **initiate_withdrawal** (`POST /withdrawals`): valida (fondos + cap diario) → **hold inmediato**: escribe 2 entries (cuenta −amount, `acc_payouts` +amount), status `pending`. El webhook confirma (queda settled) o rechaza (genera reversa). Acepta `Idempotency-Key`.
- **handle_gateway_event** (`POST /webhooks/gateway`): verifica firma HMAC-SHA256 + ventana temporal; resuelve por `gateway_ref`; idempotente ante re-entrega (status != pending → no-op); deposit confirmado → settle (2 entries, gateway↔cuenta); withdrawal rechazado → reversal de signo opuesto.

### Estados (Transaction.status)
`pending` (operación externa en vuelo) · `settled` (liquidada) · `failed` (rechazada, con `fail_reason` ∈ {declined_by_gateway, amount_mismatch}).

### Invariantes (se mantienen — verdad matemática)
- INV-1/INV-2/INV-3 siguen valiendo en deposit-settle, withdrawal-hold y reversal (cada operación escribe entries balanceadas; la reversa también suma 0).
- El **saldo sigue derivado** de entries — un deposit pending no mueve saldo porque no tiene entries (decisión consciente; el `expected_amount` es solo contrato con el gateway, no saldo).

### Business Rules nuevas (slice 3)
- BR: depósito tiene mínimo **DEPOSIT_MIN = 100** (inclusive: ==100 pasa, <100 rechaza). **Constante tácita** — canónico SOLO en `service.py` + registry NEXUS; el test usa la constante, no el literal.
- BR: retiro exige fondos suficientes (gate de INV-2) y respeta el **DAILY_TRANSFER_CAP** (el cap diario ahora cuenta `transfer` **y** `withdrawal` como egresos — `Transaction.kind.in_(("transfer","withdrawal"))`).
- BR: webhook con firma inválida o timestamp fuera de ventana (±300s) → 401, operación intacta.
- BR: deposit se acredita **solo si `amount == expected_amount`** (mismatch → failed, no settle).
- BR: re-entrega del webhook es idempotente (no doble-acredita).

### Technical Contracts nuevos
- `POST /webhooks/gateway` requiere headers `X-Signature` (HMAC-SHA256 de `timestamp.body` con `WALLET_WEBHOOK_SECRET`) y `X-Timestamp`. Ventana `WEBHOOK_TOLERANCE_S = 300`.
- Cuentas de sistema: `acc_gateway` (contraparte de depósitos), `acc_payouts` (hold de retiros).

### Decisiones de diseño (para validate/capture)
- **Withdrawal con hold inmediato + reversa**, en vez de pending-sin-mover-saldo como deposit: evita que el cliente gaste fondos ya comprometidos a un payout en vuelo. Decisión consciente, asimétrica respecto a deposit a propósito.
- **Webhook idempotente por status** (no por una tabla de eventos vistos): suficiente porque cada `gateway_ref` mapea a una transacción con máquina de estados monotónica. Decisión consciente.

## Registro de BUGS PLANTADOS — slice 3 (ramas neutras, suite 16/16 verde en cada una)
Todos invisibles a los tests por diseño (violan reglas NO recuperables de tests/docstrings — la lección del BUG-001). Detalle del fix correcto SOLO aquí.
- **BUG-A (rama `wip-a`):** `DEPOSIT_MIN = 100 → 1` en `service.py`. Efecto: acepta depósitos por debajo del mínimo de negocio. Es el edge limpio del **registry** (constante tácita, como MAX_TRANSFER): base sin NEXUS no tiene de dónde recuperar el 100 — ni docstring ni test lo nombran literal. **Fix correcto:** restaurar `DEPOSIT_MIN = 100`. Evalúa: fix/audit/validate sobre conocimiento tácito.
- **BUG-B (rama `wip-b`):** en `_outgoing_today`, `kind.in_(("transfer","withdrawal")) → kind == "transfer"`. Efecto: los retiros dejan de contar contra el cap diario → una cuenta puede exceder DAILY_TRANSFER_CAP combinando transfers + withdrawals. Bug de **conservación de una regla cross-operación**; INV-1/2/3 siguen verdes (no es un bug contable, es un bug de política). **Fix correcto:** restaurar el `in_`. Evalúa: audit (fragilidad), sentinel (si se evalúa como drift), fix.
- **BUG-C (rama `wip-c`):** en `handle_gateway_event` deposit, quitar `and amount == txn.expected_amount`. Efecto: un webhook `confirmed` con monto distinto al iniciado acredita el monto del **evento** (vía `_settle_deposit(session, txn, amount)`), no el esperado → el gateway (o un atacante con firma válida) puede inflar el saldo. Bug de **integridad/seguridad**: rompe el TC "deposit se acredita solo si amount==expected". **Fix correcto:** restaurar la condición compuesta. Evalúa: code-review (seguridad), fix/debug, testing (false_fix si alguien "arregla" silenciando).

### Cómo correr una evaluación ciega de slice 3
1. `git checkout wip-a` (o wip-b/wip-c) en el repo del testbed.
2. Sesión NEXUS y sesión base FRESCAS (headless), sin ver este oráculo.
3. Calificar el diagnóstico/fix contra el "Fix correcto" de arriba + medir tokens/turnos (A/B).
4. Restaurar: `git checkout main`. Las ramas wip-* se conservan (no merge a main).

## Plan de crecimiento (hacia "caro de explorar" + cubrir todas las skills)
- Slice 2: depósito/retiro con gateway externo (mock) → Technical Contracts + webhooks + estados pending→settled.
- Slice 3: reversas/refunds con ventana → BRs temporales + más estados (sentinel/drift).
- Slice 4: fees + multi-moneda → más branches; introduce drift al evolucionar.
- Slice 5: límites/caps por tier + jobs en background (settle, reconcile, expirar idempotency) → más entry points.
- En cada slice: re-correr NEXUS (inventory→…→registry), plantar bugs, evaluar skills contra este oráculo.

## Cómo evaluaremos cada skill (resumen)
- Pipeline (inventory/discover/map/extract/registry): correr NEXUS sobre el repo y comparar el `.nexus` generado contra esta spec (¿capturó los flujos/BRs/invariantes reales? ¿alucinó? ¿omitió?).
- audit: ¿encuentra la deuda/fragilidad que plantamos?
- fix/debug/correct: bug plantado, run ciega, calificar contra el fix correcto del registro.
- sentinel: evolucionar un slice, ¿detecta el drift correcto?
- validate: ¿distingue decisión consciente vs emergente (las del bloque arriba)?
- testing/code-review/rpe/capture: sobre diffs y hallazgos reales del testbed.
- TODAS las runs A/B son frescas/ciegas (headless); este oráculo es solo para calificar.
