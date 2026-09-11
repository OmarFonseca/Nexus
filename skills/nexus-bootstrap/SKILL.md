---
name: nexus-bootstrap
description: NEXUS Capa K (eje bootstrap) — genesis del .nexus/ greenfield. Toma un set de reglas validadas (de nexus-rule-validator, aprobadas por el architect) y siembra el conocimiento inicial del proyecto SIN código: registry de intent-BRs (CONDICIONAL, pending, origin bootstrap_intent), glosario, ADRs, arquitectura propuesta y flujos de dominio. INVIERTE la dirección de NEXUS (reglas→arquitectura→código). Escribe a .nexus_preview/ (Shadow); PREPARE promueve a .nexus/. Trigger con "/nexus-bootstrap", "arma el .nexus/ del proyecto nuevo", "siembra el conocimiento inicial", tras aprobar el set de nexus-rule-validator. Requiere set validado. NO escribe código ni .nexus/ directo. Shadow Mode.
---

# NEXUS-BOOTSTRAP v1.29.0 · Capa K — Genesis del `.nexus/` Greenfield

> **Comply with NEXUS-CORE v1.29.0** en `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

BOOTSTRAP responde: *"¿cómo siembro el `.nexus/` inicial de un proyecto que todavía no tiene código?"*

Cierra la cadena bootstrap (refine-hu → rule-validator → **bootstrap**). **Invierte la dirección de
NEXUS** (§2.6): en mantenimiento el conocimiento se deriva del código (`EXPLICITA`); en greenfield no
hay código, así que las reglas sembradas son **intención de diseño** — `CONDICIONAL` + `pending` +
`origin: bootstrap_intent`. Cuando el código se construya, el loop de mantenimiento
(inventory transiciona a `maintenance` y agenda → **REGISTRY** ejecuta la Intent Reconciliation Pass,
CORE §10.9, alimentada por EXTRACT) **reconcilia la intención contra la realidad** (→ `EXPLICITA`
conservando el `BR-NNN`, o → drift). El HVP cierra el círculo: intención = hipótesis hasta que el
código la confirme.

**No escribe `.nexus/` directo** (Capa K interactiva, §7): ensambla el SEED en `.nexus_preview/`; la
promoción a `.nexus/` es de **PREPARE** (§9, modo `promote`) bajo gate del architect.

## nexus_contract (Capa K — CORE §7.1)

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-bootstrap
layer: K
runtime_mode: interactive
requires: [nexus-rule-validator]      # consume el set validado (patrón Capa K build←design)
produces:
  - .nexus_preview/bootstrap/seed/     # SEED — registry/, project.yaml, architecture.yaml, glossary, ADRs, flows.yaml, _state seed
inputs:
  validated_set_ref: {required: true}  # VSET-... aprobado (rule-validator + architect)
  intended_stack:    {required: false} # stack que el architect planea (project.yaml provisional)
preconditions:
  - validated_rule_set_approved        # sin set aprobado → halt no_validated_rules
  - no_existing_nexus_canonical        # si ya hay .nexus/ con conocimiento → halt (usar el pipeline, no re-sembrar)
scope_limits:
  no_code_modification: true           # siembra CONOCIMIENTO, no código (la arquitectura es propuesta, no scaffolding)
  no_canonical_write: true             # escribe SOLO a .nexus_preview/; la promoción a .nexus/ es de PREPARE (§9)
  no_architect_verified: true          # solo VALIDATE asigna architect_verified (§4.2)
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

Capa K §7.1: sin `objective_check`/`exit_gates`. Integridad = precondiciones + gate del architect + Tarjeta §22.

## Procedimiento

### P.0 — Header de ejecución (CORE §13-HE). Primera instrucción, antes de cualquier tool call.

```
====================================================
  NEXUS-BOOTSTRAP  v1.29.0  |  Capa K - genesis greenfield
  proyecto : <basename(repo_root)>  |  run: iniciando
====================================================
```

### Pre-fase
**P.1** CORE check (session-cache §13 P.1). **P.2** — `validated_rule_set_approved` (sin set → halt
`no_validated_rules`) + `no_existing_nexus_canonical` (si ya hay `.nexus/` con conocimiento → halt: esto
es genesis, no re-siembra; usar el pipeline normal).

### Fase 1 — Registry seed (intent-BRs)
Convertir cada regla `pass` del VSET en un **intent-BR**: ID canónico `BR-NNN`, `confidence:
CONDICIONAL`, `verification_status: pending`, `origin: bootstrap_intent`, `evidence: [{source:
validated_rule, ref: <VSET-id>/BR-cand-NNN}]` (la regla validada es la fuente — NO hay `file:line`,
excepción §8). Las `needs_architect` se resuelven con el architect antes de sembrar; las `reject` no entran.

### Fase 2 — Glosario + ADRs
Materializar términos de dominio (de refine-hu) y las decisiones de arquitectura con su porqué (input del architect).

### Fase 3 — Arquitectura propuesta + identidad
`architecture.yaml` con módulos/fronteras **propuestos** (propuesta, no código) + `project.yaml`
provisional (`intended_stack` si se proveyó).

### Fase 4 — Flujos de dominio
`flows.yaml` con los flujos de las HU como **intención** (no traza de código).

### Fase 5 — Estado
`_state.yaml` seed con `project_mode: bootstrap` (CORE §6.4). La transición a `maintenance` la dispara
la primera corrida de `inventory` que halle código real.

### Fase 6 — Escritura (Shadow) + Tarjeta
Atomic write del seed a `.nexus_preview/bootstrap/seed/`. **NO escribe `.nexus/`.** Recomendar al
architect correr `/nexus-prepare` para **promover el seed** a `.nexus/` y, cuando haya código, reconciliar.

**6.b — Proteger el seed de `git clean` (obligatorio antes de la Tarjeta).** El seed es
conocimiento SIN código del que re-derivarse: perderlo es perder el proyecto. `git clean -fd`
borra todo lo NO trackeado (ignorado o no — la negación en `.gitignore` sola no protege nada;
solo lo commiteado sobrevive). Por eso:
1. Verificar que ningún patrón de `.gitignore` capture `.nexus_preview/` (si un patrón ancho lo
   captura, agregar `!.nexus_preview/`).
2. **Proponer al architect el commit** de `.nexus_preview/bootstrap/` (gated — INV-007: BOOTSTRAP
   no commitea solo). El preview versionado queda como copia durable: si `clean` arrasa el
   `.nexus/` promovido, se re-promueve desde ahí.
3. Verificación: `git clean -xfdn` ya NO lista `.nexus_preview/` tras el commit.

Rendir la Tarjeta §22.

## Honestidad (CORE §2.6)
El registry sembrado **NO es verdad — es intención.** Todo intent-BR es `CONDICIONAL` + `pending` +
`origin: bootstrap_intent`: deuda visible que SENTINEL/EXTRACT confirman contra código cuando exista.
Presentarlo como conocimiento confirmado sería falsa garantía.

## Lo que BOOTSTRAP NO hace
- NO escribe `.nexus/` directo (eso lo promueve PREPARE, §9). NO escribe código. NO asigna `architect_verified`.
- NO juzga reglas (eso es `nexus-rule-validator`). NO re-siembra sobre un `.nexus/` existente (halt).
- NO confirma las reglas — eso lo hace REGISTRY (Intent Reconciliation Pass §10.9) al reconciliar
  los intent-BRs contra el código en el loop de mantenimiento, conservando el `BR-NNN`.

## Tarjeta de Skill (CORE §22)

```
┌─ NEXUS-BOOTSTRAP  ·  outcome: <status>  ·  <run_id> ──────────┐
│ 1. ¿QUÉ HICE?   Sembré el SEED de .nexus/ desde <N> reglas.    │
│ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?                                     │
│    intent-BRs <N> (CONDICIONAL+pending) · ADRs <N> · flujos <N>│
│ 3. ¿QUÉ NO SÉ?   TODO es intención, no verdad — pending hasta  │
│    que el código exista y REGISTRY reconcilie (§10.9)          │
│ 4. EVIDENCIA   .nexus_preview/bootstrap/seed/                  │
│ 5. ¿QUÉ SIGUE?   /nexus-prepare promueve el seed → .nexus/     │
└─────────────────────────────────────────────────────────────────┘
```

**Y la anexa** (CORE §22.2 regla 5): rendirla en la terminal no basta — lo que la skill
observó se pierde con el scroll. Al cerrar, en cualquier outcome:

```
python nexus/tools/bitacora.py append --skill nexus-bootstrap --outcome <outcome> --run-id <run_id> --archivo -
```

## Compliance (CORE §18)
- [x] Anexa esa Tarjeta a `.nexus/bitacora.md` (CORE §22.2 regla 5).
- [x] Rinde la Tarjeta de Skill en todo outcome (§22).
- [x] `nexus_core_version: 1.29.0` · `layer: K` · `runtime_mode: interactive` (§7.1).
- [x] Escribe SOLO a `.nexus_preview/` (Shadow §2 R8); la promoción es de PREPARE (§9) bajo gate.
- [x] Intent-BRs: `CONDICIONAL` + `pending` + `origin: bootstrap_intent`, evidencia `source: validated_rule` (excepción §8).
- [x] Garantía honesta (§2.6): intención, no verdad · `project_mode: bootstrap` deuda visible.
- [x] `deletion: propose_only` · `git_actions: {commit: gated, push: forbidden}` (§18.1) · NO escribe código.
