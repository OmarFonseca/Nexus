---
name: nexus-validate
description: >
  NEXUS Capa K � capa normativa. Valida si el comportamiento documentado
  en el registry fue una decisi�n consciente del architect o emergi� sin
  ser dise�ado. Convierte BRs descriptivas en BRs anotadas con intenci�n.
  Pre-clasifica BRs en Tier 1 (se�ales detectadas) y Tier 2 (sin se�ales detectables)
  para que el architect pueda priorizar su tiempo. Modo incremental: solo
  re-valida BRs cuyo c�digo cambi� desde la �ltima sesi�n.
  Trigger con "/nexus-validate", "/nexus-validate --flow <slug>",
  "/nexus-validate --tier1-only", "/nexus-validate --incremental", o cuando
  el architect pregunta "�esto es correcto?", "�deber�a funcionar as�?",
  "valida el registry", "revisa el comportamiento de X". Requiere registry
  done. Opcional y resumible � no bloquea el pipeline principal.
---

# NEXUS-VALIDATE � Capa K

## Prop�sito

NEXUS-EXTRACT documenta lo que el sistema *hace*.
NEXUS-VALIDATE pregunta si el architect *decidi�* que lo hiciera.

La distinci�n es cr�tica: un sistema puede comportarse de forma consistente
y seguir siendo incorrecto. Los bugs m�s peligrosos son los que nadie sabe
que existen � el sistema los adquiri� sin que nadie los dise�ara.

La pregunta central de este skill NO es "�est� bien?".
Es **"�lo decidiste t�?"**

La fricci�n cognitiva del architect � la duda, el "no recuerdo", el "no
sab�a que hac�a esto" � es la se�al real. Ah� viven los bugs.

## nexus_contract (Capa K � CORE �7.1)

```yaml
nexus_core_version: 1.18.0
skill_name: nexus-validate
layer: K
runtime_mode: interactive
requires: [nexus-registry]
produces: [.nexus/validation.yaml, .nexus/validation_gaps.yaml, _state.yaml#knowledge_layer.validate]
inputs:
  flow: {required: false}
  brs: {required: false}         # lista de BR-IDs separados por espacio � G7 batch mode
  resume: {required: false}
  incremental: {required: false}
  tier1_only: {required: false}
  verify: {required: false}      # BR-ID para verificaci�n r�pida (�4.2)
preconditions: [registry_status_done, br_source_is_nexus_registry, sentinel_freshness: {threshold_hours: 48, on_stale: degrade}]
registry_load_strategy:
  always: [blast_radius:system_wide, invariants]
  scoped_by_flow: true          # carga BRs del flow activo en validaci�n
  full_load_threshold: 100      # si total BRs < 100 ? carga completa
scope_limits:
  no_code_modification: true
  no_registry_modification: true                # registry BRs permanecen frozen
  no_runtime_execution: true
  no_architect_verified_self_assignment: true   # VALIDATE solo asigna via [v] expl�cito � nunca en silencio
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

## Inputs

```
/nexus-validate                            # pre-clasifica y valida en orden de riesgo
/nexus-validate --flow <slug>              # valida un flow espec�fico
/nexus-validate --brs BR-001 BR-002 BR-003 # valida BRs espec�ficos � G7 (ej: post-CICLO)
/nexus-validate --resume                   # contin�a sesi�n interrumpida
/nexus-validate --incremental              # solo BRs con c�digo cambiado + nunca validadas
/nexus-validate --tier1-only               # solo BRs con se�ales de riesgo (sesi�n corta)
/nexus-validate --verify <BR-ID>           # verifica un BR espec�fico contra evidencia real (�4.2)
```

## P.0 � Header de ejecuci�n

Al iniciar, mostrar:

```
====================================================
    NEXUS-VALIDATE  |  Capa K � normativa
    proyecto : <id>  |  run: iniciando
====================================================
```

## P.0.5 � Gate de precondici�n (auto-enforced)

PREPARE no orquesta a VALIDATE � sus precondiciones se verifican aqu�, antes de
cualquier trabajo:

1. Leer `_state.yaml#pipeline.registry.status`. Si `!= done` ? halt `registry_not_done`
   con la lista de lo que falta. (Un `registry` no-`done` significa que las BRs aun no
   son contrato firme: VALIDATE no valida intencion sobre reglas sin congelar.)
2. Resolver el artefacto de BRs: `<repo>/.nexus/registry/business_rules.yaml`. Verificar
   su header (CORE �5): `artifact_type` de registry, `nexus_core_version` presente,
   `created_by: nexus-registry`. Si no lo es � o el archivo est� fuera de
   `.nexus/registry/` � ? halt `br_source_not_nexus_registry`. VALIDATE valida el
   registry de NEXUS, nunca BRs de otra procedencia (p.ej. un archivo `.aegis/`).
3. Registrar la procedencia en `_state.yaml#knowledge_layer.validate.brs_source:
   {artifact_path, produced_by, nexus_core_version, registry_run_hash}` � con backup de
   `_state.yaml` antes de escribir (CORE �17).

## P.1 � Cargar estado y computar delta

**P.1.1 � Cargar artifacts base.**
Leer `.nexus/_state.yaml` y `.nexus/registry/business_rules.yaml` � esta �ltima es la
fuente de las BRs a validar (frozen, `br_id` estable `BR-NNN`). `.nexus/flows.yaml` se
lee **solo como contexto**: la descripci�n en lenguaje de negocio de cada flow (P.2,
P.3.1). Las BRs NO se toman de `flows.yaml` � ah� son `BR_CANDIDATE_*` descriptivas;
VALIDATE valida las **frozen del registry** (prescriptivas), agrupadas por su
`ownership.owner_flow`.

**P.1.2 � �ndices de audit.**
Si existe `.nexus/audit.yaml`, construir dos �ndices (mismo mecanismo que
nexus-registry P.6) � filtrar findings con `severity ? {blocker, critical}`:

- `audit_critical_by_flow: {flow_slug: [{finding_id, severity, dimension, title}]}`
  � extraer flow slugs de `affected_units[]` con prefijo `FLOW:` (strip prefijo).
- `audit_critical_by_file: {filepath: [{finding_id, severity, dimension, title}]}`
  � extraer `finding.evidence[].file` de cada finding cr�tico.

Si `audit.yaml` no existe ? continuar sin �ndice, P.3.3b no mostrar� contexto.
Este �ndice se usa SOLO post-respuesta � nunca antes de que el architect conteste.

**P.1.3 � Delta computation (modo incremental).**
Si existe `.nexus/validation.yaml` con sesi�n previa:

El check es por **flow completo**, no por BR individual. Si cualquier archivo del
flow cambi�, todas las BRs del flow requieren re-validaci�n � las dependencias
cruzadas entre archivos no est�n declaradas en las evidencias individuales.

Por cada flow (agrupando las BRs del registry por su `ownership.owner_flow`):
1. Recolectar todos los archivos �nicos en `evidence[].file` de CUALQUIER BR del flow
   ? `flow_files[]`.
2. Obtener `validated_at_min`: la fecha de validaci�n m�s antigua entre todas las BRs
   del flow que tienen verdict `correct` o `correct_with_note` en validation.yaml.
3. Leer `.nexus/coverage_ledger.yaml`. Para cada archivo en `flow_files[]`, verificar
   si `last_modified > validated_at_min`.
4. Si **cualquier** archivo del flow tiene `last_modified > validated_at_min`
   ? marcar TODAS las BRs del flow como `delta_status: changed`.
   Si ning�n archivo cambi� ? marcar las BRs con verdict previo correcto como
   `delta_status: clean`.
5. Si coverage_ledger no existe o Sentinel no corri� en m�s de 48h ?
   advertir: `? Sentinel stale � tratando todos los flows como delta_changed` y
   proceder conservadoramente (re-validar todo).

Clasificaci�n resultante por BR:
- `delta_clean`: flow sin cambios + verdict previo correcto ? diferible a Tier 2
- `delta_changed`: cualquier archivo del flow cambi� ? re-validar siempre
- `never_validated`: sin registro previo ? validar siempre

Con `--incremental`: el scope se limita a `delta_changed` + `never_validated`.
Las BRs `delta_clean` se omiten completamente y se reportan como "vigentes sin cambios".

Sin `--incremental` (default): las BRs `delta_clean` van a Tier 2 autom�ticamente.
El architect puede optar por revisarlas, pero el sistema no las prioriza.

**P.1.4 � Sesi�n previa sin delta.**
Si existe sesi�n previa y el architect corre sin `--resume` ni `--incremental`:
```
Sesi�n anterior encontrada: <fecha> � <N>/<total> BRs validadas
  delta_clean:   <N> BRs (c�digo sin cambios, validaci�n vigente)
  delta_changed: <N> BRs (c�digo cambi� � requieren re-validaci�n)
  pendientes:    <N> BRs (nunca validadas)

Opciones:
  [c] continuar   � retomar desde BR-<siguiente> (modo anterior)
  [i] incremental � solo delta_changed + pendientes (<N> BRs, ~<X>h)
  [r] reiniciar   � borrar todo el progreso y empezar desde cero
                    ? Esto eliminar� N anotaciones de sesi�n. �Confirmar? [s/n]
```

Si `--resume` ? continuar directamente sin preguntar.
Si `--resume` y no hay sesi�n previa ? informar y ofrecer iniciar desde cero.

## P.1b � Pre-clasificaci�n Tier 1 / Tier 2

Despu�s de computar el delta, clasificar cada BR que requiere validaci�n
(`delta_changed` + `never_validated`) en dos tiers:

**Tier 1 � se�ales de riesgo** (cualquiera de estas condiciones):
- Tiene audit flags en `audit_critical_by_flow` o `audit_critical_by_file`
- Origen en extract: `CONDICIONAL` o `HIPOTESIS`
- `severity: critical` o `severity: important` en registry
- `blast_radius: high` o `blast_radius: system_wide`
- `cross_flow_presence >= 2` con comportamiento divergente entre flows
- Flow tiene `pending_completion` items activos en _state.yaml
- `delta_status: changed` (c�digo modificado � el comportamiento puede haber mutado)
- `verification_status: pending` en el registro � cualquier `pending_reason`
  (`condicional_flag � audit_finding � dispatch_unconfirmed � coverage_insufficient`,
  CORE �21.2): REGISTRY no la pudo congelar como contrato firme

**Tier 2 � sin se�ales detectables de riesgo** (todo lo dem�s):
- EXPLICITA + sin audit flags + severity low/medium + blast_radius bajo
- Nota: Tier 2 puede contener bugs que las se�ales no capturan. La revisi�n
  detallada y el ejemplo concreto son los que los detectan � no las se�ales
  del pipeline. Diferir Tier 2 es una decisi�n consciente, no una garant�a.

Mostrar resumen de pre-clasificaci�n antes de cualquier pregunta:

```
----------------------------------------------------
  Pre-clasificaci�n � <proyecto_id>
----------------------------------------------------
  delta_clean   : <N> BRs  ?  vigentes, c�digo sin cambios (omitidas)
  -------------------------------------------------
  TIER 1        : <N> BRs  ?  se�ales detectadas    (~<X>h)
  TIER 2        : <N> BRs  ?  sin se�ales detectadas (~<Y>h)
  -------------------------------------------------
  TOTAL activo  : <N> BRs  ?  estimado completo     (~<Z>h)

  Estimaci�n: ~1.5�5 min/BR seg�n complejidad del flow.

  Se�ales de riesgo detectadas en Tier 1:
    � <N> BRs con audit flags critical/important
    � <N> BRs con origen CONDICIONAL
    � <N> BRs con severity critical/important
    � <N> BRs con c�digo cambiado desde �ltima sesi�n

�C�mo quieres proceder?
  [1] Solo Tier 1  � <N> BRs � ~<X>h  (recomendado si el tiempo es limitado)
  [2] Tier 1 + 2  � <N> BRs � ~<Z>h  (cobertura completa)
  [f] Flow espec�fico � elegir por n�mero o slug
----------------------------------------------------
```

La elecci�n del architect se registra en `_state.yaml#knowledge_layer.validate`
como `session_scope` para referencia futura. Si elige solo Tier 1, el cierre de
sesi�n reportar� expl�citamente cu�ntas BRs de Tier 2 quedaron pendientes � sin
falsa sensaci�n de cobertura completa.

## P.2 � Selecci�n de scope y orden de flows

**`--brs <list>` (G7 � batch mode).** Si se provee `--brs BR-001 BR-002 ...`:
- Resolver cada BR-ID contra `registry/business_rules.yaml`. BR no encontrado ? warning y skip.
- Mostrar encabezado breve: `? Batch mode: <N> BRs espec�ficos � generado por work order`
- Saltar P.1b (no pre-clasificaci�n completa) y P.2 (no tabla de flows); ir directamente a P.3 por cada BR en el orden provisto.
- Al terminar: resumen compacto (P.4 abreviado) + Tarjeta. No reportar tier2_pending � el scope fue expl�cito.
- El progreso se persiste normalmente en validation.yaml para `--resume`.

Si `--flow <slug>` ? validar solo ese flow, saltar al P.3.

Si no ? despu�s de P.1b, mostrar tabla de flows ordenada dentro del scope elegido.
El architect puede no conocer los flows � nunca asumir que los conoce.

Construir la tabla agrupando las BRs del registry por `ownership.owner_flow`; la
columna ��Qu� hace?� se deriva del `flows.yaml` (contexto en lenguaje de negocio).
Ordenada por:
1. Criticidad: chassis ? variations ? independent
2. Dentro de cada grupo: Tier 1 BRs descendente (m�s se�ales de riesgo primero)
3. Dentro del mismo tier: n�mero de BRs descendente

La tabla incluye una columna `T1` mostrando cu�ntas BRs de Tier 1 tiene cada flow,
para que el architect vea visualmente d�nde concentrar atenci�n:

```
Flows en scope � <N> flows � <N> BRs activas:
+--------------------------------------------------------------------------------------+
�  # � Flow                         � Kind        � BRs  � T1 � �Qu� hace?             �
+----+------------------------------+-------------+------+----+------------------------�
�  1 � request_pipeline_ask         � chassis     �  30  �  8 � <1 l�nea en lenguaje   �
�  2 � request_action_execution_r2  � variation   �  19  �  5 �  natural � qu� hace    �
�  3 � request_discovery            � variation   �  20  �  2 �  este flow para el     �
�  4 � ...                          � ...         � ...  � .. �  usuario final>        �
+--------------------------------------------------------------------------------------+

Sesi�n anterior : <fecha | "ninguna">
BRs validadas   : <N>/<total> (<N> delta_clean vigentes)
Scope actual    : <Tier 1 only | Tier 1+2 | flow espec�fico>

Orden sugerido: 1 ? 2 ? 3 ? ... (flows con m�s T1 primero)
�Empezamos por el orden sugerido, o prefieres otro flow?
(escribe el n�mero o el slug)
```

La columna "�Qu� hace?" es obligatoria � es la que orienta al architect
que no conoce el proyecto. Derivar de las BRs del flow, en lenguaje
de negocio, sin nombres de funciones.

La columna `T1` es el indicador de concentraci�n de riesgo por flow. Un flow con
T1=0 en modo Tier 1 only simplemente no aparece en la tabla � no hay nada que revisar.

## P.3 � Sesi�n de validaci�n por flujo

Para cada flow, ejecutar:

### P.3.1 � Contexto del flujo

Antes de las preguntas, presentar una s�ntesis del flujo. Si el flow tiene BRs
de Tier 1, mostrar aqu� el contador de se�ales � sin identificar cu�les BRs
espec�ficas son Tier 1. El architect sabe que debe estar atento, pero no sabe
cu�l BR es la marcada hasta que la lee. Esto orienta sin crear framing effect
pregunta a pregunta:

```
??? Validando: <flow_slug> (<endpoint>) ???
<N> BRs � flow_kind: <kind>
[Si hay Tier 1]: ? <N> BRs con se�ales de riesgo en este flow

Comportamiento general:
<2-3 l�neas describiendo qu� hace este flow en lenguaje de negocio,
no t�cnico. Qu� recibe, qu� decide, qu� produce.>
```

El contador `?` se omite si todas las BRs del flow son Tier 2 � no hay se�al
que comunicar. Nunca revelar cu�les BRs espec�ficas son Tier 1 antes de presentarlas.

### P.3.2 � Pregunta por BR

Para cada BR del flow, presentar en formato limpio sin indicar si es Tier 1 o Tier 2.
La pregunta es siempre "�lo decidiste t�?" � sin framing previo que ancle la respuesta:

```
BR-<ID> � <severity>
---------------------------------------------
El sistema: <descripci�n de la BR en lenguaje natural, una oraci�n>
Ejemplo:    <situaci�n concreta � qu� dir�a/har�a el usuario y qu�
             responde/hace el sistema. Una l�nea, sin tecnicismos.
             Ej: "Usuario dice 'olv�dalo' con un comando activo ?
                  sistema descarta el comando y confirma con 'Entendido'.">
Evidencia:  <file>:<line>

�Lo decidiste t�?
  [s] s� � lo dise�� as�
  [v] verificado � lo dise�� as� Y lo confirm� contra evidencia real (tests, logs, producci�n)
  [p] s�, pero � lo dise�� as�, aunque matizar�a algo o tiene contexto importante
  [n] no � el sistema no deber�a hacer esto
  [?] no sab�a � no sab�a que el sistema hac�a esto
  [x] saltar � revisar despu�s
```

`[v]` es la opci�n de m�s peso: "s� + evidencia externa." No es suficiente recordar
haberlo dise�ado � implica haberlo comprobado. Ver CORE �4.2.

La raz�n de por qu� la BR es Tier 1 se revela en P.3.3b (post-respuesta), como
contexto adicional � nunca antes. Esto preserva la fricci�n cognitiva pura que
es el mecanismo de detecci�n de validate.

**Importante:** Tanto la descripci�n como el ejemplo deben estar en lenguaje
de negocio, no t�cnico. El ejemplo es clave � hace tangible algo que en
abstracto puede parecer correcto aunque no lo sea. No mencionar nombres de
funciones ni variables a menos que sean esenciales para entender el
comportamiento. El architect valida intenci�n, no c�digo.

### P.3.3 � Captura de intenci�n correcta

Si la respuesta es `v` (verificado � CORE �4.2):

```
�Contra qu� lo verificaste? (una l�nea � ej: "tests de integraci�n suite X",
"logs de producci�n 2026-05-20", "especificaci�n firmada v2.1", "lo reproduje en staging")
```

Guardar como `architect_verified_note`. Escribir en la anotaci�n:
`architect_verified: true`, `architect_verified_at: <timestamp>`. Agregar BR-ID al
`_state.yaml#knowledge_layer.validate.architect_verified_brs[]`. Este es el �nico
camino leg�timo para que un BR obtenga `architect_verified: true` (CORE �4.2).

Si la respuesta es `n` (no) o `?` (no sab�a):

```
�Qu� deber�a hacer el sistema aqu�?
(describe el comportamiento esperado, o escribe "investigar" si no est�s seguro)
```

Guardar la respuesta como `intended_behavior` en la anotaci�n.

Si la respuesta es `p` (s�, pero):

```
�Qu� matiz o contexto es importante recordar sobre esta decisi�n?
(puede ser: "funcionaba as� antes pero ya cambi�", "es intencional pero
fr�gil", "depende de X condici�n que no siempre se cumple", etc.)
```

Guardar como `architect_note`.

### P.3.3b � Contexto post-respuesta (audit + se�al de Tier 1)

Despu�s de guardar cualquier respuesta, mostrar en este orden:

**Primero � se�al de Tier 1 (si aplica):**
Si la BR era Tier 1, revelar aqu� la raz�n � despu�s de que el architect respondi�,
no antes. Esto cierra el loop de transparencia sin haber contaminado la respuesta:
```
?  Esta BR fue clasificada Tier 1: <raz�n>
   (ej: "origen CONDICIONAL", "audit flag AF-001 critical", "c�digo cambiado")
```
Si era Tier 2 ? omitir este bloque completamente.

**Segundo � contexto de audit (si aplica):**
Verificar los �ndices `audit_critical_by_flow` y `audit_critical_by_file` para
esta BR (mismo lookup dual: flow_slug + evidence files).
Si hay findings blocker/critical que la afectan, mostrar contexto adaptado al verdict:

**Para `s` o `p` (intencional):**
```
?  Contexto adicional � Audit encontr�:
   [<severity>] <t�tulo del finding>  �  dimensi�n: <dimension>
   Evidencia: <file>:<line>

   Tu respuesta ya fue registrada. �Quieres agregar una nota sobre este riesgo?
   [s] s� � agregar nota  [n] no � continuar
```
Si elige `s`: solicitar nota y appendar a `architect_note`.

**Para `n` o `?` (bug / desconocido):**
```
?  Audit tambi�n detect� esto:
   [<severity>] <t�tulo del finding>  �  dimensi�n: <dimension>
   Evidencia: <file>:<line>
   ? Quedar� en validation_gaps.yaml para nexus-fix.
```
No se pregunta nada � es informaci�n confirmatoria. Continuar autom�ticamente.

Si no hay �ndice (audit.yaml no existe) ? omitir P.3.3b completamente.

### P.3.4 � Resumibilidad y persistencia de estado

Despu�s de cada respuesta, escribir inmediatamente a `.nexus/validation.yaml`.
No acumular en memoria � si la sesi�n se interrumpe, el progreso se conserva.

Simult�neamente, actualizar `_state.yaml#knowledge_layer.validate.progress`:
- `brs_validated`: incrementar en 1
- `brs_delta_clean`: total de BRs omitidas por delta_clean en esta sesi�n
- `brs_tier1_reviewed`: incrementar cuando la BR era Tier 1
- `brs_tier2_reviewed`: incrementar cuando la BR era Tier 2
- `flows_complete`: agregar el slug cuando se termina un flow completo
- `flows_pending`: remover el slug cuando se termina
- `session_scope`: registrar si fue tier1_only, full, o incremental

Si el verdict fue `v` (verificado): agregar BR-ID a
`_state.yaml#knowledge_layer.validate.architect_verified_brs[]` (lista append � no
duplicar si ya est�; si ya exist�a de sesi�n anterior y el BR no fue stalado, mantenerlo).
Este �ndice es la fuente que ENTRYPOINT y SENTINEL consultan para `architect_verified`
(CORE �4.2).

Si el architect sale y vuelve, `/nexus-validate --resume` retoma exactamente
desde la siguiente BR sin validar. Nunca repite BRs ya respondidas.
Al resumir, recalcular delta_clean con el estado actual del ledger � una BR
que era delta_clean antes puede ser delta_changed si el c�digo cambi� entre sesiones.

## P.4 � Resumen de flujo

Al terminar cada flow:

```
--- <flow_slug> completado ----------------------------
  ? correctas:   <N> BRs
  ~ con nota:    <N> BRs (s�, pero)
  ? bugs:        <N> BRs
  ? desconocidas: <N> BRs
  ? saltadas:    <N> BRs

[Si hay bugs o desconocidas]
Hallazgos de este flow:
  BR-<ID>: <descripci�n corta del bug/desconocido>
  BR-<ID>: ...
------------------------------------------------------
�Continuar con el siguiente flow o pausar?
```

## P.5 � Cierre de sesi�n

Al terminar todos los flows o cuando el architect decide pausar:

```
--- Sesi�n de validaci�n <fecha> ----------------------
  Scope         : <tier1_only | full | incremental>
  Validadas     : <N> BRs revisadas en esta sesi�n
  Delta clean   : <N> BRs omitidas (c�digo sin cambios, validaci�n vigente)
  Total cubierto: <N>/<total> BRs con validaci�n vigente

  Resultado de esta sesi�n:
  ? <N> BRs confirmadas como intencionales
  ~ <N> BRs con notas del architect
  ? <N> bugs encontrados
  ? <N> comportamientos desconocidos
  ? <N> BRs pendientes (saltadas o sin revisar)

  Tier 1 revisadas: <N>/<N_tier1> � <N> pendientes de Tier 1
  Tier 2 revisadas: <N>/<N_tier2> � <N> pendientes de Tier 2

[Si quedan BRs Tier 1 sin revisar]
? Hay <N> BRs de Tier 1 sin revisar � tienen se�ales de riesgo pendientes.

[Si hay bugs o desconocidos]
Gap report generado: .nexus/validation_gaps.yaml
--------------------------------------------------------
```

Si el architect solo complet� Tier 1, el cierre es expl�cito sobre qu� NO revis�:
nunca sugerir cobertura completa cuando Tier 2 est� pendiente.

## P.6 � Gap report

Si hay bugs (`n`) o desconocidos (`?`), generar `.nexus/validation_gaps.yaml`:

```yaml
generated_at: <timestamp>
project_id: <id>
gaps:
  - br_id: BR-XXX
    flow: <slug>
    status: bug | unknown
    current_behavior: <descripci�n de lo que hace>
    intended_behavior: <lo que dijo el architect, o "pendiente investigaci�n">
    evidence: <file>:<line>
    severity: <del registry>
```

Este archivo es el input para decisiones de fix � no el registry general.

## Estructura de .nexus/validation.yaml

```yaml
validation_session:
  started_at: <timestamp>
  last_updated: <timestamp>
  session_scope: full | tier1_only | incremental | flow_specific
  progress:
    flows_complete: [<slug>, ...]
    flows_pending: [<slug>, ...]
    brs_validated: <N>
    brs_total: <N>
    brs_delta_clean: <N>        # omitidas por c�digo sin cambios
    brs_tier1_reviewed: <N>
    brs_tier2_reviewed: <N>
    tier1_pending: <N>          # Tier 1 sin revisar � si > 0, cobertura incompleta
    tier2_pending: <N>

annotations:
  - br_id: BR-001
    flow: <slug>
    tier: 1 | 2                 # clasificaci�n en esta sesi�n
    tier1_reason: "<se�al espec�fica si tier=1>"  # ej: "audit flag AF-001"
    delta_status: changed | clean | never_validated
    verdict: correct | correct_with_note | verified | bug | unknown | skipped
    architect_note: "<texto opcional>"
    intended_behavior: "<texto si verdict=bug|unknown>"
    validated_at: <timestamp>
    architect_verified: <bool>                  # true solo si verdict=verified (�4.2)
    architect_verified_at: <timestamp>          # timestamp del [v]
    architect_verified_note: "<contra qu�>"     # evidencia externa usada
```

## Phase C — Anti-Confirmation Bias (PS §2.5)

Ejecutar antes de reportar cualquier hallazgo con severity ≥ HIGH:

**C.1** Buscar activamente evidencia que contradiga o debilite el hallazgo.

**C.2** Documentar al menos 1 explicación alternativa (aunque sea para descartarla).

**C.3** Si se encuentra evidencia contradictoria:
  - Bajar `confidence_level` y documentar la contradicción, o
  - Revisar el hallazgo con la nueva evidencia.

**C.4** Registrar:
```
anti_bias_check: "no se encontró contraejemplo en [scope analizado]"
confidence_level: UNKNOWN | LOW | MEDIUM | HIGH
```

Si >=2 Cognitive Risk Indicators activos → segunda pasada adversarial (sombrero negro).

---

## Tarjeta de Skill (CORE �22)

Al terminar � en cualquier outcome � VALIDATE rinde:

```
+- NEXUS-VALIDATE  �  outcome: <status> -------------------------+
� 1. �QU� HICE?   Revis� <N> BRs � <N> delta_clean omitidas.     �
�    Scope: <tier1_only|full|incremental> � Tier1: <N>/<N>        �
� 2. �C�MO S� QUE EST� BIEN?                                      �
�    ? todas las respuestas registradas en validation.yaml       �
�    ? delta_clean verificadas contra coverage_ledger            �
�    ? gaps escritos en validation_gaps.yaml                     �
�    ? tier1_pending = <N> (expl�cito si > 0)                    �
� 3. �QU� NO S�?   Tier 2 pendiente � BRs saltadas              �
� 4. EVIDENCIA   .nexus/validation.yaml                          �
� 5. �QU� SIGUE?   revisar gaps � decidir fixes � /nexus-audit   �
+-----------------------------------------------------------------+
```

## Bloque "Siguiente acci�n" (post-Tarjeta)

```
--- Siguiente acci�n ----------------------------------------------
Validaci�n: <N>/<total> BRs � <N> bugs � <N> desconocidos

[Si hay gaps]
  ? Revisar .nexus/validation_gaps.yaml
  ? Decidir por cada gap: fix � defer � accept_risk
  ? Cuando est�s listo para corregir: salir de modo comprensi�n

[Si validaci�n completa sin gaps]
  ? Sistema validado. El registry refleja intenci�n confirmada.
  ? /nexus-sentinel  (monitoreo de drift, opcional)
-------------------------------------------------------------------
```

## Lo que VALIDATE NO hace

- No modifica el registry. Las BRs documentadas no cambian.
- No ejecuta c�digo ni verifica comportamiento en runtime.
- No toma decisiones de fix � eso es responsabilidad del architect.
- No reemplaza tests � la validaci�n es de intenci�n, no de ejecuci�n.
- No auto-aprueba BRs en silencio � delta_clean se omite expl�citamente
  y se reporta como "omitida por c�digo sin cambios", nunca como "aprobada".
- No sugiere cobertura completa cuando Tier 2 est� pendiente.

## Compliance

- [x] Opcional � no bloquea el pipeline principal.
- [x] Resumible � escribe a disco despu�s de cada respuesta.
- [x] No modifica registry ni flows � solo anota.
- [x] Pre-clasificaci�n Tier 1/Tier 2 siempre visible � sin falsa cobertura.
- [x] Delta computation referencia coverage_ledger � fallback conservador si stale.
- [x] delta_clean reportado expl�citamente, nunca silencioso.
- [x] Project Isolation � `.nexus/` del proyecto activo.
