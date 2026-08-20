# DESIGN — `nexus-refine-hu` (eje B · raíz del bootstrap)

> **Documento de diseño. NO construido.** Propuesta para aprobar antes de escribir el SKILL.md
> (crear una skill es expansión del framework → decisión del architect, §2 R6 / flujo ADR-014
> design→aprobar→build). Las claims sobre el modelo NEXUS existente son **hipótesis verificadas
> contra CORE** (HVP §2.3), no afirmaciones cerradas.
>
> Sesión 2026-06-15 · primer nodo del eje B tras descartar el eje A (token) con evidencia.

---

## 1. El gap que llena

NEXUS deriva conocimiento **del código**. En greenfield no hay código del cual derivar — y
hoy **no existe una puerta de entrada** que tome un requerimiento de negocio (HU / historia de
usuario) y lo convierta en conocimiento NEXUS estructurado.

`nexus-design` *parece* candidato pero **no lo es**: design integra una función nueva en un
sistema **ya modelado** (requiere `registry` + `operational_map`). `refine-hu` es **upstream de
design**: produce las reglas crudas *antes* de que exista cualquier modelo. Es la raíz libre del
eje B (sin dependencia de pipeline → arrancable en L0).

## 2. Posición en la cadena bootstrap

```
HU (Jira / texto)
     │
     ▼
nexus-refine-hu        ← ESTE DISEÑO. Extrae: HU refinada + ACs + reglas candidatas + gaps
     │  (candidatos = HIPOTESIS, nunca canónico)
     ▼
nexus-rule-validator   ← JUZGA los candidatos (six-hats / abogado-del-diablo). Gate adversarial.
     │  (reglas validadas)
     ▼
nexus-bootstrap        ← congela en .nexus/ + esqueleto de arquitectura (asigna BR-IDs canónicos)
```

**Separación extract/judge** — espejo de MAP(enumera)/EXTRACT(profundiza): refine-hu **extrae y
marca**, rule-validator **juzga**. refine-hu nunca decide si una regla es buena; solo la estructura
y señala lo dudoso.

## 3. Contrato (Capa K · §7.1)

```yaml
nexus_core_version: 1.21.0
skill_name: nexus-refine-hu
layer: K
runtime_mode: interactive
role: planner                      # estructura el intake; front del pipeline bootstrap
requires: []                       # RAÍZ — greenfield: no depende de inventory/registry/map
produces:
  - .nexus_preview/bootstrap/refined/<hu-id>.yaml    # Shadow Mode (§2 R8) — candidato, no canónico
inputs:
  hu_source:   {required: true}    # texto pegado | jira:<KEY> (vía MCP, opcional)
  glossary_ref:{required: false}   # glosario existente (proyectos mixtos) para detectar conflictos
preconditions:
  - at_least_one_hu_provided        # sin HU → halt no_input
  # NO requiere codebase — ese es el punto del modo bootstrap
scope_limits:
  no_code_modification: true
  no_canonical_br_assignment: true  # NUNCA escribe BR-IDs canónicos ni toca registry/ (eso es bootstrap)
  no_architect_verified: true
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

No declara `objective_check`/`exit_gates` (Capa K §7.1). Integridad = preconditions auto-enforced
+ verificación del architect en vivo + Tarjeta §22.

## 4. Output — el artefacto candidato

```yaml
refined_hu:
  id: HU-<source>-<n>
  source: jira:PROJ-123 | pasted_text
  original: "<texto original, scrubbed §14>"
  refined:  "<HU reescrita sin ambigüedad>"
  acceptance_criteria:
    - id: AC-cand-001
      text: "..."
      testable: true|false             # false → flag (no-testeabilidad)
  candidate_rules:
    - id: BR-cand-001                   # CANDIDATO (§8 anti-fabricación: NO un BR-ID real)
      statement: "..."
      confidence: HIPOTESIS             # SIEMPRE — viene de prosa, no de código (§4)
      evidence: {source: hu_text, excerpt: "<fragmento de la HU>"}   # la HU es la fuente; no hay file:line
      flags: []                         # ambiguity | gap | untestable | conflict_with_existing
  glossary_terms: [{term, definition}]  # anti-ambigüedad del dominio
  open_assumptions: ["supuestos implícitos detectados"]
  gaps: ["casos sin regla detectados"]
status: candidate                       # NUNCA canónico — lo decide rule-validator + architect
```

## 5. Procedimiento (fases)

- **P.0** header de ejecución (§13-HE) · **P.1** CORE check (Capa K).
- **F1 Intake** — leer la HU (texto pegado, o Jira vía MCP con atribución). Scrub de secrets (§14).
- **F2 De-ambiguación** — reescribir la HU eliminando vaguedad ("rápido", "muchos", "razonable");
  marcar términos sin definir → glosario.
- **F3 Extracción de candidatos** — pull de reglas de negocio del texto. **Cada una `HIPOTESIS`**,
  con su `evidence.source: hu_text`. Sin inventar IDs canónicos.
- **F4 Gaps & supuestos** — casos sin regla, supuestos implícitos, ACs no-testeables.
- **F5 Conflictos** (si `glossary_ref`/registry existente) — flag `conflict_with_existing`.
- **F6 Escritura a `.nexus_preview/bootstrap/` (Shadow)** + Tarjeta de Skill §22.
- **NO valida** (rule-validator) · **NO congela** (bootstrap + architect).

## 6. Reconciliación con NEXUS existente (§2 R2 — una sola fuente de verdad)

| `nexus-refine-hu` | vs | Distinción |
|---|---|---|
| `nexus-design` | design integra en sistema **ya modelado** (requiere registry+map); refine-hu es intake **greenfield**, upstream, produce reglas crudas |
| `nexus-validate` | validate anota BRs **ya congeladas** ("¿decisión consciente?"); refine-hu produce **candidatos pre-congelado** |
| `nexus-rule-validator` | refine-hu **extrae y marca**; rule-validator **juzga** (six-hats). Extract ≠ judge |
| `nexus-capture` | capture persiste conocimiento tácito **tal cual**; refine-hu **transforma** una HU en estructura + detecta huecos |
| `nexus-extract` | extract saca comportamiento **del código** (evidencia file:line); refine-hu saca reglas **del texto** (evidencia = la HU, confianza HIPOTESIS) |

## 7. Decisiones clave y riesgos (honestidad §2.6)

1. **Todo candidato es `HIPOTESIS`** (§4). En greenfield no hay código-evidencia; la prosa es el
   nivel más débil. Nada sale de refine-hu como verdad — el gate real es rule-validator + architect.
2. **Anti-fabricación de IDs (§8):** `BR-cand-NNN`, nunca `BR-NNN` canónico. Solo `bootstrap`
   (post-validación) asigna IDs canónicos. Esto evita el defecto que CORE §8 ya documenta.
3. **El valor único es detección de ambigüedad/gaps, NO la extracción.** Extraer reglas de un texto
   es fácil; lo difícil —y lo que ninguna otra skill hace— es **señalar qué está vago o falta**.
4. **Riesgo: sobre-extracción / alucinación de reglas** desde texto escaso. Mitigación: cada candidato
   flagged + Shadow Mode + architect-in-the-loop + gate rule-validator. refine-hu **nunca** produce
   conocimiento canónico.
5. **Jira MCP es opcional** — corre sobre texto pegado (sin dependencia externa dura). Eso preserva
   su condición de raíz L0.

## 8. Preguntas abiertas para el architect (antes de build)

1. **Staging en greenfield:** ¿`.nexus_preview/bootstrap/` (reusa Shadow), o un `.nexus_bootstrap/`
   nuevo? (En greenfield aún no existe `.nexus/`.) — propongo reusar `.nexus_preview/`.
2. **¿Quién crea el esqueleto `.nexus/`?** Propongo: refine-hu solo escribe su artefacto en staging;
   `nexus-bootstrap` construye `.nexus/`. refine-hu no toca `.nexus/`.
3. **Frontera con rule-validator:** ¿refine-hu marca flags pero NO juzga (mi propuesta), o hace
   auto-juicio ligero? Mantener extract puro evita duplicar el gate.
4. **¿`role: planner` o `executor`?** Produce un artefacto estructurado → me inclino por planner.

---

**Si lo aprobás**, el build implica: SKILL.md nuevo + fila en CORE §16.2 + entrada §5 + pasar el gate
de consistencia + entrar al diagrama autogenerado (todo el "impuesto" de skill nueva). El siguiente
nodo natural del eje B sería `nexus-rule-validator` (el gate que reusa el motor six-hats existente).

*Doc de diseño · sesión 2026-06-15 · pendiente de aprobación del architect.*
