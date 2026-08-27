# Auditoría externa de NEXUS — ¿funciona o es papelería?

> Corrida del **2026-08-26**. Campos: `~/.claude` (framework) y `C:/Proyectos_MOFV/asistente-voz`
> (adv, el proyecto real donde el framework se usó). **Todo número sale de un comando.**
> Postura: auditor externo. El manifiesto se usa como **declaración a contrastar**, no como fuente.

---

## 0. Alcance y método — lo que pude medir y lo que no

| Fuente | Qué mide | Qué NO mide |
|---|---|---|
| `history.jsonl` — 6,710 entradas, **401** invocaciones `/skill` | que **la escribiste** | que corriera, ni que sirviera |
| Artefactos en disco (conteo por directorio) | que **algo se produjo** alguna vez | que lo produjera *esa* skill, ni que aportara |
| `evlog` (`.nexus/invocations.log`) — **3,588** eventos | disparos de **hooks**, con precisión | **nada de skills** |
| `nexus/skills.yaml` | lo **declarado**: propósito, requisitos, productos, solapes | si la declaración es cierta |

### El dato que condiciona toda la auditoría

**`[D]` 0 de 33 skills están instrumentadas.** `evlog` tiene 8 actores y los 8 son *hooks*. El
propio manifiesto lo admite: las 33 declaran `metricas.disparos: no_computable`.

> **Nadie puede decir cuántas veces corrió una skill ni si aportó, porque ninguna lo registra.**
> Los dos sustitutos que uso son más débiles que un log, y donde el veredicto depende de ellos,
> se dice.

---

## 1. Catálogo — qué hace cada una, y si se gana el lugar

**Leyenda:** *usos* = invocaciones escritas · *sale* = artefactos en disco ·
**VIVA** (se usa y deja producto) · **DORMIDA** (sana, sin producto medible) · **MUERTA** (nunca
se usó y nada produjo).

### El pipeline — entender el proyecto de cero (capas 1-3)

| Skill | Qué hace, en llano | Usos | Sale | Veredicto |
|---|---|---|---|---|
| `nexus-inventory` | Escanea el repo y lista qué hay: archivos, endpoints, handlers. Mecánico, sin criterio. | 6 | `inventory.yaml` | **VIVA** |
| `nexus-discover` | Deduce qué **es** el proyecto: stack, framework, patrón. | 4 | `project.yaml` | **VIVA** |
| `nexus-map` | Dibuja el mapa operativo: qué comandos hay, por dónde pasa un turno, qué es crítico. | 4 | `operational_map.yaml` | **VIVA** |
| `nexus-extract` | Sigue **un** flujo de punta a punta y escribe qué hace, citando `archivo:línea`. | 12 | `flows.yaml`, 30 flujos | **VIVA** |
| `nexus-audit` | Revisa el conocimiento producido y clasifica sus problemas en 5 tipos. | 4 | `audit.yaml` + 4 históricos | **VIVA** |
| `nexus-registry` | Congela lo descriptivo en reglas de negocio con estatus de contrato. | 12 | 18 archivos | **VIVA** |
| `nexus-sentinel` | Detecta qué cambió en el código y marca qué conocimiento quedó viejo. | 25 | 18 en `drift_history/` | **VIVA** |
| `nexus-prepare` | Orquesta la cadena completa y frena en las decisiones humanas. | 24 | `_decision_log.yaml` | **VIVA** |
| `nexus-entrypoint` | Panel de estado: qué sabe NEXUS y qué conviene hacer ahora. | **62** | nada, por diseño | **DORMIDA** |

**La más usada del framework entero es `nexus-entrypoint` (62).** Es de solo lectura y no deja
rastro: **DORMIDA es un artefacto de mi criterio, no un juicio sobre ella.** Su utilidad —
orientar al humano — es real y esta auditoría no puede medirla.

### El ciclo de corrección — arreglar defectos (capa K)

| Skill | Qué hace, en llano | Usos | Sale | Veredicto |
|---|---|---|---|---|
| `nexus-fix` | Ante un bug: conjetura primero, e investiga **para matar** su propia hipótesis. | **54** | `fix_log.yaml` | **VIVA** |
| `nexus-debug` | Somete la hipótesis a la realidad: la reproduce, con tests o contigo mirando. | 17 | partes de debug | **VIVA** |
| `nexus-correct` | Aplica la corrección confirmada y agenda la re-verificación. | 7 | `validation.yaml` | **VIVA** |
| `nexus-testing` | Intenta **romper** el cambio. Su valor propio: detectar el fix que no arregló nada. | 10 | 6 reportes | **VIVA** |
| `nexus-bugs` | Lleva el estado de cada defecto en fichas versionadas. | 14 | **27** fichas | **VIVA** |
| `nexus-validate` | Pregunta si una regla fue **decidida** o simplemente pasó. | 7 | `validation_gaps.yaml` | **VIVA** |
| `nexus-code-review` | Contrasta el código contra las reglas documentadas. | 4 | 3 + 2 históricos | **VIVA** |
| `nexus-rpe` | Ordenaría los arreglos por dependencias, para no pisarse. | **0** | **nada** | **MUERTA** |

`nexus-fix` es la más usada de las que producen algo (54). El ciclo `fix → debug → correct`
está recorrido con artefactos en las tres etapas.

### Construir cosas nuevas

| Skill | Qué hace, en llano | Usos | Sale | Veredicto |
|---|---|---|---|---|
| `nexus-design` | Planea una función que **no existe**, anclada en el sistema real. | **34** | **14** diseños | **VIVA** |
| `nexus-build` | Construye desde un diseño aprobado, re-verificando contra el código. | 5 | 8 registros | **VIVA** |
| `nexus-capture` | Guarda lo que sabes de memoria para que las otras skills lo usen. | 4 | **36** capturas | **VIVA** |

### Proyecto nuevo, sin código todavía

| Skill | Qué hace, en llano | Usos | Sale | Veredicto |
|---|---|---|---|---|
| `nexus-refine-hu` | De una historia de usuario saca reglas candidatas y **detecta ambigüedad**. | 4 | *(compartido)* | **VIVA** ⚠ |
| `nexus-rule-validator` | Somete cada regla candidata a un jurado adversarial. | 1 | *(compartido)* | **VIVA** ⚠ |
| `nexus-bootstrap` | Siembra el conocimiento inicial sin que exista una línea de código. | 2 | *(compartido)* | **VIVA** ⚠ |
| `nexus-charter` | Detecta el tipo de repo y siembra el documento de proyecto. | 1 | **`PROYECTO.md` no existe** | **DORMIDA** |

⚠ **Las tres comparten `.nexus_preview/` (10 archivos).** Les asigné VIVA por el mismo
directorio y **no puedo atribuir esos archivos a ninguna en particular.** Podrían ser dos
DORMIDAS y una VIVA. Es la debilidad más grande de esta tabla.

### Consulta y navegación

| Skill | Qué hace, en llano | Usos | Sale | Veredicto |
|---|---|---|---|---|
| `nexus-explorar` | Antes de editar: enumera el territorio **por comando**, nunca de memoria. | 9 | 16 partes + métricas | **VIVA** |
| `nexus-anclaje` | Evita que una sesión larga se desvíe: escribe el contrato que los guardias vigilan. | **32** | contrato + 3,079 evaluaciones | **VIVA** |
| `nexus-impact` | Diría qué se rompe si cambias X, sin tocar nada. | **0** | **nada** | **MUERTA** |
| `nexus-trace` | Armaría la vista regla ↔ código ↔ test desde datos dispersos. | **0** | efímera | **MUERTA** |
| `las-4` | Protocolo de depuración en vivo, con el architect como ojos en runtime. | 15 | nada, por diseño | **DORMIDA** |
| `atlas` | Documenta repos que **no** tienen NEXUS. | 2 | 2 docs | **VIVA** |

### Meta — el framework mirándose

| Skill | Qué hace, en llano | Usos | Sale | Veredicto |
|---|---|---|---|---|
| `nexus-health` | Valida el framework mismo: archivos, vocabulario, invariantes. | 21 | **63** reportes | **VIVA** |
| `nexus-create-skills` | Deriva qué skills necesita este proyecto. | 2 | sí | **VIVA** |
| `nexus-create-agents` | Deriva qué subagentes necesita. | 1 | sí | **VIVA** |

**Total: 27 VIVA · 3 DORMIDA · 3 MUERTA · 0 ROTA.**

---

## 2. ¿Se pisan entre ellas?

El manifiesto **declara 28 pares de solape** — mérito real: los tiene escritos, no ocultos.
**21 están resueltos con dueño asignado. 7 siguen sin decidir.**

Como auditor, el corte que importa no es «cuántos» sino **si las dos partes se usan**:

### Solapes activos — las dos partes se usan de verdad

| Par | Usos | Qué se duplica | Estado declarado |
|---|---|---|---|
| **`nexus-fix` ~ `nexus-prepare`** | **54 + 24** | **dos orquestadores** de la misma clase de trabajo | *«pendiente de re-audit»* — **sin decisión** |
| **`las-4` ~ `nexus-debug`** | **15 + 17** | el **mismo protocolo** de 4 fases, redactado dos veces | *«diferida al re-audit; activa hasta entonces»* |
| `nexus-registry` ~ `nexus-validate` | 12 + 7 | índices de auditoría duplicados | *«extraíble a doctrina común»* |

**Estos tres son deuda real, no teórica.** Dos piezas muy usadas hacen lo mismo y la decisión
está aplazada. El caso `las-4`/`nexus-debug` es el más nítido: **el mismo protocolo mantenido
en dos lugares**, y ambos en uso — cuando uno se corrija, el otro queda viejo en silencio.

### Solapes teóricos — una de las dos nunca se usó

| Par | Usos | Lectura de auditor |
|---|---|---|
| `nexus-entrypoint` ~ `nexus-impact` | 62 + **0** | no hay conflicto operativo: `impact` nunca corrió |
| `nexus-design` ~ `nexus-trace` | 34 + **0** | idem |
| `atlas` ~ `nexus-inventory` | 2 + 6 | *«duplicación funcional casi total»*, decisión diferida. Con 2 usos, no urge |
| `nexus-create-skills` ~ `nexus-create-agents` | 2 + 1 | fusión candidata, diferida. Bajo impacto |

**Hallazgo:** las tres skills MUERTAS (`rpe`, `impact`, `trace`) aparecen justamente como el
lado no usado de solapes diferidos. **No es casualidad: son funciones que otra pieza ya cubre
de facto.**

---

## 3. ¿Funcionan en cadena?

**Sí, y es lo mejor que encontré.**

### La cadena principal, verificada

```
inventory → discover → map → extract → audit → registry → sentinel → fix → correct → debug
```

**11 eslabones**, y los artefactos de los primeros seis **existen en disco en adv**. No es un
diagrama: es una secuencia que se recorrió.

### Las conexiones, contadas

De **52 relaciones «requiere»** declaradas:

| | Cantidad |
|---|---|
| **Probadas en uso** (el requisito existía y la skill produjo) | **29** |
| Declaradas pero jamás ejercitadas | 10 |
| **ROTAS** (corrió sin su requisito y nadie lo detectó) | **0** |
| No verificables (artefacto sin ruta concreta) | 13 |

**Cero rotas es el mejor resultado de esta auditoría.** En un framework de 33 piezas con 52
dependencias declaradas, ninguna se ejecutó sin lo que necesitaba.

### Dónde se corta la cadena

**17 de 33 skills producen algo que ninguna otra consume.** En muchas está bien —un reporte de
salud es para un humano, no para otra skill—. Pero significa que **NEXUS es un embudo**: una
cadena larga y verificada al principio, y luego muchas puntas sueltas que terminan en un
archivo que alguien tiene que abrir a mano.

Las tres MUERTAS son exactamente puntas sueltas que nadie abrió nunca.

---

## 4. Lo que la auditoría encontró y nadie había contado

### 4.1 Los guardias automáticos: 3.8% de utilidad

13 hooks se auto-evalúan en cada acción. **3,588 evaluaciones, y solo el 3.8% encontró
condiciones para actuar.**

| Hook | Evaluaciones | Actuó | Utilidad |
|---|---|---|---|
| `reanchor` | **1,590** | **0** | **0%** |
| `scope_guard` | **1,489** | **0** | **0%** |
| `proyecto_gate` | **303** | **0** | **0%** |
| `knowledge_first` | 99 | 99 | **100%** |
| `lexico_guard` | 22 | 22 | **100%** |
| `map_sessionstart` · `procedencia_gate` · `poe_close` | 17 | 17 | **100%** |
| `parte_bug_guard` · `track_touched` · otros 3 | 40 | 0 | 0% |

**Tres hooks acumulan 3,382 evaluaciones y cero acciones.** Nunca hicieron nada, ni una vez.

**Matiz que un auditor honesto debe poner:** `precondition_absent` significa «no me tocaba», no
«fallé». Un guardia que espera una condición rara y no dispara **puede estar sano**. Pero
después de 1,590 evaluaciones sin una sola, la carga de la prueba se invierte: **o la condición
no ocurre nunca en este flujo, o está mal definida.** El framework mismo lo dice en sus avisos:
*«puede ser sano o el umbral está mal puesto — NO concluir muerto»*. Nadie lo ha resuelto.

### 4.2 Un guardia disparó durante esta misma auditoría

Al guardar este reporte, `lexico_guard` **bloqueó la escritura**: había usado una forma
rioplatense en la fila de `las-4`. No es anécdota — es el único tipo de evidencia que vale para
un guardián: **actuó sobre un caso real, no sobre un fixture.** Es coherente con su 22/22 de
utilidad, y contrasta con los tres que llevan 3,382 evaluaciones sin actuar nunca.

### 4.3 El propio manifiesto declara que no puede medirse

Las 33 skills traen `disparos: no_computable`. **El framework sabe que no se puede auditar y lo
dejó escrito.** Eso es honestidad de diseño, y también es el agujero.

### 4.4 Producir no es servir

Esta auditoría dice que `nexus-extract` está **VIVA** porque `flows.yaml` existe. Otra medición
del mismo día, sobre el contenido de ese archivo, encontró que **el 58% de sus citas está roto**
(`EVAL_conocimiento-desfasado-reporte.md`). **Las dos cosas son ciertas a la vez.** Mi columna
«¿Sirvió?» mide que salió algo, no que estuviera bien.

---

## 4.5 ¿Y funcionan? — cuatro pruebas, tres medibles hoy sin instrumentar nada

La versión anterior de este reporte decía que no se podía responder «¿funciona?» sin
instrumentar. **Era una conclusión apresurada:** hay evidencia acumulada que no se había
mirado. «Funciona» tiene cuatro significados distintos, y tres se pueden medir ya.

### Prueba 1 — ¿produce un artefacto válido?

La más básica: la skill corre y lo que escribe se puede leer.

`[D]` 11 artefactos principales de `adv`, verificados: **9 parsean sin problema**. Los 2
restantes —`inventory.yaml` y `validation.yaml`— parsean pero **no traen los campos que yo
esperaba**, y esa expectativa la inventé sin leer el contrato: **no cuentan como fallo, cuentan
como prueba mal construida.** *(Tercera vez en esta sesión que un verificador propio fabrica su
criterio. Declarado, no escondido.)*

**Esta prueba tiene un fallo real documentado en el ledger:** `nexus-extract` llegó a escribir
`flows.yaml` con código sin escapar, dejándolo **no parseable**. La skill «corrió bien» y
produjo un artefacto roto. **Sin esta prueba, eso pasa inadvertido.**

### Prueba 2 — ¿discrimina? *(la que más informa)*

**Una skill de verificación que siempre dice «verde» no está funcionando: está decorando.**
Funciona la que **a veces dice que no**. Medible hoy en todas las que dejan histórico:

| Skill | Corridas con histórico | ¿Alguna vez dijo que no? | Lectura |
|---|---|---|---|
| **`nexus-sentinel`** | **18** snapshots | **sí**: 4 clasificaciones distintas, deuda de **0 a 443** | **discrimina bien** |
| **`nexus-audit`** | 5 artefactos | **sí**: **82 hallazgos** acumulados | **discrimina** |
| **`nexus-code-review`** | 3 reportes | **sí**: 3 + 3 + 5 hallazgos | **discrimina** |
| **`nexus-health`** | **63** corridas | **sí, poco**: 1 UNHEALTHY, 1 DEGRADED, 1 con notas — **3 de 63 (4.8%)** | discrimina, pero rara vez |
| **`nexus-testing`** | 6 reportes | **no**: 3 con `fail: 0`, 3 sin hallazgos | **nunca falló nada aún** |

**La serie de `sentinel` es la mejor evidencia de funcionamiento del framework entero:**

```
2026-06-02  score   0  healthy      2026-08-08  score 165  critical_debt
2026-07-15  score 272  critical_debt 2026-08-17  score 443  critical_debt
2026-07-27  score   5  healthy      2026-08-20  score  26  elevated
```

Sube y baja **siguiendo el estado real del proyecto**. Un instrumento que se mueve con la
realidad no es papelería, es un termómetro.

**Y `nexus-testing` es la contracara honesta:** 6 corridas, cero fallos encontrados. Su propósito
declarado es *detectar el fix que no arregló nada*. **Nunca detectó uno.** Puede ser que los
fixes fueran buenos, o que no esté mirando donde debe. Con 6 corridas no alcanza para saberlo —
pero es la única de las cinco que no tiene ni un «no» en su haber.

### Prueba 3 — ¿alguien consume su salida?

Un artefacto que nadie lee es papelería aunque sea correcto. Medible por referencias cruzadas
entre artefactos. **No la corrí en esta pasada** — queda declarada como hueco, no como
resultado.

### Prueba 4 — ¿atrapó algo que sin ella no se habría visto?

La definición fuerte, y **la única que no se puede automatizar**: exige un caso concreto con su
fecha. El ledger tiene varios (`nexus-fix` y el bug del formulario, `nexus-explorar` y la guarda
que suprimía al dispatcher), pero **están escritos por quien los vivió**, no medidos.

### Qué se puede afirmar ahora, y qué sigue faltando

| Nivel | Estado |
|---|---|
| «no está rota» | **medible hoy** — 9 de 11 artefactos válidos |
| «discrimina» | **medible hoy** — 4 de 5 skills con histórico dijeron «no» alguna vez |
| «su salida se consume» | medible, no corrido |
| «aportó valor» | **no automatizable**, exige caso por caso |

**El nivel que sigue faltando no es «¿funciona?» sino «¿cuántas veces corrió y con qué
resultado?».** Para eso sí hace falta instrumentar: hoy sé que `sentinel` produjo 18 snapshots,
pero no si corrió 18 veces o 40 con 22 corridas que no dejaron nada.

---

## 5. Veredicto

**NEXUS no es papelería, y tampoco está sano.**

Lo que se gana el lugar: **la cadena de entender un proyecto**. Inventariar, identificar,
mapear, extraer, auditar, congelar reglas — seis piezas encadenadas que se recorrieron enteras,
con los seis artefactos en disco y sin una sola dependencia rota. Y el **ciclo de arreglar
bugs** (`fix` 54 usos, `debug`, `correct`, `bugs` con 27 fichas), que es donde más se usa. Eso
es trabajo real que existe y se puede abrir.

El peso muerto es **chico y localizado**: tres skills que nunca corrieron —y que resultan ser el
lado no usado de solapes que el propio framework ya había marcado como duplicados—, más tres
que corren sin dejar rastro. Seis de 33.

La deuda que sí duele son **dos duplicaciones activas**: `fix` y `prepare` orquestando lo mismo
(78 usos entre las dos, decisión «pendiente»), y `las-4` y `nexus-debug` manteniendo **el mismo
protocolo escrito dos veces**, ambos en uso. Cuando alguien corrija uno, el otro queda viejo y
nadie se va a enterar.

Y hay un problema mayor que todo lo anterior: **los guardias automáticos casi no trabajan.**
3,588 evaluaciones para un 3.8% de utilidad, con tres de ellos en cero absoluto tras miles de
corridas. Cuestan tiempo en cada operación y devuelven «no me tocaba».

**Y sobre si funcionan, que era el hueco:** cuatro de las cinco skills que dejan histórico
**han dicho «no» alguna vez** — `sentinel` con una serie de deuda que va de 0 a 443, `audit` con
82 hallazgos, `code-review` con 11, `health` con 3 no-verdes en 63. Eso es lo que distingue un
instrumento de un sello: **que a veces se niegue.** La excepción es `nexus-testing`: 6 corridas,
cero fallos detectados, y su razón de existir es cazar el fix que no arregló nada. **Nunca cazó
uno.**

### Lo único que arreglaría primero

**Que las skills registren que corrieron.** No los hooks —esos ya lo hacen, y por eso pude
decir con precisión cuáles son inútiles—: las skills. Para escribir este reporte tuve que
deducir su uso de lo que escribiste en el chat y de qué archivos quedaron tirados en el disco.
No sé si `nexus-fix` sirvió las 54 veces o dos. No sé si esos 63 reportes de salud aportaron
algo o son 63 verdes que nadie leyó.

**Estoy juzgando un sistema por los papeles que dejó, no por lo que hizo.** El mecanismo para
arreglarlo ya existe, funciona y está probado en los hooks. Ponerlo en las skills convertiría la
próxima auditoría —que fue medio arqueología— en una consulta de dos minutos, y permitiría
responder la pregunta que hoy quedó sin respuesta: **no cuáles se usan, sino cuáles sirven.**

---

## 6. Lo que esta auditoría no puede responder

- **Si una skill aportó valor** en un caso concreto. La prueba 4 de §4.5 no es automatizable.
- **Cuántas veces corrió cada skill y con qué resultado.** Sé que `sentinel` dejó 18 snapshots,
  no si corrió 18 veces o 40 con 22 que no dejaron nada. **Ese es el hueco que solo se cierra
  instrumentando.**
- **Cuántas veces corrió cada skill.** 401 invocaciones escritas ≠ 401 ejecuciones.
- **A cuál de `refine-hu`/`rule-validator`/`bootstrap` pertenecen sus 10 archivos compartidos.**
- **Nada sobre la calidad del contenido producido.** Ver §4.4.
- **`history.jsonl` es de un usuario en una máquina.** Otro operador daría otros números.
