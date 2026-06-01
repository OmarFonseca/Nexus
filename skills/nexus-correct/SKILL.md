---
name: nexus-correct
description: >
  NEXUS Capa K � correcci�n informada. Recibe una hip�tesis confirmada de
  nexus-fix (status: confirmed) y la entrega de dos formas, a elecci�n del
  architect: genera el prompt de correcci�n universal (usable en cualquier IA
  o IDE), o la aplica �l mismo al working tree (modo apply). Valida post-aplicaci�n con tests,
  actualiza fix_log.yaml y validation.yaml, agenda nexus-sentinel. NO toca
  registry � eso es responsabilidad de sentinel. Trigger con
  "/nexus-correct FIX-XXX", "/nexus-correct --all", "/nexus-correct --validate FIX-XXX",
  o cuando nexus-fix --confirm termina con "procede a /nexus-correct".
  Requiere fix_log.yaml con status: confirmed.
---

# NEXUS-CORRECT v1.18.0 � Capa K � Correcci�n Informada

## Prop�sito

El fix est� confirmado. Ahora se act�a � con toda la evidencia.

NEXUS-CORRECT es el �ltimo paso del pipeline de correcci�n:

```
nexus-fix (hip�tesis) ? nexus-debug (confirma) ? nexus-fix --confirm (sella) ? nexus-correct (act�a)
```

Cuando llega aqu�, el architect ya tiene:
- An�lisis est�tico de la causa ra�z
- Evidencia de runtime que la confirma (o la corrigi�)
- Alcance real del fix (incluyendo archivos descubiertos en debug)
- BRs en riesgo identificadas y clasificadas

El prompt generado es la conclusi�n de ese trabajo, no el comienzo.

## nexus_contract

```yaml
nexus_core_version: 1.18.0
skill_name: nexus-correct
layer: K
runtime_mode: interactive
requires: [nexus-fix]
produces: [prompt-de-correccion, working-tree-changes, .nexus/fix_log.yaml#correction, .nexus/validation.yaml, _state.yaml#sentinel_pending]
inputs: {fix_id: {required: false}, deliver: {required: false}, all: {required: false}, validate: {required: false}}
preconditions:                        # gates AUTO-ENFORCED � no por PREPARE
  - fix_status_confirmed               # fix_log.yaml#<fix_id>.status == confirmed
  - sentinel_freshness: {threshold_hours: 48, on_stale: warn_and_stamp}
scope_limits:
  code_modification: {permitted: true, constraints: [apply_mode_only, preview_approved, working_tree_only, no_commit, no_push, validation_gated]}
  ephemeral_test_execution: permitted   # CORE 3 (ADR-020/G15.3): P.3 corre validacion en working-tree; suite LLM-generada = max [I] (circularidad)
  no_registry_modification: true
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

## Precondici�n

`fix_log.yaml#<fix_id>.status == confirmed` � si el status es otro:

```
? FIX-<ID> tiene status '<status>' � no est� listo para correcci�n.

  proposed   ? corre /nexus-debug FIX-<ID> primero, luego /nexus-fix --confirm
  debug_done ? corre /nexus-fix --confirm FIX-<ID> primero
  applied    ? el fix ya fue aplicado. Usa --validate para cerrar el ciclo.
  verified   ? el fix ya est� verificado. Sin acci�n necesaria.
  rejected   ? el fix fue descartado. Sin acci�n.
```

## Invocaci�n

```
/nexus-correct FIX-001              # procesa un fix confirmado
/nexus-correct --all                # procesa todos los confirmed en orden de severidad
/nexus-correct --validate FIX-001   # solo corre validaci�n (fix ya aplicado externamente)
```

---

## P.0 � Header + detecci�n de modo

```
====================================================
    NEXUS-CORRECT  |  Capa K - correcci�n informada
    proyecto: <id>  |  fix: <fix_id>  |  modo: <full | validate-only>
====================================================
```

Si `--validate` ? saltar directamente a **P.3 � Validaci�n post-aplicaci�n**.

---

## P.1 � Gate de Sentinel (precondici�n auto-enforced)

Leer `_state.yaml#pipeline.sentinel.last_run`. Si SENTINEL no ha corrido, o corri�
hace m�s de 48h:

```
? Sentinel no ha corrido desde <fecha>.
  Los file:line del prompt podr�an no ser exactos.
  Opciones:
    [s] correr /nexus-sentinel primero (recomendado)
    [c] continuar � el prompt llevar� marca de stale
```

Si el architect elige `[c]` ? el prompt lleva una **l�nea de advertencia visible en el
cuerpo** (no un footer entre corchetes): `? evidence_freshness: stale � Sentinel no
corri� desde <fecha>; verifica los file:line antes de aplicar`. Si SENTINEL est� fresco,
el prompt no lleva esa l�nea. CORRECT es Capa K (interactiva): el architect decide.

---

## P.2 � Construcci�n y entrega de la correcci�n

Construir la **correcci�n** desde la confirmaci�n completa de `fix_log.yaml#<fix_id>`.
Se *entrega* de dos formas � el architect elige (gate `[p]/[a]`, abajo): `prompt`
(instrucciones que �l aplica) o `apply` (CORRECT escribe el cambio). Las fuentes y la
confianza son comunes a ambas:

**Fuentes usadas:**
- `hypothesis.root_cause` + `hypothesis.evidence` (an�lisis est�tico)
- `confirmation.root_cause_final` + `debug.evidence` (runtime)
- `confirmation.final_scope.files` (alcance real � todos los archivos)
- `confirmation.final_scope.brs` (BRs en riesgo � lista limpia, sin `risks_discarded`)
- `debug.tests_generated` (si existen � como referencia de comportamiento esperado)

**Confianza (A-07):** el prompt declara la `root_cause_confidence` del fix como la
confianza del fix � esa es la que decide si procede. La `global_confidence` (que una
afirmaci�n perif�rica `[H]` puede haber deprimido) NO se usa como el nivel del fix; a lo
sumo se menciona como contexto secundario. Una causa ra�z `[E]` con un detalle `[H]`
sigue siendo un fix de causa ra�z `[E]`.

**Gate de entrega `[p]/[a]`.** Con la correcci�n construida, CORRECT pregunta:

```
La correcci�n est� lista � FIX-<ID>.  Causa ra�z: [<root_cause_confidence>] � <N> archivo(s).
�C�mo la entrego?
  [p] dame el prompt � lo aplico yo en mi herramienta
  [a] apl�cala t� � escribes el cambio en el working tree y lo validas
```

`[p]` ? continuar abajo (renderizar el prompt). `[a]` ? ir a **P.2-apply**, omitiendo el prompt. Si el input `deliver` ya trae `p` o `a`, el gate se resuelve sin preguntar.

```
??? Prompt de correcci�n � FIX-<ID> ????????????????????

## Contexto
Proyecto: <nombre>
Este fix fue dise�ado por NEXUS con base en an�lisis est�tico confirmado
por evidencia de runtime. Confianza de la causa ra�z: [<root_cause_confidence>].

[L�nea OBLIGATORIA y visible si debug_skipped == true � NO en footer:]
? CONFIANZA [I] � SIN CONFIRMACI�N DE RUNTIME. Este fix omiti� /nexus-debug
(debug_skipped): la causa ra�z es est�tica, no confirmada en ejecuci�n. Rev�salo con
cuidado antes de aplicar.

## Comportamiento actual (bug)
<descripci�n del bug en lenguaje natural>
Ubicaci�n principal: <file>:<line>
Archivos comprometidos: <lista del alcance final>

## Comportamiento esperado
<qu� debe hacer el sistema despu�s del fix>

## Causa ra�z confirmada
<cadena causal: input ? branch ? state mutation ? symptom>
Confirmada por: <an�lisis est�tico + runtime | solo est�tico si debug_skipped>

## Cambio requerido
<instrucci�n espec�fica y m�nima � qu� archivo, qu� l�nea, qu� cambiar>
<Si alcance > 1 archivo: instrucciones por archivo en orden de dependencia>

## Restricciones � estas reglas NO deben romperse
<BRs en riesgo con descripci�n de qu� protegen � solo las del alcance final.
 Cada BR lleva su verification_status: una BR `pending` se marca �? regla a�n no
 validada � contrato provisional�; una `active` es contrato firme (I-05).>

## Verificaci�n post-fix
Despu�s de implementar, confirma que:
<una condici�n verificable por cada BR en riesgo alto/medio>
<si debug gener� tests: "Los tests en <path> deben pasar">

???????????????????????????????????????????????????????
Abre los archivos en tu herramienta de elecci�n
(Cursor, VS Code, Claude Code, ChatGPT con contexto, etc.)
y aplica este prompt.

Nota: si tu herramienta no tiene acceso al repositorio,
pega tambi�n el contenido completo de los archivos listados
junto con este prompt.
```

Las se�ales de riesgo del prompt � `evidence_freshness: stale` y `debug_skipped` � van
como **l�neas de advertencia visibles en el cuerpo** (secci�n `## Contexto` y la l�nea
del gate de Sentinel), nunca como footers entre corchetes que el architect puede pasar
por alto (I-07).

Presentar el prompt al architect y esperar confirmaci�n:

```
�Procedes a aplicar este prompt?
  [a] s� � marcar como applied cuando termines
  [m] modificar � ajustar algo antes de aplicar
  [d] descartar � rechazar este fix
```

---

## P.2b � Registro post-generaci�n

Actualizar `fix_log.yaml`:

```yaml
  correction:
    prompt_generated_at: <timestamp>
    prompt_evidence_freshness: fresh | stale   # refleja el evidence_freshness del fix (S-06)
    debug_skipped: <true | false>              # si true, el prompt llev� la advertencia [I] visible
  status: applied   # solo cuando el architect confirma que aplic�
```

Actualizar `validation.yaml` si existe anotaci�n para este `br_id`:
- `fix_applied: true`, `fix_applied_at: <timestamp>`

Actualizar `_state.yaml#knowledge_layer.fix.progress.applied`: incrementar en 1 � con
backup de `_state.yaml` antes de modificar (CORE �17).

---

## P.2-apply � modo aplicar

Rama `[a]` del gate de P.2. CORRECT escribe el cambio �l mismo � el `code_modification` se levanta aqu�, y solo aqu�, bajo las constraints de `scope_limits`.

### A.1 � Pre-check del working tree

`git status` de los archivos del `final_scope`. Limpios ? seguir. Si alguno tiene cambios sin commitear ? **gate expl�cito**: el architect confirma "aplica sobre mis cambios � entiendo que el revert no ser� limpio", o CORRECT ofrece `git stash` de ese trabajo primero. No se procede con un aviso pasivo.

### A.2 � Implementar la correcci�n

Leer los archivos objetivo y autorar el cambio que **implementa la hip�tesis confirmada, dentro de `final_scope`**, en el paradigma observado del m�dulo anfitri�n. CORRECT no re-decide causa ra�z ni alcance � implementa lo ya validado. Si al implementar descubre que el cambio correcto exige tocar algo fuera de `final_scope` ? halt `scope_underestimated`: la hip�tesis estaba incompleta, volver a FIX. No expande en silencio.

### A.3 � Preview (gate de contenido)

Mostrar el diff propuesto � la elecci�n `[a]` consinti� el *canal*, no el *contenido*:

```
??? Preview � FIX-<ID> ?????????????????????????????????
Causa ra�z: <...>   �   Confianza: [<root_cause_confidence>]
Alcance: <N> archivo(s)   �   BRs en riesgo: <BR-XXX (criticidad)�>
<? advertencias calibradas: confianza baja � multi-archivo � BR cr�tica � debug_skipped
   � proyecto sin tests ? recomendar modo prompt>

  <diff unificado, archivo por archivo>

�Aplico?   [s] s�    [a] ajustar el fix    [n] no
```

- `[s]` ? A.4.
- `[a]` ? el architect describe el ajuste; CORRECT revisa la correcci�n y re-previsualiza. Loop acotado (m�x 3 iteraciones); al agotarse ? volver a FIX.
- `[n]` ? no aplica; ofrecer caer a modo `[p] prompt`, o descartar.

### A.4 � Write

Escribir el cambio � **solo el working tree**. Nunca `git add`, nunca commit, nunca push: firmar el cambio en la historia de git es acto del architect.

### A.5 � Validar

Correr **P.3** (regresi�n + verificaci�n del bug) sobre el cambio aplicado.

### A.6 � Outcome

**Check post-apply (G15.1 / D4 -- integridad ligera de la Capa K que escribe codigo).**
Antes de registrar: re-derivar el diff aplicado (`git diff` de los archivos tocados) y
verificar que **el conjunto de archivos ⊆ `final_scope.files`** (ninguno fuera del scope
sellado) y que las transiciones de `fix_log` son validas. Diff fuera de scope ? halt
`applied_diff_outside_scope` + revertir. Es el unico chequeo externo automatico sobre el
extremo mas riesgoso (la Capa K modifica codigo fuera de los 5 mecanismos de §11).

P.3 pasa ? registrar en `fix_log.yaml#correction` con `delivery: applied` + el diff; seguir a P.4. P.3 falla ? **revertir**: `git checkout` de los archivos tocados (limpio y total, porque nada se commite�); registrar el intento y volver a FIX/DEBUG con la evidencia del fallo.

---

## P.3 � Validaci�n post-aplicaci�n

El architect aplic� el fix. Ahora verificar que funcion�.

### P.3.1 � Determinar suite de validaci�n

**Si nexus-debug gener� tests** (`debug.tests_generated` no vac�o):
- Correr esos tests � ya reproducen el bug original
- Son la verificaci�n primaria

**Si nexus-debug NO gener� tests** (modo live sin tests, o debug_skipped):
- Generar suite m�nima de validaci�n basada en `confirmation.final_scope.brs`
- Una prueba por BR en riesgo alto/medio
- Correrla

**Siempre adem�s:**
- Correr tests del proyecto que cubran los archivos modificados (regresi�n)

### P.3.2 � Ejecutar y evaluar

```
Corriendo validaci�n...
  Tests del bug original:     <N> corridos, <N> pasaron
  Tests de regresi�n (BRs):   <N> corridos, <N> pasaron
  Tests del proyecto afectado:<N> corridos, <N> pasaron
```

**Gate de �xito:**
- `bug_original_reproduced: false` (el bug ya no ocurre)
- `regression_detected: false` (ninguna BR rota)

### P.3.3 � Outcomes

**Si pasa:**

```
? Validaci�n exitosa � FIX-<ID>
  Bug original: no reproducible ?
  Regresi�n: ninguna detectada ?
  Tests pasaron: <N>/<N>

  Fix verificado. Actualizando documentaci�n...
```

**Si falla:**

```
? Validaci�n fallida � FIX-<ID>
  Bug original sigue reproducible: <s�/no>
  Regresi�n detectada en: <BR-XXX | ninguna>
  Tests fallidos: <N>/<N>

  Opciones:
    [r] revertir el fix y volver a /nexus-debug con nueva evidencia
    [a] ajustar el fix y re-validar (sin revertir)
    [i] investigar la regresi�n como bug nuevo (/nexus-fix BR-XXX)
    [f] forzar verificaci�n � acepto el resultado (se registra)
```

Si elige `[r]` ? actualizar `fix_log.yaml#status: proposed` para reiniciar el ciclo.
Si elige `[f]` ? registrar `forced_verification: true` � el architect asume la responsabilidad.

---

## P.4 � Actualizaci�n de documentaci�n

Solo ejecutar si la validaci�n pas� (o fue forzada).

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

**validation.yaml** � si existe anotaci�n para este `br_id`:

```yaml
  verdict: fixed
  resolved_at: <timestamp>
  pending_fix: false
  fix_verified: true
```

Si el fix cambi� el comportamiento de alguna BR de forma intencional:

```
? La BR-<ID> tiene un comportamiento nuevo post-fix.
  �Quieres actualizar su `intended_behavior` en validation.yaml?
  [s] s� � abrir para edici�n
  [n] no � dejar como est� (puede aparecer como gap en el pr�ximo validate)
```

**Agendar Sentinel:**

```yaml
# Registrar en _state.yaml:
sentinel_pending:
  reason: "fix aplicado � archivos modificados requieren hash update"
  files_modified: <lista del alcance final>
  triggered_by: FIX-<ID>
  scheduled_at: <timestamp>
```

Informar al architect:

```
? Sentinel agendado para actualizar hashes de <N> archivos modificados.
  Corre /nexus-sentinel cuando sea conveniente para mantener el registry sincronizado.
```

**NO actualizar registry directamente.** Sentinel tiene autoridad exclusiva sobre registry.

Actualizar `_state.yaml#knowledge_layer.fix.progress.verified`: incrementar en 1 � con backup de `_state.yaml` antes de modificar (CORE �17).

---

## P.4b � Reconciliation link (CORE �10.7)

Buscar en `_state.yaml#reconciliation[]` entradas con `status: open`. Para cada entrada:
comparar el scope de sus `pending_steps` con los BRs y flows del `final_scope` del fix.

**Si el scope del fix cubre el scope de un step:**
- Escribir en ese step: `status: resolved`, `resolved_at: <timestamp>`, `resolved_by: nexus-correct`
- Agregar el `fix_id` a la `fix_refs[]` de esa entry (si no est� ya)

**Si todos los `pending_steps` de la entry quedan `resolved` tras este fix:**
- Cerrar la entry: `status: completed`, `closed_at: <timestamp>`, `closed_by: nexus-correct`
- `resolution_summary: "Fix <fix_id> verificado � todos los steps cubiertos por el fix scope"`

**Registrar en `fix_log.yaml`:**
```yaml
  finding_id: null                # CR-N si el fix viene de nexus-code-review (para nexus-rpe)
  reconciliation_refs: [REC-<fecha>-NNN, ...]   # entradas cuyo cierre fue posible por este fix
```

Si no hay entradas `open` con scope relevante: no hacer nada (skip silencioso � la
mayor�a de fixes son independientes del ciclo de reconciliaci�n).

---

## P.5 � Cierre

```
--- NEXUS-CORRECT completo -------------------------------
  Fix: FIX-<ID>
  Validaci�n: <passed | failed | forced>
  Documentaci�n actualizada: fix_log ? � validation.yaml ?
  Registry: pendiente de /nexus-sentinel

  Estado del pipeline:
  fix ? ? debug ? ? fix --confirm ? ? correct ?
----------------------------------------------------------
```

---

## Lo que NEXUS-CORRECT NO hace

- No toca registry � sentinel tiene autoridad exclusiva.
- No aplica el fix directamente al c�digo � genera el prompt; el architect lo aplica.
- No cierra el ciclo sin validaci�n � `verified` requiere que los tests pasen (o forced expl�cito).
- No actualiza `validation.yaml` si la validaci�n fall� (excepto forced).
- No procesa bugs sin `status: confirmed` � las rutas de recuperaci�n son expl�citas.

---

## Tarjeta de Skill (CORE �22)

```
+- NEXUS-CORRECT  �  outcome: <status> -------------------------+
� 1. �QU� HICE?   Gener� prompt, valid�, actualic� documentaci�n �
� 2. �C�MO S� QUE EST� BIEN?                                      �
�    ? precondici�n confirmed verificada                         �
�    ? prompt construido desde confirmaci�n completa (2 fuentes) �
�    ? validaci�n con tests antes de declarar verified           �
�    ? registry NO tocado � agendado para sentinel               �
� 3. �QU� NO S�?   comportamientos no cubiertos por los tests    �
� 4. EVIDENCIA   fix_log.yaml � validation.yaml                  �
� 5. �QU� SIGUE?   /nexus-sentinel para sincronizar registry     �
+---------------------------------------------------------------+
```

## Compliance

- [x] Precondici�n `status: confirmed` con rutas de recuperaci�n para cualquier otro status.
- [x] Gate de Sentinel antes de generar prompt.
- [x] Prompt universal � instrucci�n para herramientas con y sin acceso al repo.
- [x] Validaci�n post-aplicaci�n antes de declarar `verified`.
- [x] Fallback de tests cuando debug no gener� suite.
- [x] Registry intocable � solo agenda sentinel.
- [x] `forced_verification` registrado cuando el architect fuerza el cierre.
- [x] Project Isolation � opera sobre .nexus/ del proyecto activo.
