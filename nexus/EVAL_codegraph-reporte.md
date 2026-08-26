# EVAL — `codegraph` contra el banco. Reporte formal

> Evaluación F-G1-CODEGRAPH del **2026-08-26**. Candidato: `colbymchenry/codegraph` **v1.6.0**.
> Banco cerrado antes de instalar en `nexus/EVAL_codegraph-banco-cerrado.md`.
> Protocolo: `nexus/evaluation_protocol.md` (seis sombreros + **F-G0**).
> Convención: `[D]` medido · `[I]` inferido · `[H]` hipótesis.
>
> **Alcance de todo `[D]`:** medido por comando sobre dos campos —
> `adv` = `C:/Proyectos_MOFV/asistente-voz` @ `59689ad` (660 archivos Python indexados) y
> `~/.claude` (36 Python + 87 YAML) — en Windows 10, con el CLI instalado y **sin cablear
> agentes**. Nada de estos números viene del folleto.

---

## 1. Madurez (gate §1) — PASA, con tres correcciones de folleto

| Ítem | `[D]` | Lectura |
|---|---|---|
| Repo | `colbymchenry/codegraph` · 68,240 estrellas · 4,343 forks | el único candidato del perfil buscado |
| Vida | creado **2026-01-18** · **905 commits** · último push el día de la medición | activo |
| Issues | 155 abiertos / **510 cerrados** · 281 PRs abiertos | se cierran; backlog alto pero vivo |
| Releases | **32 etiquetados**, v0.7.7 → **v1.6.0** | cadencia sostenida, 7 meses |
| **Windows** | `codegraph-win32-x64.zip` y `-arm64.zip` en **cada** release desde v0.9.0 | **binario verificado**: la evaluación no se detiene en §1 |
| Licencia | **MIT** | sin fricción |
| Runtime | bundle self-contained con Node embebido; instalación medida en **85.7 s**, **252 MB** | binario único real, sin toolchain |
| Solape con NEXUS | README: `skill` 2 · `memor` 2 · `score` **0** · generación de docs **0** | **hace solo el mapa** — no descalifica por clase |

**Correcciones al perfil con el que llegó el candidato:**

1. **No es Go.** Es TypeScript con kernel **Rust** (`codegraph-kernel`) y gramáticas
   tree-sitter en C. SQLite sí, vía `node:sqlite` con WAL.
2. **Escribe en `CLAUDE.md` / `AGENTS.md`** una sección marker-fenced al cablear agentes
   (README:382). Sobre este repo eso toca doctrina NEXUS y el manifiesto de acoplamiento.
   Por eso la corrida usó **solo el CLI**: `codegraph install` no se ejecutó.
3. **Telemetría anónima encendida por defecto**, con opt-out (`CODEGRAPH_TELEMETRY=0`,
   `DO_NOT_TRACK=1`). Se apagó antes de correr el banco. Convive incómodamente con el
   «100% local» de la portada.

**Verificado tras instalar:** no tocó `.gitignore` ni ningún archivo versionado de ninguno de
los dos repos. Crea `.codegraph/` y **le pone su propio `.gitignore` adentro**.

---

## 2. Build e incremental — medidos, no de folleto

| Métrica `[D]` | adv (código-dominante) | ~/.claude (documento-dominante) |
|---|---|---|
| archivos indexados | 782 (660 py + 122 yaml) | 124 (36 py + 87 yaml + 1 js) |
| nodos · aristas | **12,919 · 30,248** | 617 · 1,292 |
| tiempo de indexado | **3.4 s** | 1.1 s |
| tamaño SQLite | 34.55 MB | 1.99 MB |
| **incremental real** | 2 archivos editados → **1.4 s** | — |
| tokens de LLM consumidos | **0** | **0** |

**Contra Graphify, la comparación que ordena la escala:** Graphify produjo 1,109 nodos y 1,661
aristas por **1,651,797 tokens**. `codegraph` produce **12,919 nodos y 30,248 aristas en 3.4
segundos por 0 tokens**. Son once veces más nodos, dieciocho veces más aristas, y la parte cara
no existe: no hay LLM en el camino de extracción.

El incremental **funciona medido en Windows**. Las dos ediciones de prueba se revirtieron; `git
status` de adv quedó limpio salvo `.codegraph/` sin versionar.

---

## 3. Veredicto POR CLASE — nunca promediado (L1)

| Clase | Expectativa `[I]` previa | Resultado `[D]` | Veredicto |
|---|---|---|---|
| **C1** llamadores | debe ganar (recall ~1.0) | **12/13 = 92%** · línea base 13/13 | **PIERDE por 1** |
| **C2** blast radius | debe ganar o empatar | C2.1 12/13 · **C2.2 33/33** · **C2.3 9/9** | **GANA en 2 de 3** |
| **C3** escritores a estado dinámico | pérdida esperada | **0/2** y **0/13** | pierde — **confirmada** |
| **C4** fuentes de contrato | pérdida parcial esperada | localiza el contenedor, no enumera la población | pierde parcial — **confirmada** |
| **C5** familias por comportamiento | ciego esperado | C5.1 **0** · C5.2 **2/2** · C5.3 no enumera | **1 de 3** |
| **C6** inventario mixto | parcial | C6.3 **18/18** · estructura sí, datos **ciegos** | **parcial, confirmada** |

### C1 — llamadores · control positivo

`codegraph callers log` devuelve **12 de los 13** wrappers de evlog. Falta
`skills/nexus-anclaje/hooks/reanchor.py`.

**Causa medida, no supuesta.** `_evlog` **sí está en el índice** (`reanchor.py:28-42`, nodo
`function`), pero `codegraph callees _evlog` devuelve **lista vacía**. El código hace
`from evlog import log` y luego **`return log`** — devuelve la función sin invocarla. No hay
nodo de llamada que extraer. El extractor modela `calls` e `imports`; no modela **flujo de
valores de función**.

Es la misma frontera que Graphify tuvo con «escribe a», nombrada con precisión: no es un bug,
es un límite del modelo de aristas.

**Hallazgo de método sobre el banco propio.** El criterio decía que si C1 falla, «el problema es
del banco o del entorno» y el análisis se detiene (L2). **La evidencia refuta esa premisa**: el
archivo está indexado, el símbolo está indexado, y 12 de 13 salen — el instrumento funciona. Lo
que falló fue **la elección del control positivo**: elegí como caso trivial uno que contiene el
reto discriminante de otra clase (la indirección por variable). Por eso el banco no se descarta
y el resto se lee. La lección, que L2 no cubría:

> **Un control positivo no debe contener el reto discriminante de ninguna otra clase.** Si lo
> contiene, no puede cumplir su función de falsar el instrumento.

### C2 — blast radius estructural · la clase decisiva

| Caso | Verdad `[D]` | `codegraph` | Recall | Precisión |
|---|---|---|---|---|
| C2.1 `evlog.log` | 13 archivos | 12 | **92%** | 100% |
| C2.2 `get_config_value` | **27 → 33** (corregida) | 33 | **100%** | **100%** |
| C2.3 `CommandMapper.resolve_with_result` | 9 archivos · 14 sitios | 9 archivos · 13 sitios | **100%** | **100%** |

**C2.2 corrigió mi verdad base, y es el resultado más informativo del banco.** `codegraph`
devolvió 6 archivos fuera de mi verdad `[D]`. La cláusula del banco obliga a auditarlos a mano
antes de llamarlos fantasmas. Auditados uno por uno: **los 6 son reales**. Cinco hacen
`from src.Utils import get_config_value` y el sexto, `src/Utils/__init__.py`, **es el punto de
re-export del que dependen los otros cinco**. Mi AST contaba solo sitios de llamada
(`ast.Call`) y por eso perdía a todo importador que no invoca en el mismo archivo.

Aplicada la cláusula H-02, la verdad `[D]` **se corrige de 27 a 33** y se declara el trayecto.
`codegraph` no empató la línea base: **la superó, y expuso el defecto de su definición**.

**C2.3 es la victoria limpia.** Resolvió un **método de clase** por el tipo del receptor —
9 de 9 archivos, cero fantasmas. Ni un grep del nombre ni un AST ingenuo distinguen
`x.resolve_with_result()` del método homónimo de otra clase; acá no hizo falta.

**C2.1 pierde por el mismo archivo que C1**, por la misma causa. A cambio entrega lo que la
línea base no da en absoluto: profundidad transitiva — 27 nodos afectados a `--depth 2`,
incluyendo los `main`, `out_allow`, `out_deny` y `_salir` que llaman a los wrappers.

### C3 — escritores a estado dinámico · pérdida total, predicha

`codegraph query "settings.json"` → **0 resultados**. `codegraph query "coverage_ledger"` →
**0 resultados**. El recurso no es símbolo, y el extractor no modela «escribe a».

Se suma una causa que Graphify no tenía: **`codegraph` no indexa JSON ni Markdown**. En
`~/.claude` los lenguajes indexados son exactamente `javascript, python, yaml` — cero archivos
`.json`. `settings.json` **no existe en el índice**, y los 13 `SKILL.md` que producen el
`coverage_ledger` tampoco.

### C4 — fuentes de contrato · pérdida parcial, predicha

Consultados los dos símbolos que la familia `regex-de-slot-que-reclama-lo-ajeno` necesita:
`_INPUT_VALUE_PATTERNS` → 1 resultado (`src/Utils/intent_change_detector.py:69`) ·
`_RELIABLE_PATTERNS` → 2 (`src/Utils/mid_coaching_detector.py:38` y su import en un test).

**Localiza el contenedor con `file:line` exacto; no enumera la población de 24.** Esa población
son entradas de dos listas **evaluadas contra datos en runtime**, y eso no es una arista. Es
exactamente la conclusión que `ast-grep` ya había pagado: *la clase de familia decide si un
mapa estructural puede resolverla, y eso se sabe antes de instalar nada*.

### C5 — familias por comportamiento · 1 de 3

- **C5.1 bug 8.3** — `codegraph callers relpath` → **0**. No modela llamadas a la stdlib
  (`os.path.relpath` está fuera del corpus). `ast-grep` dio **100%** acá. **Pierde contra la
  alternativa ya medida.** La verdad `[D]` se re-midió hoy: las **3** instancias siguen sin
  arreglar (`proyecto_gate.py:117`, `scope_guard.py:91`, `track_touched.py:95`).
- **C5.2 instaladores gemelos** — **2/2**, los dos `hook_command`. **Gana donde Graphify dio
  0%.** Matiz honesto que impide inflar el resultado: los encontró porque **ambos definen una
  función con el mismo nombre**, no porque detectara que son gemelos. Con nombres distintos no
  los habría enlazado — que es la limitación que hundió a Graphify en esta clase.
- **C5.3 guarda-de-turno** — devuelve 4 símbolos que *contienen* `_intent_override`, contra una
  población de **9 sitios de 21** definida por la **posición respecto al dispatcher**. No la
  enumera. La posición en el flujo no es una arista.

### C6 — inventario mixto · la estructura sí, los datos ciegos

- **C6.3 endpoints** — **18 de 18**, en `main.py`, con línea exacta y método HTTP, como nodos
  `route` de primera clase. Aparecen 4 rutas más, en `test_security.py`, `test_stt_endpoint.py`
  y `test_tts_endpoint.py`: **no son fantasmas**, son apps FastAPI reales de prueba, y se
  distinguen por `filePath`. Recall 100%, precisión 100% una vez filtrado por archivo.
- **C6.1 pipeline `direct_full`** — `ActionHandler` localizado como clase exacta
  (`handlers/action_handler.py:23`); `CommandRouter`, `DataRouter`, `FinalInterpreter` e
  `Interpreter` son paquetes y aparecen como tales. La mitad estructural se resuelve.
- **La mitad semántica es invisible en las tres.** `catalog_routing.json` (97 KB, el archivo que
  **decide qué comando se resuelve**) **no está en el índice**, igual que `settings.json`.

**Contra el criterio de C6** —«enumera la parte estructural **y declara** la que no ve»— el
resultado es matizado, y se declara como tal: `codegraph` **no avisa** que no indexa JSON;
devuelve `0 resultados`, que es indistinguible de «no existe». La información es obtenible por
comando (`codegraph files --json` muestra los lenguajes indexados), pero **hay que saber
preguntarla**. Un agente que consulte y reciba cero puede concluir ausencia donde hay ceguera.

---

## 4. Aristas fantasma y precisión

**Cero fantasmas confirmados en todo el banco.** Es el resultado más sólido y merece decirse
sin adornos:

| Sospecha inicial | Verificación a mano | Resolución |
|---|---|---|
| 6 archivos extra en C2.2 | los 6 importan el símbolo; uno es el re-export | **reales** — la verdad `[D]` se corrigió |
| 4 rutas extra en C6.3 | apps FastAPI de prueba, con `filePath` propio | **reales** — distinguibles |
| 33 archivos contra 27 en C2.2 | ver arriba | **reales** |

Ninguna arista inventada. Contra Graphify, que necesitó una auditoría de 131 aristas colgantes
para concluir que eran imports externos, acá no hubo nada que explicar.

---

## 5. Costo por consulta, contra la línea base

| Consulta | Tiempo `[D]` | Bytes | ~Tokens |
|---|---|---|---|
| `callers log` (tabular) | 444 ms | 716 | **179** |
| `callers log --json` | 444 ms | 1,742 | 436 |
| `impact log --json` (13 archivos, d2) | 470 ms | 3,945 | 986 |
| `impact get_config_value --json` (138 archivos, d2) | 491 ms | 58,481 | **14,620** |
| `explore "how does X reach Y"` | 852 ms | 25,164 | 6,291 |
| **línea base** — regex versionado, C2.1 | — | 496 | **124** |
| **línea base** — `grep -rl`, C2.2 | — | 1,855 | 463 |

**El costo por consulta es mayor que el de la línea base**, en el formato más barato: 179 contra
124 tokens para la misma pregunta, un factor de 1.44. Con `--json`, 3.5x. Y `impact` sobre un
símbolo de fan-in ancho cuesta **14,620 tokens** — más que leer varios archivos completos.

Lo que la tabla no dice, y hay que decir: para las preguntas que la línea base **no sabe
contestar** —radio transitivo, importadores, método de clase resuelto por tipo— el costo
comparable no es de tokens sino de **escritura**. La derivación `[D]` de C2.1 costó unas 60
líneas de Python escritas a mano, y aun así perdió los 6 importadores de C2.2.

---

## 6. Frescura operativa — manual en nuestro flujo

El folleto promete auto-sync permanente: *«The index is never stale, and there is nothing to
re-run»*. **Medido: `codegraph daemon` reporta `No CodeGraph daemons running`.**

El watcher lo levanta `codegraph install` al cablear agentes — el paso que esta evaluación
**deliberadamente no ejecutó**, para no escribir en `CLAUDE.md` ni en `settings.json`. En el
flujo elegido la frescura es **manual**: `codegraph sync`, 1.4 s por 2 archivos.

No es un defecto del candidato: es la consecuencia medida de la restricción que le pusimos.
Se declara para que nadie lea «auto-sync» donde hubo `sync` a mano.

## 7. Consulta agente-consumible — cumple

`--json` en `callers`, `callees`, `impact`, `query` y `files` devuelve estructuras parseables
con `filePath`, `startLine`, `kind` y `signature`. La forma tabular es citable tal cual como
`comando + salida` en un parte de exploración. **El requisito §3.4 se cumple sin reservas.**

---

## 8. Los seis sombreros

- **Blanco — hechos.** 0 tokens de LLM · 30,248 aristas en 3.4 s · incremental 1.4 s en
  Windows · C2.2 33/33 y C2.3 9/9 con precisión 100% · C1 12/13 · C3 0/2 y 0/13 · JSON y
  Markdown fuera del índice · costo por consulta 1.44x la línea base · sin daemon.
- **Rojo — intuición.** `[H]` Incomoda retirar algo que corrigió mi propia verdad base. `[H]`
  También incomoda que la única forma de tener el auto-sync prometido sea dejarlo escribir en
  el `CLAUDE.md` del framework.
- **Negro — riesgo.** `deuda_arquitectonica`: adoptar un mapa cuyo modelo de aristas no cubre
  «escribe a» invita a leer `0 resultados` como ausencia. `fragilidad`: 252 MB y una DB de 34 MB
  por proyecto, más un binario a instalar en cada máquina — el mismo costo que `INSTALL.md`
  declara que NEXUS evita. `riesgo_operacional`: sin daemon, un mapa que se cree fresco y no lo
  está es peor que no tenerlo.
- **Amarillo — beneficio.** C2.2 y C2.3 son victorias reales sobre el método actual, y C2.2
  **encontró un defecto en la definición de la línea base**. El indexado a costo cero de LLM
  invierte por completo la economía que hundió a Graphify. C6.3 da los 18 endpoints con línea
  exacta, gratis, cada vez.
- **Verde — alternativas.** (a) adoptar solo para C2, declarando C3/C4/C5 como NO-CUBRE;
  (b) usarlo como derivador de verdad `[D]` en bancos futuros, sin cablearlo a ninguna skill;
  (c) corregir el criterio de costo y re-evaluar; (d) el candidato 2, con este mismo banco —
  que ahora tiene seis clases cerradas y verdad `[D]` pagada.
- **Azul — síntesis.** Ver §9.

---

## 9. Decisión — re-derivada de la tabla, no heredada

El criterio de adopción, comprometido **antes** de correr, exige **las cuatro** condiciones:

| Condición de §4 | Medido | ¿Cumple? |
|---|---|---|
| C1 y C2 en recall **>= línea base** | C1 **12/13** contra línea base **13/13** | **NO** |
| ...**con costo por consulta menor** | **179 tokens** contra **124** de línea base | **NO** |
| cero aristas fantasma en clases promovibles | cero, verificadas a mano | SÍ |
| incremental funcionando, medido en Windows | 1.4 s | SÍ |
| madurez sin banderas rojas | pasa, con tres correcciones menores | SÍ |

**Dos de las cinco no se cumplen, y ambas están en la primera condición. El criterio dice «si y
solo si». La consecuencia comprometida es RETIRO.**

### Lo que la medición dice sobre el criterio mismo

Retirar sin decir esto sería deshonesto, y decirlo para esquivar el veredicto también:

> **La segunda condición es inganable por construcción.** Exige «costo por consulta menor» contra
> una línea base cuyo costo de contexto es el mínimo posible: la salida de un `grep`. Toda
> herramienta que devuelva **más** información —tipo de nodo, línea exacta, profundidad
> transitiva— cuesta **más** tokens que un `grep` que devuelve rutas. Ningún candidato puede
> cumplirla, y un criterio que ningún candidato puede cumplir **no discrimina entre candidatos:
> mide cómo se escribió el criterio**.

Es el mismo defecto de forma que L1 y L2 corrigieron en su momento, en un lugar nuevo: no en la
elección de casos ni en el promedio, sino en **la condición de victoria**.

El veredicto **no** se apoya en esa condición sola. La primera —recall de C1 por debajo de la
línea base— es una pérdida real, medida, con causa identificada, y se sostiene por sí misma.

### Veredicto

**RETIRO, con resultado negativo declarado** por el criterio comprometido en §4, y con dos
constancias que el retiro no borra:

1. **`codegraph` no es Graphify.** Graphify perdió por no aportar donde importaba **y** costar
   1.65M de tokens donde la alternativa costaba cero. `codegraph` **aporta donde importa** —C2.2
   y C2.3 con recall y precisión 100%, superando la línea base y corrigiéndola— y **su indexado
   no cuesta tokens**. Pierde por un caso de C1 y por un margen de costo de consulta de 1.44x.
   Meter ambos resultados en la misma casilla de «negativo» sería el promedio entre clases que
   L1 prohíbe, aplicado a evaluaciones enteras.
2. **Las tres clases que no cubre están medidas y son estructurales**, no accidentales: no
   modela «escribe a» (C3), no evalúa datos en runtime (C4), no reconoce familias por posición
   en el flujo (C5). Cualquier candidato con modelo de aristas equivalente fallará igual. Eso ya
   es conocimiento pagado, y el candidato 2 no necesita volver a pagarlo.

### Gatillo de re-evaluación — manual y explícito

| Qué reabriría la pregunta | Condición |
|---|---|
| Corregir la condición de costo de §4 por una **ganable** (p. ej. «costo por consulta comparable, con información estrictamente mayor») y volver a correr **este mismo banco**, ya cerrado | **MANUAL.** Decisión del architect. El banco no necesita rehacerse: las seis clases están cerradas y la verdad `[D]` está pagada, incluida la corrección 27→33 |
| Un caso de C1 sin indirección por valor de función | **MANUAL.** El control positivo actual está contaminado (§3, C1) y debería reemplazarse antes de cualquier corrida futura |

Ambos manuales, por la razón de `GATILLO-FANTASMA`: no hay sensor que los dispare, y un gatillo
automático sin sensor simula una vigilancia que nadie ejerce.

### Lo que sobrevive al retiro

**Nada de código.** Sobreviven cuatro cosas, todas propias:

1. **El banco de seis clases cerrado** (`EVAL_codegraph-banco-cerrado.md`), con verdad `[D]`
   pagada y auditada. Es lo que el candidato 2 hereda.
2. **La corrección de la verdad `[D]` de C2.2**: 27 → 33. Contar «llamadores» sin contar
   **importadores** subestima el radio, y ese defecto estaba en mi propio derivador.
3. **Dos lecciones de método**, para `evaluation_protocol.md`: el control positivo no debe
   contener el reto discriminante de otra clase; y una condición de victoria que ningún
   candidato puede cumplir mide el criterio, no al candidato.
4. **La frontera medida dos veces**: «escribe a», datos en runtime y posición en el flujo no son
   aristas. Graphify lo mostró, `ast-grep` lo confirmó, `codegraph` lo confirma por tercera vez.
   Ya no es hipótesis: es un límite conocido de la capa computada, y la capa declarada de
   `.nexus/` existe justamente para eso.

---

# ADENDA — re-medición de C1 y veredicto final (2026-08-26, append-only)

> Decisión del architect tras el reporte anterior: **opción 2 acotada**. No se reinterpreta el
> veredicto — se corrigen las dos lecciones que la corrida destapó (**L3** y **L4**, ya
> residentes en `evaluation_protocol.md`), se re-mide **una sola vez** con la regla firmada
> **antes** de medir, y el resto de la tabla queda como está.

## A1. Trayecto del veredicto (patrón H-02)

**Estado 1 — RETIRO firmado.** Aplicando el criterio de §4 tal como estaba escrito: C1 12/13 por
debajo de la línea base, y costo por consulta mayor (179 contra 124 tokens). Firmado sin
apelación previa, y así queda registrado.

**Estado 2 — la objeción, presentada después de la firma.** Dos defectos del método, no del
resultado: la condición de costo era **inganable por construcción** (L3) y el control positivo
**contenía el discriminante de otra clase** (L4).

**Estado 3 — corrección y re-medición única.** El caso contaminado se reclasifica a C3, donde
suma evidencia en vez de contaminarla. C1 se cierra con un caso de llamadores **puro y ciego**.
La condición de costo se corrige a *información equivalente*. Una medición, una regla.

## A2. Reclasificación — el dato no se re-corre, cambia de casilla

| Antes | Ahora | Resultado `[D]` |
|---|---|---|
| C1.1 · wrappers de evlog · control positivo | **C3.3** · flujo de valores de función | `codegraph callees _evlog` = **lista vacía** pese a estar el símbolo indexado. **Pérdida esperada, confirmada** |

**C3 pasa de 2 casos a 3** y con eso cumple la exigencia 2 de F-G0 (mínimo 3 por clase), que
antes no cumplía. La medición no se repitió: es la misma, leída bajo la clase correcta.

**Lo que NO cambia:** C2.1 (`evlog.log`) **mantiene su verdad `[D]` de 13 y su 12/13**. Su
pregunta es «¿qué archivos quedan afectados si cambio este símbolo?», y `reanchor.py` **sí queda
afectado**. Sacarlo del denominador habría sido falsear la pregunta para mejorar el número.

## A3. C1.2 — el caso limpio

El símbolo no se eligió a mano: salió de un criterio mecánico escrito antes de ejecutarlo. El
trayecto completo —incluidos los dos defectos de mi implementación del criterio y el hecho de
que `~/.claude` **no contiene** un caso de llamadores puro con población— está en
`EVAL_codegraph-banco-cerrado.md` §5.

| Símbolo | Definición única | Verdad `[D]` | Usos por valor |
|---|---|---|---|
| `classify_plugin` | `src/Agents/CommandRouter/plugin_classifier.py:395` | **16 archivos** · 89 sitios | **0** — caso puro (L4 verificada por comando) |

### Resultado

| Métrica | Verdad `[D]` | `codegraph` | |
|---|---|---|---|
| archivos llamadores | 16 | **16** | **recall 100%** |
| fantasmas | — | **0** | los 16 coinciden uno por uno |
| tiempo | — | 452 ms | — |

**Reconciliación honesta de una diferencia que no cerró:** `codegraph` devuelve **81** entradas
de `caller`; mi AST cuenta **88** sitios de llamada y **69** funciones contenedoras distintas.
Los tres números miden cosas distintas y **no logré reconciliarlos exactamente**. La métrica del
banco es **archivos**, y ahí el acuerdo es total. Se declara sin explicación inventada.

## A4. Costo a información equivalente — calculado, no estimado (L3)

La información a igualar es la que devuelve `codegraph callers`: por cada llamador, **símbolo
contenedor + `kind` + archivo + línea**.

| Método | Bytes `[D]` | ~Tokens | ¿Responde la pregunta? |
|---|---|---|---|
| **`codegraph callers` (tabular)** | 8,082 | **2,020** | **sí, completa** |
| `codegraph callers --json` | 14,804 | 3,701 | sí, completa |
| `grep -rn` crudo | 12,721 | 3,180 | **no** — sin contenedor ni `kind`; 119 hits contra 89 llamadas reales |
| `grep` **+ contexto para resolver el contenedor** (±15 líneas por hit, 17 archivos) | 48,349 | **12,087** | sí |
| cota superior: leer los 17 archivos enteros | 218,357 | 54,589 | sí |

**`codegraph` cuesta 2,020 tokens contra los 12,087 que cuesta obtener la misma información con
el método actual: seis veces menos.** Y cuesta menos incluso que el `grep` crudo, que no
contesta la pregunta.

Con la condición original —«menor que la salida cruda de un grep»— este mismo resultado se
leía como derrota. Ese es el caso que L3 documenta.

## A5. Veredicto final — la regla firmada, aplicada

| Condición de la regla (firmada antes de medir) | Medido | |
|---|---|---|
| recall de C1.2 **>= línea base** | **16/16 = 100%** | **cumple** |
| costo **comparable a información equivalente** | 2,020 contra 12,087 tokens | **cumple con holgura** |
| cero aristas fantasma en clases promovibles | 0, verificadas a mano | cumple |
| incremental medido en Windows | 1.4 s | cumple |
| madurez sin banderas rojas | pasa, con tres correcciones menores | cumple |

# ADOPTA — capa computada del atlas

`codegraph` v1.6.0 se adopta como **capa computada del atlas**, bajo las reglas ya declaradas:
regenerable por comando, **jamás editado a mano**, **NO versionado** (su generador es la
fuente), sello de frescura en toda cita, jerarquía **código > mapa > testimonio**, las
enumeraciones de gate siguen confirmando por comando, y **el mapa no escribe doctrina**.

## NO-CUBRE declarado — omisión explícita, para que nadie futuro asuma que «tener mapa» = «ver todo»

| Clase | Qué no ve | Dónde vive esa verdad |
|---|---|---|
| **C3** escritores a estado dinámico | no modela «escribe a»; el recurso no es símbolo. Tampoco indexa JSON ni Markdown | `.nexus/` declarado a mano |
| **C4** fuentes de contrato | localiza el contenedor, no enumera poblaciones evaluadas en runtime | `familias.yaml`, resolvers ejecutables |
| **C5** familias por comportamiento | no reconoce familias definidas por **posición en el flujo** ni repetición de patrón sin símbolo compartido | `familias.yaml` |
| **C6** mitad semántica | `catalog_routing.json`, `settings.json` y todo `.json`/`.md` están fuera del índice | capa declarada |

**Ceguera silenciosa, declarada como riesgo operativo:** ante estas clases `codegraph` devuelve
`0 resultados`, que es **indistinguible de «no existe»**. Toda cita del mapa en un parte debe
llevar el sello de frescura **y** la clase de pregunta; un cero en C3/C4/C5 no es evidencia de
ausencia.

## Condiciones operativas que pasan al plan de integración (NO a esta tarea)

1. **Exclusión de `.claude/worktrees/` del indexado.** El factor 20× medido es un defecto de
   alcance del índice que contaminaría todo conteo derivado. En adv no se manifestó porque
   `codegraph` respeta `.gitignore`; eso es suerte, no diseño, y debe quedar explícito.
2. **Rol adicional declarado: derivador de verificación cruzada** para verdades `[D]` de bancos
   futuros. La corrección **27→33** de C2.2 es su credencial: encontró 6 importadores reales que
   el derivador propio perdía.

Consumidores previstos, a diseñar en la entrega siguiente: L1/L2 de `nexus-explorar` (abaratar
el triage), §2 del parte-bug (árbol de causa raíz generado del mapa), e impact map de cambios.
