# DESIGN — Reconciliación intent-BR ↔ código + forma canónica de `flows.yaml` (eje B)

> Propuesta de fix para el defecto de fondo hallado en **Wave 7** (transición bootstrap→maintenance,
> ADR-021 R5/R6). **NO implementado** — requiere aprobación del architect antes de tocar CORE/skills
> (Regla 6). Detalle del hallazgo: `testbed_oracle/PROGRESS.md` §WAVE 7 + handoff §4-B.

## 0. El problema (qué se confirmó en Wave 7)

Cuando un proyecto greenfield pasa de `bootstrap` a `maintenance` (aparece código sobre el seed),
las **intent-BRs** (`origin: bootstrap_intent`, `CONDICIONAL`, `pending`, `evidence: {source:
validated_rule}` — SIN `file:line`) deben reconciliarse contra las reglas que EXTRACT deriva del
código. **Hoy NINGUNA skill posee ese mecanismo:**

- `nexus-inventory` P.4 **agenda** `RECONCILE-bootstrap-intent-001` "contra el código (SENTINEL/EXTRACT)"
  — pero nombra ejecutores que no pueden:
  - **SENTINEL** deriva su `impact_set` por `evidence.file` (§10.1). Las intent-BRs no tienen file →
    el motor mecánico de SENTINEL **no las alcanza**.
  - **EXTRACT** produce candidatas con slugs propios; su anotación `reconciles{br,verdict}` (vista en
    Wave 7) fue **iniciativa cognitiva**, no un contrato.
  - **REGISTRY** congela candidatas de EXTRACT, pero **no tiene paso** para matchear contra intent-BRs
    pre-sembradas conservando el ID, ni para marcar su drift.
- Análogo de schema: `flows.yaml` no tiene forma nativa para las dos generaciones (intent-lista del
  seed ↔ behavioral-mapping de EXTRACT). En Wave 7 la sesión improvisó `intent_flows:` + cross-refs.

**Consecuencia:** el outcome correcto de Wave 7 (IDs conservados, drift discriminado) dependió de la
diligencia cognitiva (Knowledge-First) de la sesión, **no de una garantía del framework**. Una sesión
menos cuidadosa podría duplicar (candidatas nuevas para todo, intent-BRs huérfanas) o perder el drift.

## 1. Decisión de diseño — owner y forma

| Pregunta | Decisión | Por qué |
|---|---|---|
| ¿Quién reconcilia intent-BR↔código? | **REGISTRY** (paso nuevo "Intent Reconciliation Pass"), alimentado por las anotaciones de EXTRACT | Es la única skill que escribe `registry/business_rules.yaml` (conserva ID), ya posee la promoción `CONDICIONAL→EXPLICITA` (verification_status) y el modelo de `pending_reasons`. No requiere skill nueva → 0 cambio de catálogo. |
| ¿SENTINEL? | **NO** posee la reconciliación inicial (no puede). Sí retoma el tracking normal **después** de que un intent-BR se promueve a EXPLICITA (ya con file:line) | Honestidad: SENTINEL es mecánico sobre `evidence.file`; sin file no aplica. |
| ¿flows.yaml? | **Formalizar `intent_flows:`** (lo que la sesión improvisó) como sección canónica del schema | Hace contractual lo que ya funcionó; preserva legacy (Regla 7). |
| ¿Skill nueva? | **No.** Todo vive en REGISTRY + schema de flows | Aditivo; mantiene 25 canonical / 27 SKILL.md. |
| ¿Bump? | **MINOR 1.23.0 → 1.24.0** | Aditivo (mecanismo + enums + sección de schema); sin romper contratos. |

## 2. Parte A — Intent Reconciliation Pass (en REGISTRY)

**Cuándo corre:** REGISTRY, al activarse (`--activate`) en un proyecto con `project_mode: maintenance`
que tiene intent-BRs (`origin: bootstrap_intent`) en `registry/`. Es el ejecutor de
`RECONCILE-bootstrap-intent-001`. (REGISTRY sigue `dormant` por default; el architect lo activa tras
AUDIT, igual que hoy — coherente con el gate observado en Wave 7.)

**Entrada:** intent-BRs del registry + candidatas de EXTRACT (`flows.yaml#flows[].business_logic[]`,
con su `evidence{file,line}` y la anotación `reconciles{br,verdict}` si existe — como hint, no como verdad).

**Algoritmo (por cada intent-BR `origin: bootstrap_intent`, `verification_status: pending`):**

1. **Match por cobertura semántica.** Buscar candidata(s) de EXTRACT que realicen su `statement`,
   guiándose por: (a) el `covers:` del flow (flow→BR ya enlaza), (b) la anotación `reconciles.br` de
   EXTRACT, (c) comparación semántica del enunciado vs el comportamiento extraído. El match es una
   **Inferencia** (HVP §2.3) → gate completo, `confidence_level` registrado, Phase C si severity≥HIGH.
2. **Verdicto** (enum nuevo `intent_reconciliation_verdict`, adoptado del que emergió en Wave 7):

   | verdicto | condición | efecto sobre el intent-BR |
   |---|---|---|
   | `confirmed` | la candidata confirma el enunciado | **conserva BR-NNN**; añade `evidence` file:line del código; `confidence: CONDICIONAL→EXPLICITA`; `verification_status: pending→active` (sujeto a los otros gates §9); registra `reconciled_from: bootstrap_intent` |
   | `confirmed_partial` | confirma parte; resto sin código | conserva BR-NNN, EXPLICITA en lo cubierto; `pending_reasons += intent_unimplemented` por el resto |
   | `drift` | la candidata **contradice** el enunciado | **NO promueve**; queda `pending`, `pending_reasons += intent_code_drift`; se abre finding/drift y la regla **real del código entra como candidata separada** (ID nuevo) marcada `conflicts_with: BR-NNN`. Architect decide (corregir código o reescribir intent-BR) |
   | `not_implemented` | no hay código que la realice | conserva BR-NNN, queda `CONDICIONAL/pending`, `pending_reasons += intent_unimplemented` (deuda visible). NO se borra (Regla 7) |
   | `no_intent` | candidata sin intent-BR correspondiente | flujo normal de hoy: BR nueva |

3. **Honestidad (§2.6, fail-safe).** `confirmed`/`confirmed_partial` **exigen evidencia de código**
   (file:line) — nunca se promueve un intent-BR por el solo hecho de existir. Match ambiguo → sesgar a
   `not_implemented`/escalar, nunca a `confirmed`. Prohibido vocabulario mecánico sobre el matcheo cognitivo.
4. **Anti-duplicación.** Una candidata que matchea `confirmed` un intent-BR **NO** crea un BR nuevo —
   actualiza el intent-BR in-place conservando su ID. Solo `drift` (regla real distinta) y `no_intent`
   crean IDs nuevos. Esto es lo que cierra R5.

**Nuevos `pending_reasons`** (modelo unificado de REGISTRY): `intent_code_drift`, `intent_unimplemented`.
**Cierre:** cuando todos los targets de `RECONCILE-bootstrap-intent-001` quedan resueltos
(`confirmed`/`drift` decidido/`not_implemented` aceptado), la entrada de reconciliation se cierra (§10.7).

## 3. Parte B — `flows.yaml`: sección `intent_flows` canónica

Formaliza lo que la sesión de Wave 7 improvisó (lo hace contrato, no improvisación):

- **`intent_flows:`** (lista) — sección top-level que aloja los flujos del seed (`origin:
  bootstrap_intent`) **verbatim**, en su schema-lista. EXTRACT, en la primera corrida maintenance,
  **mueve** los flujos-lista del seed bajo `intent_flows:` (en vez de chocar con su mapping keyed-by-slug).
- **`flows.<slug>.reconciles_intent_flow: <intent-flow-id|null>`** — enlaza el flow behavioral con el
  intent-flow que realiza.
- **`intent_flows[].reconciled_by: [<slug>...]`** + **`reconciliation_status: pending|confirmed|drift|
  not_implemented`** — estado del intent-flow.
- Un intent-flow totalmente reconciliado se marca `superseded_by` (se conserva, no se borra — Regla 7).

## 4. Archivos a tocar (alcance del cambio — para tu aprobación)

| Archivo | Cambio |
|---|---|
| `CORE.md` §8 | quién reconcilia intent-BRs (REGISTRY) + que `confirmed` exige file:line |
| `CORE.md` §2.6 | regla: promoción intent→EXPLICITA solo con evidencia de código (fail-safe) |
| `CORE.md` §10.7 | `reconciliation_step` += `reconcile_intent_brs` (o nota en `re_registry_for`) |
| `CORE.md` §21 (enums) | `intent_reconciliation_verdict` + `pending_reasons` nuevos |
| `CORE.md` §5 | sección `intent_flows` en el schema de `flows.yaml` |
| `CORE.md` cabecera + `migrations/MINOR_CHANGES.md` | changelog `minor_1_24_0` |
| `skills/nexus-registry/SKILL.md` | **Intent Reconciliation Pass** (fase nueva) + verdict + pending_reasons |
| `skills/nexus-inventory/SKILL.md` | P.4: corregir referencia (RECONCILE → REGISTRY intent pass, alimentado por EXTRACT) |
| `skills/nexus-extract/SKILL.md` | mover seed list-flows a `intent_flows` + campo `reconciles_intent_flow` (contractual) |
| `skills/nexus-sentinel/SKILL.md` | aclarar: NO posee la reconciliación inicial; retoma tracking post-promoción |
| `skills/nexus-bootstrap/SKILL.md` | nota de contrato downstream (la reconciliación la ejecuta REGISTRY) |
| version stamp de los 11 framework files | re-estampar a 1.24.0 (o sumar a la deuda ya declarada en `VERSION_STAMP_DEBT.md`) |

**Gates:** `check-consistency.py` C1-C6 (versión/catálogo/routing/ASCII/diagrama) + `check-encoding.py`
deben quedar verdes; `gen_skill_diagram.py` se auto-regenera (C6). Sin skill nueva → catálogo intacto.

## 5. Verificación post-fix (cómo se prueba que el fix sirve)

Re-correr el loop de Wave 7 (mismos prompts headless ciegos sobre `salas-greenfield`) tras el fix:
- [ ] REGISTRY (intent pass) promueve BR-001/003/004/005/006/007/008 a EXPLICITA **conservando ID**.
- [ ] BR-002 → `drift` formal en `registry/` (no por iniciativa cognitiva): `pending_reasons:
      [intent_code_drift]`, candidata real `≤480` con `conflicts_with: BR-002`.
- [ ] BR-006 (rechazo) → `confirmed_partial` con `intent_unimplemented`.
- [ ] `RECONCILE-bootstrap-intent-001` se cierra (§10.7).
- [ ] `flows.yaml` con `intent_flows` canónico (no extensión ad-hoc).
- [ ] Gates verdes.

## 6. Riesgos / alternativas consideradas

- **Alt A — skill nueva `nexus-reconcile`:** descartada — REGISTRY ya es el dueño natural del ciclo de
  vida del BR; una skill nueva agregaría catálogo/routing sin ganar separación real (mismo argumento que
  impact-vs-modo-de-sentinel en 1.23.0).
- **Alt B — SENTINEL modo intent:** descartada — SENTINEL es mecánico sobre `evidence.file`; las
  intent-BRs no tienen file. Forzarlo rompería su garantía mecánica (§2.6).
- **Riesgo:** el matcheo semántico es cognitivo (Inferencia) → no es garantía mecánica. Se mitiga con el
  gate HVP + fail-safe (ambiguo → not_implemented/escala, nunca confirmed) + Phase C. Es honesto: la
  reconciliación intención↔código es intrínsecamente cognitiva; lo que el fix aporta es **un dueño, un
  contrato y anti-duplicación garantizada**, no una falsa mecanicidad.
