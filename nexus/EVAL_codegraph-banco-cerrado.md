# EVAL — banco cerrado para `codegraph` (fijado ANTES de instalar)

> **Nada instalado al escribir esto.** Verificado el 2026-08-26: `codegraph` no está en PATH
> y no existe `.codegraph/` en ninguno de los dos campos. El banco se cierra primero para que
> la elección de casos no pueda acomodarse al resultado.
> Protocolo: `nexus/evaluation_protocol.md` **F-G0**. Convención: `[D]` medido · `[I]` inferido.

## Qué se mide, y qué NO

**Se mide** si `codegraph` puede sostener la **capa computada del atlas**: un mapa estructural
del código, siempre vigente, consultable por comando, a costo de contexto ~cero.

**NO se mide:** la VISTA (zoom, tarjeta de anatomía, indicadores de criticidad — eso es
SPEC-ESQUELETO-VIVO), la integración con hooks, ni la capa declarada (responsabilidades,
familias y contratos siguen en `.nexus/` y se llenan a mano).

---

## Procedencia del banco — reuso, y las dos clases que hubo que cerrar

La instrucción manda reusar el banco de F-G0 "tal cual está". **Medido: el banco de F-G0 no
existe como un artefacto con seis clases.** Existen tres bancos con clases distintas, y al
mapearlos contra las seis clases nombradas quedan dos huérfanas:

| Clase | Origen del caso | Estado |
|---|---|---|
| C1 llamadores/llamados | `EVAL_graphify-reporte-formal.md` §1 · `EVAL_ast-grep-banco-cerrado.md` (b3) | **heredado sin tocar** |
| **C2 blast radius** | — | **sin caso: se cierra abajo** |
| C3 escritores a estado dinámico | `EVAL_graphify-reporte-formal.md` §1 (R1, R2) | **heredado sin tocar** |
| C4 fuentes de contrato | `EVAL_banco-familias-adv.md` (clases B y C) | **heredado sin tocar** |
| C5 familias por comportamiento | Graphify §1 · ast-grep (a)/(b) | **heredado sin tocar** |
| **C6 inventario mixto** | — | **sin caso: se cierra abajo** |

`SPEC-GRAPHIFY-EVAL §6`, citado como fuente de las reglas de la capa computada, **no existe en
el repo** (grep, 2026-08-26: cero ocurrencias fuera del texto de la instrucción). Las reglas
que sí existen y aplican están en `EVAL_graphify-reporte-formal.md` §6.

**Por qué se cierran C2 y C6 en vez de reportarlos vacíos:** C2 es la mitad del criterio de
adopción. Sin caso, el veredicto saldría RETIRO por un hueco del banco y no por la medición —
que es el modo de fallo exacto que **L2** existe para impedir. Se cierran **antes de instalar**,
que es lo que F-G0 exige; lo prohibido es tocar el banco después.

---

## Campo de corrida, declarado antes de indexar

| Campo | Ruta | Tamaño `[D]` | Rol |
|---|---|---|---|
| **adv** | `C:/Proyectos_MOFV/asistente-voz` @ `59689ad`, árbol limpio | **664** `.py` reales · 564 en `src/` | código-dominante |
| **~/.claude** | `C:/Users/mixtli.fonseca/.claude` | 43 `.py` · 96 documentos | documento-dominante |

**Exclusiones fijadas ahora, no después:** `.venv/` (13,429 `.py` de terceros),
`.claude/worktrees/` (**dos copias completas del repo**, 13 MB — hallazgo colateral: inflan
cualquier conteo global por 20x) y `solo_temporal/`. Sin estas exclusiones, `adv` mide 14,093
`.py` en vez de 664.

Los dos campos entran porque el banco heredado mide sobre `~/.claude` (evlog, bug 8.3,
instaladores, `settings.json`) y las familias con verdad `[D]` viven en `adv`. Cada caso corre
en el campo donde vive su verdad, sin trasplantes. De paso mide el gatillo que
`EVAL_graphify-reporte-formal.md` §6 dejó abierto: comportamiento en repo código-dominante.

---

## Las seis clases, sus casos y su verdad `[D]`

### C1 — llamadores / llamados · **CONTROL POSITIVO (L2)**

| # | Caso | Verdad `[D]` | Derivada por |
|---|---|---|---|
| C1.1 | wrappers de evlog `_ev` / `_evlog` | **13** | `ast-grep` 2026-08-24; re-confirmado hoy por AST propio + regex |

Es la clase donde Graphify dio 100% y `ast-grep` dio 100%. **Si `codegraph` falla acá, el banco
o el entorno están mal y el resto no se lee.**

### C2 — blast radius estructural · *cerrada el 2026-08-26, antes de instalar*

Pregunta: **si cambio este símbolo, ¿qué archivos quedan afectados?**

| # | Símbolo | Campo | Verdad `[D]` | Reto que aísla |
|---|---|---|---|---|
| C2.1 | `evlog.log` | ~/.claude | **13** archivos · 13 sitios | `reanchor.py:94` obtiene la función (`ev = _evlog()`) y la llama **por variable** |
| C2.2 | `get_config_value` | adv | **27** archivos en `src/` · 75 sitios | fan-in ancho; definición única en `src/Utils/config.py:193` |
| C2.3 | `CommandMapper.resolve_with_result` | adv | **9** archivos · 14 sitios | **método de clase**: resolverlo exige el tipo del receptor, no el nombre |

Derivación `[D]`, hoy, por comando: recorrido AST de `ast.Call` sobre cada campo con sus
exclusiones. Los nombres se eligieron por criterio mecánico fijado antes de mirar: definición
**única** en el campo y sin homónimo de stdlib — por eso quedaron fuera `search`, `load`,
`match`, `trace` y `read`, que encabezaban el ranking de fan-in.

### C3 — escritores a estado dinámico

| # | Caso | Verdad `[D]` | Origen |
|---|---|---|---|
| C3.1 | escritores de `settings.json` | 2 | Graphify §1 (R1) |
| C3.2 | productores de `coverage_ledger` | 6 | Graphify §1 (R2) |

Ambas se **re-miden al correr**, no se heredan: los números tienen dos días y el repo se movió.

### C4 — fuentes de contrato (Mongo, env, catálogos)

Familias de `adv` cuyo resolver **importa y ejecuta** código del proyecto o consulta servicios
(`EVAL_banco-familias-adv.md`, clases B y C). Verdad `[D]` = las poblaciones ya medidas ahí:
`token-a-hoja-resuelta-dos-veces` 2 · `reenganche-por-slot-ya-lleno` 83 ·
`regex-de-slot-que-reclama-lo-ajeno` 24 · `regex-de-slot-que-rechaza-lo-propio` 0.

### C5 — familias por comportamiento

| # | Caso | Verdad `[D]` | Origen |
|---|---|---|---|
| C5.1 | bug 8.3 `relpath(normpath(...))` en `.py` | 3 al medir | ast-grep (b2) — **se re-mide**, pudo arreglarse |
| C5.2 | `hook_command` en instaladores gemelos | 2 | ast-grep (b1) |
| C5.3 | `guarda-de-turno-que-reclama-lo-ajeno` | 9 de 21 (la familia la define la **posición** respecto al dispatcher) | ast-grep (a2) |

### C6 — inventario mixto · *cerrada el 2026-08-26, antes de instalar*

Pregunta: **enumerar algo cuya población vive mitad en código y mitad en datos declarados.**

| # | Caso | Campo | Verdad `[D]` | La mezcla |
|---|---|---|---|---|
| C6.1 | componentes del pipeline `direct_full` de un comando CAD | adv | **5** componentes + 1 catálogo | los 5 son clases o módulos (estructura); qué comando se resuelve lo decide `catalog_routing.json` (semántica) |
| C6.2 | hooks cableados del framework | ~/.claude | **13** scripts en 2 raíces | el cableado vive en `settings.json` (configuración), la implementación en `.py` (código) |
| C6.3 | endpoints HTTP de adv | adv | **18** | decorador `@app.*` (estructura) + la ruta como string (semántica) |

C6.1 se localizó por comando hoy: `handlers/action_handler.py:23`, `Agents/CommandRouter`,
`Agents/DataRouter`, `Agents/FinalInterpreter`, `Agents/Interpreter`, más
`catalog_routing.json` (97 KB). C6.3 re-medido hoy: **18**, idéntico a lo declarado en
`operational_map.yaml` el 2026-08-18 — el registro sigue vigente.

---

## Línea base, con su costo real

| Método | Qué es | Costo de tokens | Recall y precisión medidos en C2.1 |
|---|---|---|---|
| **regex versionado** | `RE_INVOCA_EVLOG` en `nexus/tools/check_wiring.py:75` | **0** — corre en Python, no pasa por contexto | recall **13/13** · precisión **13/14** (se detecta a sí misma como fantasma) |
| **AST propio** | recorrido `ast.Call`, escrito hoy | **0** | recall **12/13** · precisión **13/13** (pierde la llamada por variable) |
| `gen_project_graph.py` | proyecta artefactos ya existentes | **0** | pares, sin blast radius transitivo |

**La comparación de costo no es «caro contra barato»: es «con costo contra sin costo».** La
línea base gana en tokens por definición; lo que `codegraph` tiene que ganar es en **recall,
precisión y trabajo de escritura**, a costo de contexto comparable.

Ese es el punto exacto donde Graphify perdió: 1,651,797 tokens contra 0.

---

## Criterios, bidireccionales, fijados ahora

| Clase | GANA si | PIERDE si |
|---|---|---|
| **C1** | recall 13/13 | cualquier faltante, y entonces **el banco se detiene** (L2) |
| **C2** | recall >= línea base en los 3 casos **y** cero fantasmas no explicados. Encontrar `reanchor.py:94` y el método de C2.3 es lo que la línea base no hace limpio | recall < línea base en cualquier caso, o un fantasma sin explicación |
| **C3** | enumera los escritores del recurso | no los enumera — **pérdida esperada**: el recurso no es símbolo |
| **C4** | recupera alguna población | no la recupera — **pérdida parcial esperada** |
| **C5** | recall >= ast-grep (que dio 100% en b1 y b2) | por debajo de ast-grep |
| **C6** | enumera la parte estructural **y declara** la que no ve | enumera parcial **sin declarar** el hueco — el silencio es peor que la ausencia |

**Nunca promediado (L1).** No hay número único: las seis clases no son comparables entre sí.

**La verdad `[D]` es un piso auditado, no un techo.** Un resultado de `codegraph` fuera de la
verdad `[D]` no se cuenta como fantasma sin verificarlo a mano. Si se verifica como real, la
verdad `[D]` **se corrige y se declara el trayecto** (patrón H-02, append-only) — como ya pasó
con el 11 a 13 de los wrappers de evlog. Sin esta cláusula la línea base sería el techo y el
candidato solo podría empatar.

## Límites declarados de este banco

- **No hay juez ciego.** El operador conoce varias poblaciones. Mitigaciones, en orden de
  fuerza: (1) C1, C3, C4 y C5 salen de artefactos cerrados **antes** de esta sesión; (2) las
  tres verdades `[D]` de C2 se derivaron por comando con criterio de elección mecánico fijado
  antes de mirar el ranking; (3) las clases de precisión miden falsos positivos, y un falso
  positivo no se puede desear. Vale como **coherencia interna, no como eficacia probada**.
- **El banco heredado no cumple >=3 preguntas por clase**: C1 tiene 1 caso y C3 tiene 2. **No se
  corrige** — corregirlo sería rediseñar el banco, que es justo lo prohibido. Se declara, y el
  veredicto de esas clases se lee con esa debilidad puesta.

## Consecuencia, comprometida antes del resultado

| Resultado | Qué se hace |
|---|---|
| **C1 falla** | se detiene el análisis. El problema es del banco o del entorno, no de la herramienta (L2) |
| C1 y C2 >= línea base · cero fantasmas no explicados · incremental medido en Windows · madurez sin banderas rojas | **ADOPTA** como capa computada. C3, C4 y C5 se escriben como **NO-CUBRE declarado** |
| cualquier criterio de arriba falla | **RETIRA** con resultado negativo declarado (mecanismo B2, precedente Graphify): desinstalación verificada a cero rastros, fila en `evaluation_protocol.md`, y el candidato 2 hereda la instrucción |
| una clase gana donde se esperaba pérdida | **es hallazgo**, y se documenta con el mismo cuidado que lo inverso |

---

# ENMIENDA — re-medición única de C1 (fijada el 2026-08-26, ANTES de volver a medir)

> Decisión del architect tras la corrida: **no se reinterpreta el veredicto**. Se corrige el
> criterio con las lecciones que la propia corrida destapó (**L3** y **L4**, ya residentes en
> `evaluation_protocol.md`), se re-mide **una sola vez**, y la regla nueva se firma **antes**
> de medir. El resto de la tabla es `[D]` y **queda**: nada más se re-corre.

## 1. Reclasificación del caso contaminado — C1.1 pasa a C3.3

`reanchor.py:94` obtiene la función **por valor** (`ev = _evlog()`, tras un `return log`) en
lugar de llamarla. Eso es **flujo de valores de función**, que es el discriminante de **C3**
—escritores a estado dinámico, donde la pérdida ya estaba prevista y declarada— y no de C1.

Por **L4**, se reclasifica: deja de contaminar la medición de llamadores y pasa a **sumar
evidencia** donde pertenece.

| Antes | Ahora |
|---|---|
| C1.1 · wrappers de evlog · verdad `[D]` 13 · control positivo | **C3.3** · flujo de valores de función · verdad `[D]` 1 (`reanchor.py:94`) · **pérdida esperada, confirmada** |

El resultado ya medido —`codegraph callees _evlog` devuelve lista vacía pese a estar el símbolo
indexado— **no se re-corre**: es `[D]`, solo cambia de casilla. C3 pasa de 2 casos a **3**, y
con eso cumple la exigencia 2 de F-G0 (mínimo 3 por clase) que antes no cumplía.

## 2. Criterio de elección de C1.2 — mecánico, escrito ANTES de ejecutarlo

El símbolo del caso limpio **no se elige a mano**. Se deriva por este procedimiento, fijado
ahora, sin saber todavía qué va a devolver:

- **Campo:** `~/.claude` — el mismo del C1 heredado, para que la comparación contra la línea
  base siga siendo homogénea.
- **Candidatos:** funciones definidas **exactamente una vez** en el corpus indexado.
- **Ranking:** por número de **archivos distintos** que la invocan por llamada directa
  (`ast.Call`), y a igualdad, por número de sitios; a igualdad, orden alfabético.
- **Exclusiones, fijadas antes:**
  1. nombre homónimo de una función de la stdlib o un builtin;
  2. **cualquier** sitio que la obtenga por valor en vez de llamarla (`return <nombre>`,
     o asignación `x = <nombre>` sin paréntesis) — **verificado por comando, no por lectura**.
     Esta exclusión es L4 aplicada: mantiene fuera el discriminante de C3;
  3. pertenecer al módulo `evlog` — para no reusar el caso contaminado bajo otro nombre.
- **Verdad `[D]`:** se deriva por comando **antes** de consultar al candidato, contando
  llamadores **y** importadores (la corrección 27→33 de C2.2 ya pagó esa lección).

## 3. Condición de costo corregida — L3 aplicada

La condición original («costo por consulta **menor**» contra la salida cruda de un `grep`) queda
**retirada por inganable**. La reemplaza:

> **Costo comparable a información equivalente.** El costo del candidato se compara contra lo
> que cuesta obtener **la misma información** con el método actual: el `grep` **más** la
> interpretación **más** las consultas adicionales necesarias para armar la respuesta
> estructurada.

**Se calcula, no se estima.** La información que hay que igualar es la que devuelve
`codegraph callers <símbolo>`: por cada llamador, **símbolo contenedor + `kind` + archivo +
línea**. Un `grep -rn` da archivo, línea y texto; **no** da el símbolo contenedor ni su `kind`.
El costo de la línea base es, por lo tanto, el `grep` **más** lo que cueste resolver el
contenedor de cada hit. Ambos términos se miden en la corrida.

## 4. Regla de decisión — firmada AHORA, antes de medir

**Una medición, una regla, cero reinterpretación.**

| Resultado de C1.2 | Consecuencia |
|---|---|
| recall **>= línea base**, con costo comparable a información equivalente | **ADOPTA** como capa computada del atlas, bajo las reglas ya declaradas en §4 de la instrucción y con C3/C4/C5 escritas como **NO-CUBRE declarado** |
| recall **< línea base** con un caso **genuino de llamadas** (sin indirección por valor) | **RETIRO se ejecuta tal como está firmado**, sin segunda apelación |

Las otras cuatro condiciones de §4 ya están medidas y **no se vuelven a discutir**: cero
fantasmas (verificado a mano), incremental en Windows (1.4 s), madurez (pasa), y C2 (gana en
2 de 3). C1.2 es la única variable que queda abierta.

**Si adopta**, dos condiciones operativas pasan al plan de integración —**no a esta tarea**:

1. **Exclusión de `.claude/worktrees/` del indexado.** El factor 20× medido no es una
   curiosidad: es un defecto de alcance del índice que contaminaría todo conteo derivado.
2. **Rol adicional declarado:** derivador de **verificación cruzada** para verdades `[D]` de
   bancos futuros. La corrección 27→33 es su credencial.

**Si retira**, ese rol **muere con él**: nada queda instalado sin estatus.

## 5. C1.2 — el caso limpio, con su trayecto de elección (append-only)

**Estado 1 — el criterio se ejecutó sobre `~/.claude`, como estaba escrito.** Resultado: solo
**3** candidatos pasan las tres exclusiones, y el mejor (`wiring_de`, `check_wiring.py:46`) tiene
**un solo archivo llamador**. Un control de 1/1 no falsa nada.

**Causa medida, no excusa:** `~/.claude` tiene 36 archivos Python que son en su mayoría **hooks
autónomos**, sin símbolos compartidos entre sí. El único símbolo del campo con población real
—los wrappers de evlog, 13— es precisamente **el contaminado**. El campo no contiene un caso de
llamadores puro con población suficiente, y eso no se sabía antes de ejecutar el criterio.

**Estado 2 — el criterio se extiende al campo con población.** Mismo procedimiento, mismas tres
exclusiones, sobre **adv** (660 archivos Python indexados). **No es acomodar el criterio al
resultado: el resultado del candidato sigue sin conocerse.** Lo que falló fue la capacidad del
campo de producir un caso válido, y eso se declara en vez de taparse.

**Estado 3 — dos defectos de la implementación del criterio, declarados.** El ranking sobre adv
devolvió en cabeza:
- `get_config_value` (48 archivos) — **ya medido** como C2.2. La exclusión 3 («no reusar el caso
  contaminado bajo otro nombre») aplica igual acá: **ningún caso ya medido puede decidir**.
- `add`, `normalize`, `connect`, `post` — homónimos de **métodos de tipos builtin**
  (`set.add`, `unicodedata.normalize`, `sqlite3.connect`, `requests.post`). La exclusión 1 los
  cubría por escrito; mi implementación solo miraba `dir(builtins)` y los dejó pasar.

Aplicando las exclusiones **tal como estaban escritas**, el primer candidato limpio es el #6 del
ranking.

### El caso

| Campo | Símbolo | Definición única | Verdad `[D]` |
|---|---|---|---|
| adv | **`classify_plugin`** | `src/Agents/CommandRouter/plugin_classifier.py:395` | **16 archivos** · **89 sitios** |

**Verificación de L4, por comando:** usos **por valor** del símbolo = **0**. No hay `return
classify_plugin` ni asignación sin invocar en ningún archivo del corpus. Es un caso **puro de
llamadas**: no contiene el discriminante de C3 ni el de ninguna otra clase.

**Verdad `[D]` derivada contando llamadores UNIÓN importadores** — los 16 son ambas cosas, así
que la corrección 27→33 de C2.2 no cambia el número acá. Derivada **antes** de consultar al
candidato; el resultado de `codegraph` sobre este símbolo es, al escribir esto, **desconocido**.

### Línea base para C1.2, a igualar

La información a igualar es la de `codegraph callers`: por cada llamador, **símbolo contenedor +
`kind` + archivo + línea**. Se mide el `grep` **y** el costo de resolver el contenedor de cada
hit, según **L3**.
