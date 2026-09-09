---
name: nexus-fix
description: >
  NEXUS Capa K — análisis y confirmación de bugs, y ejecutor del ciclo cerrado
  de corrección (MODO RESOLUCIÓN). Primera pasada: CONJETURA PRIMERO (hipótesis
  cero, barata y falsable) y usa la investigación para MATARLA — no recolecta
  contexto sin blanco; cada lectura declara qué hipótesis ataca. Máximo 3
  hipótesis muertas antes de escalar a /nexus-debug. Cierra con hipótesis
  graduada [E]/[I]/[H], ejemplo antes/después falsable y kill-check adversarial
  (seis sombreros condicional al gate §2.5). Segunda pasada (post-debug): absorbe evidencia de runtime,
  confirma o expande o corrige la hipótesis, determina alcance real. NO genera
  instrucción de implementación — eso es nexus-correct. Trigger con "/nexus-fix",
  "/nexus-fix BR-XXX", "/nexus-fix --confirm FIX-XXX", "/nexus-fix --all", con un
  reporte en lenguaje natural ("esto debería X pero hace Y"), o cuando el
  architect dice "analiza este bug", "qué está mal aquí", "confirma el fix".
  Requiere validate o audit done, o reporte directo del architect.
---

# NEXUS-FIX v2 · Capa K — Análisis y Confirmación

## Propósito

Un bug documentado no es un bug entendido.
Un bug entendido estáticamente no es un bug confirmado.

NEXUS-FIX aplica el principio operacional de NEXUS al proceso de análisis:

```
comprender (estático) → confirmar (runtime) → actuar (nexus-correct)
```

Corre dos veces en el pipeline:
- **Modo 1 — Análisis** (`/nexus-fix`): investiga desde artifacts estáticos, produce hipótesis
- **Modo 2 — Confirmación** (`/nexus-fix --confirm`): absorbe evidencia de nexus-debug, sella el alcance real

## nexus_contract

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-fix
layer: K
runtime_mode: interactive
executes: MODO_RESOLUCION
requires: [nexus-registry]
produces: [.nexus/fix_log.yaml, _state.yaml#knowledge_layer.fix, _state.yaml#resolution]
inputs: {bug_id: {required: false}, request: {required: false}, confirm: {required: false}, all: {required: false}, skip_debug: {required: false}, update: {required: false}}
preconditions:                        # gates AUTO-ENFORCED — no por PREPARE
  - bug_source_present                # si ninguna fuente tiene bugs → halt no_bugs_found
  - sentinel_freshness: {threshold_hours: 48, on_stale: warn_and_stamp}
registry_load_strategy:
  always: [blast_radius:system_wide, invariants]
  scoped_by_flow: true          # carga BRs del flow bajo análisis
  full_load_threshold: 100      # si total BRs < 100 → carga completa
scope_limits:
  no_code_modification: true
  no_runtime_execution: true
  no_implementation_prompt: true
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

## Invocación

```
/nexus-fix                                  # lista bugs, el architect elige uno (Modo 1)
/nexus-fix BR-185                           # analiza este bug específico (Modo 1)
/nexus-fix --all                            # sugiere el siguiente bug a procesar según severidad (Modo 1)
/nexus-fix --confirm FIX-20260522-001       # segunda pasada post-debug (Modo 2)
/nexus-fix --skip-debug FIX-20260522-001    # confirma sin debug (registra decisión)
/nexus-fix --update FIX-20260522-001 applied | verified | rejected
```

---

## P.0 — Header de ejecución (CORE §13-HE) + detección de modo

**Primera instrucción, antes de cualquier tool call.** Obtener `repo_root` con
`git rev-parse --show-toplevel` (si falla: `[sin git]`). Renderizar inmediatamente:

```
====================================================
  NEXUS-FIX  v1.29.0  |  Capa K - analisis y confirmacion
  proyecto : <basename(repo_root)>  |  modo: <MODO RESOLUCION | Modo 1 | Modo 2 | update | skip-debug>
====================================================
```

Detectar modo antes de P.1:
- `request` en lenguaje natural (no un BR-id ni un flag) → saltar a **MODO RESOLUCIÓN**
- `--confirm <fix_id>` → saltar a **Modo 2**
- `--skip-debug <fix_id>` → saltar a **P.0c — Skip con registro**
- `--update <fix_id> <status>` → saltar a **P.0b — Update**
- `--all` → **Modo 1** con el bug de mayor severidad sin ciclo activo preseleccionado
- Sin flags → **Modo 1** mostrando la lista completa para que el architect elija

## P.0b — Modo update

Si `--update <fix_id> <status>`:
1. Leer `fix_log.yaml`. Buscar entrada con `fix_id`. No encontrada → informar y terminar.
2. Actualizar `status` en `fix_log.yaml`.
3. Sincronizar `validation.yaml`:
   - `applied`   → `fix_applied: true`
   - `verified`  → `verdict: fixed`, `resolved_at: <timestamp>`, `pending_fix: false`
   - `rejected`  → `pending_fix: false`, `linked_fix: null`
   - `escalated` → `pending_fix: false`, `linked_fix: null`, agregar nota: "escalado a deuda estructural"
4. Actualizar `_state.yaml#knowledge_layer.fix.progress`.
5. Confirmar: "FIX-XXX marcado como `<status>`. validation.yaml sincronizado."
6. **Terminar.**

## P.0c — Skip con registro

Si `--skip-debug <fix_id>`:
1. Verificar que `fix_log.yaml#<fix_id>.status == proposed`. Si no → halt con diagnóstico.
1b. **Si el entry trae `needs_reproduction: true` → halt, no es saltéable (v1.27.0).** Ese
   flag significa que el análisis estático agotó sus 3 hipótesis y ninguna sobrevivió: no hay
   nada que confirmar sin debug, y saltearlo dejaría un FIX sin causa raíz y sin vía de
   obtenerla. Mensaje: *"este FIX escaló por falta de convergencia estática, no por tener una
   hipótesis sin confirmar. `/nexus-debug` en modo exploratorio es el único camino."*
2. Advertir explícitamente:

```
⚠ Skip de debug solicitado — FIX-<ID>
  Sin debug, la hipótesis no tiene confirmación de runtime.
  La confianza máxima alcanzable es [I] — nunca [E] sin evidencia de runtime.

  ¿Confirmas que quieres continuar sin debug?
    [s] sí, asumo el riesgo — registrar y continuar a Modo 2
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

## MODO RESOLUCIÓN — ciclo cerrado de corrección

FIX es el **ejecutor** del flujo `MODO RESOLUCIÓN` (CORE §11, ADR-013): el lazo que va de una petición en lenguaje natural a un defecto corregido y validado. Se dispara cuando FIX recibe un `request` en lenguaje natural (P.0). FIX secuencia las etapas, usando MODO 1 y MODO 2 por dentro. No reemplaza la invocación manual skill-por-skill — es opt-in. El estado se persiste en `_state.yaml#resolution` (resumibilidad: una invocación posterior retoma desde `stage`).

### R.0 — Intake

Normalizar el `request` (texto natural) a estructura:

```yaml
request:
  descripcion: "<el reporte tal cual>"
  comportamiento_esperado: "<lo que debería pasar>"
  comportamiento_observado: "<lo que pasa>"
  ubicacion_sugerida: "<archivo/flow si el architect lo mencionó — opcional>"
```

Si el reporte es demasiado vago para estructurarlo (falta el "debería" o el "hace") → preguntar al architect, no adivinar. Abrir `_state.yaml#resolution` con `resolution_id: RES-<fecha>-NNN`, `stage: R.0`.

### R.1 — Clasificación

Corre tras verificar `registry: done` (precondición de FIX); el gate de frescura de SENTINEL (P.1) se evalúa al entrar a MODO 1 en R.2. Dos preguntas:

**R.1a — Gate de discrepancia.** ¿El `request` afirma que algo está mal? Si NO afirma discrepancia (es una pregunta — "¿qué hace X?", "explícame Y") → no es una corrección: halt suave, redirigir a `/nexus-entrypoint --drill-into` o responder directo. No entra al lazo.

**R.1b — Clasificación.** Contrastando el `request` contra el modelo de NEXUS (operational_map, flows, BRs):
- `defecto` — el comportamiento descrito está mal (algo modelado está roto) → continúa a R.2.
- `cambio` — el comportamiento deseado no existe → halt `out_of_scope_cambio`, **rutear a MODO CONSTRUCCIÓN**: `/nexus-design` planea/verifica la función nueva → architect aprueba → `/nexus-build` la construye (ADR-014, CORE §11). MODO RESOLUCIÓN cubre solo `defecto`.
- mixto (defecto + cambio) → halt, separar: atender el defecto, diferir el cambio.
- confianza < `INFERIDA` → halt `request_classification_indeterminate`, preguntar.

Registrar `request_kind` y `classification_confidence` en `_state.yaml#resolution`.

### R.2 — Trazado

Para `defecto`: ejecutar **MODO 1** (P.1–P.5) — la investigación estática produce la hipótesis con causa raíz, evidencia, `final_scope` y `root_cause_confidence`; el `comportamiento_esperado/observado` del `request` la alimenta. "Sin cabos sueltos" = la exhaustividad de MODO 1: cada BR del impact set listada, cadena causal completa.

**Gate R.2 — revisión del trazado.** FIX presenta la hipótesis al architect:
- `continuar` → al fix (R.3).
- `solo entender` → el architect quería el diagnóstico; el flujo termina aquí, el trazado queda en `fix_log.yaml`.
- `investiga más` → vuelve a P.4 con los supuestos a resolver.

### R.3 — Confirmación

Decisión de runtime, según `debug_recommendation` y `root_cause_confidence`: invocar `/nexus-debug` para confirmar la hipótesis, o `skip_debug` (registrado). El architect decide.

**Caso sin hipótesis (v1.27.0).** Si R.2 terminó con `needs_reproduction: true` —el tope de 3
hipótesis muertas de P.4.0b— no hay `root_cause_confidence` que evaluar y esta decisión no
aplica: **`/nexus-debug` en modo exploratorio es obligatorio, y `skip_debug` queda prohibido**.
Saltear el runtime acá dejaría el lazo sin ninguna vía de resolución: el estático ya declaró
que no converge. Presentar las tres descartadas y pasar a DEBUG.

### R.4 — Sello

Ejecutar **MODO 2** (P.7–P.10, `--confirm`): absorbe la evidencia de runtime, sella el `final_scope`. La hipótesis queda `status: confirmed`.

### R.5 — Acción

Invocar `/nexus-correct` sobre el `fix_id` confirmado. CORRECT presenta el gate `[p] prompt / [a] aplicar`. FIX no escribe código — CORRECT actúa.

### R.6 — Cierre

CORRECT agenda `sentinel_pending`. FIX cierra `_state.yaml#resolution` (`stage: R.6`, `linked_fix`). Rendir la Tarjeta del flujo.

---

## MODO 1 — Análisis estático

### P.1 — Gate de Sentinel (precondición auto-enforced)

Leer `_state.yaml#pipeline.sentinel.last_run`. Si SENTINEL no ha corrido, o corrió hace
más de 48h:

```
⚠ Sentinel no ha corrido desde <fecha>.
  El código puede haber cambiado. Los file:line referenciados podrían ser inexactos.
  Opciones:
    [s] correr /nexus-sentinel primero (recomendado)
    [c] continuar de todas formas (los file:line pueden no ser exactos)
```

Si el architect elige `[c]` → estampar en el fix `evidence_freshness: {status: stale,
sentinel_last_run: <fecha>, repo_hash_at_analysis: <git HEAD>}` (S-06). Si SENTINEL está
fresco → `evidence_freshness: {status: fresh, sentinel_last_run, repo_hash_at_analysis}`.
El sello viaja a `fix_log.yaml` y de ahí al prompt de CORRECT — el architect siempre
sabe contra qué snapshot se calcularon los `file:line`. FIX es Capa K (interactiva): el
architect decide; no hay halt duro.

### P.2 — Consolidación de fuentes

Cargar bugs de todas las fuentes disponibles:
- `validation_gaps.yaml` — verdict: bug | unknown
- `audit.yaml` — severity: critical | important
- Reporte directo del architect → generar `direct_bug_id: BUG-<YYYYMMDD>-NNN`, vincular al `flow_id` más cercano en `operational_map.yaml`

**Deduplicación:** mismo BR-ID o mismo file:line → consolidar con `sources: [audit, validate]`.

**Deduplicación de fix existente:** si ya existe entrada en `fix_log.yaml` con `br_id == X` y
`status → {proposed, debug_pending}` → no crear nueva, ofrecer:

```
Ya existe FIX-XXX para BR-<ID> en estado '<status>'.
  [c] continuar con ese fix existente
  [r] reemplazar con nuevo análisis
```

**Conflicto validate vs audit:** si un BR está `correct` en `validation.yaml` pero `critical`
en `audit.yaml` → flaggear y esperar respuesta del architect antes de continuar.

### P.3 — Lista consolidada + selección de uno

Mostrar todos los bugs disponibles ordenados por severidad — solo como contexto para que
el architect elija. nexus-fix procesa **un bug por sesión**. El ciclo completo
(fix → debug → fix --confirm → correct) debe completarse antes de pasar al siguiente.

```
Bugs documentados — <N> total  |  pendientes de pipeline: <N>
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│ ID         │ Severity │ Problema                           │ Fuente   │ Estado    │ Confianza  │
├────────────┼──────────┼────────────────────────────────────┼──────────┼───────────┼────────────┤
│ BR-185     │ critical │ <descripción>                      │ audit+v  │ pendiente │ low →      │
│ BR-224     │ critical │ <descripción>                      │ validate │ en ciclo  │ high       │
│ BR-204     │ important│ <descripción>                      │ audit    │ pendiente │ —          │
└────────────────────────────────────────────────────────────────────────────────────────────────┘

Confianza: confianza del architect al validar esta BR en nexus-validate.
  high = "sí, lo diseñé así" · medium = "sí, pero..." · low = "no sabía" · — = sin dato de validate

→ Un bug por sesión — el pipeline fix→debug→fix--confirm→correct
  se completa para cada bug antes de empezar el siguiente.

¿Cuál analizamos? (escribe el ID — critical + low confianza tiene prioridad máxima)
```

Si el architect escribe un ID con `status: en ciclo` (fix ya propuesto, debug pendiente):
```
FIX-XXX para BR-<ID> ya está en ciclo — status: <proposed|debug_done>.
  [c] continuar el ciclo: /nexus-debug FIX-XXX
  [r] re-analizar desde cero (descarta el fix actual)
```

### P.4 — Investigación estática

Para el bug seleccionado.

> **Qué se mide acá — y qué NO se mide acá.** Esta fase responde **una sola** de las cuatro
> preguntas del ciclo: *¿la causa raíz propuesta es real?* Las otras tres tienen dueño y
> momento propios, y adelantarlas es una de las formas de divagar:
>
> | Pregunta | Quién la responde | Con qué |
> |---|---|---|
> | ¿La causa raíz es real? | **esta fase**, y DEBUG la confirma | evidencia `file:line` + reproducción en runtime |
> | ¿El fix corrige? | CORRECT / TESTING | el ejemplo ANTES/DESPUÉS de P.5 — la única aserción falsable |
> | ¿No rompe lo que funciona? | TESTING + BRs en riesgo | regresión y contradicción con reglas congeladas |
> | ¿Cuánta confianza hay? | P.5 la declara | dos grados: causa raíz y global (el piso honesto) |
>
> Una causa **runtime-dependiente no puede declararse probada leyendo código**, por
> convincente que suene el razonamiento. Por eso existe DEBUG: no es un trámite, es el único
> lugar donde la hipótesis se contrasta contra el sistema corriendo.

**P.4.-1 — Reproducción del síntoma (ANTES de la hipótesis — CORE §2.10, cláusula 4)**

Antes de formular nada, correr el síntoma tal como lo reportó el architect, por el camino que
toma producción —el endpoint, el turno del orquestador, el comando—, y dejar en el parte-bug
`reproduccion: {comando, salida}`. Ese parte es lo que `parte_bug_guard` vigila y lo que
`check_procedencia` bloquea si una afirmación no trae su procedencia. Medir una función con
argumentos armados por quien investiga —incluido `{}`— no cuenta: activa ramas que producción
no toma. Si no se reproduce, el resultado de esta fase es «no reproducido», se declara y se
entrega; no se pasa a P.4.0 con una hipótesis sobre un síntoma que nadie vio.

**P.4.0 — Hipótesis cero (PRIMERO — antes de leer de más)**

Con el síntoma y una lectura mínima del punto de falla, formular **la explicación más simple
que produciría ese síntoma**. Barata, concreta, marcada `[H]`, y escrita para ser matada — no
para ser defendida:

```
HIPÓTESIS CERO  [H]
  Causa candidata : <una oración: qué estaría pasando>
  Predice         : <qué debería verse en el código o en runtime si es cierta>
  La mataría      : <qué observación concreta la descarta>
```

- **Si no se puede formular ninguna**, decirlo explícitamente y parar: significa que el
  síntoma no está caracterizado (no hay entrada concreta, no hay salida observada). Eso es
  información, no un fracaso — se pide la caracterización que falta.
- La hipótesis cero **casi nunca sobrevive**, y está bien: su función es darle blanco a la
  investigación, no acertar.

**Por qué esto va primero (anti-divagación).** Hasta v1.27.0 esta fase pedía "contexto
completo" ANTES de que existiera hipótesis alguna — 112 líneas de recolección sin objetivo — y
el kill-check adversarial quedaba antes de la hipótesis que debía matar. Un escéptico sin
objeto se vuelve sobre lo único disponible: el propio instrumento. Síntoma reportado en uso
real: *"me quedé auditando el instrumento y nunca formulé la hipótesis; medir sin hipótesis es
divagar"*. **Medir sin hipótesis no es rigor, es ruido caro.**

**P.4.0b — Ciclo de hipótesis (matar rápido, registrar siempre)**

La investigación es un lazo, no una recolección lineal:

1. Hipótesis viva → buscar **lo que la mata**, no lo que la confirma (sesgo de confirmación).
2. **Muere** → registrarla en `alternatives_discarded` (**a nivel de entry**, no dentro de
   `hypothesis`: las descartadas existen aunque ninguna sobreviva) con la evidencia que la
   mató, y volver
   al paso 1 con la siguiente. Ese registro es conocimiento negativo: lo más caro de
   regenerar y lo primero que se pierde.
3. **Sobrevive a su propio kill-check** (P.4.4) → pasa a P.5 como hipótesis formal.

**Tope duro: 3 hipótesis muertas.** Al cuarto intento fallido, PARAR. Seguir conjeturando
después de tres refutaciones no converge — significa que falta información que el análisis
estático no puede dar, y casi siempre es la misma: reproducción.

Al llegar al tope, escribir el entry y escalar (NO seguir):

```yaml
status: proposed
hypothesis: null                # legítimo: no sobrevivió ninguna
needs_reproduction: true        # DEBUG lo lee y corre en modo exploratorio
alternatives_discarded:         # MISMO campo que usa DEBUG (A-08), a nivel de entry
  - {causa: "<...>", murio_por: "<la observación que la mató>", evidencia: "<file:line>"}
```

Presentarlo al architect así: *"tres hipótesis descartadas con evidencia; el análisis estático
no alcanza. Lo que falta es reproducir — `/nexus-debug FIX-<ID>` corre exploratorio."* DEBUG
acepta este caso explícitamente (schema incompleto legítimo) y busca la reproducción sin
exigir una causa previa. **Escalar con tres refutaciones documentadas no es fracasar: es el
resultado correcto.** Fracasar sería el cuarto intento.

**P.4.1a — Verificar que existe la entidad del caso (primero, antes de leer nada)**

Todo id, comando, endpoint, tabla, flag o ruta que el reporte nombre se comprueba contra el
sistema **antes** de investigar sobre el. Es una linea de codigo y es lo primero que se hace.

Medido el 2026-09-08: un ciclo completo —analisis, debug automated y confirm— corrio sobre un
comando que no existia en el catalogo (`CAD_18`; existen tres variantes donde el estado es
parte del id). La premisa central del fix era falsa y nadie lo noto hasta que se fue a escribir
el codigo. `catalog.exists("CAD_18") -> False` habria costado un segundo.

Si la entidad NO existe: eso es el hallazgo. El reporte usa un nombre que el sistema no
reconoce, y averiguar cual es el real es la primera pregunta al architect — no una nota al pie.

**P.4.1 — Investigación DIRIGIDA (no "contexto completo")**

**Regla dura:** cada lectura declara **qué hipótesis intenta confirmar o matar**. Si no puedes
nombrarla, no hagas la lectura. Sin hipótesis que acote, "completo" no tiene borde — y una
investigación sin borde no termina, se abandona.

Fuentes disponibles, a consultar **solo cuando la hipótesis viva lo pida**:
- Archivo completo donde ocurre (o sección relevante)
- Archivos que dependen del componente afectado (upstream/downstream)
- BRs del mismo flow en el registry — cargar bajo **§15.2 (tratamiento M2): input bajo HVP,
  no verdad.** Registrar de cada una su `verification_status`, su confianza §4
  (`EXPLICITA|INFERIDA|CONDICIONAL|HIPOTESIS`) y su `evidence_freshness`. Una BR `pending`
  (cualquier `pending_reason`, CORE §21.2) NO es contrato firme; al listarla en «BRs en
  riesgo» se marca «AVISO: regla no validada» (I-05). **Confrontar el claim de cada BR `active`
  contra el código actual en su evidencia antes de usarla:** si el código la contradice,
  gana el código y la BR se marca candidata a drift (→ SENTINEL) — no anclar la hipótesis en
  una BR no confrontada. Peso graduado: `active+EXPLICITA+fresh` = guía fuerte; lo demás = pista.
- BRs de otros flows que referencian el mismo componente
- Findings de audit relacionados
- Captures relevantes en `.nexus/captures/` — si `_state.yaml#knowledge_captures` existe,
  filtrar por `xref` que incluya el `br_id` o `flow_id` del bug, o por keywords del
  componente; mostrar como contexto antes de formular hipótesis

**P.4.2 — Investigación externa (si aplica)**
Si el bug involucra librería externa, buscar comportamiento esperado en documentación
oficial. El contexto interno tiene precedencia — la investigación externa complementa.

**P.4.3 — Análisis de dependencias**
Identificar BRs impactadas por el fix potencial:
- `alto` — el fix probablemente altera este comportamiento
- `medio` — el fix podría alterar en edge cases
- `bajo` — impacto improbable pero posible

**P.4.4 — Kill-check adversarial (siempre) + seis sombreros (condicional §2.5)**

> **Tiene objeto: la hipótesis viva de P.4.0.** No se corre en el vacío. Si llegaste acá sin
> una hipótesis formulada, vuelve a P.4.0 — un kill-check sin conclusión que matar se convierte
> en auditoría del propio proceso, que es puro costo.

B2 (decision_log M1): correr el aparato adversarial completo por default no mejoró ningún
fix vs Claude base, costó hasta 3× tokens, y en un caso desvió hacia la respuesta incorrecta.
El aparato pasa de obligatorio a **condicional** — disparado por el gate de escepticismo
elevado de CORE §2.5, no en cada corrida. Lo que NO es condicional es el anti-anclaje barato:

**Siempre, antes de cerrar la hipótesis (anti-anclaje, no ceremonia):**
- Negro (kill-check): ¿qué contraevidencia disuelve la causa raíz aparente? ¿qué puede
  estar mal en la interpretación más obvia? **¿estoy anclado en una BR o capture que el
  código actual refuta?** (§15.2 M2 — el conocimiento propio es input, no verdad) — poder
  MATAR la hipótesis aquí, antes de formularla (no solo enumerar riesgos).
- Azul: ¿qué nivel de confianza es honesto declarar?

**Seis sombreros completos — solo si dispara el gate §2.5** (severity >= HIGH del bug o de un
BR-en-riesgo · `confidence_level` <= MEDIUM tras el kill-check · ó >=2 Cognitive Risk Indicators
activos):
- Blanco: ¿qué dice el código exactamente?
- Rojo: ¿qué intuición genera este bug?
- Amarillo: ¿qué beneficio produce el fix correcto?
- Verde: ¿hay alternativas a la causa raíz aparente?

Si el gate NO dispara, se omite la pasada completa y se registra en `fix_log.yaml#hypothesis`
`adversarial_apparatus: not_triggered (gate §2.5 inactivo)` — declararlo, no simular rigor
(§2.6 anti-simulación). El kill-check negro + azul corrieron igual.

**El sombrero negro se muestra siempre al architect**; el verde, cuando corrió la pasada
completa. Son los más críticos para detectar sesgo — el architect debe poder corregirlos
antes de aprobar. El resto permanece interno.

Formato del bloque visible:

```
⚠ Riesgos de esta hipótesis:
  · <por qué podría estar equivocada la causa raíz propuesta>
  · <qué no puede ver el análisis estático — requiere runtime para confirmar>

▸ Alternativas consideradas:
  · <hipótesis alternativa 1> — descartada porque <razón con evidencia>
  · <hipótesis alternativa 2> — descartada porque <razón con evidencia>
  (Si no se encontraron alternativas viables: declarar explícitamente)
```

Si el architect ve algo incorrecto en este bloque, puede pedir "investigar más" antes
de que se formule la hipótesis completa. Esto evita que un error de razonamiento
se propague al fix_log.yaml con aprobación formal.

### P.5 — Hipótesis de fix

Presentar primero el bloque negro+verde (P.4.4), esperar que el architect lo lea.
Solo después presentar la hipótesis completa. Si el architect pide ajustar el
razonamiento antes de continuar, hacerlo antes de mostrar el cuadro de hipótesis.

```
─── Hipótesis — BR-<ID> / BUG-<ID> ─────────────────────

COMPORTAMIENTO ACTUAL:
  <qué hace el sistema hoy>
  Evidencia: <file>:<line>  [E|I|H]

COMPORTAMIENTO ESPERADO:
  <qué debería hacer>

EJEMPLO CONCRETO — ANTES vs DESPUÉS (obligatorio, no es opcional):
  Entrada:  <un caso concreto y reproducible: input, request, estado o comando exacto —
             no "un usuario con datos inválidos" sino el dato que dispara el defecto>
  ANTES:    <la salida/efecto observable HOY con esa entrada>   [E|I|H] + evidencia
  DESPUÉS:  <la salida/efecto observable con el fix aplicado>    [H] hasta validarse
  <Por qué obligatorio: una causa raíz correcta puede convivir con un fix que no cambia
   nada observable. El ejemplo es lo que hace la hipótesis FALSABLE — y es el criterio
   que /nexus-testing va a verificar y el que /nexus-correct usa para saber si terminó.
   Honestidad §2.6: el ANTES se cita con evidencia (o se marca [I] si es inferido del
   código sin ejecutar); el DESPUÉS es PREDICCIÓN — nunca se escribe como [E] antes de
   que exista la corrección validada. Si no puedes construir el ejemplo, dilo: es señal
   de que no entendés el defecto todavía, no un trámite a completar.>

CAMINO ACTUAL Y SUS SALIDAS (obligatorio — dos tablas, en texto plano):

  El camino que el sistema recorre HOY para la entrada del ejemplo, paso a paso:

    paso                        resultado         va a
    --------------------------  ----------------  --------------------
    <funcion o decision>        <lo que devuelve> <siguiente paso>

  Y TODAS LAS SALIDAS del camino — no solo la que falla:

    salida                cuando                      cuantos
    --------------------  --------------------------  -----------
    <salida sana>         <bajo que condicion>        <cuantos casos>
    <la que falla>        <bajo que condicion>        <cuantos casos>   <- el defecto

  <Por que la segunda tabla es obligatoria: la prosa permite no mencionar una rama, y una
   rama no mencionada es un impacto mal medido. Ocurrio el 2026-09-08 en FIX-20260908-002:
   la hipotesis afirmo "26 de 44 parametros no pueden disparar el re-enganche" y el debug
   lo corrigio a 37 COMANDOS, porque Path B rescata los 40 de un solo input. Esa rama
   existia en el codigo y no aparecia en el analisis. Una tabla que exige un numero por
   salida no deja dejarla vacia. Si no puedes llenar una fila, no conoces esa rama todavia
   -- eso es el hallazgo, no un tramite.>

  <Formato: texto plano o tabla, nunca mermaid ni un renderizador. El artefacto se lee en
   la terminal, en un `diff` y en un `grep`; un diagrama que necesita motor no se lee en
   ninguno de los tres. Decidido por el architect el 2026-09-08.>

CAUSA RAÍZ:
  <por qué ocurre — cada afirmación con su nivel [E/I/H]>

CAMBIO PROPUESTO:
  <descripción técnica — qué cambiar, dónde, por qué>
  Archivos a modificar: <lista>

CONFIANZA — dos métricas (A-07):
  causa raíz : [E]|[I]|[H]  — mínimo SOLO sobre las afirmaciones que sostienen la causa raíz
  global     : [E]|[I]|[H]  — mínimo sobre TODAS las afirmaciones (el piso honesto)
  <una afirmación periférica [H] baja la global pero no necesariamente la causa raíz;
   CORRECT usa root_cause_confidence para decidir si proceder>

BRs EN RIESGO:  (AVISO = verification_status: pending — regla no validada)
  [alto]  BR-XXX — <riesgo>  [AVISO si pending]
  [medio] BR-XXX — <riesgo>  [AVISO si pending]
  [bajo]  BR-XXX — <riesgo>  [AVISO si pending]

NATURALEZA DE LA CAUSA (M3 — reproducir antes de concluir):
  EXPLICITA (código-visible, runtime-independiente) | runtime-dependiente
  <EXPLICITA: el código mismo es la regla (§4) → [E] estático legítimo.
   runtime-dependiente (comportamiento dinámico, cross-flow, estado en ejecución):
   máx [I] hasta reproducir (§2.5 runtime-dependent) → recomendar debug, no skip.
   "No tengo supuestos sin verificar" NO prueba suficiencia estática — el Q7
   (¿qué no analicé?, §2.5) cubre ese punto ciego.>

SUPUESTOS NO VERIFICADOS ESTÁTICAMENTE:
  - <supuesto que solo runtime puede confirmar>
  (si vacío Y la causa es EXPLICITA → [E] sin debug; si la causa es runtime-dependiente
   → [E] solo tras reproducción, aunque la lista esté vacía — alinea con P.0c)

RECOMENDACIÓN DE DEBUG:
  modo: automated | live | both
  razón: <por qué ese modo para este tipo de bug>
  <si la causa es runtime-dependiente y reproducible → debug NO es opcional para [E]:
   recomendar automated/live, no skip (M3). Si la reproducción es imposible (efectos
   externos, datos faltantes) → degradar a [I] "no confirmada por runtime", no bloquear (§7).>

───────────────────────────────────────────────────────
¿Apruebas esta hipótesis?
  [a] aprobar — registrar y pasar a /nexus-debug
  [m] modificar — ajustar causa raíz o cambio propuesto
  [i] investigar más — hay supuestos que quiero resolver aquí
  [s] skip debug — confirmar sin runtime (se registra la decisión)
  [d] descartar — este bug no se corrige ahora
```

### Phase C — Anti-Confirmation Bias (PS §2.5)

Ejecutar antes de P.6 **solo cuando dispara el gate §2.5** — severity >= HIGH (del bug o de
un BR-en-riesgo) · `confidence_level` <= MEDIUM tras el kill-check de P.4.4 · ó >=2 Cognitive
Risk Indicators activos. Si el gate no dispara, Phase C no corre; registrar en
`fix_log.yaml#hypothesis` `phase_c: not_triggered (gate §2.5 inactivo)` — no presentarla como
rigor aplicado (§2.6 anti-simulación). (M1, decision_log: antes corría con "cualquier supuesto
sin verificar", lo que la disparaba casi siempre — ceremonia, no escepticismo gateado.)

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

### P.5b — Mejoras adyacentes (obligatorio declarar, aunque sea para decir que no hay)

> **Va DESPUÉS de la hipótesis a propósito** (movido de P.4.5 en v1.27.0). Buscar mejoras
> antes de tener una causa raíz es otra tarea exploratoria sin blanco compitiendo con el
> diagnóstico — exactamente el patrón que P.4.0 corrige. Primero se entiende el defecto;
> recién después se mira alrededor.

Al investigar el defecto se lee código que nadie más va a mirar con esta atención. Lo que
se ve ahí y no se registra, se pierde. Esta fase lo captura **sin arreglarlo** — es el
patrón registrar-no-arreglar que el framework ya usa para los hallazgos fuera de alcance.

Responder explícitamente, incluso en negativo:

```
MEJORAS DETECTADAS: <N>   |   ninguna
  [tipo] <qué mejorar>  ·  <file>:<line>
    Por qué:  <qué problema real evita — no "es más limpio">
    Antes:    <cómo se comporta o se lee hoy>
    Después:  <cómo quedaría>   [H] — propuesta, no medida
    Clase:    defecto latente | cambio | deuda estructural
```

Reglas que la acotan (sin esto, FIX se convierte en un motor de refactor):

- **No se aplican acá.** FIX analiza; aplicar es de CORRECT (si es `defecto`) o de
  DESIGN→BUILD (si es `cambio`). Una mejora aplicada de contrabando junto al fix rompe la
  contención del `final_scope` que A.6 de CORRECT verifica.
- **Clasificar es obligatorio**, porque decide el destino: `defecto latente` → candidato a
  su propio FIX-ID; `cambio` → `/nexus-design`; `deuda estructural` → queda registrada.
- **"Ninguna" es una respuesta legítima y frecuente.** Inventar mejoras para llenar la
  sección es ruido que compite con el defecto real (§2.6: no inflar el aporte). Si el área
  está sana, dilo.
- **Nada de estilo sin consecuencia.** Si no puedes nombrar qué falla concreta evita, no es
  una mejora: es una preferencia.

**No se persiste.** `.nexus/structural_debts.yaml` quedó **retirado el 2026-08-26**: en
todos los campos medidos no lo leía ninguna skill, ningún hook y ningún check — ni por ruta
ni por nombre. Escribir deuda que nadie consulta es papelería aunque la deuda sea real.

**Lo que NO cambia:** la clasificación de esta fase sigue siendo obligatoria, porque decide
el destino de cada mejora adyacente. Lo que cambia es dónde termina la rama
`deuda estructural`: se **nombra en la Tarjeta de Skill** de esta corrida y muere ahí, en vez
de ir a un archivo sin lector. Las otras dos ramas conservan su destino real
(`defecto latente` → su propio FIX-ID; `cambio` → `/nexus-design`).

**Declarado, no resuelto:** que la deuda estructural no tenga consumidor es un hueco de
diseño, no una consecuencia deseada del retiro. Si merece uno, es decisión del architect —
y entonces el artefacto se reabre con lector, que es su condición de reapertura.

### P.6 — Registro en fix_log.yaml (Modo 1)

**Schema validation antes de escribir:**
Verificar que todos los campos requeridos están presentes y bien formados.
Si alguno falta → halt con diagnóstico: "Campo `<campo>` requerido para status `proposed`."

**Validación mecánica antes del `rename` (regla Q, obligatoria).** Escribir a `fix_log.yaml.tmp`
y correr `python ~/.claude/nexus/tools/validar_artefacto.py .nexus/fix_log.yaml.tmp --solo-parse`;
solo con código 0 se reemplaza el archivo. El parse estricto rechaza claves repetidas, que es
exactamente lo que dejó ilegible `fix_log.yaml` en tres proyectos de la máquina (`status`
duplicado dentro de una entrada, 2026-09-06): PyYAML se queda con el último en silencio y el
lector del índice rechaza el archivo entero. El comando y su primera línea van en la Tarjeta.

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
    root_cause: "<causa raíz>"
    evidence:
      - file: "path/file.py"
        line: 42
        detail: "<qué muestra>"
        confidence: E | I | H
    proposed_change:
      description: "<qué cambiaría>"
      files_affected: []
      brs_at_risk:
        - br_id: BR-XXX
          impact: alto | medio | bajo
    unverified_assumptions: []
    global_confidence: E | I | H
    debug_recommendation: automated | live | both
    debug_reason: "<razón>"

  debug_skipped: false
  architect_approved: true
  generated_at: <timestamp>
```

Actualizar `_state.yaml#knowledge_layer.fix`:
- `status`: `not_started` → `has_pending`
- `progress.proposed`: incrementar en 1

Actualizar `validation.yaml` si existe anotación para este `br_id`:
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

## MODO 2 — Confirmación post-debug

### P.7 — Cargar y validar estado

1. Leer `fix_log.yaml`. Buscar `fix_id`. No encontrada → halt con diagnóstico claro.
2. **Schema validation del estado esperado:**

```
Status actual: <status>

Si status == proposed (sin debug):
  → Este fix no pasó por nexus-debug.
  Opciones:
    [d] correr /nexus-debug FIX-<ID> primero (recomendado)
    [s] continuar igual — registrar como debug_skipped

Si status == confirmed | applied | verified:
  → Este fix ya fue confirmado el <fecha>.
  ¿Quieres re-analizar con nueva evidencia? [s/n]

Si status == debug_done → continuar normalmente.
```

### P.8 — Síntesis de evidencia

Leer ambas secciones de `fix_log.yaml#FIX-<ID>`:
- `hypothesis` — lo que el análisis estático produjo (Modo 1)
- `debug` — lo que nexus-debug produjo (runtime)

Cruzar y determinar outcome:

**a) Confirmada** — la evidencia de runtime valida la causa raíz estática.
- Upgradeaa confianza a `[E]` (evidencia de dos fuentes independientes)
- Sella alcance con los archivos originales

**b) Expandida** — debug encontró archivos adicionales comprometidos o más BRs en riesgo.
- Mantiene la causa raíz original
- Agrega `additional_files_compromised` al alcance
- Actualiza `brs_at_risk` con los nuevos hallazgos

**c) Corregida** — la causa raíz real es diferente de lo que el análisis estático sugirió.
- Reformula causa raíz desde la evidencia de runtime
- Genera `risks_discarded`: lista de `brs_at_risk` del Modo 1 que ya no aplican
- Confianza `[E]` si la evidencia de runtime es directa

### P.9 — Propuesta de confirmación

```
─── Confirmación — FIX-<ID> ────────────────────────────

OUTCOME: <confirmed | expanded | corrected>

CAUSA RAÍZ FINAL:
  <causa raíz — actualizada si outcome == corrected>
  Confianza: [E] — estático + runtime

ALCANCE FINAL:
  Archivos: <N total>
    <lista de todos los archivos, incluyendo los de debug>
  BRs en riesgo: <N total>
    <lista actualizada>

[Si corrected]:
RIESGOS DESCARTADOS (del análisis estático):
  - BR-XXX: <por qué ya no aplica>

SUPUESTOS RESUELTOS POR DEBUG:
  - <supuesto original> → <qué confirmó debug>

───────────────────────────────────────────────────────
¿Apruebas esta confirmación?
  [a] aprobar — sellar como confirmed, proceder a /nexus-correct
  [m] modificar — ajustar alcance o causa raíz
  [r] rechazar — descartar este fix
```

### P.10 — Actualizar fix_log.yaml (Modo 2)

**Schema validation antes de escribir:**
Verificar que `debug` section existe con campos requeridos.
Si falta → halt: "fix_log.yaml#FIX-<ID>.debug incompleto — ¿nexus-debug completó su ejecución?"

```yaml
# Agregar a la entrada existente:
  confirmation:
    outcome: confirmed | expanded | corrected
    root_cause_final: "<causa raíz sellada>"
    confidence_final: E | I | H
    evidence_sources: [static, runtime]  # o [static] si debug fue skipped
    additional_files_compromised: []
    additional_brs_at_risk: []
    risks_discarded: []                  # solo si outcome == corrected
    claims_obsoletos:              # lo que la evidencia de runtime DEJO SIN VIGENCIA
      - claim: "<la afirmacion del Modo 1 que ya no rige, citada tal cual>"
        origen: hypothesis.evidence | hypothesis.proposed_change
        reemplazada_por: "<la afirmacion que rige ahora, con su medicion>"
        motivo: "<que la corrigio>"
    assumptions_resolved: []
    final_scope:
      files: []
      brs: []
    confirmed_at: <timestamp>
  status: confirmed
```

**Marcar lo obsoleto, no borrarlo ni dejarlo intacto (regla dura).** Si la evidencia de
runtime corrige una afirmacion del Modo 1 —un numero de impacto, un alcance, una causa
parcial— esa afirmacion NO se borra (se perderia el aprendizaje: alguien volveria a
calcularla igual) ni se deja como estaba (miente con el mismo grado `[E]` que la nueva).
Se registra en `claims_obsoletos` con lo que la reemplaza.

Medido el 2026-09-08 en `FIX-20260908-002`: la entrada quedo con «26 de 44 parametros»
`[E]` y «37 comandos» `[E]` conviviendo, sin nada que indicara cual regia. Quien lo lea en
tres meses no puede saber que la primera fue corregida — y CORRECT toma el alcance de ahi.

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

## P.10b — Enganche con nexus-bugs (si el defecto está registrado en `docs/bugs/`)

Al recibir el reporte: `bugs_resolver.py crear` si no existe. Tras `--confirm` (causa raíz `[D]`):
`bugs_resolver.py avanzar <BUG-ID>` a `diagnosticado`, y volcar las hipótesis que el kill-check
mató a `## Descartado` del bug — en el momento, no al cerrar. Contrato de exit codes del
resolver: ante `2` (regla) se reporta la regla citada al architect, **nunca se reintenta
variando el mensaje**; `4` es bug del resolver, no regla.

## P.11 — Resumen de sesión

```
--- NEXUS-FIX sesión completa --------------------------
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

- No genera instrucción de implementación — eso es nexus-correct.
- No corre tests ni accede a runtime — eso es nexus-debug.
- No avanza automáticamente a debug ni a correct — el architect decide.
- No toca registry ni validation.yaml excepto para marcar `pending_fix` y `linked_fix`.
- No modifica código.

---

## Tarjeta de Skill (CORE §22)

```
┌─ NEXUS-FIX  ·  outcome: <status> ─────────────────────────────┐
│ 1. ¿QUÉ HICE?   <Modo 1: hipótesis | Modo 2: confirmación>     │
│ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?                                      │
│    ✓ hipótesis aprobada por architect                          │
│    ✓ kill-check negro siempre · 6 sombreros si gate §2.5       │
│    ✓ BRs en riesgo identificadas                               │
│    ✓ schema validation antes de escribir fix_log.yaml          │
│    ✓ artifact_validates_mech  validar_artefacto.py --solo-parse -> 0 │
│ 3. ¿QUÉ NO SÉ?   supuestos sin verificar · debug pendiente     │
│ 4. EVIDENCIA   .nexus/fix_log.yaml                             │
│ 5. ¿QUÉ SIGUE?   /nexus-debug FIX-<ID> | /nexus-correct FIX-<ID> │
└──────────────────────────────────────────────────────────────────┘
```

**Y la anexa** (CORE §22.2 regla 5): rendirla en la terminal no basta — lo que la skill
observó se pierde con el scroll. Al cerrar, en cualquier outcome:

```
python nexus/tools/bitacora.py append --skill nexus-fix --outcome <outcome> --run-id <run_id> --archivo -
```

## Compliance

- [x] Anexa esa Tarjeta a `.nexus/bitacora.md` (CORE §22.2 regla 5).
- [x] Gate de Sentinel antes de investigación.
- [x] Hipótesis explícita con [E]/[I]/[H] por afirmación antes de cualquier propuesta.
- [x] Kill-check del sombrero negro siempre antes de formular; seis sombreros completos condicional al gate §2.5 (M1).
- [x] BRs del registry consumidas como input bajo HVP, no verdad; el código actual gana si las contradice (M2, §15.2).
- [x] Causa runtime-dependiente no se concluye [E] sin reproducción; reproducción imposible degrada a [I], no bloquea (M3).
- [x] Architect sign-off obligatorio — nunca automático.
- [x] Schema validation de fix_log.yaml antes de cada escritura.
- [x] Rutas de recuperación para status inesperado en Modo 2.
- [x] `--skip-debug` registra la decisión explícitamente — nunca silencioso.
- [x] Project Isolation — opera sobre .nexus/ del proyecto activo.
