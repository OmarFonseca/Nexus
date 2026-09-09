---
name: nexus-validate
description: >
  NEXUS Capa K — capa normativa. Valida si el comportamiento documentado
  en el registry fue una decisión consciente del architect o emergió sin
  ser diseñado. Convierte BRs descriptivas en BRs anotadas con intención.
  Pre-clasifica BRs en Tier 1 (señales detectadas) y Tier 2 (sin señales detectables)
  para que el architect pueda priorizar su tiempo. Modo incremental: solo
  re-valida BRs cuyo código cambió desde la última sesión.
  Trigger con "/nexus-validate", "/nexus-validate --flow <slug>",
  "/nexus-validate --tier1-only", "/nexus-validate --incremental", o cuando
  el architect pregunta "¿esto es correcto?", "¿debería funcionar así?",
  "valida el registry", "revisa el comportamiento de X". Requiere registry
  done. Opcional y resumible — no bloquea el pipeline principal.
---

# NEXUS-VALIDATE · Capa K

## Propósito

NEXUS-EXTRACT documenta lo que el sistema *hace*.
NEXUS-VALIDATE pregunta si el architect *decidió* que lo hiciera.

La distinción es crítica: un sistema puede comportarse de forma consistente
y seguir siendo incorrecto. Los bugs más peligrosos son los que nadie sabe
que existen — el sistema los adquirió sin que nadie los diseñara.

La pregunta central de este skill NO es "¿está bien?".
Es **"¿lo decidiste tú?"**

La fricción cognitiva del architect — la duda, el "no recuerdo", el "no
sabía que hacía esto" — es la señal real. Ahí viven los bugs.

## nexus_contract (Capa K — CORE §7.1)

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-validate
layer: K
runtime_mode: interactive
requires: [nexus-registry]
produces: [.nexus/validation.yaml, .nexus/validation_gaps.yaml, _state.yaml#knowledge_layer.validate]
inputs:
  flow: {required: false}
  brs: {required: false}         # lista de BR-IDs separados por espacio — G7 batch mode
  resume: {required: false}
  incremental: {required: false}
  tier1_only: {required: false}
  verify: {required: false}      # BR-ID para verificación rápida (§4.2)
preconditions: [registry_status_done, br_source_is_nexus_registry, sentinel_freshness: {threshold_hours: 48, on_stale: degrade}]
registry_load_strategy:
  always: [blast_radius:system_wide, invariants]
  scoped_by_flow: true          # carga BRs del flow activo en validación
  full_load_threshold: 100      # si total BRs < 100 -> carga completa
scope_limits:
  no_code_modification: true
  no_registry_modification: true                # registry BRs permanecen frozen
  no_runtime_execution: true
  no_architect_verified_self_assignment: true   # VALIDATE solo asigna via [v] explícito — nunca en silencio
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

## Inputs

```
/nexus-validate                            # pre-clasifica y valida en orden de riesgo
/nexus-validate --flow <slug>              # valida un flow específico
/nexus-validate --brs BR-001 BR-002 BR-003 # valida BRs específicos — G7 (ej: post-CICLO)
/nexus-validate --resume                   # continúa sesión interrumpida
/nexus-validate --incremental              # solo BRs con código cambiado + nunca validadas
/nexus-validate --tier1-only               # solo BRs con señales de riesgo (sesión corta)
/nexus-validate --verify <BR-ID>           # verifica un BR específico contra evidencia real (§4.2)
```

## P.0 — Header de ejecución (CORE §13-HE)

**Primera instrucción — antes de cualquier tool call.** Obtener `repo_root` vía
`git rev-parse --show-toplevel`. Si falla (no es repo git) → halt en pre-fase con el
template `not_a_git_repo` (indica el comando `git init`; CORE §12.1 / A2); para el header,
mostrar `proyecto: [no-git-repo]`. Renderizar inmediatamente:

```
====================================================
  NEXUS-VALIDATE  v1.29.0  |  Capa K — normativa
  proyecto : <basename(repo_root)>  |  run: <run_id si disponible, sino 'iniciando'>
====================================================
```

El header es idéntico en cualquier outcome (done/halted/...); las sub-invocaciones igual lo rinden (§13-HE).

## P.0.5 — Gate de precondición (auto-enforced)

PREPARE no orquesta a VALIDATE — sus precondiciones se verifican aquí, antes de
cualquier trabajo:

1. Leer `_state.yaml#pipeline.registry.status`. Si `!= done` -> halt `registry_not_done`
   con la lista de lo que falta. (Un `registry` no-`done` significa que las BRs aun no
   son contrato firme: VALIDATE no valida intencion sobre reglas sin congelar.)
2. Resolver el artefacto de BRs: `<repo>/.nexus/registry/business_rules.yaml`. Verificar
   su header (CORE §5): `artifact_type` de registry, `nexus_core_version` presente,
   `created_by: nexus-registry`. Si no lo es — o el archivo está fuera de
   `.nexus/registry/` — -> halt `br_source_not_nexus_registry`. VALIDATE valida el
   registry de NEXUS, nunca BRs de otra procedencia (p.ej. un archivo `.aegis/`).
3. Registrar la procedencia en `_state.yaml#knowledge_layer.validate.brs_source:
   {artifact_path, produced_by, nexus_core_version, registry_run_hash}` — con backup de
   `_state.yaml` antes de escribir (CORE §17).

## P.1 — Cargar estado y computar delta

**P.1.1 — Cargar artifacts base.**
Leer `.nexus/_state.yaml` y `.nexus/registry/business_rules.yaml` — esta última es la
fuente de las BRs a validar (frozen, `br_id` estable `BR-NNN`). `.nexus/flows.yaml` se
lee **solo como contexto**: la descripción en lenguaje de negocio de cada flow (P.2,
P.3.1). Las BRs NO se toman de `flows.yaml` — ahí son `BR_CANDIDATE_*` descriptivas;
VALIDATE valida las **frozen del registry** (prescriptivas), agrupadas por su
`ownership.owner_flow`.

**P.1.2 — Índices de audit.**
Si existe `.nexus/audit.yaml`, construir dos índices (mismo mecanismo que
nexus-registry P.6) — filtrar findings con `severity en {blocker, critical}`:

- `audit_critical_by_flow: {flow_slug: [{finding_id, severity, dimension, title}]}`
  — extraer flow slugs de `affected_units[]` con prefijo `FLOW:` (strip prefijo).
- `audit_critical_by_file: {filepath: [{finding_id, severity, dimension, title}]}`
  — extraer `finding.evidence[].file` de cada finding crítico.

Si `audit.yaml` no existe -> continuar sin índice, P.3.3b no mostrará contexto.
Este índice se usa SOLO post-respuesta — nunca antes de que el architect conteste.

**P.1.3 — Delta computation (modo incremental).**
Si existe `.nexus/validation.yaml` con sesión previa:

El check es por **flow completo**, no por BR individual. Si cualquier archivo del
flow cambió, todas las BRs del flow requieren re-validación — las dependencias
cruzadas entre archivos no están declaradas en las evidencias individuales.

Por cada flow (agrupando las BRs del registry por su `ownership.owner_flow`):
1. Recolectar todos los archivos únicos en `evidence[].file` de CUALQUIER BR del flow
   -> `flow_files[]`.
2. Obtener `validated_at_min`: la fecha de validación más antigua entre todas las BRs
   del flow que tienen verdict `correct` o `correct_with_note` en validation.yaml.
3. Leer `.nexus/coverage_ledger.yaml`. Para cada archivo en `flow_files[]`, verificar
   si `last_modified > validated_at_min`.
4. Si **cualquier** archivo del flow tiene `last_modified > validated_at_min`
   -> marcar TODAS las BRs del flow como `delta_status: changed`.
   Si ningún archivo cambió -> marcar las BRs con verdict previo correcto como
   `delta_status: clean`.
5. Si coverage_ledger no existe o Sentinel no corrió en más de 48h ?
   advertir: `AVISO: Sentinel stale — tratando todos los flows como delta_changed` y
   proceder conservadoramente (re-validar todo).

Clasificación resultante por BR:
- `delta_clean`: flow sin cambios + verdict previo correcto -> diferible a Tier 2
- `delta_changed`: cualquier archivo del flow cambió -> re-validar siempre
- `never_validated`: sin registro previo -> validar siempre

Con `--incremental`: el scope se limita a `delta_changed` + `never_validated`.
Las BRs `delta_clean` se omiten completamente y se reportan como "vigentes sin cambios".

Sin `--incremental` (default): las BRs `delta_clean` van a Tier 2 automáticamente.
El architect puede optar por revisarlas, pero el sistema no las prioriza.

**P.1.4 — Sesión previa sin delta.**
Si existe sesión previa y el architect corre sin `--resume` ni `--incremental`:
```
Sesión anterior encontrada: <fecha> · <N>/<total> BRs validadas
  delta_clean:   <N> BRs (código sin cambios, validación vigente)
  delta_changed: <N> BRs (código cambió — requieren re-validación)
  pendientes:    <N> BRs (nunca validadas)

Opciones:
  [c] continuar   — retomar desde BR-<siguiente> (modo anterior)
  [i] incremental — solo delta_changed + pendientes (<N> BRs, ~<X>h)
  [r] reiniciar   — borrar todo el progreso y empezar desde cero
                    -> Esto eliminará N anotaciones de sesión. ¿Confirmar? [s/n]
```

Si `--resume` -> continuar directamente sin preguntar.
Si `--resume` y no hay sesión previa -> informar y ofrecer iniciar desde cero.

## P.1b — Pre-clasificación Tier 1 / Tier 2

Después de computar el delta, clasificar cada BR que requiere validación
(`delta_changed` + `never_validated`) en dos tiers:

**Tier 0 — OBLIGATORIAS** (CORE §4.2, v1.27.0): BRs con `blast_radius: system_wide` que aún
no tienen `architect_verified`. Van **separadas y primero**, no mezcladas en Tier 1: ahí son
una señal de riesgo entre ocho, y acá son el único conjunto donde la verificación humana dejó
de ser opcional. Razón: §15.2 las carga SIEMPRE en toda skill de Capa K, así que una
`system_wide` mal inferida no daña un módulo — contamina todo análisis posterior que la use
como ancla. Reportar su cuenta explícita aunque la sesión sea `--tier1-only` o incremental:
que queden fuera del alcance elegido es legítimo; que no se vean, no.

**Tier 1 — señales de riesgo** (cualquiera de estas condiciones):
- Tiene audit flags en `audit_critical_by_flow` o `audit_critical_by_file`
- Origen en extract: `CONDICIONAL` o `HIPOTESIS`
- `severity: critical` o `severity: important` en registry
- `blast_radius: high` o `blast_radius: system_wide`
- `cross_flow_presence >= 2` con comportamiento divergente entre flows
- Flow tiene `pending_completion` items activos en _state.yaml
- `delta_status: changed` (código modificado — el comportamiento puede haber mutado)
- `verification_status: pending` en el registro — cualquier `pending_reason`
  (`condicional_flag · audit_finding · dispatch_unconfirmed · coverage_insufficient`,
  CORE §21.2): REGISTRY no la pudo congelar como contrato firme

**Tier 2 — sin señales detectables de riesgo** (todo lo demás):
- EXPLICITA + sin audit flags + severity low/medium + blast_radius bajo
- Nota: Tier 2 puede contener bugs que las señales no capturan. La revisión
  detallada y el ejemplo concreto son los que los detectan — no las señales
  del pipeline. Diferir Tier 2 es una decisión consciente, no una garantía.

Mostrar resumen de pre-clasificación antes de cualquier pregunta:

```
----------------------------------------------------
  Pre-clasificación — <proyecto_id>
----------------------------------------------------
  delta_clean   : <N> BRs  ->  vigentes, código sin cambios (omitidas)
  -------------------------------------------------
  TIER 1        : <N> BRs  ->  señales detectadas    (~<X>h)
  TIER 2        : <N> BRs  ->  sin señales detectadas (~<Y>h)
  -------------------------------------------------
  TOTAL activo  : <N> BRs  ->  estimado completo     (~<Z>h)

  Estimación: ~1.5–5 min/BR según complejidad del flow.

  Señales de riesgo detectadas en Tier 1:
    • <N> BRs con audit flags critical/important
    • <N> BRs con origen CONDICIONAL
    • <N> BRs con severity critical/important
    • <N> BRs con código cambiado desde última sesión

¿Cómo quieres proceder?
  [1] Solo Tier 1  — <N> BRs · ~<X>h  (recomendado si el tiempo es limitado)
  [2] Tier 1 + 2  — <N> BRs · ~<Z>h  (cobertura completa)
  [f] Flow específico — elegir por número o slug
----------------------------------------------------
```

La elección del architect se registra en `_state.yaml#knowledge_layer.validate`
como `session_scope` para referencia futura. Si elige solo Tier 1, el cierre de
sesión reportará explícitamente cuántas BRs de Tier 2 quedaron pendientes — sin
falsa sensación de cobertura completa.

## P.2 — Selección de scope y orden de flows

**`--brs <list>` (G7 — batch mode).** Si se provee `--brs BR-001 BR-002 ...`:
- Resolver cada BR-ID contra `registry/business_rules.yaml`. BR no encontrado -> warning y skip.
- Mostrar encabezado breve: `? Batch mode: <N> BRs específicos — generado por work order`
- Saltar P.1b (no pre-clasificación completa) y P.2 (no tabla de flows); ir directamente a P.3 por cada BR en el orden provisto.
- Al terminar: resumen compacto (P.4 abreviado) + Tarjeta. No reportar tier2_pending — el scope fue explícito.
- El progreso se persiste normalmente en validation.yaml para `--resume`.

Si `--flow <slug>` -> validar solo ese flow, saltar al P.3.

Si no -> después de P.1b, mostrar tabla de flows ordenada dentro del scope elegido.
El architect puede no conocer los flows — nunca asumir que los conoce.

Construir la tabla agrupando las BRs del registry por `ownership.owner_flow`; la
columna «¿Qué hace?» se deriva del `flows.yaml` (contexto en lenguaje de negocio).
Ordenada por:
1. Criticidad: chassis -> variations -> independent
2. Dentro de cada grupo: Tier 1 BRs descendente (más señales de riesgo primero)
3. Dentro del mismo tier: número de BRs descendente

La tabla incluye una columna `T1` mostrando cuántas BRs de Tier 1 tiene cada flow,
para que el architect vea visualmente dónde concentrar atención:

```
Flows en scope — <N> flows · <N> BRs activas:
+--------------------------------------------------------------------------------------+
¦  # ¦ Flow                         ¦ Kind        ¦ BRs  ¦ T1 ¦ ¿Qué hace?             ¦
+----+------------------------------+-------------+------+----+------------------------¦
¦  1 ¦ request_pipeline_ask         ¦ chassis     ¦  30  ¦  8 ¦ <1 línea en lenguaje   ¦
¦  2 ¦ request_action_execution_r2  ¦ variation   ¦  19  ¦  5 ¦  natural — qué hace    ¦
¦  3 ¦ request_discovery            ¦ variation   ¦  20  ¦  2 ¦  este flow para el     ¦
¦  4 ¦ ...                          ¦ ...         ¦ ...  ¦ .. ¦  usuario final>        ¦
+--------------------------------------------------------------------------------------+

Sesión anterior : <fecha | "ninguna">
BRs validadas   : <N>/<total> (<N> delta_clean vigentes)
Scope actual    : <Tier 1 only | Tier 1+2 | flow específico>

Orden sugerido: 1 -> 2 -> 3 -> ... (flows con más T1 primero)
¿Empezamos por el orden sugerido, o prefieres otro flow?
(escribe el número o el slug)
```

La columna "¿Qué hace?" es obligatoria — es la que orienta al architect
que no conoce el proyecto. Derivar de las BRs del flow, en lenguaje
de negocio, sin nombres de funciones.

La columna `T1` es el indicador de concentración de riesgo por flow. Un flow con
T1=0 en modo Tier 1 only simplemente no aparece en la tabla — no hay nada que revisar.

## P.3 — Sesión de validación por flujo

Para cada flow, ejecutar:

### P.3.1 — Contexto del flujo

Antes de las preguntas, presentar una síntesis del flujo. Si el flow tiene BRs
de Tier 1, mostrar aquí el contador de señales — sin identificar cuáles BRs
específicas son Tier 1. El architect sabe que debe estar atento, pero no sabe
cuál BR es la marcada hasta que la lee. Esto orienta sin crear framing effect
pregunta a pregunta:

```
--- Validando: <flow_slug> (<endpoint>) ---
<N> BRs · flow_kind: <kind>
[Si hay Tier 1]: -> <N> BRs con señales de riesgo en este flow

Comportamiento general:
<2-3 líneas describiendo qué hace este flow en lenguaje de negocio,
no técnico. Qué recibe, qué decide, qué produce.>
```

El contador de aviso se omite si todas las BRs del flow son Tier 2 — no hay señal
que comunicar. Nunca revelar cuáles BRs específicas son Tier 1 antes de presentarlas.

### P.3.2 — Pregunta por BR

Para cada BR del flow, presentar en formato limpio sin indicar si es Tier 1 o Tier 2.
La pregunta es siempre "¿lo decidiste tú?" — sin framing previo que ancle la respuesta:

```
BR-<ID> · <severity>
---------------------------------------------
El sistema: <descripción de la BR en lenguaje natural, una oración>
Ejemplo:    <situación concreta — qué diría/haría el usuario y qué
             responde/hace el sistema. Una línea, sin tecnicismos.
             Ej: "Usuario dice 'olvídalo' con un comando activo ?
                  sistema descarta el comando y confirma con 'Entendido'.">
Evidencia:  <file>:<line>

¿Lo decidiste tú?
  [s] sí — lo diseñé así
  [v] verificado — lo diseñé así Y lo confirmé contra evidencia real (tests, logs, producción)
  [p] sí, pero — lo diseñé así, aunque matizaría algo o tiene contexto importante
  [n] no — el sistema no debería hacer esto
  [?] no sabía — no sabía que el sistema hacía esto
  [x] saltar — revisar después
```

`[v]` es la opción de más peso: "sí + evidencia externa." No es suficiente recordar
haberlo diseñado — implica haberlo comprobado. Ver CORE §4.2.

La razón de por qué la BR es Tier 1 se revela en P.3.3b (post-respuesta), como
contexto adicional — nunca antes. Esto preserva la fricción cognitiva pura que
es el mecanismo de detección de validate.

**Importante:** Tanto la descripción como el ejemplo deben estar en lenguaje
de negocio, no técnico. El ejemplo es clave — hace tangible algo que en
abstracto puede parecer correcto aunque no lo sea. No mencionar nombres de
funciones ni variables a menos que sean esenciales para entender el
comportamiento. El architect valida intención, no código.

### P.3.3 — Captura de intención correcta

Si la respuesta es `v` (verificado — CORE §4.2):

```
¿Contra qué lo verificaste? (una línea — ej: "tests de integración suite X",
"logs de producción 2026-05-20", "especificación firmada v2.1", "lo reproduje en staging")
```

Guardar como `architect_verified_note`. Escribir en la anotación:
`architect_verified: true`, `architect_verified_at: <timestamp>`. Agregar BR-ID al
`_state.yaml#knowledge_layer.validate.architect_verified_brs[]`. Este es el único
camino legítimo para que un BR obtenga `architect_verified: true` (CORE §4.2).

Si la respuesta es `n` (no) o `?` (no sabía):

```
¿Qué debería hacer el sistema aquí?
(describe el comportamiento esperado, o escribe "investigar" si no estás seguro)
```

Guardar la respuesta como `intended_behavior` en la anotación.

Si la respuesta es `p` (sí, pero):

```
¿Qué matiz o contexto es importante recordar sobre esta decisión?
(puede ser: "funcionaba así antes pero ya cambió", "es intencional pero
frágil", "depende de X condición que no siempre se cumple", etc.)
```

Guardar como `architect_note`.

### P.3.3b — Contexto post-respuesta (audit + señal de Tier 1)

Después de guardar cualquier respuesta, mostrar en este orden:

**Primero — señal de Tier 1 (si aplica):**
Si la BR era Tier 1, revelar aquí la razón — después de que el architect respondió,
no antes. Esto cierra el loop de transparencia sin haber contaminado la respuesta:
```
AVISO: esta BR fue clasificada Tier 1: <razón>
   (ej: "origen CONDICIONAL", "audit flag AF-001 critical", "código cambiado")
```
Si era Tier 2 -> omitir este bloque completamente.

**Segundo — contexto de audit (si aplica):**
Verificar los índices `audit_critical_by_flow` y `audit_critical_by_file` para
esta BR (mismo lookup dual: flow_slug + evidence files).
Si hay findings blocker/critical que la afectan, mostrar contexto adaptado al verdict:

**Para `s` o `p` (intencional):**
```
AVISO: contexto adicional — Audit encontró:
   [<severity>] <título del finding>  ·  dimensión: <dimension>
   Evidencia: <file>:<line>

   Tu respuesta ya fue registrada. ¿Quieres agregar una nota sobre este riesgo?
   [s] sí — agregar nota  [n] no — continuar
```
Si elige `s`: solicitar nota y appendar a `architect_note`.

**Para `n` o `?` (bug / desconocido):**
```
AVISO: Audit también detectó esto:
   [<severity>] <título del finding>  ·  dimensión: <dimension>
   Evidencia: <file>:<line>
   -> Quedará en validation_gaps.yaml para nexus-fix.
```
No se pregunta nada — es información confirmatoria. Continuar automáticamente.

Si no hay índice (audit.yaml no existe) -> omitir P.3.3b completamente.

### P.3.4 — Resumibilidad y persistencia de estado

Después de cada respuesta, escribir inmediatamente a `.nexus/validation.yaml`.
No acumular en memoria — si la sesión se interrumpe, el progreso se conserva.

Simultáneamente, actualizar `_state.yaml#knowledge_layer.validate.progress`:
- `brs_validated`: incrementar en 1
- `brs_delta_clean`: total de BRs omitidas por delta_clean en esta sesión
- `brs_tier1_reviewed`: incrementar cuando la BR era Tier 1
- `brs_tier2_reviewed`: incrementar cuando la BR era Tier 2
- `flows_complete`: agregar el slug cuando se termina un flow completo
- `flows_pending`: remover el slug cuando se termina
- `session_scope`: registrar si fue tier1_only, full, o incremental

Si el verdict fue `v` (verificado): agregar BR-ID a
`_state.yaml#knowledge_layer.validate.architect_verified_brs[]` (lista append — no
duplicar si ya está; si ya existía de sesión anterior y el BR no fue stalado, mantenerlo).
Este índice es la fuente que ENTRYPOINT y SENTINEL consultan para `architect_verified`
(CORE §4.2).

Si el architect sale y vuelve, `/nexus-validate --resume` retoma exactamente
desde la siguiente BR sin validar. Nunca repite BRs ya respondidas.
Al resumir, recalcular delta_clean con el estado actual del ledger — una BR
que era delta_clean antes puede ser delta_changed si el código cambió entre sesiones.

## P.4 — Resumen de flujo

Al terminar cada flow:

```
--- <flow_slug> completado ----------------------------
  OK correctas:   <N> BRs
  ~ con nota:    <N> BRs (sí, pero)
  XX bugs:        <N> BRs
  ? desconocidas: <N> BRs
  -> saltadas:    <N> BRs

[Si hay bugs o desconocidas]
Hallazgos de este flow:
  BR-<ID>: <descripción corta del bug/desconocido>
  BR-<ID>: ...
------------------------------------------------------
¿Continuar con el siguiente flow o pausar?
```

## P.5 — Cierre de sesión

Al terminar todos los flows o cuando el architect decide pausar:

```
--- Sesión de validación <fecha> ----------------------
  Scope         : <tier1_only | full | incremental>
  Validadas     : <N> BRs revisadas en esta sesión
  Delta clean   : <N> BRs omitidas (código sin cambios, validación vigente)
  Total cubierto: <N>/<total> BRs con validación vigente

  Resultado de esta sesión:
  OK <N> BRs confirmadas como intencionales
  ~ <N> BRs con notas del architect
  XX <N> bugs encontrados
  ? <N> comportamientos desconocidos
  -> <N> BRs pendientes (saltadas o sin revisar)

  Tier 1 revisadas: <N>/<N_tier1> — <N> pendientes de Tier 1
  Tier 2 revisadas: <N>/<N_tier2> — <N> pendientes de Tier 2

[Si quedan BRs Tier 1 sin revisar]
AVISO: hay <N> BRs de Tier 1 sin revisar — tienen señales de riesgo pendientes.

[Si hay bugs o desconocidos]
Gap report generado: .nexus/validation_gaps.yaml
--------------------------------------------------------
```

Si el architect solo completó Tier 1, el cierre es explícito sobre qué NO revisó:
nunca sugerir cobertura completa cuando Tier 2 está pendiente.

## P.6 — Gap report

Si hay bugs (`n`) o desconocidos (`?`), generar `.nexus/validation_gaps.yaml`:

```yaml
generated_at: <timestamp>
project_id: <id>
gaps:
  - br_id: BR-XXX
    flow: <slug>
    status: bug | unknown
    current_behavior: <descripción de lo que hace>
    intended_behavior: <lo que dijo el architect, o "pendiente investigación">
    evidence: <file>:<line>
    severity: <del registry>
```

Este archivo es el input para decisiones de fix — no el registry general.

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
    brs_delta_clean: <N>        # omitidas por código sin cambios
    brs_tier1_reviewed: <N>
    brs_tier2_reviewed: <N>
    tier1_pending: <N>          # Tier 1 sin revisar — si > 0, cobertura incompleta
    tier2_pending: <N>
    phase_c: {triggered: <N>, substantive: <N>, ceremonial: <N>}   # B1 — rollup honesto de Phase C; triggered=0 ⇒ not_triggered (0 hallazgos severity >= HIGH en la corrida)

annotations:
  - br_id: BR-001
    flow: <slug>
    tier: 1 | 2                 # clasificación en esta sesión
    tier1_reason: "<señal específica si tier=1>"  # ej: "audit flag AF-001"
    delta_status: changed | clean | never_validated
    verdict: correct | correct_with_note | verified | bug | unknown | skipped
    architect_note: "<texto opcional>"
    intended_behavior: "<texto si verdict=bug|unknown>"
    validated_at: <timestamp>
    architect_verified: <bool>                  # true solo si verdict=verified (§4.2)
    architect_verified_at: <timestamp>          # timestamp del [v]
    architect_verified_note: "<contra qué>"     # evidencia externa usada
    phase_c_effect: not_applicable | ceremonial | substantive   # B1 (§2.6 anti-simulación): not_applicable = verdict no alcanzó severity >= HIGH (Phase C no corrió sobre este BR); ceremonial = corrió y alteró 0 conclusiones; substantive = corrió y bajó confidence_level / revisó verdict / documentó contradicción
```

## Phase C — Anti-Confirmation Bias (PS §2.5)

Ejecutar antes de reportar cualquier hallazgo con severity >= HIGH:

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

**C.5 — Efecto de Phase C (B1 — anti-simulación, §2.6).** No presentar Phase C como rigor
si no alteró nada. Clasificar el efecto y persistirlo en `phase_c_effect` (por BR en
`annotations`) + rollup en `phase_c` (stats):

| Estado | Condición | Declaración honesta |
|---|---|---|
| `not_applicable` | el BR no alcanzó el gate (verdict != bug/unknown con severity >= HIGH) — Phase C no corrió sobre él | "Phase C no aplicó" — NO contar como rigor |
| `ceremonial` | corrió y NO cambió ninguna conclusión (ninguna contradicción, ningún confidence bajado, ningún verdict revisado) | "Phase C ejecutada, 0 conclusiones alteradas (ceremonial en esta corrida)" |
| `substantive` | corrió y cambió >=1 conclusión (C.3 disparó: contradicción documentada, `confidence_level` bajado, o verdict revisado) | "Phase C alteró: <BRs/cambios>" |

Regla de honestidad (§2.5, formulación prohibida): si todos los `phase_c_effect` de la
corrida son `not_applicable`/`ceremonial`, la Tarjeta y el bloque "Siguiente acción" deben
decir *"Phase C: sin efecto en esta corrida"* — nunca implicar que el anti-sesgo cambió el
resultado. Un check que no movió ninguna conclusión es deuda visible (§2.6), no garantía.

---

## Tarjeta de Skill (CORE §22)

Al terminar — en cualquier outcome — VALIDATE rinde:

```
+- NEXUS-VALIDATE  ·  outcome: <status> -------------------------+
¦ 1. ¿QUÉ HICE?   Revisé <N> BRs · <N> delta_clean omitidas.     ¦
¦    Scope: <tier1_only|full|incremental> · Tier1: <N>/<N>        ¦
¦ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?                                      ¦
¦    OK todas las respuestas registradas en validation.yaml       ¦
¦    OK delta_clean verificadas contra coverage_ledger            ¦
¦    OK gaps escritos en validation_gaps.yaml                     ¦
¦    OK tier1_pending = <N> (explícito si > 0)                    ¦
¦    OK phase_c: substantive <N> · ceremonial <N> · n/a <N>       ¦
¦ 3. ¿QUÉ NO SÉ?   Tier 2 pendiente · BRs saltadas              ¦
¦ 4. EVIDENCIA   .nexus/validation.yaml                          ¦
¦ 5. ¿QUÉ SIGUE?   revisar gaps · decidir fixes · /nexus-audit   ¦
+-----------------------------------------------------------------+
```

## Bloque "Siguiente acción" (post-Tarjeta)

```
--- Siguiente acción ----------------------------------------------
Validación: <N>/<total> BRs · <N> bugs · <N> desconocidos
Phase C: substantive <N> · ceremonial <N> · n/a <N>  — si substantive=0, declarar "sin efecto en esta corrida" (no presentar como rigor, §2.6)

[Si hay gaps]
  -> Revisar .nexus/validation_gaps.yaml
  -> Decidir por cada gap: fix · defer · accept_risk
  -> Cuando estés listo para corregir: salir de modo comprensión

[Si validación completa sin gaps]
  OK Sistema validado. El registry refleja intención confirmada.
  -> /nexus-sentinel  (monitoreo de drift, opcional)
-------------------------------------------------------------------
```

## Lo que VALIDATE NO hace

- No modifica el registry. Las BRs documentadas no cambian.
- No ejecuta código ni verifica comportamiento en runtime.
- No toma decisiones de fix — eso es responsabilidad del architect.
- No reemplaza tests — la validación es de intención, no de ejecución.
- No auto-aprueba BRs en silencio — delta_clean se omite explícitamente
  y se reporta como "omitida por código sin cambios", nunca como "aprobada".
- No sugiere cobertura completa cuando Tier 2 está pendiente.

**Y la anexa** (CORE §22.2 regla 5): rendirla en la terminal no basta — lo que la skill
observó se pierde con el scroll. Al cerrar, en cualquier outcome:

```
python nexus/tools/bitacora.py append --skill nexus-validate --outcome <outcome> --run-id <run_id> --archivo -
```

## Compliance

- [x] Anexa esa Tarjeta a `.nexus/bitacora.md` (CORE §22.2 regla 5).
- [x] Opcional — no bloquea el pipeline principal.
- [x] Resumible — escribe a disco después de cada respuesta.
- [x] No modifica registry ni flows — solo anota.
- [x] Pre-clasificación Tier 1/Tier 2 siempre visible — sin falsa cobertura.
- [x] Delta computation referencia coverage_ledger — fallback conservador si stale.
- [x] delta_clean reportado explícitamente, nunca silencioso.
- [x] Project Isolation — `.nexus/` del proyecto activo.
