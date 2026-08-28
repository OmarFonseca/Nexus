# SPEC v2 — capa de control de skills (delta sobre v1)

> Estado: **PROPUESTA**, sin implementar. Fecha 2026-08-27.
> **Lee esto junto a `SPEC-CONTROL-DE-SKILLS.md` (v1), no en su lugar.** v2 no reescribe: deroga
> partes de v1, fija las decisiones A1-A3 y reduce lo nuevo a tres piezas. Lo que v2 no menciona,
> sigue vigente de v1.
> Marcas: `[D]` verificado por comando · `[I]` inferencia · `[H]` hipotesis.

**Por que hay un v2.** La matriz de cobertura P1-P8 mostro que v1 proponia construir cosas que ya
existen: un artefacto de metricas que duplica `token_audit.py` §4, un grafo de consumo que
`check_manifest.py` ya valida, y un registro de huecos que repite el esquema de `nexus-bugs`.
**La matriz reemplaza al SPEC como documento de diagnostico**; v2 es solo la parte que sobrevive.

---

## 1. Reconciliacion de conteos — cerrada `[D]`

### 1.1 Que es un episodio, y por que 534 no era el numero

Tres definiciones sobre los mismos datos (`nexus-anclaje`, 1,130 registros atribuidos):

| definicion | valor | que cuenta |
|---|---|---|
| cambios de atribucion en el orden del archivo, sin agrupar por sesion | **534** | reentradas por alternancia, recontadas en cada archivo — **inflado, era el metodo ingenuo** |
| tramo maximal en la sesion, cortando por alternancia o gap > 30 min | **31** | activaciones efectivas |
| una vez por sesion | **16** | sesiones en que participo |

Ninguna es "la verdadera": son preguntas distintas. **Decision:** la unidad primaria es
**`sesiones`** — no depende de umbral, no la mueve la alternancia y se interpreta sin nota al pie.
`episodios` queda como secundaria y **nunca se publica sin su definicion**. Ambas viven en el
docstring de `nexus/tools/skill_metrics.py`, seccion UNIDADES.

### 1.2 Inventario: una sola lista canonica

**34 directorios en `skills/`, todos con `SKILL.md`** `[D]`. De ahi sale todo lo demas:

| conteo que se veia | de donde salia | reconciliacion |
|---|---|---|
| **34** dirs | `ls skills/` | la base |
| **33** filas en manifiesto | `skills.yaml` | 34 dirs − 1 alias (`nexus` → `nexus-entrypoint`) |
| **31** activas | `skills.yaml` `estado` | 33 − 2 retiradas: `nexus-impact`, `nexus-trace` (2026-08-26, fila conservada) |
| **32** SKILL.md | `check-consistency.py` C2 | solo familia `nexus-*` + alias: excluye `atlas` y `las-4`, que son companions de Claude Code (CORE §16.3) |
| **27** canonical | `check-consistency.py` | las que declaran `nexus_core_version`; las otras 7 no lo declaran por diseno |
| **30** en disco | `health-NNN.yaml` | el reporte es del **2026-08-13** y estampa 1.25.0, que **era la version correcta ese dia** `[D]`: CORE subio a 1.28.0 el 2026-08-19 (`c7acdcf`). No es mal estampado — es que health no se ha corrido en 14 dias. Ver `HUECO-health-sin-corrida-no-avisa` |
| **38** con datos | transcripts | ver abajo |

Las 38 del transcript **no** son 38 skills del framework. Desglose exacto `[D]` (sin ventana;
38 = 28 + 7 + 1 + 2):

- **28** skills del framework con uso (de 33 filas).
- **7** de plugins externos, correctamente fuera del manifiesto: `artifact-design` (102 reg),
  `figma:figma-use` (95), `artifact-diagramming` (28), `figma:figma-generate-library` (15),
  `figma:figma-create-new-file` (11), `figma:figma-generate-design` (10), `engram:memory` (4).
  En la ventana del backtest (`--hasta 2026-08-26`) son **5**: dos aparecieron despues del corte.
- **1** alias: `nexus` (1,082 registros) — **se suma a `nexus-entrypoint`**, no se cuenta aparte.
- **2 hallazgo:** `graphify` (57 registros) y `medir-capa-c` (31 registros) — skills del framework
  que corrieron de verdad y hoy **no tienen dir ni fila**. Se borraron sin conservar su fila, y el
  manifiesto es append-only (`estado: retirada` existe justamente para esto). El lector las delata
  con un aviso propio.

**Efecto de resolver el alias:** `nexus-entrypoint` pasa de 4 episodios a **24 episodios / 14
sesiones** `[D]`, y deja de ser la mas usada "que no produce nada" para ser sencillamente la mas
usada. Contar el alias aparte partia en dos la skill mas corrida del framework.

---

## 2. Backtest bidireccional sobre la lista reconciliada `[D]`

`python nexus/tools/skill_metrics.py --hasta 2026-08-26` · 101,566 registros · 33 filas.

**(a) Las 3 MUERTAS:** `nexus-impact` 0 y `nexus-trace` 0 — coinciden. `nexus-rpe` **1 sesion, 23
registros, 2026-08-25**: la auditoria la declaro muerta un dia despues de que corriera de verdad
(leyo `.nexus/`, uso `AskUserQuestion`, analizo `git log`, lanzo un subagente). Se activo por
descripcion, sin `/nexus-rpe` escrito.

**(b) Sin registro pero vivas para la auditoria:** `atlas`, `nexus-code-review`, `nexus-charter`
— y `nexus-health` con 1 sesion contra 63 reportes. **Causa unica: el horizonte de 30 dias**
(§3.0 de v1). Ninguna resulto ser activacion por via alterna (hook, `CLAUDE.md`, referencia,
subagente). El sensor tiene punto ciego **temporal**, no de via.

Conclusion operativa: una auditoria que mira 5 meses y un sensor que mira 5 semanas **no son
comparables**, y la comparacion anterior las trataba como si lo fueran.

---

## 3. Decisiones tomadas

### A1 — Ficha de skill = `skills.yaml` + bloque en el parte de guardia

**DEROGA v1 §2.1.** No se crea `nexus/skills_metrics.yaml`. La ficha declarada vive donde ya vive
(`skills.yaml`, campo nuevo `revision:`); lo medido no se persiste como artefacto propio: se
**calcula al vuelo** y se muestra en el parte de guardia. Un YAML generado seria una tercera copia
de datos que ya tienen dueno, y quedaria stale entre corridas.

Unico campo nuevo en `skills.yaml` (declarado a mano, no generado):
```yaml
revision: {fecha: "2026-08-26", evidencia: "[D]", fuente: AUDITORIA-USO-REAL.md, veredicto: VIVA}
```

### A2 — Hueco = ficha `nexus-bugs` con `tipo: hueco`

**DEROGA v1 §2.2** (`docs/nexus/huecos/` y `check_huecos.py` desaparecen). Se reutiliza el
esquema que ya funciona `[D]`: 27 fichas en `asistente-voz/docs/bugs/`, todas con `estado`,
`familia`, `reproduccion`, `fix_sha` y **`verificador`** — que es exactamente la via fuerte que v1
inventaba de cero.

Campos que agrega un hueco sobre la ficha de bug:
```yaml
tipo: hueco                    # ausente = bug (default, no toca las 27 fichas existentes)
clase: ninguna_aplico          # | skill_aplico_mal | intervencion_manual
skills: [nexus-extract]
condicion_activacion:          # solo si se cierra por observacion (via 2, v1 §5.1)
  forma: evento                # comando | evento | atribucion
  valor: "knowledge_first/knowledge_first_reminder/fired"
```

**Donde viven los huecos de NEXUS.** Un hueco del framework no es de ningun proyecto: vive en
`~/.claude/docs/bugs/`, porque `~/.claude` **es** un repo git y su `.gitignore` ya trae `!docs/`
`[D]`. Misma regla que para cualquier proyecto —el conocimiento se versiona, fuera de `.nexus/`—
sin excepcion nueva ni residencia especial. Hoy ese directorio no existe; lo crea la primera ficha.

**Como los recorre el runner: por repo, nunca cross-repo.** El runner lee `docs/bugs/*.md` del
repo del `cwd` actual y solo ese. Un hueco de NEXUS se verifica cuando trabajas en `~/.claude`; los
27 bugs de `asistente-voz`, cuando trabajas ahi. Es la restriccion de "filtrado por proyecto
actual" y ademas evita lo absurdo: correr el `pytest` de un proyecto desde el repo de otro.

### A3 — Activacion via `skill_metrics.py`, citando lo que ya existe

**DEROGA de la ficha v1 los campos `tokens_atribuidos` y el grafo de consumo.** Reparto fijo:

| dato | dueno unico | el resto |
|---|---|---|
| activacion: sesiones, episodios, proyectos, ultimo uso | `skill_metrics.py` | — |
| carga estatica en contexto | `skill_metrics.py` (`carga_estatica()`) | — |
| **costo de corrida (tokens)** | **`token_audit.py` §4** | se cita, no se recalcula |
| **grafo requiere/produce, solapes declarados, ciclos** | **`check_manifest.py` P2/P3/P4** | se cita, no se recalcula |
| disparos de hooks | `evlog` + `check_wiring.py` W4 | se cita |

Regla dura: **si un numero ya lo produce otra pieza, el parte de guardia lo invoca o lo referencia
por nombre de comando. Nunca lo reimplementa.** Dos implementaciones de la misma cuenta divergen, y
la que se lee primero gana sin que nadie lo note.

---

## 4. Las tres piezas nuevas — y ninguna mas

### (a) Runner de verificadores — la unica sin precedente

Ejecuta los `verificador:` que las fichas **ya declaran** y que hoy **nadie corre** `[D]`.
Sirve a bugs y huecos por igual. Restricciones de diseno, todas del architect:

| restriccion | como se cumple |
|---|---|
| **no corre en pre-commit** | cablearlo ahi haria que commitear cueste minutos; un gate que frustra se desactiva, y desactivado da 0% |
| SessionStart o bajo demanda | ver §4a.1: el presupuesto de SessionStart lo decide la medicion, no el gusto |
| timeout por verificador | por defecto 120 s; el que lo excede es `NO_VERIFICABLE`, jamas `FALLA` |
| solo lectura | no aplica fixes, no toca git, no reescribe codigo. Solo edita el front-matter de la ficha que reabre |
| filtrado por proyecto actual | `docs/bugs/` del `cwd`, sin cross-repo (A2) |

**Tres resultados, y el tercero es el que hace honesto al instrumento:**

- `PASA` — exit 0. El defecto no se reproduce.
- `FALLA` — exit != 0 con senal de ejecucion real. **Reabre la ficha**: `estado: reabierto`,
  `reapertura: {fecha, rc, salida: <ultimos 400 chars>}`, y una linea de historial en el cuerpo.
- `NO_VERIFICABLE` — no se pudo ejecutar: entorno faltante, dependencia ausente, timeout, no
  collection. **No es "pasa" y no es "falla".** Un runner que colapse este caso en verde certifica
  lo contrario de lo que mide; si lo colapsa en rojo, reabre fichas sanas y se desactiva por ruido.

### (a.1) Baseline honesto de P6 — corrido el 2026-08-27 `[D]`

Las 27 fichas de `asistente-voz`, con sus `verificador:` tal como estan declarados hoy:

| resultado | n | lectura |
|---|---|---|
| **PASA** | **18** | el defecto no se reproduce |
| **FALLA** | **0** | ninguno volvio |
| **NO_VERIFICABLE** | **5** | no se pudieron ejecutar (los 5, por timeout) |
| **SIN_VERIFICADOR** | **4** | `verificador: null` — las 4 son bugs `descartado`, correcto por diseno |

De los 23 con comando, **18 pasan y 5 no se pueden correr: 22% del registro no es verificable
hoy**. Y `0 FALLA` **no significa "ningun bug volvio"** con la fuerza que aparenta: los 18 que
pasan son en su mayoria `pytest` unitarios escritos junto al fix, y nadie registro que fallaran
antes. Es la via fuerte de v1 §5 sin su punto 2. **Un verificador que nunca fallo no ha demostrado
que sirva** — solo que corre.

**Reparto del tiempo, y de aca sale el diseno:**

| | tiempo | % |
|---|---|---|
| los 18 que PASAN | 137.2 s | 8.5% |
| los 5 que NO VERIFICAN NADA | 1,473.7 s | **91.5%** |
| **total** | **1,610.9 s (26.8 min)** | |

**Tres consecuencias duras, ninguna opinable:**

1. **SessionStart no ejecuta. Reporta.** 27 minutos de arranque es absurdo; ni siquiera los 137 s
   del camino feliz caben. El runner se invoca bajo demanda (`--run`) o en background. En
   SessionStart solo aparece la linea: cuantas fichas sin verificar y desde cuando.
2. **El timeout debe matar el arbol de procesos.** Los 5 casos declararon `TIMEOUT 45s` y tardaron
   entre 281 y 315 segundos en retornar `[D]`: `subprocess.run(shell=True, timeout=…)` mata el
   shell pero se queda esperando a que cierren los pipes de los hijos. Sin `taskkill /T /F` (o
   grupo de procesos en POSIX) el timeout no acota nada, y con 5 casos asi el runner tarda 7x lo
   que declara.
3. **`NO_VERIFICABLE` no es un caso raro: es el 22%.** Un runner que lo colapsara en verde estaria
   certificando como sano casi un cuarto del registro. Los 5 son los verificadores que NO son
   `pytest` unitario —baterias contra el dispatcher y repros que necesitan entorno—, y son
   justamente los de los bugs mas dificiles.

**Sugerencia derivada, no implementada:** las fichas podrian declarar `verificador_clase`
(`unitario` | `bateria` | `repro_con_entorno`) para que el runner corra por clase — los unitarios
en 137 s bajo demanda, las baterias solo con `--all` explicito. Es un campo, no una pieza.

### (b) Cruce solape × uso real

Lo unico que falta de P2. Toma los `solapes` de `skills.yaml` `[D]` (49 pares declarados, 2 sin
resolucion) y las sesiones de `skill_metrics.py`, y clasifica: **activo** (ambas partes con uso —
deuda real) vs **teorico** (una sin registro — no urge). Es un join, ~30 lineas, sin fuente nueva.
Convierte en dato vivo el corte que la auditoria del 2026-08-26 hizo a mano una vez.

### (c) Bloque de skills y huecos en el parte de guardia

`hooks/nexus_map_sessionstart.py` ya agrega cuatro cosas en SessionStart `[D]`. Se le suma un
bloque, en el estilo terso que ya usa: skills sin registro en la ventana, solapes activos, fichas
sin verificar y huecos abiertos. **Es la respuesta a P7 y no requiere artefacto nuevo** — el
vehiculo ya existe y ya esta cableado.

---

## 5. A4 — PENDIENTE DE DECISION (no implementar)

Proxies de resultado para P3, **todos `[I]`**, ninguno califica una skill por si solo: sirven para
ordenar candidatos a revision humana. El registro de "fue util" por el propio LLM sigue descartado
(choca con C1 de `evlog`).

| # | proxy | evento que lo alimenta | falso positivo |
|---|---|---|---|
| 1 | fin de corrida (completa/abandonada) | ultimo registro del episodio: ¿le sigue entrega, corte del usuario, o fin de sesion? | **delegacion legitima**: `fix`→`correct` se ve igual que un abandono |
| 2 | correccion del usuario en N turnos | turno `user` en la ventana, lista **cerrada** de marcadores | el usuario corrige el **dominio**, no la skill; y la correccion educada sin marcador no se ve |
| 3 | reinvocacion en la misma sesion | ≥2 episodios de la misma skill, mismo `sessionId` | **uso iterativo legitimo**: `extract` corre una vez por flujo |
| 4 | friccion (no pedido) | `AskUserQuestion` durante el episodio | no mide utilidad; mide cuantas veces tuvo que detenerse a preguntar — sin la ambiguedad de los otros tres |

Los cuatro comparten un falso positivo: la ventana de 30 dias corta desenlaces (v1 §3.0).

---

## 6. Que queda derogado de v1

| v1 | estado en v2 |
|---|---|
| §2.1 `nexus/skills_metrics.yaml` | **derogado** — A1 |
| §2.2 `docs/nexus/huecos/` + `check_huecos.py` | **derogado** — A2 |
| ficha con `tokens_atribuidos` y grafo de consumo propios | **derogado** — A3, se citan |
| §4 "completar `check_manifest.py` §5" | **diferido**: sin artefacto generado no hay que validar el join. La validacion del campo `revision:` sigue siendo candidata |
| §3.0 horizonte de 30 dias · §5 criterios cubierto/verificado · §5.1 via 2 por observacion · §7 validacion empirica | **vigentes sin cambios** |

## 7. Orden de implementacion (aprobado por el architect)

1. **Runner de verificadores** — sirve a bugs y huecos por igual, y es lo unico sin precedente.
2. **Bloque en el parte de guardia** — responde P7 sobre lo que el runner ya produce.
3. **Cruce solape × uso** — el mas barato y el menos urgente.

Ninguna de las tres se escribe antes de que el architect apruebe este v2.

---

## 8. Distribucion: N maquinas, N proyectos

Contexto agregado por el architect (2026-08-27): NEXUS lo van a usar otras personas en sus propios
repos. Todo lo anterior asumia una maquina. Lo que sigue es lo minimo que hace falta para que no
lo asuma — y lo que se difiere a proposito.

**Nada de esto necesita infraestructura nueva `[D]`:** `~/.claude` ya es un repo git con remote
(`OmarFonseca/Nexus.git`), `nexus/registry_of_projects.yaml` ya es el deposito donde los proyectos
registran su estado en NEXUS, y cada `.nexus/_state.yaml` de proyecto ya estampa
`nexus_core_version` (hoy 1.28.0 en `asistente-voz`). **El transporte es git y ya esta puesto.**

### 8.1 El sensor es local, y puede estar mudo en la maquina del otro

`attributionSkill` depende de la version de **Claude Code de esa persona**, no de NEXUS. En una
maquina donde el campo no exista, el lector no da error: da ceros. Sin el estado del guardia junto
al dato, esos ceros llegan al analisis como "alla nadie usa las skills".

**Por eso el estado del guardia viaja con el agregado, y es el primer campo.** Un export con
`sensor: fired` (campo ausente) se descarta entero: no aporta ceros, aporta nada.

### 8.2 Agregado minimo que exporta cada maquina

Un comando: `python nexus/tools/skill_metrics.py --export`. Escribe **un** archivo pequeno.
**Nunca transcripts** — contienen el codigo y las conversaciones de esa persona, y no son nuestros.

```yaml
# nexus/telemetria/<machine_id>.yaml   (machine_id = hash corto y estable, no el hostname)
machine_id: a3f9c1                     # hash; no revela quien ni donde
generado: "2026-08-27"
sensor: passed                         # passed | fired | precondition_absent  <- §8.1
nexus_core_version: "1.28.0"           # que version de NEXUS tiene instalada
claude_code_version: "2.1.247"         # para correlacionar si el sensor se rompe por version
ventana: {desde: "2026-07-28", dias: 30}
skills:
  - {id: nexus-fix, sesiones: 16, episodios: 6, proyectos: 2, ultimo: "2026-08-25"}
  - {id: nexus-rpe, sesiones: 0,  episodios: 0, proyectos: 0, ultimo: null}
huecos: [{id: HUECO-extract-citas-rotas, clase: skill_aplico_mal, estado: detectado}]
```

Que **no** lleva, y es deliberado: nombres de proyecto, rutas, ramas, contenido de artefactos,
`cwd`. `proyectos` es un **conteo**, no una lista. Lo que se pierde con eso: no se puede analizar
"esta skill funciona en repos Django y no en FastAPI" con datos de terceros. **Perdida declarada**,
a cambio de que exportar no sea una decision de privacidad cada vez.

Donde se deposita: `nexus/telemetria/` del repo de NEXUS, un archivo por maquina, via PR. Un
archivo por maquina y no uno compartido para que dos personas no colisionen en el mismo archivo.

### 8.3 Camino de ida y de vuelta de un hueco

**Ida (proyecto de un compañero → NEXUS).** El hueco nace donde se sufre: ficha en el
`docs/bugs/` de SU repo, con `tipo: hueco` (A2). Pero cubrirlo se decide en NEXUS. El comando
`--export` incluye el **extracto** del hueco —`id`, `clase`, `skills`, `condicion_activacion`,
evidencia minima— y **no** el cuerpo de la ficha, que puede citar codigo propietario. Ese extracto
llega al repo de NEXUS por PR, donde se convierte en ficha propia bajo `~/.claude/docs/bugs/`.
La ficha original se queda en el repo del compañero como el registro local de que le paso.

**Vuelta (NEXUS → proyecto).** NEXUS cubre el hueco y lo estampa con **version**. El compañero
actualiza (`git pull` + instalador) y su parte de guardia deja de avisar. No hay push: la vuelta
viaja en la version, que es lo que ya se distribuye.

### 8.4 "Cubierto" es de NEXUS; "verificado" es de cada proyecto

Esta es la parte que una sola maquina no obligaba a distinguir:

| | donde es un hecho | como se escribe |
|---|---|---|
| **cubierto** | en NEXUS, una vez | `cubierto: {version: "1.29.0", commit: <sha>}` en la ficha del hueco |
| **verificado** | en cada proyecto, N veces | `verificado_en: [{proyecto: adv, version_instalada: "1.29.0", fecha, salida}]` |

Reglas que se derivan, todas mecanicas:

1. Un hueco puede estar **cubierto y sin verificar en ningun lado**. Es el estado normal el dia
   del release, y no es un error: es exactamente lo que v1 §5 llamaba "cubierto no cierra".
2. **Cerrado** exige ≥1 verificacion en al menos un proyecto **con la version que lo cubre o
   posterior**. Verificar con una version anterior no prueba nada sobre el fix.
3. El parte de guardia de cada proyecto compara dos numeros que **ya existen**: el `cubierto.version`
   de la ficha y el `nexus_core_version` de su `.nexus/_state.yaml`. De ahi sale, literal:
   `hueco X cubierto en 1.29.0 · tienes 1.28.0 -> actualiza`.
4. Con la version al dia y el verificador sin correr todavia, el aviso cambia a
   `hueco X cubierto en tu version · sin verificar aqui -> corre el runner`.

### 8.5 Cero friccion para el compañero

Nada que ir a buscar. Todo lo que ese usuario tiene que ver aparece en el parte de guardia, que el
instalador ya cablea a `SessionStart` en su maquina `[D]`. Un solo comando manual en todo el
circuito: `--export`, y solo cuando quiere contribuir sus datos. Detectar, avisar y comparar
versiones es automatico.

### 8.6 Lo que NO cabe en el minimo — diferido, no ignorado

| diferido | por que | cuando se retoma |
|---|---|---|
| **telemetria automatica** (servidor, endpoint, subida sin PR) | exige infra, autenticacion y una decision de privacidad que hoy nadie pidio; el transporte por git ya alcanza | si exportar a mano resulta ser la razon por la que nadie exporta |
| **deduplicacion de huecos entre personas** (el mismo hueco reportado por tres) | con 1-2 maquinas se resuelve leyendo; un dedup automatico sobre 3 fichas es aparato sin problema | al tercer reporte duplicado real |
| **metricas cross-maquina agregadas** ("¿esta skill se usa en las 5 maquinas?") | requiere ≥2 maquinas exportando con regularidad; hoy hay 1 | cuando exista el segundo `telemetria/*.yaml` |
| **analisis por tipo de proyecto** | el agregado no lleva nombres ni stacks a proposito (§8.2) | solo si alguien acepta exportar mas, explicitamente |
| **el runner corriendo verificadores de OTRO repo** | ya excluido por A2 (por repo, nunca cross-repo) y ademas imposible sin su entorno | no se retoma; es una frontera, no una deuda |

**Lo que esto agrega a las tres piezas nuevas:** ninguna pieza nueva. `--export` es una bandera de
`skill_metrics.py`; la comparacion de versiones es una linea del bloque del parte de guardia; el
`cubierto.version` es un campo de la ficha. El circuito multi-maquina **no cambia el orden de
implementacion** de §7.

---

## 9. Condiciones de aprobacion (architect, 2026-08-27) — resueltas

### C1 — Alcance del runner: A2 y §8.4 se contradecian

A2 decia "el runner lee `docs/bugs/` del cwd y **solo** ese"; §8.4 pedia que un hueco de NEXUS se
verifique en cada proyecto. Con la regla de A2, un hueco de NEXUS **nunca** podia verificarse desde
un proyecto y la regla 2 era inalcanzable. Se resuelve con un campo de ambito:

```yaml
ambito: proyecto     # proyecto | framework
```

- `ambito: framework` — se manifiesta en el repo de NEXUS (un gate que no corre, un check
  incoherente). Se verifica **solo** con cwd = `~/.claude`.
- `ambito: proyecto` — se manifiesta al usar NEXUS sobre cualquier repo (una skill que no aplica,
  un aviso que no llega). Se verifica **en cada proyecto**, con el entorno de ese proyecto.

**Que corre el runner con cwd = un proyecto:** las fichas de `docs/bugs/` de ese repo **mas** los
huecos de `~/.claude/docs/bugs/` con `ambito: proyecto`. Nada mas: los de `ambito: framework` no,
y las fichas de otros proyectos tampoco.

**Donde se escribe el resultado — la parte que C1 corrige.** El resultado de un hueco de NEXUS
**no se escribe en su ficha**: esa ficha vive en el clon de NEXUS del compañero y ensuciarla le
mete ruido en `git status` de un repo que solo consume. Va al **export** (§8.2), y `verificado_en`
se construye **en NEXUS** al integrar los exports. Un solo escritor por archivo.

**Regla 2 de §8.4, reescrita para que sea alcanzable:**

> Un hueco pasa a **cerrado** cuando NEXUS tiene ≥1 verificacion `PASA` registrada para el, con
> `version_instalada >= cubierto.version`, proveniente de un export **o** —cuando el hueco es
> `ambito: framework`— de una corrida local en `~/.claude`. La ficha del hueco se edita **solo en
> NEXUS**, nunca en el clon donde se verifico.

Con una sola maquina (hoy) el circuito se cierra igual: el export local se integra sin PR.

### C2 — Precondiciones antes de ejecutar

Campo nuevo en la ficha, opcional pero recomendado para todo lo que no sea `pytest` puro:

```yaml
precondiciones:
  - {cmd: "test -f .env", razon: "el repro necesita el entorno cargado"}
  - {cmd: "curl -sf localhost:8100/health", razon: "la bateria consulta el servicio real"}
```

Limite **5 s por precondicion**, y su fallo produce `NO_VERIFICABLE` **con la `razon` declarada**,
sin ejecutar el verificador. El timeout con kill del arbol queda como **red de seguridad**, no
como mecanismo principal: cuando el timeout es lo que te frena, ya pagaste el tiempo entero.

**Cuanto del 91.5% se habria evitado — estimacion con su limite `[I]`:**

| verificador | dependencia | ¿precondicion barata? |
|---|---|---|
| `repro_drift_checker_ciego.py` | `.env` — el propio bug se llama `SIN-ENV` `[D]` | **si**, trivial |
| `check_dispatcher_battery.py` (×2) | su docstring dice "mide el intent que devuelve el **LLM REAL**" `[D]` | **si**: credencial o ping |
| `check_reparto_multivalor.py` | no determinada sin leerlo entero | probable |
| `check_prompt_drift.py --strict` | no determinada | probable |

**3 de 5 confirmados, 2 probables** → entre **55% y 91.5%** del tiempo evitable, o sea entre 885 s
y 1,474 s de los 1,611 s. **Con una condicion que no se puede omitir: hoy ninguna ficha declara
precondiciones.** El campo no ahorra nada por existir; ahorra cuando alguien las escribe. La
estimacion mide el techo, no el resultado.

### C3 — Ejecucion sin intervencion

- **SessionStart lanza en background y no bloquea**, solo la clase `unitario` (137 s medidos para
  18 fichas `[D]`, fuera del camino critico del arranque).
- El resultado lo lee **el parte de guardia de la sesion siguiente**. Es asincronia declarada: lo
  que ves al abrir es el resultado de la sesion anterior, y el parte lo dice con su fecha. Un
  numero fresco que bloquea 137 s vale menos que uno de ayer que no cuesta nada.
- `bateria` y `repro_con_entorno` **solo con `--all` explicito**.

`verificador_clase` **pasa de sugerencia a campo del esquema**:

```yaml
verificador_clase: unitario     # unitario (default) | bateria | repro_con_entorno
```

Default `unitario` para no tocar las 27 fichas existentes. **Aviso cuando la duracion medida
contradiga la clase**: un `unitario` que tarda mas de ~30 s esta mal clasificado (el p90 medido de
los unitarios reales es 7.8 s `[D]`) y el runner lo dice en vez de arrastrarlo cada sesion.

### C4 — Prueba de falla: lo que hoy nadie valida

`0 FALLA` sobre 18 verificadores no prueba que ninguno sirva: prueba que corren. Falta el punto 2
de v1 §5 — **que fallaran antes del fix**.

- **Fichas existentes (27):** el runner las reporta como `sin_prueba_de_falla`. **No se les exige
  retroactivamente** —reconstruir el fallo de un bug cerrado hace meses cuesta mas de lo que
  informa—, pero el parte de guardia **las distingue** de las verificadas de verdad. Un tablero que
  las mezcle vuelve a certificar de mas, que es lo que este SPEC existe para evitar.
- **Fichas nuevas:** campo obligatorio.

```yaml
fallo_registrado: {fecha: "2026-08-27", sha: "ba8f3af", salida: "AssertionError: ..."}
```

Validado en `hooks/check-consistency.py` (pre-commit, barato: lee YAML, no ejecuta nada). **Sin
`fallo_registrado`, el estado `verificado` no cuenta** — la ficha puede cerrarse por la via 2 de
observacion (v1 §5.1, marcada `[I]`), nunca por la via fuerte.

### C5 — Un verificador se acepta con su prueba en AMBAS direcciones (doctrina, 2026-08-27)

Todo verificador —de ficha o de checkpoint— se acepta solo si al crearlo se ejecutaron **las dos**
pruebas: **pasa contra lo real** y **falla contra su ausencia**. Una sola direccion no distingue un
verificador que mide de uno que siempre dice lo mismo.

Van dos casos propios, uno de cada signo, y ninguno lo habria pasado esta regla:

| | que se creyo | que pasaba |
|---|---|---|
| **falso verde** | las precondiciones cortaban en 0.1 s, "funcionaban" | el parser truncaba el comando en la comilla escapada: `python -c \` falla SIEMPRE, y nunca se ejecuto la guarda. Faltaba probar que **pasa** cuando el servicio esta arriba |
| **falso rojo** | `--check-parte` decia "falta el bloque de skills" | el bloque existia; el checker buscaba `"skills sin registro"` y el parte emite `"skills sin uso en 30d"`. Faltaba probar que **falla** cuando el bloque no esta |

Los dos son la misma omision con distinto signo: se probo una direccion y se dio por buena la otra.

**Como se registra.** El campo `fallo_registrado` (C4) cubre la direccion "falla": documenta el
fallo previo con fecha, sha y salida. La direccion "pasa" queda en el `verificador` mismo, que el
runner ejecuta. Una ficha con `verificador` y sin `fallo_registrado` tiene una sola direccion
probada, y `check-consistency` lo avisa (C7c).

**Alcance.** Se exige a fichas y checkpoints NUEVOS. Las 27 existentes no lo llevan
retroactivamente (C4): reconstruir el fallo de un bug cerrado hace meses cuesta mas de lo que
informa. El aviso las distingue, no las bloquea.

### 9.5 No bloqueantes de esta pasada

**Parte de guardia — vocabulario y contradicciones.** Nunca dice "muerta": dice
`sin uso en 30d · ultimo uso <fecha>`, o `sin registro en la ventana` cuando no hay fecha. El
sensor mide una ventana movil, no una lapida. **Y avisa cuando `revision.veredicto` contradice al
sensor**: el caso `nexus-rpe` (declarada MUERTA el 26, con uso real el 25) tiene que aparecer solo,
no esperar a que alguien corra un backtest.

**§8.2 — el `machine_id` no anonimiza.** Corregido en el SPEC: llega por PR desde una cuenta de
GitHub con nombre y correo, y el commit lo firma. El hash **evita colisiones de archivo y no
publica el hostname**; eso es todo lo que hace. Llamarlo anonimizacion seria falsa garantia (§2.6).
Quien exporta sabe que exporta, y a nombre de quien.

**`--export` con `commit+push` a `telemetria/<machine_id>`:** evaluado y **aceptado con
salvaguarda**. Un solo comando real vale, pero un tool que hace push por su cuenta puede empujar
trabajo sin terminar del compañero. Diseno: `--export` escribe siempre el archivo; el push ocurre
**solo con `--push`**, sobre una rama propia, **y aborta si el working tree tiene cambios sin
commitear ajenos al export**. Nunca a `main`, nunca con `--force`.
