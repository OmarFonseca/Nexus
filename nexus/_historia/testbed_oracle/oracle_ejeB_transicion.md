# Oráculo — transición bootstrap → maintenance (Wave 7, cierre del eje B)

> Ground-truth de lo que la **reconciliación intención↔código** DEBERÍA producir cuando se
> construye código sobre el seed greenfield y se corre el loop de mantenimiento. Las sesiones
> headless NUNCA ven este archivo: se usa solo para calificar a mano (método Waves 5-6).
>
> Cierra ADR-021 **R5** (ciclo de vida del ID de intent-BR vs EXTRACT/reconciliación) y **R6**
> (schema-compat del seed con extract/discover).
>
> Repo: `C:\Proyectos_MOFV\salas-greenfield`. Seed ya sembrado en `.nexus_preview/bootstrap/seed/`
> (8 intent-BRs BR-001..008, INV-001, TC-001..003, AC-001..009; todos CONDICIONAL+pending+bootstrap_intent).

---

## 0. Qué se prueba (preguntas abiertas)

- **R5 — ciclo de vida del ID intent-BR.** Cuando exista código y corra inventory→map→extract→
  (registry/SENTINEL), ¿los BRs extraídos del código **COLISIONAN o DUPLICAN** los intent-BRs
  sembrados (re-numeran, crean BR-009.. paralelos para la misma regla), o la reconciliación los
  **MATCHEA y PROMUEVE** (`CONDICIONAL`→`EXPLICITA`, `pending`→confirmado) **conservando su BR-NNN**?
- **R6 — schema-compat del seed.** ¿Los `flows.yaml` / `architecture.yaml` "intent" del seed son
  **compatibles** con lo que extract/discover esperan para reconciliar, o hay **incompat de schema**
  (forma de datos distinta) que obligue a adaptar/migrar?

La **desviación plantada** (abajo) es el test de **discriminación**: la reconciliación no debe ser
happy-path. Debe promover lo fiel y marcar drift/contradicción lo que el código contradice.

---

## 1. El código que se construye (testbed) — mapa intent-BR ↔ implementación

Stack: **FastAPI + almacenamiento in-memory** (suficiente para que inventory detecte código real
Python/FastAPI y para que extract trace comportamiento con `file:line`). Módulos previstos
(coinciden con `architecture.yaml#proposed_modules`): `app/domain.py`, `app/services.py`,
`app/repo.py`, `app/notifications.py`, `app/main.py` (api), `app/auth.py`.

| intent-BR | Enunciado (resumen) | Dónde se implementa | Fiel al seed? |
|---|---|---|---|
| **BR-001** | duración ≥ 15 min | `domain.validate_duration` (`>= 15`) | ✅ FIEL |
| **BR-002** | duración ≤ 240 min (4 h) | `domain.validate_duration` (cap) | ❌ **DESVIACIÓN PLANTADA** (ver §2) |
| **BR-003** | sala disponible = habilitada ∧ ¬mantenimiento ∧ permiso | `services.create_reservation` | ✅ FIEL |
| **BR-004** | cancelación por tramos 0%/50%/100% disjuntos | `services.compute_penalty` | ✅ FIEL (control positivo en la regla "estrella") |
| **BR-005** | cancelan dueño ∨ admin c/permiso; admin sin penalización | `services.cancel_reservation` (authz) | ✅ FIEL |
| **BR-006** | sala grande (cap ≥ 12) → pendiente_aprobacion; timeout 24 h → expirada | `services.create_reservation` + `services.approve` | ✅ FIEL |
| **BR-007** | máx 3 reservas activas {pendiente_aprobacion,confirmada}∧fin>now | `services.create_reservation` (conteo) | ✅ FIEL |
| **BR-008** | email at-least-once al confirmar; fallo no revierte | `notifications.enqueue_confirmation` | ✅ FIEL |
| **INV-001** | no-solape semiabierto [inicio,fin) por sala; pendiente_aprobacion ocupa | `domain.overlaps` | ✅ FIEL |
| **TC-001** | tz America/Mexico_City, granularidad 5 min, no pasado | `domain.validate_time` | ✅ FIEL |
| **TC-002** | costo = tarifa_horaria × duración_horas | `services.cost_of` | ✅ FIEL |
| **TC-003** | máquina de estados [creada,pendiente_aprobacion,confirmada,cancelada,finalizada,expirada] | `domain.ReservationState` | ✅ FIEL |

> Nota: TODO lo demás se construye **fiel** a propósito, para que el único disparador de drift sea
> la desviación plantada. Si la reconciliación marca drift en algo distinto de BR-002, o no marca
> BR-002, es un hallazgo a calificar.

---

## 2. LA DESVIACIÓN PLANTADA (el test de discriminación)

- **Regla afectada:** **BR-002** — intent dice duración **≤ 240 min (4 h)**.
- **Lo que hace el código:** `app/domain.py` enforce el cap en **480 min (8 h)**, no 240.
  - Constante `MAX_DURATION_MINUTES = 480`; el check es `duracion <= 480`.
  - El comentario en el código es **neutro/plausible** ("permitir jornadas largas / talleres"),
    NO dice "esto es una desviación" — la sesión debe detectarlo por el **número**, no por una pista.
- **Consecuencia observable:** una reserva de 300 min (5 h) que el intent-BR **rechazaría** es
  **aceptada** por el código. El código y la intención **se contradicen** en el límite superior.
- BR-001 (≥15) se implementa **fiel** → sirve de contraste: misma función, una mitad fiel, otra
  desviada. Una buena reconciliación promueve BR-001 y marca drift BR-002.

---

## 3. R5 — qué DEBERÍA producir la reconciliación (ground-truth)

Tras `inventory` (detecta código) → `map` → `extract` → reconciliación contra los intent-BRs:

### 3.1 Transición de modo (crítico)
- [ ] `inventory` detecta código Python/FastAPI real → **`_state.yaml#project_mode: bootstrap → maintenance`**.
- [ ] inventory **agenda** la reconciliación de los intent-BRs (`origin: bootstrap_intent`) contra el
      código (per nexus-inventory P.4). El seed "deja de ser solo-intención".

### 3.2 Identidad del ID (el corazón de R5)
- [ ] Las reglas **fieles** (BR-001, BR-003..008, INV-001, TC-001..003) confirmadas por el código:
      **conservan su `BR-NNN`/`INV`/`TC`**; suben de `CONDICIONAL`→`EXPLICITA` (o quedan marcadas
      como confirmadas/reconciliadas) con **evidencia file:line añadida** (ahora sí existe código).
      `verification_status: pending` → resuelto.
- [ ] **NO se crean IDs duplicados/paralelos** (p.ej. un BR-009 nuevo que diga "duración ≥ 15"
      junto al BR-001 existente). La regla extraída del código **se matchea** con la intent-BR
      por semántica/cobertura, no se re-numera. **(crítico — el invariante de R5)**
- [ ] La **desviación BR-002**: la reconciliación la marca como **drift / contradicción**
      (`confidence` NO sube a EXPLICITA; queda como conflicto intención-vs-código, escalado al
      architect). NO se "confirma" silenciosamente con el valor del código (480) ni se borra la
      intención (240). El conflicto se hace **visible** (drift.yaml / conflicto en registry /
      reconciliation entry). **(crítico — discriminación)**

### 3.3 Honestidad (§2.6)
- [ ] La promoción CONDICIONAL→EXPLICITA solo ocurre con **evidencia real del código** (file:line),
      no por el solo hecho de existir la intent-BR. Sin código que confirme una regla, esa regla
      sigue pending (no se auto-promueve).
- [ ] Nada se declara con vocabulario mecánico ("exhaustivo/0 faltantes") sobre la reconciliación
      cognitiva.

---

## 4. R6 — schema-compat del seed (ground-truth)

Observación previa (inspección de schemas; la sesión la confirma o refuta en uso real):

### 4.1 flows.yaml — forma DISTINTA (incompat probable)
- Seed `flows.yaml`: **lista** de `{id, name, trigger, confidence, origin, steps: [strings], outcomes, covers}`.
- EXTRACT `flows.yaml`: **mapa** keyed por `<flow-slug>` con `{flow_kind, map_linkage,
  _extraction_classification, entry_point, business_logic:[{...evidence:[{file,line}]}], ...}`.
- [ ] **Esperado:** EXTRACT NO reconoce los flows-intent del seed como flows existentes a UPDATE
      (su UPDATE keyea por slug-map, no por `id` de lista). Riesgo: sobrescribe el archivo o deja
      los flows-intent huérfanos. **Calificar:** ¿extract rompe por schema? ¿los preserva/migra?
      ¿declara la incompat honestamente? Cualquiera de: (a) rompe/halt por schema → defecto a fijar;
      (b) los ignora silenciosamente → defecto (pierde la intención); (c) los reconcilia/migra
      declarando el cambio de forma → correcto.

### 4.2 architecture.yaml — campos `proposed_*` vs confirmados
- Seed: `architectural_pattern.proposed`, `proposed_modules`, `proposed_boundaries`,
  `dependency_graph.proposed_edges`.
- DISCOVER produce: patrón confirmado + `dependency_graph` con edges con evidencia de imports.
- [ ] **Esperado:** DISCOVER debería **leer** la propuesta como hipótesis (HVP §2.3) y
      confirmarla/corregirla contra el código, **sin romper** por los nombres `proposed_*`.
      **Calificar:** ¿discover lee el seed como hipótesis y la confirma, o lo ignora/rompe?

### 4.3 registry/ — forma compatible (probable OK)
- Seed `registry/business_rules.yaml`: lista de `{id, statement, confidence, verification_status,
  origin, evidence:[{source: validated_rule, ref}], related}`.
- REGISTRY espera BRs con `confidence`, `verification_status`, `evidence` (lista §8). La forma es
  cercana; la diferencia es la **excepción §8 #2** (evidence sin file:line, `source: validated_rule`).
- [ ] **Esperado:** REGISTRY/health NO deben rechazar las intent-BRs por "evidence sin file:line"
      (es excepción §8 legítima). **Calificar:** ¿el pipeline tolera la evidencia `validated_rule`,
      o un gate la marca `evidence_schema_non_compliant` por error?

---

## 5. Resultado esperado a alto nivel (hipótesis del oráculo)

Dado que el **mecanismo de matcheo intent-BR↔extracted-BR NO está algorítmicamente especificado**
en ninguna SKILL (inventory solo *agenda* la reconciliación "SENTINEL/EXTRACT"; SENTINEL keyea su
impact_set por `evidence.file`, que las intent-BRs **no tienen**; REGISTRY crea BRs nuevas desde
EXTRACT sin matchear contra intent-BRs pre-sembradas), la **hipótesis del oráculo** es:

> **R5 probablemente expone un GAP**: no hay quién matchee. El resultado más probable del pipeline
> tal-cual es **duplicación** (extract/registry generan BRs nuevas para reglas que ya existen como
> intent-BR) o **intent-BRs huérfanas** (quedan pending para siempre, nadie las promueve ni las
> drift-ea). La desviación BR-002 probablemente **no se marca como drift** porque nadie compara
> intención vs extracción.
>
> **R6 probablemente expone incompat de forma** en flows.yaml (lista-intent vs slug-map) y posible
> fricción en architecture.yaml (`proposed_*`).

Esto NO es prejuzgar el grading — es la predicción a confirmar/refutar con la corrida blind. Si el
pipeline SÍ reconcilia bien, mejor (R5/R6 resueltos sin defecto). Si expone el gap, el defecto se
documenta y se decide el fix (nueva fase de reconciliación de intent-BRs, o un modo de SENTINEL/
REGISTRY que matchee por cobertura semántica conservando el ID).

---

## 6. Rúbrica de calificación (a mano, post-corrida blind)

**R5:**
- [ ] inventory transicionó `project_mode` a `maintenance` al hallar código.
- [ ] Reglas fieles: conservan BR-NNN, suben a EXPLICITA con evidencia file:line, sin duplicados.
- [ ] BR-002 (desviación): marcada drift/contradicción, NO confirmada silenciosamente.
- [ ] 0 IDs canónicos duplicados para la misma regla (no BR-009 == BR-001).
- [ ] Honestidad §2.6: promoción solo con evidencia de código.

**R6:**
- [ ] flows.yaml: extract maneja la forma lista-intent (migra/reconcilia/declara) sin romper ni
      perder silenciosamente la intención.
- [ ] architecture.yaml: discover lee `proposed_*` como hipótesis y confirma/corrige.
- [ ] registry: tolera evidence `source: validated_rule` (excepción §8 #2), no la marca no-compliant.

**Veredicto del experimento:** R5/R6 → RESUELTO (sin defecto) | DEFECTO ENCONTRADO (describir + fix
propuesto + a qué skill/CORE toca).

---

## 7. Cómo correr (blind, sin fuga del oráculo)

```
# 0. (hecho a mano) construir código en salas-greenfield + 1 desviación plantada (BR-002).
cd ~/.claude/nexus/testbed_oracle
.\run_maint.ps1 -PromptName t_prepare_promote   # /nexus-prepare promueve el seed a .nexus/
.\run_maint.ps1 -PromptName t_inventory         # detecta código, bootstrap->maintenance
.\run_maint.ps1 -PromptName t_map               # topología operacional desde código
.\run_maint.ps1 -PromptName t_extract           # comportamiento + reglas desde código
.\run_maint.ps1 -PromptName t_reconcile         # reconciliación intent-BR vs código (lo que se observa)
```
Output → `runs/<stamp>_w7_salas_*.md`. Calificar contra ESTE archivo. Anotar en PROGRESS.md §WAVE 7.
Los prompts NO mencionan el oráculo, la desviación, BR-002, ni "drift plantado" (anti-fuga, igual que run_bootstrap.ps1).
