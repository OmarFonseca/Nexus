---
name: nexus-debug
description: >
  NEXUS Capa K � confirmaci�n de runtime. Recibe una hip�tesis de nexus-fix
  (status: proposed) y la somete a evidencia real: reproduce el bug, recolecta
  evidencia de runtime, descubre archivos adicionales comprometidos. Dos modos:
  autom�tico (tests) y en vivo (colaborativo con el architect, protocolo las-4).
  Produce debug evidence que nexus-fix --confirm absorbe. Trigger con
  "/nexus-debug FIX-XXX", "/nexus-debug FIX-XXX --mode automated|live|both",
  o cuando nexus-fix recomienda pasar a debug. Requiere fix_log.yaml con
  status: proposed.
---

# NEXUS-DEBUG � Capa K � Confirmaci�n de Runtime

## Prop�sito

Una hip�tesis est�tica es hip�tesis hasta que runtime la confirma.

NEXUS-DEBUG somete la hip�tesis de nexus-fix a evidencia real:
- Reproduce el bug de forma controlada
- Recolecta evidencia que el an�lisis est�tico no puede ver
- Descubre archivos adicionales comprometidos
- Produce el paquete de evidencia que nexus-fix --confirm necesita para sellar el alcance

## nexus_contract

```yaml
nexus_core_version: 1.18.0
skill_name: nexus-debug
layer: K
runtime_mode: interactive
requires: [nexus-fix]
produces: [.nexus/fix_log.yaml#debug, _state.yaml#knowledge_layer.fix.progress]
inputs: {fix_id: {required: true}, mode: {required: false}}
preconditions: [fix_status_proposed]
scope_limits:
  no_code_modification: true
  no_implementation_prompt: true
  ephemeral_test_execution: permitted   # CORE 3 carve-out (ADR-020/G14.1): crear+correr repro tests en working-tree; nunca commit; test-desde-hipotesis = max [I]; gate si toca estado externo
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

## Precondici�n

`fix_log.yaml#<fix_id>.status == proposed` � si el status es otro:

```
Status actual: <status>

proposed_sin_debug    ? este es el camino correcto, continuar
debug_done            ? ya fue debuggeado el <fecha>. �Re-correr? [s/n]
confirmed             ? ya confirmado. Solo corre /nexus-correct FIX-<ID>
applied / verified    ? fix ya aplicado. Sin acci�n de debug necesaria.
```

## Invocaci�n

```
/nexus-debug FIX-001                   # usa el modo recomendado por nexus-fix
/nexus-debug FIX-001 --mode automated  # fuerza tests autom�ticos
/nexus-debug FIX-001 --mode live       # fuerza sesi�n colaborativa
/nexus-debug FIX-001 --mode both       # autom�tico primero, live si insuficiente
```

---

## P.0 � Header + carga de hip�tesis

```
====================================================
    NEXUS-DEBUG  |  Capa K - confirmaci�n de runtime
    proyecto: <id>  |  fix: <fix_id>  |  modo: <modo>
====================================================
```

1. Leer `fix_log.yaml#<fix_id>`. **Schema validation:**
   - Verificar que existe `hypothesis.root_cause`, `hypothesis.evidence`, `hypothesis.proposed_change`
   - Si alguno falta ? halt: "fix_log.yaml#<fix_id> incompleto � �nexus-fix Modo 1 complet� su ejecuci�n?"
2. Mostrar resumen de la hip�tesis a confirmar:

```
Hip�tesis a confirmar:
  Bug: <br_id o direct_bug_id>
  Causa ra�z: <root_cause>
  Confianza actual: [<nivel>]
  Supuestos sin verificar: <N>
  Modo de debug recomendado: <recommendation>
  Modo que se usar�: <modo seleccionado>
```

3. **Captures relevantes** � si existe `_state.yaml#knowledge_captures`, buscar captures
   donde `xref` incluya el `br_id` o `flow_id` del fix, o por keywords del componente;
   si hay matches, mostrarlos antes de iniciar la sesi�n de debug como contexto adicional.

---

## MODO AUTOM�TICO

### A.1 � Buscar tests existentes

Buscar en el proyecto tests que cubran el componente afectado:
- `file` referenciado en `hypothesis.evidence`
- `flow_id` de la entrada del fix

Si existen tests relevantes:
- Correrlos, capturar output completo
- Verificar si el s�ntoma de la hip�tesis es reproducible
- Documentar: pas� / fall� / resultado inesperado

Si NO existen tests:
```
No se encontraron tests para <componente>.
Generando test m�nimo de reproducci�n basado en la hip�tesis...
```
Generar un test que reproduzca exactamente el comportamiento descrito en
`hypothesis.root_cause`. Correrlo. Si falla al reproducir ? escalar a modo live.

### A.2 � Investigaci�n autom�tica adicional

Con el output de los tests, investigar si hay archivos adicionales comprometidos:
- Stack traces ? leer archivos referenciados
- Archivos con l�gica relacionada al componente fallido
- Dependencias upstream que podr�an ser la causa ra�z real

Para cada archivo adicional encontrado: documentar qu� muestra y por qu� es relevante.

### A.3 � Evaluaci�n de confianza autom�tica

�La evidencia autom�tica es suficiente para confirmar o descartar la hip�tesis?

- **Suficiente** (`[E]`): el test reprodujo el bug exactamente como describe la hip�tesis,
  y la causa ra�z es directamente observable en el output.
- **Parcial** (`[I]`): el test fall� pero el output no apunta directamente a la causa ra�z
  hipotizada � podr�a ser otra causa.
- **Insuficiente** (`[H]`): el test no pudo reproducir el bug, o el resultado es ambiguo.

Si `[I]` o `[H]` ? ofrecer:
```
La evidencia autom�tica no alcanza [E].
  [l] escalar a modo live para completar la investigaci�n
  [c] continuar con confianza [I/H] � el architect acepta la limitaci�n
```

---

## MODO EN VIVO (colaborativo)

El architect es los ojos en runtime. NEXUS-DEBUG es el investigador.
Protocolo basado en las-4: Entender ? Investigar ? Analizar ? Comprender.

### L.1 � Entender (anclar el s�ntoma)

Si la hip�tesis ya tiene s�ntoma documentado, reformularlo en una l�nea y confirmar
con el architect.

**Alternativas en juego (A-08 � anti-anclaje).** Cargar
`fix_log#hypothesis.alternatives_discarded` � las hip�tesis que FIX descart� en su
sombrero verde � y presentarlas al architect en la apertura: *"FIX descart� estas
alternativas con razonamiento est�tico: `<lista>`. La evidencia de runtime puede reabrir
cualquiera � la hip�tesis de FIX es la gu�a, no la verdad."* El modo live **investiga,
no ratifica**: FIX descart� sin runtime; DEBUG s� lo tiene.

Si falta algo cr�tico, preguntar:

```
Para investigar necesito:
  Handle de correlaci�n � el identificador que apunta a este caso en runtime:
  (request-id, session-id, trace-id, log timestamp, URL, screenshot)

  �Lo tienes disponible?
```

Sin handle de correlaci�n en modo live ? el debug no puede proceder.
Ofrecer: usar modo autom�tico o agendar el debug para cuando el bug sea reproducible.

### L.2 � Investigar (evidencia antes que teor�a)

Con el handle, investigar en el runtime del architect:
- Logs del handle � estructurados primero, no-estructurados despu�s
- Estado en DB / cache / cola para los registros que el fallo referencia
- C�digo del path que el fallo recorri� (respetando la hip�tesis como gu�a, no como verdad)
- Red: req/res si hay HTTP/RPC involucrado

**Disciplina:** no teorizar antes de citar evidencia. Cada afirmaci�n lleva su fuente.

**Anti-drift:** si llevan >5 ciclos de investigaci�n sin avanzar a L.3, detener,
imprimir s�ntoma original, declarar por qu� la pista actual sigue viva.

### L.3 � Analizar (hip�tesis ranked)

Con evidencia recolectada, evaluar la hip�tesis original de nexus-fix:
- �La evidencia de runtime la confirma directamente?
- �La contradice? �Se�ala otra causa?
- �Hay hip�tesis alternativas que la evidencia hace m�s probables?

Si hay ambig�edad real: usar AskUserQuestion con opciones concretas y valores reales,
no "�qu� piensas?".

### L.4 � Comprender (causa ra�z + gate de confianza)

Para declarar confianza `[E]` en modo live, se requieren los 4 gates:

1. **Cadena causal narrada paso a paso**: input ? branch ? state mutation ? symptom
2. **Evidencia de al menos 2 fuentes**: log + c�digo, c�digo + state, etc.
3. **Segunda pasada**: buscar evidencia adicional confirmatoria, no solo la primera que encaj�
4. **Hip�tesis alternativas descartadas con evidencia**, no por preferencia

Si falla siquiera uno ? confianza m�xima `[I]`, no `[E]`.

---

## MODO AMBOS

1. Correr **modo autom�tico** completo primero
2. Evaluar confianza alcanzada
3. Si `[E]` con cobertura completa ? terminar, no es necesario modo live
4. Si `[I]` o `[H]` ? informar al architect:
   ```
   Modo autom�tico completado � confianza alcanzada: [I]
   Gap: <qu� no pudo confirmar el modo autom�tico>
   Escalando a modo live para completar la investigaci�n.
   ```
5. Continuar con **modo live**, usando lo que el autom�tico ya encontr� como contexto

---

## Bug-durante-bug

Si durante la investigaci�n se descubre un bug distinto al que se est� debuggeando:

- Anotar en `debug.additional_bugs_found` � NO investigar en esta sesi�n
- Continuar con el bug original
- Al cerrar, ofrecer al architect:
  ```
  Durante la investigaci�n encontr� tambi�n:
    BUG-<desc>: <s�ntoma breve>
  �Lo procesamos como nuevo /nexus-fix ahora o despu�s?
  ```
- Nunca mezclar dos bugs en la misma sesi�n de debug

---

## P.1 � Registro de evidencia en fix_log.yaml

**Schema validation antes de escribir:**
Verificar que la entrada base existe y tiene `status: proposed` (o `debug_done` si es re-run).

```yaml
# Agregar a fix_log.yaml#<fix_id>:
  debug:
    mode_used: automated | live | both
    outcome: confirmed | expanded | corrected
    confidence_reached: E | I | H
    evidence:
      - type: test_result | log | runtime_state | code_trace | stack_trace
        source: "path/file o handle de correlaci�n"
        detail: "<qu� muestra y c�mo soporta o contradice la hip�tesis>"
        confidence: E | I | H
    tests_generated:
      - path: "tests/path/test_file.py"
        description: "<qu� reproduce>"
        result: passed | failed | error
    additional_files_compromised:
      - file: "path/file.py"
        reason: "<por qu� est� comprometido>"
        evidence: "<qu� lo muestra>"
    additional_bugs_found:
      - description: "<s�ntoma>"
        direct_bug_id: null    # nexus-fix lo asignar� cuando se procese
    bugs_discarded:
      - hypothesis: "<lo descartado>"
        reason: "<evidencia que lo descart�>"
    handle_used: "<request-id u otro handle � null si modo autom�tico>"
    completed_at: <timestamp>
  status: debug_done
```

Actualizar `_state.yaml#knowledge_layer.fix.progress.debug_done`: incrementar en 1 �
con backup de `_state.yaml` antes de modificar (CORE �17).

---

## Phase C — Anti-Confirmation Bias (PS §2.5)

Ejecutar antes de P.2 cuando `outcome: confirmed` y severity del fix original ≥ HIGH:

**C.1** Buscar activamente evidencia que contradiga la hipótesis confirmada por el debug.

**C.2** Documentar al menos 1 explicación alternativa del síntoma observado.

**C.3** Si se encuentra evidencia contradictoria:
  - Cambiar `outcome` a `corrected` o `expanded` y ajustar evidencia.

**C.4** Registrar en el bloque debug:
```yaml
anti_bias_check: "no se encontró contraejemplo en [scope de debug]"
confidence_level: UNKNOWN | LOW | MEDIUM | HIGH
```

Si `confidence_reached: H` → `confidence_level` máx: MEDIUM.

---

## P.2 � Cierre

```
--- NEXUS-DEBUG completo ---------------------------------
  Fix: FIX-<ID>
  Modo: <automated | live | both>
  Outcome: <confirmed | expanded | corrected>
  Confianza alcanzada: [<nivel>]
  Archivos adicionales comprometidos: <N>
  Tests generados: <N>
  Bugs adicionales encontrados: <N>

  Siguiente paso: /nexus-fix --confirm FIX-<ID>
----------------------------------------------------------
```

---

## Lo que NEXUS-DEBUG NO hace

- No modifica c�digo del proyecto.
- No genera instrucci�n de implementaci�n � eso es nexus-correct.
- No avanza autom�ticamente a nexus-fix --confirm � el architect decide.
- No investiga m�ltiples bugs en la misma sesi�n.
- No aplica fixes, ni parciales, ni como "mientras tanto".
- No saltarse la hip�tesis de nexus-fix � debug confirma o refuta, no reemplaza.

---

## Tarjeta de Skill (CORE �22)

```
+- NEXUS-DEBUG  �  outcome: <status> ---------------------------+
� 1. �QU� HICE?   Debugge� FIX-<ID> en modo <modo>.             �
� 2. �C�MO S� QUE EST� BIEN?                                     �
�    ? hip�tesis sometida a evidencia de runtime                �
�    ? confianza declarada con gates objetivos                  �
�    ? schema validation antes de escribir fix_log.yaml         �
�    ? un bug a la vez � sin mezclar investigaciones            �
� 3. �QU� NO S�?   <gaps de confianza � bugs adicionales>       �
� 4. EVIDENCIA   .nexus/fix_log.yaml#debug                      �
� 5. �QU� SIGUE?   /nexus-fix --confirm FIX-<ID>                �
+---------------------------------------------------------------+
```

## Compliance

- [x] Precondici�n `status: proposed` verificada con rutas de recuperaci�n.
- [x] Schema validation de fix_log.yaml antes de escribir.
- [x] Gate de confianza `[E]` con 4 objetivos en modo live.
- [x] Anti-drift: m�ximo 5 ciclos de investigaci�n antes de reanclar.
- [x] Bug-durante-bug: anotar y ofrecer, nunca mezclar.
- [x] No modifica c�digo � read + reproduce + document only.
- [x] Project Isolation � opera sobre .nexus/ del proyecto activo.
