# PILOTO DE USO — ¿el mapa sirve en el flujo real? (cerrado ANTES de correr)

> Protocolo: `nexus/evaluation_protocol.md` **F-G0**, con **L1** (nunca promediar entre clases),
> **L3** (condición ganable) y **L4** (control sin discriminantes ajenos).
> Convención: `[D]` medido · `[I]` inferido · `[H]` hipótesis.
>
> **Nada consultado al mapa al escribir esto.** La clasificación se corre después de fijar el
> criterio, y la medición después de la clasificación.

## Qué mide este piloto, y por qué el banco anterior no alcanza

El banco de F-G1 midió **la herramienta**: recall y precisión por clase de pregunta, contra
verdad `[D]`. Adoptó con C1 16/16 y C2 en 2 de 3.

Lo que **no** midió, y decide si sirve:

> **¿Qué fracción de las preguntas de exploración REALES es del tipo que el mapa contesta?**

Una herramienta que gana 6× en el 10% de las preguntas y es ciega en el 90% **no sirve**, por
más que su recall sea perfecto donde llega. El banco medía puntería; el piloto mide si el
blanco es el que aparece en el campo.

La demo previa ya mostró el riesgo en un caso real: ante «¿qué consume `feed_scope.py`?», el
`grep` encontró **B32 y B33 del manifiesto** y cuatro citas de `SPEC-PARTE-BUG.md`; el mapa
devolvió 3 nodos del propio archivo. Correcto e inútil para esa pregunta.

**NO se mide:** si los partes están bien hechos, si el nivel declarado fue el correcto, ni si
otro operador habría preguntado otra cosa. Eso es juicio del architect.

---

## Universo — preguntas reales, no inventadas por quien evalúa

**`[D]` 53 preguntas de exploración**, extraídas de los campos `territorio[].pregunta` de los
**13 partes** de `adv` que lo declaran (`.nexus/_parte-*.yaml`). Cada una trae:

- la **pregunta** tal como se formuló durante la tarea,
- el **comando** con que se contestó,
- el **resultado** que produjo.

**Mitigación de juez ciego, la más fuerte de esta serie:** las 53 fueron escritas por el
architect entre el 2026-08-17 y el 2026-08-20, **antes de que esta conversación existiera** y
sin saber que serían el universo de un piloto. Ni las preguntas ni su reparto por tipo los
eligió quien corre la prueba. Sigue sin haber juez ciego para la *lectura* del resultado, y eso
se declara: vale como **coherencia interna**, no como eficacia probada.

---

## Clasificación — mecánica, por el COMANDO, fijada antes de ejecutarla

El tipo **no lo asigna mi juicio**: lo decide el comando que el architect usó, que es un dato
objetivo del artefacto. Reglas, en este orden de precedencia:

| Tipo | Regla mecánica sobre el comando | Qué clase de pregunta es |
|---|---|---|
| **T4 runtime** | contiene `uv run python`, `python3 -`, `harness`, o consulta a Mongo | hay que **ejecutar** para saber |
| **T2 familia** | menciona `familias.yaml` | doctrina declarada a mano |
| **T3 ambiente** | menciona `ops/envs/` o `.env` | configuración por ambiente |
| **T6 existencia** | empieza con `find` o `ls` | ¿existe este artefacto? |
| **T5 región** | `sed -n`, o `grep` con `-A`/`-n` sobre **un** archivo nombrado | leer un tramo concreto |
| **T1 símbolos** | `grep -rn` de un símbolo sobre `src/` o el repo | **quién llama / usa / escribe** |
| **T0 otro** | no cae en ninguna | se cuenta aparte, no se promedia |

**T1 es la única clase donde el mapa puede aportar.** Las demás están declaradas como NO-CUBRE
en `EVAL_codegraph-reporte.md`.

## Predicción `[I]`, registrada ANTES de clasificar

Registrarla es lo que permite que el piloto pueda refutarme:

- **T1 será minoría.** `[H]` entre 20% y 35% de las 53. Las preguntas de exploración reales
  tienden a ser de comportamiento y de doctrina, no de estructura.
- **T4 será la clase más grande.** `[H]` La exploración de este architect **ejecuta**: el paso 4
  de `nexus-explorar` dice «si la pregunta es de comportamiento: ejecutar, no leer».

Si T1 resulta mayoritaria, la predicción está mal y **es hallazgo**, con el mismo cuidado que lo
inverso.

---

## Criterios, bidireccionales, fijados ahora

### Métrica 1 — cobertura (¿el blanco aparece?)

| | |
|---|---|
| **SIRVE** | T1 **>= 25%** de las 53 preguntas |
| **NO SIRVE como capa de exploración** | T1 **< 25%** — el mapa contestaría menos de una de cada cuatro preguntas reales, y cablearlo en `nexus-explorar` agrega una consulta que casi siempre falla |

El 25% se fija **ahora**, sin conocer el reparto. Justificación: por debajo de uno de cada
cuatro, el paso extra cuesta más disciplina de la que ahorra.

### Métrica 2 — acierto dentro de T1 (¿le pega al blanco?)

Sobre una **muestra de las T1**, con la verdad `[D]` que el propio parte registró como
`resultado`:

| | |
|---|---|
| **GANA** | recupera la población que el comando original halló, con costo a información equivalente menor o comparable (**L3**) |
| **PIERDE** | pierde miembros que el `grep` sí halló, o cuesta más para la misma información |

### Métrica 3 — el riesgo que importa: ceguera silenciosa

Por cada pregunta **fuera de T1** consultada al mapa: ¿devuelve `0 resultados` (indistinguible
de «no existe») o algo que **declara** que no es su clase?

| | |
|---|---|
| **ACEPTABLE** | el operador puede distinguir ceguera de ausencia sin conocer la implementación |
| **RIESGO CONFIRMADO** | devuelve cero liso, y un agente concluiría «no existe» donde hay ceguera |

Esta métrica **no puede ganarse**: mide un riesgo, y su resultado no cambia el veredicto de
adopción — cambia **cómo hay que citarlo**. Se mide porque un cero mal leído en `nexus-explorar`
produce un parte que declara territorio vacío donde hay territorio.

## Consecuencia, comprometida antes del resultado

| Resultado | Qué se hace |
|---|---|
| T1 >= 25% **y** gana en la muestra | se diseña la integración en `nexus-explorar` paso 3, con el `grep` como red obligatoria para todo lo que no sea T1 |
| T1 >= 25% **y** pierde en la muestra | no se cablea; queda como consulta manual y como derivador de verificación cruzada de bancos |
| **T1 < 25%** | **no se cablea en `nexus-explorar`**, cualquiera sea su acierto. El rol se reduce al de verificación cruzada, y se dice por escrito que la capa computada **no es** una capa de exploración para este flujo |
| ceguera silenciosa confirmada | toda cita del mapa lleva obligatoriamente **clase de pregunta + sello de frescura**, y un cero nunca se escribe como «no hay» en un parte |

**Nunca promediado (L1):** el veredicto se reporta por tipo. No hay número único.

---

# RESULTADO — corrida del 2026-08-26

## Métrica 1 — cobertura: el blanco casi no aparece

**`[D]` Reparto de las 53 preguntas reales**, por la clasificación mecánica fijada antes:

| Tipo | Preguntas | % | ¿el mapa aporta? |
|---|---|---|---|
| **T4 runtime** — hay que ejecutar | **17** | **32.1%** | no |
| **T5 región** — leer un tramo concreto | 12 | 22.6% | parcial (`node` da la fuente) |
| **T1 símbolos** | **11** | **20.8%** | **es su clase** |
| T6 existencia | 4 | 7.5% | parcial (`files`) |
| T2 familia · T3 ambiente | 3 + 3 | 11.3% | no |
| T0 otro | 3 | 5.7% | — |

**T1 = 20.8%, por debajo del umbral de 25% fijado antes de mirar.** La predicción `[I]`
registrada («T1 entre 20% y 35%; T4 la clase más grande») **acertó en ambas puntas**.

### Y la cobertura real es peor: la clasificación mecánica sobreestimó T1

Al leer las 11 T1 con su verdad `[D]`, **solo 3 son preguntas de llamadas**. Las otras 8
preguntan **quién escribe a un estado dinámico** —`system_state.command`, `_fp_decisions`,
`missing`, `self.intent_classifier`— o quién emite un **string de evento** (`turn_resolution`).
Eso es **C3**, la clase donde el banco ya midió **0/2 y 0/13**.

La regla mecánica falló por una razón instructiva y que conviene registrar: **`grep -rn` se usa
igual para «quién llama a esta función» que para «quién escribe a este dict»**. El comando no
distingue la clase de pregunta; solo la verdad `[D]` lo hace.

> **`[D]` Cobertura del mapa sobre el universo de preguntas de exploración reales: 3 de 53.**
>
> **Qué significa la cifra**, para que no viaje sola (L3 de forma, aplicada a las cifras): de las
> 53 preguntas extraídas de `territorio[].pregunta` de 13 partes de adv escritos entre el
> 2026-08-17 y el 2026-08-20, **3 son del tipo que el mapa contesta** — llamadas entre símbolos.
> Es **cobertura del universo de preguntas, no acierto**: donde llega acierta 3 de 3. Se compara
> contra un umbral de **25%** fijado antes de medir; **más alto es mejor**, y 3 de 53 queda
> **cuatro veces por debajo** del umbral. (4 de 53 contando como parcial la de constructores de
> reset.)

**Veredicto Métrica 1: NO SIRVE como capa de exploración.** No por poco: por un factor de
cuatro respecto del umbral.

## Métrica 2 — donde llega, le pega: 3 de 3, y corrigió al parte

| Caso T1 de llamadas puras | Verdad `[D]` del parte | `codegraph` | |
|---|---|---|---|
| `FastPathChain.should_run_dispatcher` | 2 archivos | **3** | el extra **es real** |
| `LastExecutedTracker.apply` | 1 sitio real + docstring | **2** | exacto, **calificando el símbolo** |
| `resolve_estado_emergencia_leaf` | definidor + 1 usuario | **2** | exacto |

**Dos hallazgos dentro de esta métrica:**

1. **El mapa volvió a corregir una verdad base.** `test_fastpath_sin_trabajo_no_suprime.py:19`
   llama a `should_run_dispatcher` y **no está en el parte**. El archivo es del 2026-08-18, el
   mismo día del parte: o el `grep` del architect lo perdió, o el test nació después. En
   cualquiera de los dos casos **el parte quedó desfasado y el mapa lo detectó**. Es la segunda
   corrección a una verdad `[D]` (la primera fue 27→33 en C2.2).
2. **Un fallo de precisión que resultó ser mal uso mío, no de la herramienta.**
   `codegraph callers apply` devuelve **11 archivos** — `apply` es homónimo. Calificando el
   símbolo, `codegraph callers LastExecutedTracker.apply` devuelve **2**, la respuesta exacta.
   **Consecuencia operativa: toda consulta a un método debe calificarse `Clase.metodo`.** Un
   nombre desnudo produce un resultado inflado que parece una respuesta.

## Métrica 3 — ceguera silenciosa: RIESGO CONFIRMADO, en su forma peor

| Pregunta real | Verdad `[D]` | El mapa devuelve |
|---|---|---|
| ¿quién lee/escribe `_fp_decisions`? | `Pipeline.py:2183-2303` | **cero liso** |
| flag `ADV_ENABLE_PROMPT_TREE_INTENT` por ambiente | `ops/envs/*.env` + `main.py:322-340` | **cero liso** |
| ¿quién **escribe** `system_state.command`? | **42 escritores en 8 archivos** | **1 nodo** |
| ¿quién manipula `missing`? | ~25 sitios en 10 archivos | **5 nodos** |
| ¿quién emite/consume `turn_resolution`? | 1 emisor + 3 consumidores | 2 nodos |

**El peligro no es el cero liso: es el resultado parcial sin señal de parcialidad.** Un cero se
nota raro y empuja a verificar. «1 nodo» para `system_state.command` **parece una respuesta**, y
un parte escrito sobre eso declararía **un** escritor donde hay **42**.

La ironía mide la gravedad: el parte `tuberias-comando-activo` **existe precisamente para haber
descubierto esa asimetría** —42 escritores del comando contra 1 del anchor—, que es su hallazgo
central. Un mapa consultado sin red la habría borrado.

## Veredicto del piloto — por métrica, nunca promediado (L1)

| Métrica | Resultado | Consecuencia comprometida |
|---|---|---|
| **1 cobertura** | **5.7% real** (20.8% por clasificación mecánica) contra umbral 25% | **NO se cablea en `nexus-explorar`** |
| **2 acierto en T1 puras** | **3 de 3**, más una corrección al parte | el rol de verificación cruzada **se sostiene** |
| **3 ceguera silenciosa** | **confirmada**, y la forma parcial es peor que el cero | toda cita exige clase de pregunta + sello de frescura |

### Lo que esto decide

**`codegraph` NO es una capa de exploración para este flujo.** La adopción de F-G1 se sostiene
—el banco midió bien y la herramienta hace lo que dice— pero **el rol que parecía natural no es
el suyo**: cuatro de cada cinco preguntas de exploración reales de este architect son de
comportamiento en runtime, de doctrina declarada o de configuración por ambiente, y ninguna de
esas es una arista de código.

**El rol que el piloto sí sostiene, con evidencia:** **derivador de verificación cruzada**. En
dos de dos oportunidades encontró deriva en una verdad base que un humano había pagado por
comando —los 6 importadores de C2.2 y el test faltante del parte de dispatcher—. Ese es un
trabajo que nadie está haciendo hoy y que el mapa hace por 452 ms y cero tokens de LLM.

**Lo que el piloto le quita:** la ilusión de que un mapa estructural abarata la exploración. No
la abarata: la exploración de este proyecto **pregunta por comportamiento**, y eso se contesta
ejecutando, que es exactamente lo que el paso 4 de `nexus-explorar` ya manda hacer.
