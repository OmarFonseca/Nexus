# DESIGN — `nexus-bootstrap` (eje B · genesis del `.nexus/` greenfield)

> **Documento de diseño. NO construido.** Cierra la cadena bootstrap (refine-hu → rule-validator →
> **bootstrap**). Es el nodo más consecuente: **invierte la dirección de NEXUS** (reglas→arquitectura→
> código, no código→conocimiento) y siembra `.nexus/`. Claims sobre el modelo existente = hipótesis
> verificadas contra CORE (HVP §2.3).
>
> Sesión 2026-06-15 · tercer y último nodo del eje B.

---

## 1. El gap + la inversión

`refine-hu` extrae candidatos, `rule-validator` los juzga. Falta **materializar las reglas validadas
en un `.nexus/` real**: registry, arquitectura propuesta, glosario, ADRs, flujos de dominio. Eso es
`nexus-bootstrap`.

**La inversión, dicha sin maquillaje (§2.6):** en mantenimiento NEXUS deriva conocimiento *del código*
(evidencia `file:line`, confianza `EXPLICITA`). En greenfield **no hay código** → las reglas son
**intención de diseño**, no verdad. bootstrap siembra esa intención; cuando el código se construya, el
loop de mantenimiento (inventory→…→SENTINEL) la **reconcilia contra la realidad**. El HVP cierra el
círculo: intención = `HIPOTESIS`/`CONDICIONAL` hasta que el código la confirme (→ `EXPLICITA`) o la
contradiga (→ drift, SENTINEL §10).

## 2. Posición en la cadena (y quién promueve)

```
refine-hu → rule-validator → set validado (architect aprueba)
                                   │
                                   ▼
                          nexus-bootstrap   ← ESTE DISEÑO
                                   │  ensambla el SEED en .nexus_preview/bootstrap/seed/
                                   ▼
                          architect gate  →  PREPARE (modo promote §9)  →  .nexus/ real
                                   │
                                   ▼  (cuando exista código)
                          inventory → discover → map → extract → SENTINEL
                                   RECONCILIAN la intención contra el código
```

**bootstrap NO escribe `.nexus/` directo.** Es Capa K interactiva → por §7 no escribe conocimiento
canónico. Ensambla el seed en `.nexus_preview/` (Shadow Mode §2 R8); la **promoción a `.nexus/` es de
PREPARE** (§9, la única skill con modo `promote`), bajo gate del architect. Reusa la maquinaria
existente — no duplica el promotor (§2 R2).

## 3. Las 5 decisiones reales (TUYAS — architect)

### D1 — Colisión de nombre "bootstrap"
CORE §16.1 ya dice que `nexus-inventory` "absorbe el bootstrap — crea `.nexus/` si no existe". Ese
"bootstrap" es **mecánico** (crear el directorio al escanear código existente). El nuestro es
**semántico greenfield** (genesis desde reglas, sin código). Dos cosas distintas con el mismo nombre.
- **Propuesta A (recomendada):** mantener `nexus-bootstrap` para el greenfield y **desambiguar la
  redacción de §16.1** → inventory "crea el *directorio* `.nexus/`". 
- **Propuesta B:** renombrar el greenfield a `nexus-genesis` / `nexus-scaffold` (más claro, pero rompe
  el nombre que venimos usando en el catálogo/RPE).

### D2 — Modelo de evidencia de las reglas sembradas (el núcleo)
Las BRs que bootstrap siembra **no tienen `file:line`** (no hay código). Rompería el contrato §8 si se
escribieran como BRs normales. Propuesta: se escriben con
- `confidence: CONDICIONAL` (nunca `EXPLICITA` — §4),
- `verification_status: pending` (§21.2, ya existe para esto),
- `evidence: [{source: validated_rule, ref: VSET-…/BR-cand-NNN}]` (la regla validada es la fuente, no `file:line`),
- una marca `origin: bootstrap_intent` para que SENTINEL/EXTRACT sepan que esperan confirmación por código.

Esto es **honestidad §2.6**: el registry sembrado declara "esto es intención, falta confirmarlo contra
código" — deuda visible, no verdad disfrazada.

### D3 — Modo del proyecto en `_state.yaml`
NEXUS necesita saber si está en **bootstrap** (sin código) o **mantenimiento** (con código). Propuesta:
`_state.yaml#project_mode: bootstrap | maintenance`. bootstrap lo setea a `bootstrap`. La **transición a
`maintenance`** la dispara la primera corrida de `inventory` que encuentra código real → ahí arranca la
reconciliación de las reglas-intención contra el código.

### D4 — Qué siembra (el SEED) vs qué reconcilia el pipeline
bootstrap produce un seed **provisional** que el pipeline normal luego refina. NO reemplaza
inventory/discover/map/extract — los **precede** con intención:

| Artefacto sembrado | Estado inicial | Quién lo reconcilia |
|---|---|---|
| `registry/business_rules.yaml` (intent-BRs, IDs canónicos) | `CONDICIONAL` + `pending` + `origin: bootstrap_intent` | EXTRACT/SENTINEL cuando exista código |
| `registry/acceptance_criteria.yaml` | desde los ACs validados | testing cuando exista código |
| `glosario` (términos de dominio) | de refine-hu | estable |
| `ADRs/` (decisiones + su porqué) | del architect | estable |
| `architecture.yaml` (esqueleto propuesto: módulos, fronteras) | **propuesta**, no código | discover/map cuando exista código |
| `flows.yaml` (flujos de dominio de las HU) | intención, no traza de código | extract cuando exista código |
| `_state.yaml` (mode: bootstrap) | inicializado | sentinel/inventory en la transición |

### D5 — `nexus-bootstrap` y `nexus-design`
design planea *una función nueva* contra un sistema ya modelado; bootstrap **siembra el sistema
entero** desde reglas, sin sistema previo. design es incremental sobre `.nexus/` existente; bootstrap
**crea** `.nexus/`. No se pisan.

## 4. Contrato (Capa K · §7.1)

```yaml
nexus_core_version: 1.21.0
skill_name: nexus-bootstrap
layer: K
runtime_mode: interactive
role: executor
requires: []                          # Capa K no orquestada; gate = precondición de abajo
produces:
  - .nexus_preview/bootstrap/seed/     # SEED (registry/, project.yaml, architecture.yaml, glossary, ADRs, flows.yaml, _state seed)
inputs:
  validated_set_ref: {required: true}  # VSET-… aprobado (rule-validator + architect)
  intended_stack:    {required: false} # stack que el architect planea usar (project.yaml provisional)
preconditions:
  - validated_rule_set_approved        # sin set aprobado → halt no_validated_rules
  - no_existing_nexus_canonical        # si ya hay .nexus/ con conocimiento → halt (usar el pipeline normal, no re-sembrar)
scope_limits:
  no_code_modification: true           # siembra CONOCIMIENTO, no código (la arquitectura es propuesta, no scaffolding de archivos)
  no_canonical_write: true             # escribe SOLO a .nexus_preview/; la promoción a .nexus/ es de PREPARE (§9)
  no_architect_verified: true
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

Capa K §7.1: sin `objective_check`/`exit_gates`. Integridad = precondiciones + gate del architect + Tarjeta §22.

## 5. Procedimiento (fases)

- **P.0** header §13-HE · **P.1** CORE check · **P.2** verificar `validated_rule_set_approved` +
  `no_existing_nexus_canonical` (si ya hay `.nexus/` → halt: este es genesis, no re-siembra).
- **F1 — Registry seed:** convertir cada regla `pass` del VSET en intent-BR (ID canónico `BR-NNN`,
  `CONDICIONAL`, `pending`, `origin: bootstrap_intent`, evidencia = la regla validada). Las
  `needs_architect` se resuelven con el architect antes de sembrar; las `reject` no entran.
- **F2 — Glosario + ADRs:** materializar términos de dominio (de refine-hu) y las decisiones de
  arquitectura con su porqué (input del architect).
- **F3 — Arquitectura propuesta:** `architecture.yaml` con módulos/fronteras propuestos (PROPUESTA,
  no código) + `project.yaml` provisional (`intended_stack`).
- **F4 — Flujos de dominio:** `flows.yaml` con los flujos de las HU como intención (no traza de código).
- **F5 — Estado:** `_state.yaml` seed con `project_mode: bootstrap`.
- **F6 — Escritura a `.nexus_preview/bootstrap/seed/` (Shadow) + Tarjeta §22.** Recomienda al architect
  correr `/nexus-prepare` para promover el seed y, cuando haya código, reconciliar.

## 6. Reconciliación con NEXUS existente (§2 R2)

| `nexus-bootstrap` | vs | Distinción |
|---|---|---|
| `nexus-inventory` ("absorbe el bootstrap") | inventory crea el **dir** `.nexus/` al escanear **código existente**; bootstrap es genesis **semántico greenfield sin código** (D1) |
| `nexus-registry` | registry congela BRs **derivadas de código** (EXTRACT, `EXPLICITA`); bootstrap siembra **intent-BRs** (`CONDICIONAL`, `pending`) — el pipeline las promueve a `EXPLICITA` al reconciliar |
| `nexus-design` | design = función nueva sobre sistema modelado; bootstrap = sistema entero desde reglas (D5) |
| `nexus-prepare` | bootstrap ensambla el seed; **PREPARE promueve** (§9) y orquesta la reconciliación posterior |
| `nexus-sentinel` | SENTINEL reconcilia las intent-BRs contra el código cuando aparece (§10) — cierra el círculo de la inversión |

## 7. Riesgos + honestidad (§2.6)

1. **El registry sembrado NO es verdad — es intención.** `CONDICIONAL` + `pending` + `origin:
   bootstrap_intent`. Presentarlo como conocimiento confirmado sería falsa garantía. SENTINEL/EXTRACT
   lo confirman contra código.
2. **Riesgo: el seed se "fosiliza"** y nadie reconcilia cuando llega el código → registry permanentemente
   `pending`. Mitigación: `project_mode: bootstrap` visible en ENTRYPOINT como deuda; la transición a
   `maintenance` la fuerza inventory al hallar código.
3. **bootstrap escribe a preview, no a `.nexus/`** (§7 interactive) — la promoción es de PREPARE bajo
   gate. No hay auto-genesis silenciosa de conocimiento canónico.
4. **`no_existing_nexus_canonical`**: si ya hay `.nexus/`, bootstrap halt — no re-siembra encima de
   conocimiento real (eso es trabajo del pipeline, no genesis).

## 8. Preguntas abiertas (antes de build)

1. **D1 naming:** ¿mantener `nexus-bootstrap` + desambiguar §16.1 (mi propuesta A), o renombrar a
   `nexus-genesis`/`nexus-scaffold` (B)?
2. **D2 evidencia:** ¿`origin: bootstrap_intent` como marca nueva (mínima) en el schema de BR, o
   reusar solo `verification_status: pending` + `confidence: CONDICIONAL`? (propongo la marca explícita
   para que SENTINEL la distinga de un `pending` por flag/audit).
3. **D3 modo:** ¿`_state.yaml#project_mode` es el nombre correcto del campo? ¿Lo audita HEALTH/ENTRYPOINT?
4. **Promoción:** ¿PREPARE necesita un sub-modo "promover seed de bootstrap", o su `promote` actual (§9)
   sirve tal cual? (probablemente necesite saber que el seed va a `.nexus/` raíz, no a un shadow de una skill).

---

## Cierre del eje B — plan de build de los 3 nodos

Con `refine-hu` y `rule-validator` ya construidos, `nexus-bootstrap` es el tercero. Su build (cuando se
apruebe este diseño) es el de mayor blast radius porque toca:
- el contrato del registry (D2: intent-BRs) — posible toque a CORE §8/§4/§21.2,
- el modo de proyecto (D3) — nuevo campo `_state.yaml#project_mode` + CORE §6.4,
- PREPARE (promoción del seed, D4/promoción),
- desambiguación de §16.1 (D1),
- + el "impuesto de skill nueva" (CORE §16.2 fila, §5, §24.1 routing, gate, diagrama).

Por eso `bootstrap` es **diseño primero, build con aprobación explícita de las 4 decisiones** — es el que
más cerca está de tocar invariantes (registry/evidencia), no un ensamblaje mecánico como los dos primeros.

*Doc de diseño · sesión 2026-06-15 · pendiente de aprobación del architect (D1-D4).*
