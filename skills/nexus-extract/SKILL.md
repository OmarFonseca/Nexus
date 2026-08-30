---
name: nexus-extract
description: NEXUS Capa 2 — extrae el COMPORTAMIENTO end-to-end de un flujo (input→validación→branches→business logic→side effects→outcome) y lo escribe a flows.yaml. Cada regla cita evidencia file:line. Requiere que MAP haya completado el esqueleto operacional (skeleton >= 0.85). Toma el path del operational_map como skeleton y profundiza. Trigger con "/nexus-extract <flujo>", "extrae el flujo de X", "nexus-extract --next". NO enumera comandos (MAP), NO congela reglas formales (REGISTRY). Shadow Mode. Un flujo por invocación.
---

# NEXUS-EXTRACT v1.29.0 (Capa 2 — cognitiva)

> **Comply with NEXUS-CORE v1.29.0** en `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

EXTRACT responde **una sola pregunta**: *"¿cómo funciona este flujo end-to-end?"*

Es depth-first: cubre UN flujo desde input hasta side effects/outcome. Está
**estructuralmente bloqueada** hasta que MAP complete el esqueleto operacional
(NEXUS-INV-002). Toma el path del `operational_map` como skeleton — no re-enumera nodes,
profundiza en el comportamiento de cada uno. Es el productor primario de evidencia
trazable que REGISTRY congelará.

## nexus_contract

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-extract
layer: 2
runtime_mode: cognitive
role: executor
requires: [nexus-map]
preconditions:
  - operational_skeleton_coverage: ">= 0.85"   # NEXUS-INV-002
produces:
  - .nexus_preview/flows.yaml                  # entry agregada/actualizada
  - coverage_ledger (UPDATE)
inputs:
  flow_name: {required: false}                 # opcional si --next
  next: {required: false, default: false}      # M1 — selecciona próximo flow por criticality
  flow_kind: {required: false, default: inferred}
  inherits_from: {required: false}
  anchor: {required: false}                    # path_id del map si flow_name ambiguo
  pydantic_introspection: {required: false, default: false}   # M3
exit_gates:
  - map_consumed: true
  - flow_resolved_to_map_path: true
  - flow_kind_determined: true
  - behavioral_trace_complete: true
  - rules_extracted: true
  - side_effects_categorized: true
  - evidence_traceability_validated: true      # file+line_start+line_end por regla
  - rule_ownership_validated: true             # ninguna regla unrelated
  - cross_flow_rule_dedup_attempted: true
  - branch_coverage_explicit: true
  - secrets_scrubbed: true                     # NEXUS-INV-005
  - extraction_classification: complete        # NEXUS-PRINCIPLE-001 — partial NO es done
  - atomic_write_succeeded: true
objective_check:
  - rule: flows_yaml_parses_clean
    check: "flows.yaml carga con un loader YAML estándar (yaml.safe_load) sin error — excerpts/notes con código deben ir como block-scalar `|` (§7.3b). Si no parsea, la extracción NO está done"
    severity_if_fail: critical
  - rule: evidence_file_line_resolvable
    check: "every business_logic[].evidence file exists, line_start <= line_end <= file_lines"
    severity_if_fail: critical
  - rule: evidence_excerpt_matches
    check: "if excerpt provided -> file content at line range matches (post-scrubbing)"
    severity_if_fail: critical
  - rule: branch_coverage_reproducible
    check: "branch_coverage.covered == count of branches documented in flow"
    severity_if_fail: critical
  - rule: extraction_classification_consistency
    check: "_extraction_classification derivable from sources_coverage + rules_ratio + branch_coverage"
    severity_if_fail: critical
  - rule: map_linkage_valid
    check: "every flow.map_linkage.path_ids exists in operational_map.paths[] AND map_linkage.dispatch_confidence == mínimo de las confidence de los path_ids en operational_map.yaml AND dynamic_nodes_in_path == count(sequence con dispatch:dynamic) de los paths"
    severity_if_fail: critical
  - rule: rule_origin_not_unrelated
    check: "no business_logic[] has rule_origin: unrelated"
    severity_if_fail: critical
failure_gates:
  - core_unreadable
  - map_not_done
  - prerequisites_stale
  - concurrent_invocation_detected
  - operational_skeleton_below_threshold       # NEXUS-INV-002 — bloqueo duro
  - flow_not_in_map
  - flow_ambiguous
  - flow_too_complex                           # call graph > 30 archivos
  - flow_more_complex_than_map_indicates       # MAP perdió nodes -> re-MAP
  - chassis_referenced_not_exists
  - no_rules_extractable
  - evidence_traceability_violation
  - unrelated_rule_detected
  - circular_flow_unsafe
  - branch_coverage_incomplete
  - extraction_below_completeness_threshold    # partial/incomplete -> halt + escalate
  - pydantic_introspection_failed
  - atomic_write_failed
exhaustiveness_threshold: complete             # _extraction_classification debe ser 'complete'
retry_policy:
  enabled: true
  max_retries: 1
  retry_eligible: [atomic_write_failed, pydantic_introspection_failed]
  retry_blocked: [unrelated_rule_detected, operational_skeleton_below_threshold, circular_flow_unsafe]
scope_limits:
  max_call_depth: 8          # cap de seguridad anti-explosión (no precisión); override en extract_config; >cap → truncated_at_depth ruidoso
  max_files_per_flow: 30     # cap de seguridad por flujo; override en extract_config; superarlo escala, no rompe en silencio
                             # CONSECUENCIA DECLARADA (§2.6): el cap muerde justo en los flujos
                             # MAS complejos, que son los que mas valdria modelar. Si se deja sin
                             # override, el conocimiento del proyecto queda sesgado hacia lo simple
                             # y esa ausencia no se ve en las metricas de cobertura (un flujo no
                             # modelado no baja el % de los que si lo estan). Al halt: decir que
                             # flujo quedo afuera, no solo que se corto.
  no_code_modification: true
  no_topology_construction: true               # el grafo lo construye MAP
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

## Procedimiento

### Pre-fase — Sanity + Lock + Handoff + Precondition gate

**P.0 — Header de ejecucion (CORE §13-HE). Primera instruccion — antes de cualquier
tool call.** Obtener `repo_root` con `git rev-parse --show-toplevel` (si falla:
`[no-git-repo]`). Renderizar inmediatamente:

```
====================================================
  NEXUS-EXTRACT  v1.29.0  |  Capa 2 - cognitiva
  proyecto : <basename(repo_root)>  |  run: iniciando
====================================================
```

**P.1 — CORE check. P.2 — Lock (CORE §13).**

**P.3 — Handoff de MAP.** `pipeline.map.status == done`, `repo_hash` match. Cargar
`operational_map.yaml`.

**P.4 — Precondition NEXUS-INV-002.** `operational_skeleton_coverage >= 0.85`. Si < 0.85:
leer `_state.yaml#pipeline.map.override`. **Con `approve_partial_skeleton` registrado por el
architect** (MAP 6.2 se lo ofreció y él lo aceptó): continuar, declarando en la Tarjeta y en cada
flujo producido que el esqueleto era parcial (`skeleton_partial: true` + el valor y el motivo), de
modo que quien lea el flujo sepa sobre qué base se construyó. **Sin override**: halt
`operational_skeleton_below_threshold`.

El invariante sigue siendo duro en lo que importa: nadie sigue sin decisión explícita del architect
y sin que quede escrita. Lo que se corrige es una contradicción real entre dos skills: MAP daba un
permiso que EXTRACT desconocía, y el pipeline moría en el paso 4 de 6 con un mensaje sin salida
(medido el 2026-08-29 sobre un data warehouse con `validators_total: 0`). Un override que la skill
siguiente ignora no es un invariante duro: es una trampa.

**P.5 — Resolver flow target.**
- `inputs.next == true` (M1): cargar `criticality_ranking` del map + `flows.yaml`;
  construir cola de path_ids no cubiertos; ordenar por criticality; tomar el primero.
- `inputs.flow_name`: resolver contra `commands[]`/`paths[]` del map. Ambiguo + sin
  `anchor` -> halt `flow_ambiguous`. Sin match -> halt `flow_not_in_map` (re-correr MAP,
  no extender EXTRACT).

**P.6 — State-aware.** Flow ya `complete` @ HEAD actual -> skip a Report.

**P.7 — Status de inicio (obligatorio — renderizar antes de cualquier trabajo pesado).**

Calcular scope y complejidad desde el path del map (`sequence[]`, `call_depth`,
`source_files[]`) y el flows.yaml (cuántos flows pendientes en total).

Complejidad:
- `LOW`    : <= 2 archivos fuente · <= 4 nodos MAP · <= 3 branches conocidos  -> ~1-3 min
- `MEDIUM` : 3-6 archivos · 5-12 nodos · 4-10 branches                     -> ~3-8 min
- `HIGH`   : 7+ archivos · 13+ nodos · 10+ branches                        -> ~8-20 min
- `UNKNOWN`: datos de MAP insuficientes para estimar (se actualiza al leer fuentes)

Nota al estimado: el tiempo depende de la complejidad real del código, no solo del
grafo. Flows con loops, dynamic dispatch, o múltiples branches anidados pueden estar
en el tramo alto del rango. El estimado es orientativo — no es un contrato.

Renderizar obligatoriamente:

```
--- NEXUS-EXTRACT · Iniciando -------------------------------
  Flow       : <slug>  (<CMD-XXX-001>  ·  <método> <path>)
  Por qué    : <si M1: "seleccionado por criticidad · score X · posición N/M pendientes"
               si flow_name: "solicitado explícitamente por el architect">
  Scope      : ~<N> archivos fuente · <K> nodos MAP · <B> branches conocidos
  Complejidad: <LOW|MEDIUM|HIGH|UNKNOWN>  ->  estimado <rango>

  Progreso   : [ ] F1 resolución   [ ] F2 behavioral trace
               [ ] F3 reglas       [ ] F4 states/flags
               [ ] F5 branch cov.  [ ] F6 self-audit   [ ] F7 write
-------------------------------------------------------------
```

Si hay flows pendientes después de este: indicar también cuántos quedan en la cola
(ej. `Cola: 3 flows pendientes después de este · próximo CMD-ANA-002 (critical 0.62)`).

### Fase 1 — Resolución del flujo

> -> **F1/7 — Resolución del flujo** · cargando skeleton del map...

**1.1 — Cargar el path del map** como skeleton (la `sequence[]`). Propagar al
`map_linkage` del flow la `confidence` del/los path(s) del map como `dispatch_confidence`
(el **mínimo**, orden `EXPLICITA > INFERIDA > HIPOTESIS`, si el flow abarca varios paths),
y contar los nodos con `dispatch: dynamic` de la `sequence[]` como `dynamic_nodes_in_path`.
Así REGISTRY ve — sin re-leer el map — si las BRs del flow se apoyan en un dispatcher
resuelto como [E], [I] o [H]. **1.2 — flow_kind:** inferir chassis/variation/independent;
variation -> verificar chassis existe o halt `chassis_referenced_not_exists`.

### Fase 2 — Behavioral trace (input -> output)

> → **F2/7 — Behavioral trace** · leyendo <N> archivos fuente · trazando input→output...
> (actualizar scope si se descubren archivos adicionales al leer el código)

**2.1 — Skeleton del map.** EXTRACT NO re-construye el call graph: toma el path del map.
**2.2 — Profundizar por node.** Por cada step: leer la función completa; identificar
inputs, validations, branches, transformations, business logic, side effects. Si una
rama llama función no enumerada en el map -> halt `flow_more_complex_than_map_indicates`
(MAP perdió algo). **2.3 — Side effects** categorizados con `side_effect_kind` (CORE
§21.2, 10 valores). **2.4 — Schemas (M3):** si `pydantic_introspection` -> proyecto usa
Pydantic -> introspection (`schema_source: pydantic_introspection`); falla -> halt
`pydantic_introspection_failed`.

### Fase 3 — Reglas + confianza + ownership + cross-flow

> -> **F3/7 — Extrayendo reglas de negocio** · consolidando evidencia file+line...

**3.1** — Convertir observaciones en reglas con `confidence` (CORE §4) + evidencia
`file+line_start+line_end`. Sin trazabilidad -> HIPOTESIS u omitir. **3.2 — Rule
Ownership Validation:** clasificar `rule_origin` (CORE §21.2); `unrelated` -> halt
`unrelated_rule_detected`. **3.3 — Cross-flow dedup:** comparar reglas con flows previos;
idénticas -> `cross_flow_presence.shared_status: candidate_for_promotion`.

### Fase 4 — States · flags · configs · schemas · lineage

> -> **F4/7 — States, flags, configs, schemas**...

States (si hay máquina explícita), feature flags (reglas dependientes -> CONDICIONAL),
configs consumidos, schemas input/output, data lineage.

### Fase 5 — Branch coverage explícito

> -> **F5/7 — Branch coverage** · verificando cobertura <branches_extraídos>/<branches_map>...

Comparar branches del path (map) vs branches extraídas **vs branches visibles en el
codigo leido en F2** (D1/G4.3, CORE 2.6): el denominador NO es solo el conteo de MAP --
si F2 revela branches que MAP no enumero, entran al denominador (y se reporta el gap de
MAP). `branch_coverage.percent` honesto = cubiertas / branches reales del codigo.
< 1.00 sin justificación → halt `branch_coverage_incomplete`. El 1.00 contra un conteo de
MAP incompleto es falso `complete` -- garantia cognitiva, no mecanica.

### Fase 6 — Self-audit + Anti-omission + Tests

> -> **F6/7 — Self-audit · test linkage** · casi listo...

**6.1 — Self-audit hostil** por regla. **6.2 — Test linkage real (M5):** por cada test,
verificar que invoca el entry_point del flow (`client.get(<endpoint>)`,
`runner.invoke(<cmd>)`, etc.) -> `validated: true/false`. **6.3 — Anti-omission:**
declarar `coverage`.

### Fase 7 — Classification + Scrubbing + Write + Report

> -> **F7/7 — Clasificando · scrubbing · escribiendo artefacto**...

**7.1 — Clasificar extracción:** `complete` (sources >=0.90, ratio >=0.80, branches 1.00,
>=1 business_logic) · `partial` · `incomplete` · `failure`.

> Umbrales tunables (default; override en `_state.yaml#extract_config`). Fundamento:
> `branches 1.00` es duro a propósito (un branch sin trazar = comportamiento no modelado,
> CORE 2.6); `sources >=0.90` / `ratio >=0.80` toleran ~1 de cada 10/5 referencias periféricas
> sin que el flujo deje de ser "complete". No son medidas mecánicas: son cobertura cognitiva declarada.

**7.2 — Gate NEXUS-PRINCIPLE-001:** si != `complete`:
- `failure` -> halt `extraction_below_completeness_threshold` (no se escribe).
- `partial`/`incomplete` -> halt + escalate. Architect: `accept_partial` (override +
  `_pending_completion`) · `provide_missing_evidence` (re-corre) · `reject_extraction`.

**7.3 — Secret scrubbing (NEXUS-INV-005).** Todo `excerpt` se escanea y redacta antes
del atomic write.

**7.3b — Emisión YAML-segura de `excerpt` (OBLIGATORIO).** Un `excerpt` es código fuente:
contiene `:`, comillas, llaves, `=` y a menudo varias líneas. Emitirlo como string inline o
plano multi-línea **rompe el YAML** (defecto real: flows.yaml no parseable en todos los
proyectos auditados). Regla dura: **todo `excerpt` se escribe como YAML block-scalar literal**
(`excerpt: |`) con el cuerpo indentado bajo la clave — nunca inline ni plano multi-línea. Un
excerpt de una sola línea sin caracteres especiales puede ir inline entre comillas dobles
**solo si** no contiene `"` ni `:`; ante la duda, usar `|`. Igual disciplina para cualquier
campo de texto que pueda contener código (`description`, `note`, `observation`). El artefacto
DEBE parsear con un loader YAML estándar — si no parsea, la extracción no está `done`.

**7.4 — Atomic write** `.nexus_preview/flows.yaml` (UPDATE si el flow ya existía; Flow
Revision System — no sobrescribe, marca `_superseded_by`).

**7.4b — Intent flows del seed (eje B — CORE §10.9).** Si el `flows.yaml` existente trae flujos en
**forma lista** con `origin: bootstrap_intent` (seed greenfield promovido) — schema incompatible con el
mapping keyed-by-slug de EXTRACT — **NO sobrescribir ni descartar** (Regla 7): moverlos verbatim a la
sección top-level `intent_flows:` y enlazar cada flow behavioral nuevo con `reconciles_intent_flow:
<intent-flow-id>` (y el intent-flow con `reconciled_by`). El veredicto fino intención↔código por **regla**
es de REGISTRY (Intent Reconciliation Pass §2.5); EXTRACT solo deja la estructura navegable y puede
anotar `business_logic[].reconciles{br,verdict}` como hint.

**7.5 — UPDATE del ledger.** Crear unit `FLOW:<slug>`. Units estructurales del flow ?
`behavior_modeled: true`, `understanding: modeled_confident`.

**7.6 — Chassis candidacy (M2).** Si el flow comparte entry pipeline con >=2 flows
extraídos -> sugerir promote a chassis.

**7.7 — _state.yaml** -> `pipeline.extract.status = review_pending`; backup antes. Log +
engram. Liberar lock.

**7.8 — STOP.** Architect confirma `flow_kind` (Regla 6) + aprueba para promoción. La pregunta se
hace **en los términos del proyecto, no del framework** (CORE §22.5): el architect casi nunca conoce
el vocabulario `chassis|variation|independent`, pero siempre sabe el dato que lo decide.

```
  Este flujo, ¿es el patrón que otros repiten cambiando un parámetro (región, cliente,
  esquema), es una copia de otro con cambios, o es único?
     el patrón que otros repiten  -> chassis
     una copia con cambios        -> variation
     único                        -> independent

  recomendado : <el inferido en 1.2, con la evidencia que lo sugiere>
  si eliges otra : cambia qué flujos se comparan contra este y cuáles se dan por cubiertos.
  reversible : sí — se corrige en flows.yaml sin re-extraer.
```

## Schema de `flows.yaml` (condensado)

```yaml
# Sección intent_flows (eje B — CORE §10.9): SOLO en proyectos que vienen de bootstrap.
# EXTRACT mueve acá, verbatim, los flujos-lista del seed (schema-lista, origin: bootstrap_intent)
# en la 1ra corrida maintenance, en vez de chocar con el mapping keyed-by-slug de `flows`.
intent_flows:
  - id: <intent-flow-id>           # p.ej. flow-crear-reserva (schema-lista del seed, intacto)
    # ...campos del seed verbatim (name, trigger, steps, outcomes, covers, origin, confidence)...
    reconciled_by: [<flow-slug>]   # flows behavioral que lo realizan (cross-ref)
    reconciliation_status: pending | confirmed | drift | not_implemented
    superseded_by: <flow-slug|null>  # si totalmente reconciliado (se conserva — Regla 7)
flows:
  <flow-slug>:
    flow_kind: chassis|variation|independent
    inherits_from: <chassis-slug|null>
    reconciles_intent_flow: <intent-flow-id|null>   # eje B: intent-flow que este flow realiza (§10.9)
    map_linkage: {path_ids: [...], command_id: <>, criticality_from_map: <>,
                  dispatch_confidence: <EXPLICITA|INFERIDA|HIPOTESIS>,   # confianza del/los path(s) del map — su resolución de dispatch
                  dynamic_nodes_in_path: <int>}                          # nº de nodos dispatch:dynamic en el/los path(s)
    _extraction_classification: {category, sources_coverage_percent, rules_ratio, branch_coverage: {covered, total, percent}}
    entry_point: {...}  schemas: {input: {schema_source}, output}
    inputs: [...]  validations: [...]  branches: [{..., covered_in_extraction}]
    transformations: [...]
    business_logic:
      - {rule_candidate_id, rule_origin, rule_origin_evidence, description,
         evidence: [{file, line_start, line_end, excerpt}], confidence,
         cross_flow_presence: {appears_in_other_flows, shared_status}}
    inherited_brs: [...]
    side_effects: {persistence, messaging, cache, notifications, billing, audit,
                   external_api_call, state_mutation, event_emission, error_signal}
    external_contracts: [...]  states: {...}  feature_flags: [...]  configs_consumed: [...]
    data_lineage: {...}  tests: [{test_file, kind, validated, validation_evidence}]
    revisions: []
    _pending_verification: [{claim, confidence, evidence, verification_suggestion: {type, description, estimated_effort}}]
    _anti_omission: {...}
```

## Lo que EXTRACT NO hace

- No enumera comandos ni construye topología (MAP).
- No congela reglas formales — `business_logic` son CANDIDATAS; REGISTRY las congela.
- No modifica código. No escribe directo a `.nexus/` (Shadow Mode).
- No duplica contenido del chassis en variations.
- No acepta extracción `partial` como `done`.

## Tarjeta de Skill (CORE §22)

Al terminar — en cualquier outcome — EXTRACT rinde:

```
+- NEXUS-EXTRACT  ·  outcome: <status> --------------------------+
¦ 1. ¿QUÉ HICE?   Tracé el flujo <slug> end-to-end.              ¦
¦ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?  (objective_check)                  ¦
¦    OK evidence_file_line_resolvable    todas las reglas         ¦
¦    OK evidence_excerpt_matches         excerpts verificados     ¦
¦    OK branch_coverage_reproducible     <cov>                    ¦
¦    OK extraction_classification        complete|partial|incompl.¦
¦    OK map_linkage_valid                path_ids en el map       ¦
¦    OK rule_origin_not_unrelated        sin reglas unrelated     ¦
¦ 3. ¿QUÉ NO SÉ?   reglas HIPOTESIS · _pending_verification      ¦
¦ 4. EVIDENCIA   flows.yaml#<slug>                               ¦
¦ 5. ¿QUÉ SIGUE?   confirmación flow_kind -> audit (Reviewer)     ¦
+-----------------------------------------------------------------+
```

## Bloque "Siguiente acción" (post-Tarjeta)

Inmediatamente después de la Tarjeta, si el flow fue **promovido** (`outcome: done`),
renderizar este bloque calculando el estado real desde `_state.yaml`:

```
OK Promovido. <N> flows en .nexus/flows.yaml · operational_modeling: <valor>

--- Siguiente acción ----------------------------------------------
[CASO A — hay flows pendientes en queue]
  Cola: <N> paths restantes · Próximo: <next_flow_slug>
  -> /nexus-extract

[CASO B — queue vacía, registry_frozen < 1.00]
  Cola vacía. Flows extraídos pendientes de congelar.
  -> /nexus-registry --activate

[CASO C — queue vacía, registry_frozen == 1.00]
  Pipeline de comprensión completo. operational_modeling: 1.00
  -> /nexus-sentinel  (monitoreo de drift, opcional)
-------------------------------------------------------------------
```

Si el outcome es `review_pending` (esperando approve del architect), el bloque
"Siguiente acción" NO se renderiza — en su lugar el Architect Review Session
ya indica las opciones: `approve · reject_with_feedback · request_changes`.

## Compliance (CORE §18)

- [x] Rinde la Tarjeta de Skill al architect en todo outcome (CORE §22).
- [x] `nexus_core_version: 1.29.0` + cumple RULES.md. Lock (CORE §13).
- [x] `requires: [nexus-map]` + precondition skeleton >= 0.85 (NEXUS-INV-002).
- [x] 4 niveles de confianza (CORE §4). Evidence Traceability (CORE §8).
- [x] `rule_origin`, `flow_kind`, `side_effect_kind` exactamente como CORE §21.2.
- [x] Secret scrubbing antes de escribir excerpts (NEXUS-INV-005).
- [x] `complete` o halt — partial no es done (NEXUS-PRINCIPLE-001).
- [x] Shadow Mode; atomic write; `_state.yaml.backup`; Project Isolation.
