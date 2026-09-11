---
name: nexus-rule-validator
description: NEXUS Capa K (eje bootstrap) — el gate adversarial. Recibe reglas candidatas de nexus-refine-hu (HIPOTESIS de prosa, sin código-verdad) y las JUZGA con el método de los seis sombreros (evaluation_protocol.md): ambigüedad, no-testeabilidad, contradicción entre reglas, huecos, y conflicto con reglas ya canónicas. Produce un verdicto por regla (pass | reject | needs_architect). NO congela ni asigna BR-IDs (eso es nexus-bootstrap + architect). Es el hogar concreto del aparato adversarial siempre-activo del bootstrap (CORE §2.5). Trigger con "/nexus-rule-validator", "valida estas reglas", "¿estas reglas se contradicen?", o tras nexus-refine-hu. Requiere reglas candidatas. Shadow Mode.
---

# NEXUS-RULE-VALIDATOR v1.27.0 · Capa K — Gate Adversarial del Bootstrap

> **Comply with NEXUS-CORE v1.29.0** en `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

RULE-VALIDATOR responde: *"¿estas reglas candidatas merecen volverse contrato — o son ambiguas,
contradictorias o incompletas?"*

Es **el gate**: una regla no entra a `.nexus/` hasta pasarlo. En mantenimiento el código es la verdad
y el escepticismo se gatea por señales (§2.5); en bootstrap las reglas son `HIPOTESIS` de prosa **sin
código-verdad**, así que el aparato adversarial está **siempre activo por construcción** — RULE-VALIDATOR
es su hogar concreto. Evita que NEXUS le dé estructura autoritativa a basura ("garbage-in canónico").

## nexus_contract (Capa K — CORE §7.1)

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-rule-validator
layer: K
runtime_mode: interactive
requires: [nexus-refine-hu]          # consume el artefacto refined/ (patrón Capa K build←design)
produces:
  - .nexus_preview/bootstrap/validated/<set-id>.yaml   # Shadow Mode — verdictos, NO canónico
inputs:
  candidates_ref: {required: true}   # artefacto refined/<hu-id>.yaml de nexus-refine-hu
  registry_ref:   {required: false}  # registry existente (proyecto mixto) -> conflict-check
preconditions:
  - refined_hu_candidates_present    # sin candidatos → halt no_candidates
registry_load_strategy:              # §15.2 — si hay registry, cargar sparse para el conflict-check
  always: [blast_radius:system_wide, invariants]
  scoped_by_flow: false
  full_load_threshold: 100
scope_limits:
  no_code_modification: true
  no_canonical_br_assignment: true   # NO congela ni asigna BR-IDs (eso es bootstrap + architect)
  no_architect_verified: true        # solo VALIDATE asigna architect_verified (§4.2)
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

Capa K §7.1: NO declara `objective_check`/`exit_gates`. Su mecanismo anti-sesgo es el protocolo de
seis sombreros (`evaluation_protocol.md`), no Phase C — es un reviewer, como AUDIT.

## Procedimiento

### P.0 — Header de ejecución (CORE §13-HE). Primera instrucción, antes de cualquier tool call.

```
====================================================
  NEXUS-RULE-VALIDATOR  v1.28.0  |  Capa K - gate adversarial
  proyecto : <basename(repo_root)>  |  run: iniciando
====================================================
```

### Pre-fase
**P.1 — CORE check** (session-cache §13 P.1). **P.2** — verificar `refined_hu_candidates_present`;
sin candidatos → halt `no_candidates`. Cargar `candidates_ref`; si `registry_ref` → sparse-load §15.2.

### Fase 1 — Juicio por-regla (seis sombreros, evaluation_protocol.md, secuencial)
Por cada `BR-cand-NNN`, aplicar los sombreros sin mezclarlos:
- **Blanco (hechos):** ¿el enunciado es verificable? ¿testeable? → flags `ambiguity` / `untestable`.
  **Partir de los flags que REFINE-HU ya marcó** (`ambiguity`/`untestable`/`conflict_with_existing`
  en el `refined/<hu-id>.yaml`), no re-derivarlos de cero: son la señal de dónde mirar primero.
  Que las dos skills evalúen lo mismo es deliberado —refine-hu detecta ambigüedad *para
  reportarla al architect*, esta juzga si esa ambigüedad descalifica la regla como contrato—
  pero **coincidir no es confirmar**: si acá el veredicto difiere del flag previo, decir por
  qué. Dos pasadas independientes que se contradicen sin explicación son ruido, no rigor.
- **Rojo (intuición):** riesgo percibido, como `HIPOTESIS` (§2.3) — nombrar, no afirmar.
- **Negro (riesgo):** qué puede fallar — respetando la taxonomía `audit_dimension` (§21.2).
- **Amarillo (beneficio):** obligatorio — qué aporta si se sostiene (regla de rigor 6 del protocolo).
- **Verde (alternativas):** reformulación testeable, enfoque distinto.
- **Azul (síntesis):** verdicto razonado — **NO decide por el architect (§3)**.

### Fase 2 — Juicio del set (cross-regla)
Con el set completo: **contradicciones** (pares de reglas que se excluyen → `incoherencia_funcional`),
**huecos** (`fragilidad`), y **conflicto con canónicas** si hay `registry_ref` (`drift`).

### Fase 3 — Verdicto + escritura (Shadow) + Tarjeta
Verdicto por regla: `pass` · `reject` (contradicción no resuelta) · `needs_architect` (ambigüedad /
no-testeabilidad reformulable). Atomic write a `.nexus_preview/bootstrap/validated/<set-id>.yaml`
con `status: judged`. **NO congela** (bootstrap + architect). Rendir la Tarjeta §22.

## Output

```yaml
validation_set:
  id: VSET-<source>-<n>
  source_candidates: refined/<hu-id>.yaml
  rules:
    - candidate_id: BR-cand-001
      six_hats: {white: [...], red: [...], black: [...], yellow: [...], green: [...], blue: "síntesis"}
      verdict: pass | reject | needs_architect
      unresolved_flags: []           # contradiction | ambiguity | untestable | gap | canonical_conflict
  set_findings:
    contradictions: [[BR-cand-001, BR-cand-004]]
    gaps: ["caso X sin regla"]
    canonical_conflicts: []
  summary: {pass: N, reject: N, needs_architect: N}
status: judged                       # NUNCA canónico — el architect aprueba, bootstrap congela
```

## Honestidad (CORE §2.6)
Una regla `pass` sigue siendo **intención de diseño aceptable**, NO verdad: en greenfield no hay
código aún → confianza máx `CONDICIONAL`/`INFERIDA`, nunca `EXPLICITA`. Cuando el código se construya,
SENTINEL reconcilia la regla contra él. "Validada" != "verdadera".

## Lo que RULE-VALIDATOR NO hace
- NO extrae reglas (eso es `nexus-refine-hu`). NO congela ni asigna BR-IDs (eso es `nexus-bootstrap`).
- NO decide por el architect (el azul integra, §3). NO toca código. NO asigna `architect_verified`.

## Tarjeta de Skill (CORE §22)

```
┌─ NEXUS-RULE-VALIDATOR  ·  outcome: <status>  ·  <run_id> ──────┐
│ 1. ¿QUÉ HICE?   Juzgué <N> reglas candidatas con seis sombreros.│
│ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?                                     │
│    pass <N> · reject <N> · needs_architect <N> · seis sombreros │
│    completos (blanco..azul) por regla                          │
│ 3. ¿QUÉ NO SÉ?   contradicciones detectadas <N> · gaps <N> ·   │
│    veredictos son propuesta; el architect decide (§3)           │
│ 4. EVIDENCIA   .nexus_preview/bootstrap/validated/<set-id>.yaml │
│ 5. ¿QUÉ SIGUE?   architect aprueba el set → /nexus-bootstrap    │
└─────────────────────────────────────────────────────────────────┘
```

**Y la anexa** (CORE §22.2 regla 5): rendirla en la terminal no basta — lo que la skill
observó se pierde con el scroll. Al cerrar, en cualquier outcome:

```
python nexus/tools/bitacora.py append --skill nexus-rule-validator --outcome <outcome> --run-id <run_id> --archivo -
```

## Compliance (CORE §18)
- [x] Anexa esa Tarjeta a `.nexus/bitacora.md` (CORE §22.2 regla 5).
- [x] Rinde la Tarjeta de Skill en todo outcome (§22).
- [x] `nexus_core_version: 1.29.0` · `layer: K` · `runtime_mode: interactive` (§7.1).
- [x] Reusa `evaluation_protocol.md` (seis sombreros) — anti-sesgo estructurado, no Phase C.
- [x] El azul integra, NO decide (§3) · veredictos NUNCA canónicos · anti-fabricación de IDs (§8).
- [x] Garantía honesta (§2.6): regla validada = intención, no verdad · Shadow Mode (§2 R8).
- [x] `deletion: propose_only` · `git_actions: {commit: gated, push: forbidden}` (§18.1).
