---
name: nexus-correct
description: >
  NEXUS Capa K — corrección informada. Recibe una hipótesis confirmada de
  nexus-fix (status: confirmed) y la entrega de dos formas, a elección del
  architect: genera el prompt de corrección universal (usable en cualquier IA
  o IDE), o la aplica él mismo al working tree (modo apply). Valida post-aplicación con tests,
  actualiza fix_log.yaml y validation.yaml, agenda nexus-sentinel. NO toca
  registry — eso es responsabilidad de sentinel. Trigger con
  "/nexus-correct FIX-XXX", "/nexus-correct --all", "/nexus-correct --validate FIX-XXX",
  o cuando nexus-fix --confirm termina con "procede a /nexus-correct".
  Requiere fix_log.yaml con status: confirmed.
---

# NEXUS-CORRECT v1.29.0 · Capa K — Corrección Informada

## Propósito

El fix está confirmado. Ahora se actúa — con toda la evidencia.

NEXUS-CORRECT es el último paso del pipeline de corrección:

```
nexus-fix (hipótesis) -> nexus-debug (confirma) -> nexus-fix --confirm (sella) -> nexus-correct (actúa)
```

Cuando llega aquí, el architect ya tiene:
- Análisis estático de la causa raíz
- Evidencia de runtime que la confirma (o la corrigió)
- Alcance real del fix (incluyendo archivos descubiertos en debug)
- BRs en riesgo identificadas y clasificadas

El prompt generado es la conclusión de ese trabajo, no el comienzo.

## nexus_contract

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-correct
layer: K
runtime_mode: interactive
requires: [nexus-fix]
produces: [prompt-de-correccion, working-tree-changes, .nexus/fix_log.yaml#correction, .nexus/validation.yaml, _state.yaml#sentinel_pending]
inputs: {fix_id: {required: false}, deliver: {required: false}, all: {required: false}, validate: {required: false}}
preconditions:                        # gates AUTO-ENFORCED — no por PREPARE
  - fix_status_confirmed               # fix_log.yaml#<fix_id>.status == confirmed
  - sentinel_freshness: {threshold_hours: 48, on_stale: warn_and_stamp}
scope_limits:
  code_modification: {permitted: true, constraints: [apply_mode_only, preview_approved, working_tree_only, no_commit, no_push, validation_gated]}
  ephemeral_test_execution: permitted   # CORE 3 (ADR-020/G15.3): P.3 corre validacion en working-tree; suite LLM-generada = max [I] (circularidad)
  no_registry_modification: true
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

## Precondición

`fix_log.yaml#<fix_id>.status == confirmed` — si el status es otro:

```
AVISO: FIX-<ID> tiene status '<status>' — no está listo para corrección.

  proposed   -> corre /nexus-debug FIX-<ID> primero, luego /nexus-fix --confirm
  debug_done -> corre /nexus-fix --confirm FIX-<ID> primero
  applied    -> el fix ya fue aplicado. Usa --validate para cerrar el ciclo.
  verified   -> el fix ya está verificado. Sin acción necesaria.
  rejected   -> el fix fue descartado. Sin acción.
```

## Invocación

```
/nexus-correct FIX-001              # procesa un fix confirmado
/nexus-correct --all                # procesa todos los confirmed en orden de severidad
/nexus-correct --validate FIX-001   # solo corre validación (fix ya aplicado externamente)
```

---

## P.0 — Header de ejecución (CORE §13-HE) + detección de modo

**Primera instrucción, antes de cualquier tool call.** Obtener `repo_root` con
`git rev-parse --show-toplevel` (si falla: `[sin git]`). Renderizar inmediatamente:

```
====================================================
  NEXUS-CORRECT  v1.29.0  |  Capa K - correccion informada
  proyecto : <basename(repo_root)>  |  fix: <fix_id>  |  modo: <full | validate-only>
====================================================
```

Si `--validate` -> saltar directamente a **P.3 — Validación post-aplicación**.

---

## P.1 — Gate de Sentinel (precondición auto-enforced)

Leer `_state.yaml#pipeline.sentinel.last_run`. Si SENTINEL no ha corrido, o corrió
hace más de 48h:

```
AVISO: Sentinel no ha corrido desde <fecha>.
  Los file:line del prompt podrían no ser exactos.
  Opciones:
    [s] correr /nexus-sentinel primero (recomendado)
    [c] continuar — el prompt llevará marca de stale
```

Si el architect elige `[c]` -> el prompt lleva una **línea de advertencia visible en el
cuerpo** (no un footer entre corchetes): `AVISO evidence_freshness: stale — Sentinel no
corrió desde <fecha>; verifica los file:line antes de aplicar`. Si SENTINEL está fresco,
el prompt no lleva esa línea. CORRECT es Capa K (interactiva): el architect decide.

---

## P.2 — Construcción y entrega de la corrección

Construir la **corrección** desde la confirmación completa de `fix_log.yaml#<fix_id>`.
Se *entrega* de dos formas — el architect elige (gate `[p]/[a]`, abajo): `prompt`
(instrucciones que él aplica) o `apply` (CORRECT escribe el cambio). Las fuentes y la
confianza son comunes a ambas:

**Fuentes usadas:**
- `hypothesis.root_cause` + `hypothesis.evidence` (análisis estático)
- `confirmation.root_cause_final` + `debug.evidence` (runtime)
- `confirmation.final_scope.files` (alcance real — todos los archivos)
- `confirmation.final_scope.brs` (BRs en riesgo — lista limpia, sin `risks_discarded`)
- `debug.tests_generated` (si existen — como referencia de comportamiento esperado)

**Confianza (A-07):** el prompt declara la `root_cause_confidence` del fix como la
confianza del fix — esa es la que decide si procede. La `global_confidence` (que una
afirmación periférica `[H]` puede haber deprimido) NO se usa como el nivel del fix; a lo
sumo se menciona como contexto secundario. Una causa raíz `[E]` con un detalle `[H]`
sigue siendo un fix de causa raíz `[E]`.

**Gate de entrega `[p]/[a]`.** Con la corrección construida, CORRECT pregunta:

```
La corrección está lista — FIX-<ID>.  Causa raíz: [<root_cause_confidence>] · <N> archivo(s).
¿Cómo la entrego?
  [p] dame el prompt — lo aplico yo en mi herramienta
  [a] aplícala tú — escribes el cambio en el working tree y lo validas
```

`[p]` -> continuar abajo (renderizar el prompt). `[a]` -> ir a **P.2-apply**, omitiendo el prompt. Si el input `deliver` ya trae `p` o `a`, el gate se resuelve sin preguntar.

```
--- Prompt de corrección — FIX-<ID> --------------------

## Contexto
Proyecto: <nombre>
Este fix fue diseñado por NEXUS con base en análisis estático confirmado
por evidencia de runtime. Confianza de la causa raíz: [<root_cause_confidence>].

[Línea OBLIGATORIA y visible si debug_skipped == true — NO en footer:]
AVISO CONFIANZA [I] — SIN CONFIRMACIÓN DE RUNTIME. Este fix omitió /nexus-debug
(debug_skipped): la causa raíz es estática, no confirmada en ejecución. Revísalo con
cuidado antes de aplicar.

## Comportamiento actual (bug)
<descripción del bug en lenguaje natural>
Ubicación principal: <file>:<line>
Archivos comprometidos: <lista del alcance final>

## Comportamiento esperado
<qué debe hacer el sistema después del fix>

## Causa raíz confirmada
<cadena causal: input -> branch -> state mutation -> symptom>
Confirmada por: <análisis estático + runtime | solo estático si debug_skipped>

## Cambio requerido
<instrucción específica y mínima — qué archivo, qué línea, qué cambiar>
<Si alcance > 1 archivo: instrucciones por archivo en orden de dependencia>

## Restricciones — estas reglas NO deben romperse
<BRs en riesgo con descripción de qué protegen — solo las del alcance final.
 Cada BR lleva su verification_status: una BR `pending` se marca «AVISO: regla aún no
 validada — contrato provisional»; una `active` es contrato firme (I-05).>

## Verificación post-fix
Después de implementar, confirma que:
<una condición verificable por cada BR en riesgo alto/medio>
<si debug generó tests: "Los tests en <path> deben pasar">

-------------------------------------------------------
Abre los archivos en tu herramienta de elección
(Cursor, VS Code, Claude Code, ChatGPT con contexto, etc.)
y aplica este prompt.

Nota: si tu herramienta no tiene acceso al repositorio,
pega también el contenido completo de los archivos listados
junto con este prompt.
```

Las señales de riesgo del prompt — `evidence_freshness: stale` y `debug_skipped` — van
como **líneas de advertencia visibles en el cuerpo** (sección `## Contexto` y la línea
del gate de Sentinel), nunca como footers entre corchetes que el architect puede pasar
por alto (I-07).

Presentar el prompt al architect y esperar confirmación:

```
¿Procedes a aplicar este prompt?
  [a] sí — marcar como applied cuando termines
  [m] modificar — ajustar algo antes de aplicar
  [d] descartar — rechazar este fix
```

---

## P.2b — Registro post-generación

Actualizar `fix_log.yaml`:

```yaml
  correction:
    prompt_generated_at: <timestamp>
    prompt_evidence_freshness: fresh | stale   # refleja el evidence_freshness del fix (S-06)
    debug_skipped: <true | false>              # si true, el prompt llevó la advertencia [I] visible
  status: applied   # solo cuando el architect confirma que aplicó
```

Actualizar `validation.yaml` si existe anotación para este `br_id`:
- `fix_applied: true`, `fix_applied_at: <timestamp>`

Actualizar `_state.yaml#knowledge_layer.fix.progress.applied`: incrementar en 1 — con
backup de `_state.yaml` antes de modificar (CORE §17).

---

## P.2-apply — modo aplicar

Rama `[a]` del gate de P.2. CORRECT escribe el cambio él mismo — el `code_modification` se levanta aquí, y solo aquí, bajo las constraints de `scope_limits`.

### A.1 — Pre-check del working tree

`git status` de los archivos del `final_scope`. Limpios -> seguir. Si alguno tiene cambios sin commitear -> **gate explícito**: el architect confirma "aplica sobre mis cambios — entiendo que el revert no será limpio", o CORRECT aplica en un `git worktree` aparte (CORE §3.2: nunca `stash` sobre trabajo ajeno). No se procede con un aviso pasivo.

### A.2 — Implementar la corrección

Leer los archivos objetivo y autorar el cambio que **implementa la hipótesis confirmada, dentro de `final_scope`**, en el paradigma observado del módulo anfitrión. CORRECT no re-decide causa raíz ni alcance — implementa lo ya validado. Si al implementar descubre que el cambio correcto exige tocar algo fuera de `final_scope` -> halt `scope_underestimated`: la hipótesis estaba incompleta, volver a FIX. No expande en silencio.

### A.3 — Preview (gate de contenido)

Mostrar el diff propuesto — la elección `[a]` consintió el *canal*, no el *contenido*:

```
--- Preview — FIX-<ID> ---------------------------------
Causa raíz: <...>   ·   Confianza: [<root_cause_confidence>]
Alcance: <N> archivo(s)   ·   BRs en riesgo: <BR-XXX (criticidad)…>
<AVISO advertencias calibradas: confianza baja · multi-archivo · BR crítica · debug_skipped
   · proyecto sin tests -> recomendar modo prompt>

  <diff unificado, archivo por archivo>

¿Aplico?   [s] sí    [a] ajustar el fix    [n] no
```

- `[s]` -> A.4.
- `[a]` -> el architect describe el ajuste; CORRECT revisa la corrección y re-previsualiza. Loop acotado (máx 3 iteraciones); al agotarse -> volver a FIX.
- `[n]` -> no aplica; ofrecer caer a modo `[p] prompt`, o descartar.

### A.4 — Write

Escribir el cambio — **solo el working tree**. Nunca `git add`, nunca commit, nunca push: firmar el cambio en la historia de git es acto del architect.

### A.5 — Validar

Correr **P.3** (regresión + verificación del bug) sobre el cambio aplicado.

### A.6 — Outcome

**Check post-apply (G15.1 / D4 -- integridad ligera de la Capa K que escribe codigo).**
Antes de registrar: re-derivar el diff aplicado (`git diff` de los archivos tocados) y
verificar que **el conjunto de archivos ⊆ `final_scope.files`** (ninguno fuera del scope
sellado) y que las transiciones de `fix_log` son validas. Diff fuera de scope -> halt
`applied_diff_outside_scope` + revertir. Es el unico chequeo externo automatico sobre el
extremo mas riesgoso (la Capa K modifica codigo fuera de los 5 mecanismos de §11).

P.3 pasa -> registrar en `fix_log.yaml#correction` con `delivery: applied` + el diff; seguir a P.4. P.3 falla -> **revertir**: `git checkout` de los archivos tocados (limpio y total, porque nada se commiteó); registrar el intento y volver a FIX/DEBUG con la evidencia del fallo.

---

## P.3 — Validación post-aplicación

El architect aplicó el fix. Ahora verificar que funcionó.

### P.3.1 — Determinar suite de validación

**Si nexus-debug generó tests** (`debug.tests_generated` no vacío):
- Correr esos tests — ya reproducen el bug original
- Son la verificación primaria
- **Si alguno vive en una ruta efímera (`solo_temporal/` u otra ignorada por git), promoverlo
  a test del repo como parte de la corrección.** El fix que se aplica sin dejar la prueba que
  lo vigila queda sin red: la próxima regresión no tiene quién la detecte, y la evidencia que
  sostiene el `[E]` desaparece con `git clean -fd`. Medido el 2026-09-08: 12 de 38 fixes de
  asistente-voz citan evidencia en `solo_temporal/`. La promoción va en el mismo diff del fix
  — es parte de la corrección, no un extra. Si el repro no merece vigilarse, decirlo y volcar
  su salida al artefacto; no dejarlo citado como si fuera a estar ahí.

**Si nexus-debug NO generó tests** (modo live sin tests, o debug_skipped):
- Generar suite mínima de validación basada en `confirmation.final_scope.brs`
- Una prueba por BR en riesgo alto/medio
- Correrla

**Siempre que exista, el ejemplo ANTES/DESPUÉS de la hipótesis (fix P.5) es el caso de
prueba primario.** Es la única aserción que el propio análisis declaró falsable: entrada
concreta, salida esperada. Verificarlo explícitamente y reportar el resultado — hasta ese
momento el "DESPUÉS" era una predicción `[H]`, y esta corrida es lo que la convierte en
medida o la refuta. Un fix cuyo ejemplo no cambia de ANTES a DESPUÉS es un `false_fix`
aunque la suite pase: la causa raíz no era la que se creía.

**Siempre además:**
- Correr tests del proyecto que cubran los archivos modificados (regresión)

### P.3.2 — Ejecutar y evaluar

```
Corriendo validación...
  Tests del bug original:     <N> corridos, <N> pasaron
  Tests de regresión (BRs):   <N> corridos, <N> pasaron
  Tests del proyecto afectado:<N> corridos, <N> pasaron
```

**Gate de éxito:**
- `bug_original_reproduced: false` (el bug ya no ocurre)
- `regression_detected: false` (ninguna BR rota)

### P.3.3 — Outcomes

**Si pasa:**

```
OK Validación exitosa — FIX-<ID>
  Bug original: no reproducible ?
  Regresión: ninguna detectada ?
  Tests pasaron: <N>/<N>

  Fix verificado. Actualizando documentación...
```

**Si falla:**

```
FALLO Validación fallida — FIX-<ID>
  Bug original sigue reproducible: <sí/no>
  Regresión detectada en: <BR-XXX | ninguna>
  Tests fallidos: <N>/<N>

  Opciones:
    [r] revertir el fix y volver a /nexus-debug con nueva evidencia
    [a] ajustar el fix y re-validar (sin revertir)
    [i] investigar la regresión como bug nuevo (/nexus-fix BR-XXX)
    [f] forzar verificación — acepto el resultado (se registra)
```

Si elige `[r]` -> actualizar `fix_log.yaml#status: proposed` para reiniciar el ciclo.
Si elige `[f]` -> registrar `forced_verification: true` — el architect asume la responsabilidad.

---

## P.4 — Actualización de documentación

Solo ejecutar si la validación pasó (o fue forzada).

**fix_log.yaml:**

```yaml
  correction:
    validation:
      tests_run: <N>
      tests_passed: <N>
      bug_original_reproduced: false
      regression_detected: false
      outcome: passed | failed | forced
      validated_at: <timestamp>
  status: verified
```

**validation.yaml** — si existe anotación para este `br_id`:

```yaml
  verdict: fixed
  resolved_at: <timestamp>
  pending_fix: false
  fix_verified: true
```

Si el fix cambió el comportamiento de alguna BR de forma intencional:

```
AVISO: la BR-<ID> tiene un comportamiento nuevo post-fix.
  ¿Quieres actualizar su `intended_behavior` en validation.yaml?
  [s] sí — abrir para edición
  [n] no — dejar como está (puede aparecer como gap en el próximo validate)
```

**Agendar Sentinel:**

```yaml
# Registrar en _state.yaml:
sentinel_pending:
  reason: "fix aplicado — archivos modificados requieren hash update"
  files_modified: <lista del alcance final>
  triggered_by: FIX-<ID>
  scheduled_at: <timestamp>
```

Informar al architect:

```
-> Sentinel agendado para actualizar hashes de <N> archivos modificados.
  Corre /nexus-sentinel cuando sea conveniente para mantener el registry sincronizado.
```

**NO actualizar registry directamente.** Sentinel tiene autoridad exclusiva sobre registry.

Actualizar `_state.yaml#knowledge_layer.fix.progress.verified`: incrementar en 1 — con backup de `_state.yaml` antes de modificar (CORE §17).

---

## P.4b — Reconciliation link (CORE §10.7)

Buscar en `_state.yaml#reconciliation[]` entradas con `status: open`. Para cada entrada:
comparar el scope de sus `pending_steps` con los BRs y flows del `final_scope` del fix.

**Si el scope del fix cubre el scope de un step — PROPONER, no resolver (v1.27.0):**
- Escribir en ese step: `status: candidate_resolved`, `candidate_by: nexus-correct`,
  `candidate_evidence: "<por qué este fix cubre este step: qué BRs/flows del final_scope
  intersectan con el scope del step, y qué quedó verificado en P.3>"`
- Agregar el `fix_id` a la `fix_refs[]` de esa entry (si no está ya)

**CORRECT NO cierra la entrada.** El paso a `resolved` y el cierre son de SENTINEL, en su
corrida siguiente (ya agendada por esta skill en `_state.yaml#sentinel_pending`).

*Por qué (H19, CORE §10.7):* esta skill es la única que escribe código y está fuera de los
cinco mecanismos de integridad de cadena (§11) por diseño. Declarar saldada la deuda de
conocimiento que el propio fix generó la volvía juez y parte sobre un artefacto de gobernanza
del pipeline. Proponer con evidencia conserva lo que esta skill sabe —es quien mejor conoce
el alcance real de su fix— sin darle la última palabra sobre su propio trabajo. Si SENTINEL
devuelve el step a `pending`, eso es información valiosa: el fix no cubría lo que se creía.

**Registrar en `fix_log.yaml`:**
```yaml
  finding_id: null                # CR-N si el fix viene de nexus-code-review (para nexus-rpe)
  reconciliation_refs: [REC-<fecha>-NNN, ...]   # entradas con steps PROPUESTOS por este fix
                                                # (confirmarlas es de SENTINEL)
```

Si no hay entradas `open` con scope relevante: no hacer nada (skip silencioso — la
mayoría de fixes son independientes del ciclo de reconciliación).

---

## P.4c — Enganche con nexus-bugs (si el defecto está registrado en `docs/bugs/`)

Post-validación: definir `verificador` en el bug (el comando que DEBE pasar — sin él R1 bloquea),
anotar `ref_fix` y `fix_sha` (listas), y `bugs_resolver.py avanzar <BUG-ID>` a `corregido` — el
resolver ejecuta verificador Y reproducción; el resultado real, no el esperado. Si
`familia: sin-evaluar`, plantear la pregunta al architect ANTES de intentar cerrar (R2). Ante
exit `2` (regla) se reporta la regla, **nunca se reintenta variando el mensaje**; `4` es bug del
resolver, no regla.

## P.5 — Cierre

```
--- NEXUS-CORRECT completo -------------------------------
  Fix: FIX-<ID>
  Validación: <passed | failed | forced>
  Documentación actualizada: fix_log OK · validation.yaml OK
  Registry: pendiente de /nexus-sentinel

  Estado del pipeline:
  fix OK -> debug OK -> fix --confirm OK -> correct OK
----------------------------------------------------------
```

---

## Lo que NEXUS-CORRECT NO hace

- No toca registry — sentinel tiene autoridad exclusiva.
- No aplica código fuera del modo `[a]` apply (gated, preview + scope sellado, ADR-013) — y nunca commit/push.
- No cierra el ciclo sin validación — `verified` requiere que los tests pasen (o forced explícito).
- No actualiza `validation.yaml` si la validación falló (excepto forced).
- No procesa bugs sin `status: confirmed` — las rutas de recuperación son explícitas.

---

## Tarjeta de Skill (CORE §22)

```
+- NEXUS-CORRECT  ·  outcome: <status> -------------------------+
¦ 1. ¿QUÉ HICE?   Entregué la corrección (prompt o apply), validé ¦
¦ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?                                      ¦
¦    OK precondición confirmed verificada                         ¦
¦    OK prompt construido desde confirmación completa (2 fuentes) ¦
¦    OK validación con tests antes de declarar verified           ¦
¦    OK registry NO tocado — agendado para sentinel               ¦
¦ 3. ¿QUÉ NO SÉ?   comportamientos no cubiertos por los tests    ¦
¦ 4. EVIDENCIA   fix_log.yaml · validation.yaml                  ¦
¦ 5. ¿QUÉ SIGUE?   /nexus-sentinel para sincronizar registry     ¦
+---------------------------------------------------------------+
```

**Y la anexa** (CORE §22.2 regla 5): rendirla en la terminal no basta — lo que la skill
observó se pierde con el scroll. Al cerrar, en cualquier outcome:

```
python nexus/tools/bitacora.py append --skill nexus-correct --outcome <outcome> --run-id <run_id> --archivo -
```

## Compliance

- [x] Anexa esa Tarjeta a `.nexus/bitacora.md` (CORE §22.2 regla 5).
- [x] Precondición `status: confirmed` con rutas de recuperación para cualquier otro status.
- [x] Gate de Sentinel antes de generar prompt.
- [x] Prompt universal — instrucción para herramientas con y sin acceso al repo.
- [x] Validación post-aplicación antes de declarar `verified`.
- [x] Fallback de tests cuando debug no generó suite.
- [x] Registry intocable — solo agenda sentinel.
- [x] `forced_verification` registrado cuando el architect fuerza el cierre.
- [x] Project Isolation — opera sobre .nexus/ del proyecto activo.
