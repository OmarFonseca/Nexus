---
name: nexus-design
description: >
  NEXUS Capa K — disenador de funciones nuevas (prospectiva: planea lo que NO existe).
  Verifica la idea contra el conocimiento del sistema (operational_map, flows, BRs — como
  hipotesis a confirmar contra el codigo, B2/M2) ANTES de proponer un plan. NO escribe
  codigo: produce un DESIGN verificado que el architect aprueba y nexus-build construye.
  Trigger: "/nexus-design", "quiero agregar X", "planea esta funcion nueva", "como
  encajaria Y en el sistema?", "disena el feature Z". Requiere registry + operational_map.
---

# NEXUS-DESIGN v1.29.0 · Capa K — Diseño de Función Nueva

> **Comply with NEXUS-CORE v1.29.0** en `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

## Propósito

Una función nueva mal planeada duplica lo que ya existe, choca con una regla congelada, o
rompe un flujo sin que nadie lo vea hasta que está construida.

NEXUS-DESIGN es la pata prospectiva del framework: el resto analiza lo que YA existe
(retrospectivo); esta skill planea lo que NO existe todavía, pero anclada en el conocimiento
de lo existente para no diseñar en el vacío.

No construye. Produce un **plan verificado**: qué reusar, qué choca, qué patrón seguir, qué
impacto cross-flow. El architect decide; nexus-build construye.

Lección incorporada de la validación empírica (B2): el conocimiento del sistema (BRs, flows)
se usa como **hipótesis a confirmar contra el código**, no como verdad — una BR puede estar
desactualizada y anclar el diseño en un supuesto falso (§15.2, tratamiento M2).

## nexus_contract

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-design
layer: K
runtime_mode: interactive
requires: [nexus-registry]            # Capa K: precondición real (registry + map) verificada en P.1
produces:
  - .nexus/designs/DESIGN-<YYYYMMDD>-NNN.md   # documento: cuerpo legible + línea status; build re-verifica anchors vs código
inputs:
  request:    {required: true}        # descripción de la función nueva a diseñar
  scope_hint: {required: false}       # módulo/flujo donde el architect cree que cae
preconditions:                        # gates AUTO-ENFORCED — no por PREPARE
  - knowledge_base_present: true      # .nexus/registry + operational_map existen — gate P.1
registry_load_strategy:
  scoped_by_flow: true                # carga BRs/flows del área donde caería la función
scope_limits:
  no_code_modification: true          # design NUNCA escribe código (eso es build / fix)
  no_remediation_planning: true       # no ordena fixes existentes (eso es nexus-rpe)
  no_registry_modification: true      # no congela reglas (eso es nexus-registry)
  no_validation: true                 # no valida comportamiento (eso es validate / testing)
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

## Invocación

```
/nexus-design "agregar exportación de cartera a CSV"        # diseña esta función
/nexus-design "notificaciones por email" --scope cobranza   # con pista de dónde cae
```

---

## P.0 — Header de ejecución (CORE §13-HE)

**Primera instrucción, antes de cualquier tool call.** Obtener `repo_root` con
`git rev-parse --show-toplevel` (si falla: `[sin git]`). Renderizar inmediatamente:

```
====================================================
  NEXUS-DESIGN  v1.29.0  |  Capa K - diseno de funcion nueva
  proyecto : <basename(repo_root)>  |  request: "<request>"
====================================================
```

Luego leer `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

## P.1 — Gate de conocimiento + construcción del andamiaje (precondición auto-enforced)

NEXUS no puede verificar una función nueva contra un sistema que no conoce — y **el valor de
design sobre un proyecto NEXUS-preparado es ANCLAR en el conocimiento curado, no re-leer el
código desde cero.** Si design termina apoyándose en `file:line` crudos cuando había flows y
BRs disponibles, falló su propósito (defecto observado: una corrida real citó 0 de 236 BRs y
0 de 20 flows, y fabricó IDs de registry que no existían).

1. **Precondición.** Si no existe `.nexus/registry` y `.nexus/operational_map` → halt
   `no_knowledge_base` ("corre /nexus-prepare primero; sin el modelo, diseñar sería a ciegas").
2. **Construir el andamiaje (obligatorio, ANTES de leer código crudo).** Del área indicada por
   `scope_hint` (o del sistema), materializar explícitamente:
   - **flows** del `operational_map` / `flows.yaml` que caen en el blast-radius estimado de la
     petición — por slug.
   - el **conjunto scoped de BR / AC / TC / INV** del registry que gobiernan esos flows — por
     ID real (leídos del registry, no inventados).
   - los **findings de `audit.yaml`** (riesgos/deuda ya conocidos) en esa área.
   - los **captures** de `.nexus/captures/` que toquen el área (conocimiento tácito que el
     architect ya registró — decisiones, escenarios, restricciones), como hacen fix/debug.
   Este andamiaje es el SPINE del diseño. El código crudo entra después, como **evidencia
   `file:line` bajo** una claim anclada en un flow/BR — nunca en su lugar.
   *(Solape S7: esta agregación BR↔código↔test es la misma vista que ensambla `nexus-trace`,
   que además verifica que cada test citado exista antes de darlo por cubierto. Si necesitas
   la trazabilidad como respuesta —y no solo como insumo del diseño— usa `/nexus-trace`.)*
3. **Regla anti-fabricación (dura).** Todo `BR-/AC/-TC/-INV-` citado DEBE existir en el registry
   (verificable por ID). Si no encontrás el ID, es un hallazgo de código, no una regla:
   etiquétalo como `[code-finding]`, no como un ID inventado. Fabricar un ID = halt y re-anclar.

## P.2 — Comprensión + diálogo de clarificación (el corazón interactivo)

design es Capa K **interactiva**: su valor es partir de una petición vaga y, apoyado en el
andamiaje de P.1, conducir al architect a las decisiones que el diseño necesita. No asume:
pregunta. Esta fase NO es opcional ni se resume en "preguntar si algo es ambiguo".

**P.2.a — Presentar lo que NEXUS ya sabe (apertura).** Abrir mostrando al architect un resumen
del andamiaje de P.1: *"esto es lo que NEXUS sabe de tu sistema en esta área"* — los flows, las
BRs/AC/TC y los riesgos de audit que la petición tocaría. Así las preguntas se ven ancladas en
su arquitectura real, no genéricas. Es el "tenemos esto" que da sentido a lo que sigue.

**P.2.b — Derivar las decisiones abiertas (proactivo).** Reformular la petición en el UOM (§1.1)
y, **de cada componente del andamiaje que la petición toca, derivar la decisión operativa o
arquitectónica que implica** y planteársela al architect — aunque él no la haya mencionado. El
deber es SACAR las dudas que surgen de la arquitectura y del uso operativo, no esperar a que
aparezcan. Ej.: si toca un endpoint de entrada y uno de salida, preguntar entrada vs salida por
separado; si toca un catálogo/almacén de datos, preguntar qué pasa con esos datos; si toca
validadores de dominio, preguntar si el dominio cambia.

**P.2.c — Gate conversacional (parar y esperar).** Si alguna decisión abierta **cambia el
diseño**, PARAR aquí y esperar la respuesta del architect ANTES de FASE 2 — no diseñar sobre un
supuesto que una pregunta resolvería. Las dudas que NO cambian el diseño se registran como
supuestos [H] en P.8 (no bloquean). Declarar explícitamente qué se entendió y qué queda abierto.

**P.2.d — Acotar el alcance.** Si la petición es grande (apunta a `system_wide` o a varios flows
no relacionados), ofrecer **acotarla o dividirla en sub-diseños** antes de diseñar el todo: un
DESIGN monolítico que mezcla decisiones independientes es más difícil de aprobar y de construir.

## FASE 1 — Verificación contra lo existente (read-only)

### P.3 — ¿Ya existe algo parecido? (anclado en el andamiaje de P.1)

Recorrer los **flows del andamiaje** y el **conjunto scoped de BRs** primero — el reuso se
expresa por **flow-slug y BR/AC/TC-ID real**, con `file:line` como evidencia de soporte. Reportar:
- **Ya existe:** si un flow o una capacidad cubierta por una BR ya hace lo pedido → decirlo y
  parar (citar el flow-slug / BR-ID); quizá no hay nada que construir.
- **Existe pero se comporta distinto a lo pedido:** el caso ambiguo, y hay que resolverlo acá.
  Si el comportamiento actual **contradice** una BR/AC documentada, es `defecto` → **parar y
  derivar a `/nexus-fix`**, no diseñar encima. Si el caso pedido simplemente **nunca estuvo
  especificado**, es `cambio` legítimo y sigue por acá. Decir cuál de los dos es, con la
  evidencia que lo sostiene: quien invoca DESIGN directamente no pasó por el ruteo de FIX, así
  que ésta es la única barrera antes de construir sobre un defecto.
- **Existe parcial:** qué flow/módulo/patrón ya documentado se reusa en vez de duplicar.
- **No existe:** confirmado como función genuinamente nueva — y si el área SÍ tenía flows/BRs
  cargados pero ninguno aplica, decir por qué (no basta "no encontré nada").


### P.3.1 — Demostrar el mecanismo actual (gate, CORE §2.9)

P.3 no cierra con una conclusión: cierra con una demostración. Antes de pasar a FASE 2 hay que
reconstruir **el camino que el sistema recorre hoy** para el comportamiento pedido —qué recibe,
por dónde pasa, qué decide en cada punto, y dónde se pierde lo que hace falta— y declarar **por
qué ese camino no basta**.

- **El camino se muestra con sus salidas, en texto plano.** Dos tablas: la cadena paso a paso
  (`paso | resultado | va a`) y **TODAS LAS SALIDAS** del camino (`salida | cuando | cuantos`),
  no solo la que motiva el diseno. La prosa permite no mencionar una rama, y una rama no
  mencionada es un impacto mal medido: el 2026-09-08 un analisis afirmo «26 de 44 parametros»
  y la rama que rescataba 40 casos no aparecia en el texto. Si no puedes llenar una fila, no
  conoces esa rama todavia. Nunca mermaid ni nada que necesite renderizador: el artefacto se
  lee en la terminal, en un `diff` y en un `grep`.
- **La ausencia no es demostración.** «No existe el componente X» es un grep negativo: prueba
  que no está con ese nombre, no que el camino actual no resuelva el caso por otra vía. Lo que
  vale es el flujo reconstruido de punta a punta.
- **Si el caso trae un ejemplo concreto, reproducirlo es OBLIGATORIO antes de analizarlo**
  (`NEXUS-PRINCIPLE-005`, §2.10). Primero se verifica que cada entidad nombrada existe —el id,
  el comando, el endpoint, la tabla—, después se captura el estado del sistema, y recién
  entonces se traza el camino. Un camino trazado con estado que construyo yo a partir del texto
  del requerimiento demuestra que entendi el texto, no el sistema, y su techo es `[I]`. Y medir
  componentes con estado real tampoco es reproducir: el sintoma se corre de punta a punta por
  el camino de produccion, y la propuesta cita `reproducción: <comando> → <salida>` o dice
  «no reproducido» (§2.10, clausula 4).
- **Evidencia ejecutada, no leída.** El grado `[E]` exige la corrida que lo produjo (§2.3 HVP):
  un repro sobre las funciones reales, una traza, una consulta al conocimiento. Leer el código
  y afirmar cómo se comporta es `[I]`, y se etiqueta así.
- **La causa, no el síntoma.** Aislado el punto donde falla, barrer la familia: si la limitación
  es una tabla incompleta, medir cuántos casos de la clase caen. Ese número decide si el arreglo
  cierra el caso o cierra la clase.
- **Si el camino actual SÍ basta**, el diseño termina acá — no hay nada que construir, y eso es
  un resultado, no un fracaso.

Sin esta demostración el diseño no pasa a FASE 2. Proponer sobre un mecanismo que nunca se trazó
es una propuesta sobre supuestos, que es justo lo que §2.9 prohíbe.

### P.3b — ¿Otro proyecto de esta máquina ya lo tiene? (índice de máquina, CORE §12.5)

Solo si P.3 concluyó «No existe» o «Existe parcial». Correr
`python ~/.claude/nexus/tools/indice_consulta.py --buscar "<dos o tres palabras de la función>"
--excepto <project_id>` y leer las primeras filas. Por cada candidato: proyecto, id, path, commit
indexado y cuántos commits va adelante ese repositorio.

- **Sin índice o sin filas:** decirlo en una línea y seguir. NO es un halt; el reuso entre
  proyectos es opcional y su ausencia no bloquea un diseño.
- **Con candidatos:** listarlos en `## Reuso › Entre proyectos` con grado **[H]** (es una pista con
  ancla, no evidencia: este proceso no leyó ese repositorio ni puede hacerlo), y proponer al
  architect UNA de tres salidas: **(a) copiar y adaptar**, citando el archivo del proyecto origen
  que el architect abrirá; **(b) extraer a librería compartida**, que es un DESIGN aparte;
  **(c) descartar**, con el motivo, para que nadie vuelva a buscar lo mismo.

Nunca se lee el `.nexus/` del otro repositorio, ni se cita su BR como si fuera de este: un ID ajeno
en el registry propio es contaminación cruzada, que es justo lo que §12 previene. Un candidato con
`commits_adelante > 0` puede citar una línea que ya se movió; decirlo al proponerlo.

### P.4 — ¿Choca con algo? (contra el conjunto scoped, por ID real)

Confrontar la función pedida contra el conjunto BR/AC/TC/INV del andamiaje:
- ¿Contradice una BR/AC/TC del registry? → citar el **ID real** + su `verification_status` +
  el `file:line` de su evidencia.
- ¿Rompe o altera un flow existente? → citar el slug.
- ¿Viola un invariante (NEXUS-INV-* del proyecto)? → citar el `inv_id`.
- **Cada conflicto se etiqueta [E]/[I]/[H]** (B2/M2): una BR es hipótesis hasta confirmarla
  contra el código actual. Si una BR parece chocar, verificar el código real antes de afirmar
  el conflicto — la BR puede estar stale (gana el código, → SENTINEL). El `file:line` confirma;
  no reemplaza al ID.

### P.5 — ¿Choca con una skill o capacidad ya existente?

(petición explícita del architect) Verificar que la función pedida no duplique algo que el
sistema ya hace por otra vía. Reportar solapamientos.

### P.5.1 — Self-check de anclaje (honestidad, §2.6)

Antes de pasar a FASE 2, contar: ¿cuántos flows y BRs/AC/TC del registry ancló el análisis?
Sobre un proyecto preparado (registry done), **un diseño que cita ~0 flows y ~0 BRs es una
señal de alarma** — o el área es genuinamente greenfield (declararlo y justificar por qué la
petición no toca nada modelado), o el análisis se saltó el andamiaje y debe **re-anclar (volver
a P.3 con el conjunto scoped en mano)**. No entregar un diseño code-only en silencio cuando
había conocimiento curado disponible.

## FASE 2 — Diseño del plan

### P.6 — Patrón arquitectónico a seguir

Del discover / map, identificar el patrón del sistema (layered, chassis+variations, etc.) y
cómo la función nueva debe encajar en él para no introducir un estilo ajeno. Proponer dónde
vive (capa, módulo).

### P.7 — Blast-radius estimado

Qué flujos, módulos y BRs tocaría la función nueva. Estimación honesta etiquetada [I]/[H] (no
se puede medir con certeza algo que no existe aún). Marcar el alcance con el enum §21.1:
`flow_only | module | cross_module | system_wide`.

### P.8 — Plan verificado (el entregable)

Producir un plan que incluye: qué se reusa (P.3) y qué se construye nuevo · conflictos
detectados (P.4/P.5) y cómo el diseño los resuelve o evita · patrón y ubicación (P.6) ·
blast-radius y BRs/flows afectados (P.7) · supuestos abiertos, cada uno [E]/[I]/[H], con qué
los confirmaría · preguntas pendientes para el architect.

**Plantilla del DESIGN (documento `.md`, no YAML).** Un diseño es un documento que el architect
lee y aprueba — narrativa, decisiones, plan por pasos — no un record. Se escribe como Markdown
con **encabezados H2 fijos** (para que nexus-build los navegue) y una **línea `status:`** que
build usa como gate. Los `file:line` y los IDs (BR/AC/TC/flow-slug) van **inline** en el texto;
build los re-verifica contra el código (M2), así que no se duplican en un bloque máquina aparte
(eso sería ceremonia redundante). Encabezados obligatorios:

```markdown
---
id: DESIGN-<YYYYMMDD>-NNN
titulo: <request en una linea>
tipo: design
estado: borrador          # borrador | espera-decision | aprobado | cerrado
severidad: <alta|media|baja>
alcance: <flow_only | module | cross_module | system_wide>   # §21.1
actualizado: <YYYY-MM-DD>
---

# DESIGN-<YYYYMMDD>-NNN — <request en una línea>

> **En una línea.** <de qué va, para quien abre el archivo y decide si sigue leyendo>

## Decisiones (<n> tomadas · <m> esperan tu respuesta)
<tabla: # · decisión · estado (tomada | espera). Las que esperan llevan abajo su subsección
 con ejemplos concretos: sin un ejemplo, "no me queda claro" es la respuesta esperable.
 Incluye los supuestos abiertos cuyo confirmar_con es el architect — es lo mismo, y tenerlo
 en dos lugares hace que se responda uno solo. Si no hay ninguna: "ninguna — listo para aprobar">

## Hallazgos (<n> · <k> severidad alta)
<tabla: severidad (alta|media|baja) · hallazgo · evidencia (file:line o la corrida). Lo
 derivado a otra skill va en una fila con severidad "—" y su destino>

## Reproducción

`reproducción: <comando> → <salida>` del síntoma reportado, corrido de punta a punta por el
camino de producción — o «no reproducido», que también es un resultado (§2.10, cláusula 4).

## Requerimientos
<qué se pide y qué NO; decisiones de alcance resueltas con el architect>

## Andamiaje (P.1) — flows y reglas del área
<flows por slug · BR/AC/TC/INV por ID real · findings de audit en el blast-radius>

## Camino actual (P.3.1) — cómo funciona hoy y por qué no alcanza
<el flujo reconstruido de punta a punta + la evidencia que lo produjo (corrida, traza) con su
 grado [E/I/H] + dónde se pierde lo que hace falta. Si el camino actual basta, el diseño cierra acá
 Dos tablas en texto plano: la cadena (paso | resultado | va a) y TODAS LAS SALIDAS
 (salida | cuando | cuantos). Una rama sin fila es un impacto mal medido>

## Reuso (P.3)
<qué flow/módulo/patrón ya existe se reusa — flow-slug / BR-ID, con file:line de evidencia>

### Entre proyectos (P.3b) — omitir la subsección si no corrió o no hubo candidatos
<proyecto · id · path · commit indexado · commits adelante · salida propuesta (copiar y adaptar |
 extraer a librería | descartar) + motivo. Todo [H]: pista del índice, sin verificar en su código>

## Arquitectura y ubicación (P.6)
<patrón a seguir + dónde vive la función; pasos de implementación si aplica>

## Alcance de archivos
<lista estimada de archivos a crear/modificar — el denominador del check post-apply de nexus-build>

## Conflictos (P.4/P.5)
<por ID real: regla, confianza [E/I/H], verification_status, cómo el diseño lo resuelve.
 Hallazgos sin ID de registry → marcados [code-finding], nunca un ID inventado>

## Supuestos abiertos
<cada uno: confianza [E/I/H] + confirmar_con (architect | codigo | runtime)>

## Phase C  (C.2 siempre; C.1/C.3 solo si corrió el gate §2.5)
<contraevidencia buscada, alternativa, ajuste; o "0 cambios" si no alteró nada>
```

### Phase C — Anti-confirmation bias (C.2 siempre; C.1/C.3 condicionales, B2/M1)

Corre **tras P.8 y ANTES de P.9** (entregar) — NO por default. SOLO si se disparan los Cognitive
Risk Indicators del gate §2.5 (el diseño toca algo `system_wide` · hay un conflicto de severidad
alta · ó confianza baja en un supuesto clave). Si corre:
- **C.1** Buscar activamente evidencia que debilite el plan — el reuso propuesto podría no
  aplicar, el conflicto detectado podría ser una BR stale (no un choque real).
- **C.2** Documentar al menos una alternativa de diseño (aunque sea para descartarla).
- **C.3** Si aparece evidencia que cambia el plan, revisarlo ANTES de entregar (P.9).

**C.2 corre siempre**, dispare o no el gate: por CORE §2.9 la alternativa elegida se justifica
contra las descartadas —impacto, reuso, complejidad, riesgo— sobre el comportamiento actual que
P.3.1 ya demostró. Sin ese contraste no hay decisión, hay preferencia. Si el gate no dispara,
C.1 y C.3 no corren. Si Phase C corre y no cambia nada, declararlo ("Phase C corrida, 0
cambios") en vez de presentarla como rigor (§2.6 anti-simulación).

### P.9 — Registro y entrega

Crear `.nexus/designs/` si no existe (igual que inventory crea `.nexus/` — no asumir el dir).
Guardar el plan en `.nexus/designs/DESIGN-<YYYYMMDD>-NNN.md` con la plantilla de P.8, atomic
write (CORE §17). **NO construye.** Entregar al architect con la Tarjeta. El plan es el input de
`nexus-build` si el architect cambia la línea `status:` a `approved`.

---

## Lo que NEXUS-DESIGN NO hace

- No escribe ni modifica código — produce un plan; nexus-build (o nexus-fix) construye.
- No planea remediación de bugs existentes ni ordena fixes — eso es nexus-rpe.
- No congela reglas — eso es nexus-registry.
- No valida comportamiento — eso es nexus-validate / nexus-testing.
- No decide si se construye — entrega el plan; el architect decide.

---

## Tarjeta de Skill (CORE §22)

```
┌─ NEXUS-DESIGN  ·  outcome: <status> ──────────────────────────────┐
│ 1. ¿QUÉ HICE?   Mostré lo que NEXUS sabe, aclaré decisiones        │
│    abiertas con tú, y produje un plan anclado.                    │
│ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?                                         │
│    ✓ camino actual demostrado antes de proponer (§2.9 · P.3.1)     │
│    ✓ anclado en flows + BRs reales del registry (no code-only)     │
│    ✓ IDs verificados — 0 fabricados; file:line = evidencia         │
│    ✓ conflictos [E]/[I]/[H] — BR=hipótesis, código manda (M2)      │
│    ✓ self-check de anclaje pasado (§2.6) · blast-radius declarado  │
│    ✓ decisiones abiertas planteadas al architect (P.2)             │
│ 3. ¿QUÉ NO SÉ?   supuestos abiertos [H] a confirmar al construir   │
│ 4. EVIDENCIA   .nexus/designs/DESIGN-<id>.md                       │
│ 5. ¿QUÉ SIGUE?   architect decide → /nexus-build DESIGN-<id>       │
└───────────────────────────────────────────────────────────────────┘
```

**Y la anexa** (CORE §22.2 regla 5): rendirla en la terminal no basta — lo que la skill
observó se pierde con el scroll. Al cerrar, en cualquier outcome:

```
python nexus/tools/bitacora.py append --skill nexus-design --outcome <outcome> --run-id <run_id> --archivo -
```

## Compliance

- [x] Anexa esa Tarjeta a `.nexus/bitacora.md` (CORE §22.2 regla 5).
- [x] `nexus_core_version: 1.29.0` + cumple RULES.md.
- [x] `layer: K`, `runtime_mode: interactive` — contrato §7.1 (requires/produces/inputs/preconditions).
- [x] P.0 renderiza el header de ejecución antes de P.1 (CORE §13-HE).
- [x] NO escribe código — invariante de frontera con nexus-build / nexus-fix.
- [x] BRs del registry consumidas como input bajo HVP, no verdad; el código gana si las contradice (M2, §15.2).
- [x] P.3.1 demuestra el mecanismo actual antes de FASE 2 y C.2 justifica la alternativa elegida (CORE §2.9).
- [x] Afirmaciones con [E]/[I]/[H] (INV-003) — supuestos sin certeza nunca se presentan como hechos.
- [x] Rinde la Tarjeta de Skill al architect (CORE §22).
- [x] Project Isolation — opera sobre .nexus/ del proyecto activo (git rev-parse).
- [x] No toca registry/validate/rpe — fronteras declaradas en scope_limits.
- [x] deletion: propose_only · git_actions {commit: gated, push: forbidden} (NEXUS-INV-007).
