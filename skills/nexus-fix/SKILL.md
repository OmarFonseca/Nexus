---
name: nexus-fix
description: >
  NEXUS Capa K � an�lisis y confirmaci�n de bugs, y ejecutor del ciclo cerrado
  de correcci�n (MODO RESOLUCI�N). Primera pasada: investiga est�ticamente,
  formula hip�tesis con [E]/[I]/[H], aplica sombreros internamente, recomienda
  modo de debug. Segunda pasada (post-debug): absorbe evidencia de runtime,
  confirma o expande o corrige la hip�tesis, determina alcance real. NO genera
  instrucci�n de implementaci�n � eso es nexus-correct. Trigger con "/nexus-fix",
  "/nexus-fix BR-XXX", "/nexus-fix --confirm FIX-XXX", "/nexus-fix --all", con un
  reporte en lenguaje natural ("esto deber�a X pero hace Y"), o cuando el
  architect dice "analiza este bug", "qu� est� mal aqu�", "confirma el fix".
  Requiere validate o audit done, o reporte directo del architect.
---

# NEXUS-FIX v2 � Capa K � An�lisis y Confirmaci�n

## Prop�sito

Un bug documentado no es un bug entendido.
Un bug entendido est�ticamente no es un bug confirmado.

NEXUS-FIX aplica el principio operacional de NEXUS al proceso de an�lisis:

```
comprender (est�tico) ? confirmar (runtime) ? actuar (nexus-correct)
```

Corre dos veces en el pipeline:
- **Modo 1 � An�lisis** (`/nexus-fix`): investiga desde artifacts est�ticos, produce hip�tesis
- **Modo 2 � Confirmaci�n** (`/nexus-fix --confirm`): absorbe evidencia de nexus-debug, sella el alcance real

## nexus_contract

```yaml
nexus_core_version: 1.18.0
skill_name: nexus-fix
layer: K
runtime_mode: interactive
executes: MODO_RESOLUCION
requires: [nexus-registry]
produces: [.nexus/fix_log.yaml, .nexus/structural_debts.yaml, _state.yaml#knowledge_layer.fix, _state.yaml#resolution]
inputs: {bug_id: {required: false}, request: {required: false}, confirm: {required: false}, all: {required: false}, skip_debug: {required: false}, update: {required: false}}
preconditions:                        # gates AUTO-ENFORCED � no por PREPARE
  - bug_source_present                # si ninguna fuente tiene bugs ? halt no_bugs_found
  - sentinel_freshness: {threshold_hours: 48, on_stale: warn_and_stamp}
registry_load_strategy:
  always: [blast_radius:system_wide, invariants]
  scoped_by_flow: true          # carga BRs del flow bajo an�lisis
  full_load_threshold: 100      # si total BRs < 100 ? carga completa
scope_limits:
  no_code_modification: true
  no_runtime_execution: true
  no_implementation_prompt: true
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

## Invocaci�n

```
/nexus-fix                                  # lista bugs, el architect elige uno (Modo 1)
/nexus-fix BR-185                           # analiza este bug espec�fico (Modo 1)
/nexus-fix --all                            # sugiere el siguiente bug a procesar seg�n severidad (Modo 1)
/nexus-fix --confirm FIX-20260522-001       # segunda pasada post-debug (Modo 2)
/nexus-fix --skip-debug FIX-20260522-001    # confirma sin debug (registra decisi�n)
/nexus-fix --update FIX-20260522-001 applied | verified | rejected
```

---

## P.0 � Header + detecci�n de modo

```
====================================================
    NEXUS-FIX  |  Capa K - an�lisis y confirmaci�n
    proyecto : <id>  |  modo: <MODO RESOLUCI�N | Modo 1 | Modo 2 | update | skip-debug>
====================================================
```

Detectar modo antes de P.1:
- `request` en lenguaje natural (no un BR-id ni un flag) ? saltar a **MODO RESOLUCI�N**
- `--confirm <fix_id>` ? saltar a **Modo 2**
- `--skip-debug <fix_id>` ? saltar a **P.0c � Skip con registro**
- `--update <fix_id> <status>` ? saltar a **P.0b � Update**
- `--all` ? **Modo 1** con el bug de mayor severidad sin ciclo activo preseleccionado
- Sin flags ? **Modo 1** mostrando la lista completa para que el architect elija

## P.0b � Modo update

Si `--update <fix_id> <status>`:
1. Leer `fix_log.yaml`. Buscar entrada con `fix_id`. No encontrada ? informar y terminar.
2. Actualizar `status` en `fix_log.yaml`.
3. Sincronizar `validation.yaml`:
   - `applied`   ? `fix_applied: true`
   - `verified`  ? `verdict: fixed`, `resolved_at: <timestamp>`, `pending_fix: false`
   - `rejected`  ? `pending_fix: false`, `linked_fix: null`
   - `escalated` ? `pending_fix: false`, `linked_fix: null`, agregar nota: "escalado a deuda estructural"
4. Actualizar `_state.yaml#knowledge_layer.fix.progress`.
5. Confirmar: "FIX-XXX marcado como `<status>`. validation.yaml sincronizado."
6. **Terminar.**

## P.0c � Skip con registro

Si `--skip-debug <fix_id>`:
1. Verificar que `fix_log.yaml#<fix_id>.status == proposed`. Si no ? halt con diagn�stico.
2. Advertir expl�citamente:

```
? Skip de debug solicitado � FIX-<ID>
  Sin debug, la hip�tesis no tiene confirmaci�n de runtime.
  La confianza m�xima alcanzable es [I] � nunca [E] sin evidencia de runtime.

  �Confirmas que quieres continuar sin debug?
    [s] s�, asumo el riesgo � registrar y continuar a Modo 2
    [n] no, prefiero correr /nexus-debug primero
```

3. Si confirma: actualizar `fix_log.yaml`:
   ```yaml
   debug_skipped: true
   debug_skipped_at: <timestamp>
   debug_skipped_reason: "architect decision"
   status: debug_done   # permite que Modo 2 proceda
   ```
4. Continuar a **Modo 2**.

---

## MODO RESOLUCI�N � ciclo cerrado de correcci�n

FIX es el **ejecutor** del flujo `MODO RESOLUCI�N` (CORE �11, ADR-013): el lazo que va de una petici�n en lenguaje natural a un defecto corregido y validado. Se dispara cuando FIX recibe un `request` en lenguaje natural (P.0). FIX secuencia las etapas, usando MODO 1 y MODO 2 por dentro. No reemplaza la invocaci�n manual skill-por-skill � es opt-in. El estado se persiste en `_state.yaml#resolution` (resumibilidad: una invocaci�n posterior retoma desde `stage`).

### R.0 � Intake

Normalizar el `request` (texto natural) a estructura:

```yaml
request:
  descripcion: "<el reporte tal cual>"
  comportamiento_esperado: "<lo que deber�a pasar>"
  comportamiento_observado: "<lo que pasa>"
  ubicacion_sugerida: "<archivo/flow si el architect lo mencion� � opcional>"
```

Si el reporte es demasiado vago para estructurarlo (falta el "deber�a" o el "hace") ? preguntar al architect, no adivinar. Abrir `_state.yaml#resolution` con `resolution_id: RES-<fecha>-NNN`, `stage: R.0`.

### R.1 � Clasificaci�n

Corre tras verificar `registry: done` (precondici�n de FIX); el gate de frescura de SENTINEL (P.1) se eval�a al entrar a MODO 1 en R.2. Dos preguntas:

**R.1a � Gate de discrepancia.** �El `request` afirma que algo est� mal? Si NO afirma discrepancia (es una pregunta � "�qu� hace X?", "expl�came Y") ? no es una correcci�n: halt suave, redirigir a `/nexus-entrypoint --drill-into` o responder directo. No entra al lazo.

**R.1b � Clasificaci�n.** Contrastando el `request` contra el modelo de NEXUS (operational_map, flows, BRs):
- `defecto` � el comportamiento descrito est� mal (algo modelado est� roto) ? contin�a a R.2.
- `cambio` � el comportamiento deseado no existe ? halt `out_of_scope_cambio` (el ciclo cerrado v1.3.0 cubre solo `defecto`; ADR-014 cubrir� `cambio`).
- mixto (defecto + cambio) ? halt, separar: atender el defecto, diferir el cambio.
- confianza < `INFERIDA` ? halt `request_classification_indeterminate`, preguntar.

Registrar `request_kind` y `classification_confidence` en `_state.yaml#resolution`.

### R.2 � Trazado

Para `defecto`: ejecutar **MODO 1** (P.1�P.5) � la investigaci�n est�tica produce la hip�tesis con causa ra�z, evidencia, `final_scope` y `root_cause_confidence`; el `comportamiento_esperado/observado` del `request` la alimenta. "Sin cabos sueltos" = la exhaustividad de MODO 1: cada BR del impact set listada, cadena causal completa.

**Gate R.2 � revisi�n del trazado.** FIX presenta la hip�tesis al architect:
- `continuar` ? al fix (R.3).
- `solo entender` ? el architect quer�a el diagn�stico; el flujo termina aqu�, el trazado queda en `fix_log.yaml`.
- `investiga m�s` ? vuelve a P.4 con los supuestos a resolver.

### R.3 � Confirmaci�n

Decisi�n de runtime, seg�n `debug_recommendation` y `root_cause_confidence`: invocar `/nexus-debug` para confirmar la hip�tesis, o `skip_debug` (registrado). El architect decide.

### R.4 � Sello

Ejecutar **MODO 2** (P.7�P.10, `--confirm`): absorbe la evidencia de runtime, sella el `final_scope`. La hip�tesis queda `status: confirmed`.

### R.5 � Acci�n

Invocar `/nexus-correct` sobre el `fix_id` confirmado. CORRECT presenta el gate `[p] prompt / [a] aplicar`. FIX no escribe c�digo � CORRECT act�a.

### R.6 � Cierre

CORRECT agenda `sentinel_pending`. FIX cierra `_state.yaml#resolution` (`stage: R.6`, `linked_fix`). Rendir la Tarjeta del flujo.

---

## MODO 1 � An�lisis est�tico

### P.1 � Gate de Sentinel (precondici�n auto-enforced)

Leer `_state.yaml#pipeline.sentinel.last_run`. Si SENTINEL no ha corrido, o corri� hace
m�s de 48h:

```
? Sentinel no ha corrido desde <fecha>.
  El c�digo puede haber cambiado. Los file:line referenciados podr�an ser inexactos.
  Opciones:
    [s] correr /nexus-sentinel primero (recomendado)
    [c] continuar de todas formas (los file:line pueden no ser exactos)
```

Si el architect elige `[c]` ? estampar en el fix `evidence_freshness: {status: stale,
sentinel_last_run: <fecha>, repo_hash_at_analysis: <git HEAD>}` (S-06). Si SENTINEL est�
fresco ? `evidence_freshness: {status: fresh, sentinel_last_run, repo_hash_at_analysis}`.
El sello viaja a `fix_log.yaml` y de ah� al prompt de CORRECT � el architect siempre
sabe contra qu� snapshot se calcularon los `file:line`. FIX es Capa K (interactiva): el
architect decide; no hay halt duro.

### P.2 � Consolidaci�n de fuentes

Cargar bugs de todas las fuentes disponibles:
- `validation_gaps.yaml` � verdict: bug | unknown
- `audit.yaml` � severity: critical | important
- Reporte directo del architect ? generar `direct_bug_id: BUG-<YYYYMMDD>-NNN`, vincular al `flow_id` m�s cercano en `operational_map.yaml`

**Deduplicaci�n:** mismo BR-ID o mismo file:line ? consolidar con `sources: [audit, validate]`.

**Deduplicaci�n de fix existente:** si ya existe entrada en `fix_log.yaml` con `br_id == X` y
`status ? {proposed, debug_pending}` ? no crear nueva, ofrecer:

```
Ya existe FIX-XXX para BR-<ID> en estado '<status>'.
  [c] continuar con ese fix existente
  [r] reemplazar con nuevo an�lisis
```

**Conflicto validate vs audit:** si un BR est� `correct` en `validation.yaml` pero `critical`
en `audit.yaml` ? flaggear y esperar respuesta del architect antes de continuar.

### P.3 � Lista consolidada + selecci�n de uno

Mostrar todos los bugs disponibles ordenados por severidad � solo como contexto para que
el architect elija. nexus-fix procesa **un bug por sesi�n**. El ciclo completo
(fix ? debug ? fix --confirm ? correct) debe completarse antes de pasar al siguiente.

```
Bugs documentados � <N> total  |  pendientes de pipeline: <N>
+------------------------------------------------------------------------------------------------+
� ID         � Severity � Problema                           � Fuente   � Estado    � Confianza  �
+------------+----------+------------------------------------+----------+-----------+------------�
� BR-185     � critical � <descripci�n>                      � audit+v  � pendiente � low ?      �
� BR-224     � critical � <descripci�n>                      � validate � en ciclo  � high       �
� BR-204     � important� <descripci�n>                      � audit    � pendiente � �          �
+------------------------------------------------------------------------------------------------+

Confianza: confianza del architect al validar esta BR en nexus-validate.
  high = "s�, lo dise�� as�" � medium = "s�, pero..." � low = "no sab�a" � � = sin dato de validate

? Un bug por sesi�n � el pipeline fix?debug?fix--confirm?correct
  se completa para cada bug antes de empezar el siguiente.

�Cu�l analizamos? (escribe el ID � critical + low confianza tiene prioridad m�xima)
```

Si el architect escribe un ID con `status: en ciclo` (fix ya propuesto, debug pendiente):
```
FIX-XXX para BR-<ID> ya est� en ciclo � status: <proposed|debug_done>.
  [c] continuar el ciclo: /nexus-debug FIX-XXX
  [r] re-analizar desde cero (descarta el fix actual)
```

### P.4 � Investigaci�n est�tica

Para el bug seleccionado:

**P.4.1 � Contexto completo**
- Archivo completo donde ocurre (o secci�n relevante)
- Archivos que dependen del componente afectado (upstream/downstream)
- BRs del mismo flow en el registry � registrar el `verification_status` de cada una:
  una BR `pending` (cualquier `pending_reason`, CORE �21.2) NO es contrato firme; al
  listarla en �BRs en riesgo� se marca �? regla no validada� (I-05)
- BRs de otros flows que referencian el mismo componente
- Findings de audit relacionados
- Captures relevantes en `.nexus/captures/` � si `_state.yaml#knowledge_captures` existe,
  filtrar por `xref` que incluya el `br_id` o `flow_id` del bug, o por keywords del
  componente; mostrar como contexto antes de formular hip�tesis

**P.4.2 � Investigaci�n externa (si aplica)**
Si el bug involucra librer�a externa, buscar comportamiento esperado en documentaci�n
oficial. El contexto interno tiene precedencia � la investigaci�n externa complementa.

**P.4.3 � An�lisis de dependencias**
Identificar BRs impactadas por el fix potencial:
- `alto` � el fix probablemente altera este comportamiento
- `medio` � el fix podr�a alterar en edge cases
- `bajo` � impacto improbable pero posible

**P.4.4 � Aplicar sombreros**
Antes de formular hip�tesis, pasar por los seis sombreros internamente:
- Blanco: �qu� dice el c�digo exactamente?
- Rojo: �qu� intuici�n genera este bug?
- Negro: kill-check **antes** de cerrar la hip�tesis � �qu� puede estar mal en la
  interpretaci�n m�s obvia? �hay contraevidencia que disuelva la causa ra�z aparente?
  (no solo enumerar riesgos: poder matar la hip�tesis aqu�, antes de formularla)
- Amarillo: �qu� beneficio produce el fix correcto?
- Verde: �hay alternativas a la causa ra�z aparente?
- Azul: �qu� nivel de confianza es honesto declarar?

**Sombrero negro y verde se muestran al architect** antes de presentar la hip�tesis.
Son los m�s cr�ticos para detectar sesgo � el architect debe poder corregirlos antes de aprobar.
Blanco, rojo, amarillo y azul permanecen internos.

Formato del bloque visible:

```
? Riesgos de esta hip�tesis:
  � <por qu� podr�a estar equivocada la causa ra�z propuesta>
  � <qu� no puede ver el an�lisis est�tico � requiere runtime para confirmar>

?? Alternativas consideradas:
  � <hip�tesis alternativa 1> � descartada porque <raz�n con evidencia>
  � <hip�tesis alternativa 2> � descartada porque <raz�n con evidencia>
  (Si no se encontraron alternativas viables: declarar expl�citamente)
```

Si el architect ve algo incorrecto en este bloque, puede pedir "investigar m�s" antes
de que se formule la hip�tesis completa. Esto evita que un error de razonamiento
se propague al fix_log.yaml con aprobaci�n formal.

### P.5 � Hip�tesis de fix

Presentar primero el bloque negro+verde (P.4.4), esperar que el architect lo lea.
Solo despu�s presentar la hip�tesis completa. Si el architect pide ajustar el
razonamiento antes de continuar, hacerlo antes de mostrar el cuadro de hip�tesis.

```
??? Hip�tesis � BR-<ID> / BUG-<ID> ?????????????????????

COMPORTAMIENTO ACTUAL:
  <qu� hace el sistema hoy>
  Evidencia: <file>:<line>  [E|I|H]

COMPORTAMIENTO ESPERADO:
  <qu� deber�a hacer>

CAUSA RA�Z:
  <por qu� ocurre � cada afirmaci�n con su nivel [E/I/H]>

CAMBIO PROPUESTO:
  <descripci�n t�cnica � qu� cambiar, d�nde, por qu�>
  Archivos a modificar: <lista>

CONFIANZA � dos m�tricas (A-07):
  causa ra�z : [E]|[I]|[H]  � m�nimo SOLO sobre las afirmaciones que sostienen la causa ra�z
  global     : [E]|[I]|[H]  � m�nimo sobre TODAS las afirmaciones (el piso honesto)
  <una afirmaci�n perif�rica [H] baja la global pero no necesariamente la causa ra�z;
   CORRECT usa root_cause_confidence para decidir si proceder>

BRs EN RIESGO:  (? = verification_status: pending � regla no validada)
  [alto]  BR-XXX � <riesgo>  [? si pending]
  [medio] BR-XXX � <riesgo>  [? si pending]
  [bajo]  BR-XXX � <riesgo>  [? si pending]

SUPUESTOS NO VERIFICADOS EST�TICAMENTE:
  - <supuesto que solo runtime puede confirmar>
  (si vac�o ? confianza [E] posible sin debug)

RECOMENDACI�N DE DEBUG:
  modo: automated | live | both
  raz�n: <por qu� ese modo para este tipo de bug>

???????????????????????????????????????????????????????
�Apruebas esta hip�tesis?
  [a] aprobar � registrar y pasar a /nexus-debug
  [m] modificar � ajustar causa ra�z o cambio propuesto
  [i] investigar m�s � hay supuestos que quiero resolver aqu�
  [s] skip debug � confirmar sin runtime (se registra la decisi�n)
  [d] descartar � este bug no se corrige ahora
```

### Phase C — Anti-Confirmation Bias (PS §2.5)

Ejecutar antes de P.6 para toda hipótesis de confianza `[E]` o `[I]` con
cualquier supuesto sin verificar o BR-en-riesgo de severity >= HIGH:

**C.1** Buscar activamente evidencia que contradiga o debilite la hipótesis formulada
— la causa raíz propuesta podría no ser la real.

**C.2** Documentar al menos 1 explicación alternativa de la causa raíz (aunque sea para
descartarla con evidencia) — alimenta el sombrero verde de P.4.4.

**C.3** Si se encuentra evidencia contradictoria:
  - Bajar el `confidence_level` y registrar la contradicción en `fix_log.yaml#hypothesis`, o
  - Revisar la hipótesis con la nueva evidencia antes de continuar.

**C.4** Registrar el resultado del check en `fix_log.yaml#hypothesis`:
```yaml
anti_bias_check: "no se encontró contraejemplo en [scope analizado]"
confidence_level: UNKNOWN | LOW | MEDIUM | HIGH
```

Si una sola fuente de evidencia sostiene la causa raíz → `confidence_level` máx: MEDIUM.
Si >=2 Cognitive Risk Indicators activos → segunda pasada adversarial obligatoria (sombrero negro).

---

### P.6 � Registro en fix_log.yaml (Modo 1)

**Schema validation antes de escribir:**
Verificar que todos los campos requeridos est�n presentes y bien formados.
Si alguno falta ? halt con diagn�stico: "Campo `<campo>` requerido para status `proposed`."

```yaml
- fix_id: FIX-<YYYYMMDD>-NNN
  br_id: BR-XXX              # null si es reporte directo
  direct_bug_id: null        # BUG-<YYYYMMDD>-NNN si es reporte directo
  flow_id: <flow vinculado>
  source: validate | audit | direct | code_review
  finding_id: null         # CR-N si proviene de nexus-code-review fix_package (para nexus-rpe reconciliation)
  status: proposed
  knowledge_freshness: fresh | stale

  hypothesis:
    root_cause: "<causa ra�z>"
    evidence:
      - file: "path/file.py"
        line: 42
        detail: "<qu� muestra>"
        confidence: E | I | H
    proposed_change:
      description: "<qu� cambiar�a>"
      files_affected: []
      brs_at_risk:
        - br_id: BR-XXX
          impact: alto | medio | bajo
    unverified_assumptions: []
    global_confidence: E | I | H
    debug_recommendation: automated | live | both
    debug_reason: "<raz�n>"

  debug_skipped: false
  architect_approved: true
  generated_at: <timestamp>
```

Actualizar `_state.yaml#knowledge_layer.fix`:
- `status`: `not_started` ? `has_pending`
- `progress.proposed`: incrementar en 1

Actualizar `validation.yaml` si existe anotaci�n para este `br_id`:
- Agregar: `pending_fix: true`, `linked_fix: <fix_id>`, `fix_proposed_at: <timestamp>`

**Terminar Modo 1 con:**

```
--- FIX-<ID> registrado ---------------------------------
  Status: proposed
  Confianza: [<nivel>]
  Supuestos sin verificar: <N>

  Siguiente paso: /nexus-debug FIX-<ID> --mode <recommended>
---------------------------------------------------------
```

---

## MODO 2 � Confirmaci�n post-debug

### P.7 � Cargar y validar estado

1. Leer `fix_log.yaml`. Buscar `fix_id`. No encontrada ? halt con diagn�stico claro.
2. **Schema validation del estado esperado:**

```
Status actual: <status>

Si status == proposed (sin debug):
  ? Este fix no pas� por nexus-debug.
  Opciones:
    [d] correr /nexus-debug FIX-<ID> primero (recomendado)
    [s] continuar igual � registrar como debug_skipped

Si status == confirmed | applied | verified:
  ? Este fix ya fue confirmado el <fecha>.
  �Quieres re-analizar con nueva evidencia? [s/n]

Si status == debug_done ? continuar normalmente.
```

### P.8 � S�ntesis de evidencia

Leer ambas secciones de `fix_log.yaml#FIX-<ID>`:
- `hypothesis` � lo que el an�lisis est�tico produjo (Modo 1)
- `debug` � lo que nexus-debug produjo (runtime)

Cruzar y determinar outcome:

**a) Confirmada** � la evidencia de runtime valida la causa ra�z est�tica.
- Upgradeaa confianza a `[E]` (evidencia de dos fuentes independientes)
- Sella alcance con los archivos originales

**b) Expandida** � debug encontr� archivos adicionales comprometidos o m�s BRs en riesgo.
- Mantiene la causa ra�z original
- Agrega `additional_files_compromised` al alcance
- Actualiza `brs_at_risk` con los nuevos hallazgos

**c) Corregida** � la causa ra�z real es diferente de lo que el an�lisis est�tico sugiri�.
- Reformula causa ra�z desde la evidencia de runtime
- Genera `risks_discarded`: lista de `brs_at_risk` del Modo 1 que ya no aplican
- Confianza `[E]` si la evidencia de runtime es directa

### P.9 � Propuesta de confirmaci�n

```
??? Confirmaci�n � FIX-<ID> ????????????????????????????

OUTCOME: <confirmed | expanded | corrected>

CAUSA RA�Z FINAL:
  <causa ra�z � actualizada si outcome == corrected>
  Confianza: [E] � est�tico + runtime

ALCANCE FINAL:
  Archivos: <N total>
    <lista de todos los archivos, incluyendo los de debug>
  BRs en riesgo: <N total>
    <lista actualizada>

[Si corrected]:
RIESGOS DESCARTADOS (del an�lisis est�tico):
  - BR-XXX: <por qu� ya no aplica>

SUPUESTOS RESUELTOS POR DEBUG:
  - <supuesto original> ? <qu� confirm� debug>

???????????????????????????????????????????????????????
�Apruebas esta confirmaci�n?
  [a] aprobar � sellar como confirmed, proceder a /nexus-correct
  [m] modificar � ajustar alcance o causa ra�z
  [r] rechazar � descartar este fix
```

### P.10 � Actualizar fix_log.yaml (Modo 2)

**Schema validation antes de escribir:**
Verificar que `debug` section existe con campos requeridos.
Si falta ? halt: "fix_log.yaml#FIX-<ID>.debug incompleto � �nexus-debug complet� su ejecuci�n?"

```yaml
# Agregar a la entrada existente:
  confirmation:
    outcome: confirmed | expanded | corrected
    root_cause_final: "<causa ra�z sellada>"
    confidence_final: E | I | H
    evidence_sources: [static, runtime]  # o [static] si debug fue skipped
    additional_files_compromised: []
    additional_brs_at_risk: []
    risks_discarded: []                  # solo si outcome == corrected
    assumptions_resolved: []
    final_scope:
      files: []
      brs: []
    confirmed_at: <timestamp>
  status: confirmed
```

Actualizar `_state.yaml#knowledge_layer.fix.progress.confirmed`: incrementar en 1.

**Terminar Modo 2 con:**

```
--- FIX-<ID> confirmado ----------------------------------
  Outcome: <confirmed | expanded | corrected>
  Confianza final: [E]
  Alcance: <N archivos, N BRs>

  Siguiente paso: /nexus-correct FIX-<ID>
----------------------------------------------------------
```

---

## P.11 � Resumen de sesi�n

```
--- NEXUS-FIX sesi�n completa --------------------------
  Modo: <Modo 1 | Modo 2>
  Bugs procesados:    <N>
  Propuestos:         <N>
  Confirmados:        <N>
  Descartados:        <N>
  Debug skipped:      <N>
--------------------------------------------------------
```

---

## Lo que NEXUS-FIX NO hace

- No genera instrucci�n de implementaci�n � eso es nexus-correct.
- No corre tests ni accede a runtime � eso es nexus-debug.
- No avanza autom�ticamente a debug ni a correct � el architect decide.
- No toca registry ni validation.yaml excepto para marcar `pending_fix` y `linked_fix`.
- No modifica c�digo.

---

## Tarjeta de Skill (CORE �22)

```
+- NEXUS-FIX  �  outcome: <status> -----------------------------+
� 1. �QU� HICE?   <Modo 1: hip�tesis | Modo 2: confirmaci�n>     �
� 2. �C�MO S� QUE EST� BIEN?                                      �
�    ? hip�tesis aprobada por architect                          �
�    ? sombreros aplicados antes de formular                     �
�    ? BRs en riesgo identificadas                               �
�    ? schema validation antes de escribir fix_log.yaml          �
� 3. �QU� NO S�?   supuestos sin verificar � debug pendiente     �
� 4. EVIDENCIA   .nexus/fix_log.yaml                             �
� 5. �QU� SIGUE?   /nexus-debug FIX-<ID> | /nexus-correct FIX-<ID> �
+------------------------------------------------------------------+
```

## Compliance

- [x] Gate de Sentinel antes de investigaci�n.
- [x] Hip�tesis expl�cita con [E]/[I]/[H] por afirmaci�n antes de cualquier propuesta.
- [x] Sombreros aplicados internamente antes de formular hip�tesis.
- [x] Architect sign-off obligatorio � nunca autom�tico.
- [x] Schema validation de fix_log.yaml antes de cada escritura.
- [x] Rutas de recuperaci�n para status inesperado en Modo 2.
- [x] `--skip-debug` registra la decisi�n expl�citamente � nunca silencioso.
- [x] Project Isolation � opera sobre .nexus/ del proyecto activo.
