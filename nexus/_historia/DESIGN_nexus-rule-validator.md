# DESIGN — `nexus-rule-validator` (eje B · el gate adversarial del bootstrap)

> **Documento de diseño. NO construido.** Propuesta para aprobar antes de escribir el SKILL.md.
> Par de `DESIGN_nexus-refine-hu.md` — se construyen juntos. Claims sobre el modelo existente =
> hipótesis verificadas contra CORE (HVP §2.3).
>
> Sesión 2026-06-15 · segundo nodo del eje B.

---

## 1. El gap que llena — y por qué AQUÍ revive la Fase C

En mantenimiento, **el código es la verdad** → toda regla se confirma contra evidencia `file:line`
→ el escepticismo se gatea por señales (B2, §2.5). En bootstrap, las reglas candidatas vienen de
**prosa** (la HU) — son `HIPOTESIS` puras, **sin código que las confirme**. No hay verdad externa
contra la cual chequear.

Esto resuelve el "Fase C / six-hats mal archivada" del catálogo, y lo hace **mecánico**: el input
de rule-validator son reglas candidatas de prosa → `confidence: HIPOTESIS` por construcción →
**el aparato adversarial de §2.5 está SIEMPRE activo en bootstrap.** No es juicio difuso de "¿amerita
escepticismo?": en bootstrap, sí, siempre — porque el código-como-verdad no existe y el gate
adversarial es su **sustituto**.

`rule-validator` es **el gate**: una regla no entra a `.nexus/` hasta pasarlo. Es lo que evita que
NEXUS le dé estructura autoritativa a basura ("garbage-in canónico").

## 2. Posición en la cadena bootstrap

```
nexus-refine-hu  →  reglas candidatas (HIPOTESIS, flagged)
                          │
                          ▼
nexus-rule-validator  ← ESTE DISEÑO. JUZGA con six-hats (evaluation_protocol.md) + Phase C §2.5
                          │  verdicto por regla: pass | reject | needs_architect
                          ▼
                    set validado  →  nexus-bootstrap  (architect aprueba → congela, asigna BR-IDs)
```

## 3. Qué chequea (los 5 del catálogo, mapeados al motor existente)

Reusa `evaluation_protocol.md` **verbatim** (no reinventa — §2 R2). Los chequeos son el *contenido*
de los sombreros blanco y negro, en **dos pasadas**:

| Chequeo | Sombrero | Nivel |
|---|---|---|
| **Ambigüedad** ("rápido", "muchos", "razonable") | Blanco (¿es verificable?) | por-regla |
| **No-testeabilidad** (no convertible en assertion) | Blanco | por-regla |
| **Contradicción** entre reglas (dos que se excluyen) | Negro (`incoherencia_funcional`) | **set-level** |
| **Huecos** (casos sin regla) | Negro (`fragilidad`) | set-level |
| **Conflicto con reglas YA canónicas** (proyectos mixtos) | Negro (`drift`) | set-level, opcional |

Amarillo (beneficio) y verde (alternativas) obligatorios — evitan que el gate sea puro rechazo
(regla de rigor 6 del protocolo). Azul sintetiza el verdicto **pero no decide por el architect** (§3).

## 4. Contrato (Capa K · §7.1)

```yaml
nexus_core_version: 1.21.0
skill_name: nexus-rule-validator
layer: K
runtime_mode: interactive
role: reviewer                     # juzga — como validate/audit
requires: []                       # Capa K no se orquesta; su gate es la precondición de abajo
produces:
  - .nexus_preview/bootstrap/validated/<set-id>.yaml   # Shadow — verdictos, NO canónico
inputs:
  candidates_ref: {required: true}        # artefacto refined/<hu-id>.yaml de refine-hu
  registry_ref:   {required: false}       # si existe registry (proyecto mixto) → conflict-check
preconditions:
  - refined_hu_candidates_present          # sin candidatos → halt no_candidates
registry_load_strategy:                    # §15.2 — si hay registry, cargar sparse para conflict-check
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

Sin `objective_check`/`exit_gates` (§7.1). Integridad = precondición + six-hats completo + Tarjeta §22.

## 5. Output — verdicto por regla

```yaml
validation_set:
  id: VSET-<source>-<n>
  source_candidates: refined/<hu-id>.yaml
  rules:
    - candidate_id: BR-cand-001
      six_hats:                         # evaluation_protocol.md, secuencial
        white: ["hechos verificables del enunciado"]
        red:   ["intuición de riesgo — HIPOTESIS"]
        black: ["contradicción con BR-cand-004 (incoherencia_funcional)"]
        yellow:["beneficio si se sostiene"]
        green: ["formulación alternativa testeable"]
        blue:  "síntesis: rechazada por contradicción no resuelta"
      verdict: pass | reject | needs_architect
      unresolved_flags: [contradiction|ambiguity|untestable|gap|canonical_conflict]
  set_findings:
    contradictions: [[BR-cand-001, BR-cand-004]]
    gaps: ["caso X sin regla"]
    canonical_conflicts: []            # vs registry si existe
  summary: {pass: N, reject: N, needs_architect: N}
status: judged                          # NUNCA canónico — el architect aprueba, bootstrap congela
```

## 6. Reconciliación con NEXUS existente (§2 R2)

| `nexus-rule-validator` | vs | Distinción |
|---|---|---|
| `nexus-validate` | validate anota BRs **ya congeladas** ("¿fue decisión consciente?", post-canónico); rule-validator juzga **candidatos pre-congelado** ("¿esto debería ser regla?"). Mismo rol (reviewer), distinta etapa del ciclo de vida |
| `nexus-audit` | audit revisa la **comprensión de un sistema existente** (5 dimensiones, reviewer_pass de shadows); rule-validator revisa **candidatos sin sistema todavía**. Ambos usan six-hats; distinto input |
| `nexus-refine-hu` | refine-hu **extrae y marca** (flags); rule-validator **juzga** (six-hats + verdicto). Extract ≠ judge |
| Phase C / §2.5 | rule-validator **es el hogar concreto** del gate adversarial siempre-activo del bootstrap — operacionaliza el "frame shift adversarial" sobre reglas |

## 7. Decisiones clave y riesgos (§2.6)

1. **Adversarialismo siempre-activo en bootstrap** (no gateado por señales como en mantenimiento):
   el input es `HIPOTESIS` de prosa sin código-verdad → §2.5 aplica completo, por construcción.
2. **El gate NO congela.** rule-validator produce verdictos; el architect aprueba el set y `bootstrap`
   congela + asigna BR-IDs canónicos. El azul integra, no decide (§3). Anti-fabricación §8: nunca
   emite BR-IDs reales.
3. **Las reglas validadas siguen siendo intención, no verdad de código.** En greenfield no hay código
   aún → confianza máx `CONDICIONAL`/`INFERIDA`, nunca `EXPLICITA`. Cuando el código se construya,
   SENTINEL reconcilia la regla contra él. Honestidad §2.6: "validada" = "el architect la aceptó como
   intención de diseño", no "es verdad".
4. **La detección de contradicciones (set-level) es el núcleo cognitivo duro** — comparación pairwise
   de reglas, `HIPOTESIS`. El architect confirma; rule-validator propone.
5. **Riesgo: gate sello-de-goma o sobre-rechazo.** Mitigación: six-hats fuerza negro **y** amarillo
   (riesgo y beneficio), architect-in-the-loop, verdicto `needs_architect` explícito para lo dudoso.
6. **Reusa `evaluation_protocol.md` verbatim** (hoy a 1.19.0 — su re-stamp a 1.21.0 es deuda de
   framework aparte, no de este diseño).

## 8. Preguntas abiertas para el architect (antes de build)

1. **Dos pasadas (por-regla + set-level) en una invocación, o set-level como fase aparte?** Propongo
   una invocación, dos fases internas (las contradicciones necesitan el set completo).
2. **`needs_architect` vs `reject`:** ¿una regla ambigua se rechaza o se devuelve a refine-hu para
   reformular? Propongo: ambigüedad/no-testeabilidad → `needs_architect` (reformulable); contradicción
   no resuelta → `reject` hasta que el architect decida cuál regla gana.
3. **Conflict-check con registry canónico:** ¿obligatorio en proyectos mixtos o siempre opcional?
   Propongo opcional (`registry_ref`), sparse-load §15.2 si se provee.
4. **¿Reusar evaluation_protocol.md tal cual, o agregarle sombreros bootstrap-específicos?** Propongo
   reusarlo verbatim — los 5 chequeos son contenido de blanco/negro, no sombreros nuevos.

---

## Plan de build conjunto (refine-hu + rule-validator)

Al aprobar ambos diseños, el build implica (las dos skills juntas, una sola pasada de sincronización):

1. `skills/nexus-refine-hu/SKILL.md` + `skills/nexus-rule-validator/SKILL.md` (contrato §7.1, header §13-HE, Tarjeta §22).
2. CORE §16.2 — dos filas nuevas en la tabla Capa K · §5 — entradas `bootstrap/refined/` + `bootstrap/validated/` · conteo §16/§5.
3. CORE §24.1 — routing: "función nueva greenfield / HU → /nexus-refine-hu" (+ sync con el template de nexus-prepare §4.1, que el gate C3 verifica).
4. Pasar `check-consistency.py` (C1 versión, C2 catálogo, C3 routing, C4 ASCII, C6 diagrama) + el diagrama se autoregenera con las 2 skills nuevas.
5. (Opcional) HEALTH: reconocer el nuevo sub-flujo bootstrap.

Es el "impuesto de skill nueva" ×2, en una sola pasada coherente. `nexus-bootstrap` (el tercero del eje B)
quedaría como diseño siguiente, ya con la cadena refine→validate lista.

*Doc de diseño · sesión 2026-06-15 · pendiente de aprobación del architect.*
