# DESIGN: Conocimiento consultable. Lo que le falta a NEXUS para que una sesión arranque sabiendo

status: approved_for_execution (aprobado por el architect el 2026-09-04: "diseno aprobado")
fecha: 2026-09-04
architect: Omar Fonseca
ejecuta: otro modelo, en sesiones separadas, una fase por vez
predecesores: `nexus/DESIGN_conocimiento-vivo.md` (el índice y la app existen; este plan los completa)
             y `nexus/EVAL_promesa-de-nexus.md` (la medición que causó este plan)
registro: `.nexus/_plan-cobertura-y-pausas.md` (plan vivo del 2026-09-04) · T-27 y T-28 en `MEJORAS.md`

---

## 0. Cómo usar este documento (léelo completo antes de la primera acción)

1. Este plan se ejecuta **fase por fase**, en el orden escrito. Cada fase termina con sus criterios
   cumplidos y medidos, o con una nota honesta de qué quedó fuera y por qué.
2. Hay **dos repositorios**: el framework en `~/.claude` (Python de librería estándar, skills en
   prosa, gates de pre-commit) y la app en `C:/Proyectos_MOFV/nexus-desktop` (Tauri 2, Rust, React).
   Cada tarea dice en cuál va. Nunca se commitea en los dos con un mismo mensaje.
3. Antes de tocar el framework, leer `nexus/framework_coupling.md`. Al cerrar una fase, agregar la
   fila que este plan obliga (§8).
4. Reglas del `CLAUDE.md` del architect que no se negocian: español neutro sin voseo; sin guiones
   largos; commits de una línea de hasta 72 caracteres sin firma de IA; listar los archivos que se
   van a tocar y esperar confirmación; archivos de trabajo a `solo_temporal/`.
5. **Lo que se afirma se mide.** Cada criterio tiene un comando o un número. Cada verificador nuevo
   se falsa una vez a propósito antes de confiar en él.
6. **El costo importa.** El architect lo dijo: "estas pruebas nos están saliendo muy caras pero
   valen la pena". Por eso este plan separa lo determinista (Rust, Python, fixtures: cero tokens,
   se verifica en cada fase) de lo que exige al modelo (una corrida del pipeline y un banco). Lo
   caro se corre **una sola vez, al final, ya corregido** (fase H). Ninguna fase intermedia
   gasta un banco para "ver cómo va".
7. Repos ajenos (`Nexus_DWH`, `Nexus_bancos/*`): prohibido `push`, sin commits. Sirven como
   banco de medición y nada más.
8. La regla del error repetido (EVAL §1) gobierna todo el plan: **nada se construye sin nombrar
   antes quién lo consume y cómo se va a medir que lo consumió.**

---

## 1. Diagnóstico: lo que le falta a NEXUS, medido

El architect lo resumió en cuatro verbos: mapear, conectar, leer, escribir. Se agrega el quinto
que su objetivo 3 nombra: acumular. Cada hueco lleva su número, su evidencia y su fuente. Ninguno
es una opinión.

### 1.1 El objetivo contra el que se diagnostica (palabras del architect, 2026-09-04)

> Una sesión nueva sobre un proyecto conocido debe arrancar sabiendo, no explorando, y esa
> diferencia debe medirse en tokens ahorrados y en tiempo hasta la primera acción útil.
> 1. Taxonomía completa y viva: qué archivos, qué hace cada uno, qué funciones y clases, quién
>    llama a quién. El esqueleto entero, **consultable, no re-descubierto**.
> 2. La pregunta de la rodilla y la cadera: tocar aquí, ¿qué se rompe allá? Qué comparte este
>    patrón. Qué tests cubren esto.
> 3. Que el trabajo se acumule: bugs con causa y familia, decisiones con su porqué, reglas y qué
>    las contradice.
> Más el concentrado de conocimiento de todos los proyectos, para reusar entre ellos.

### 1.2 Lo que está bien y se conserva

| Pieza | Evidencia de que sirve |
|---|---|
| El pipeline produce el esqueleto (inventory, discover, map) y lo versiona con el repo | nexus_dwh: 1.320 unidades, 18 comandos, 57 caminos, 2.068 tablas, 8.827 aristas de datos en el índice |
| El índice SQLite de máquina y `indice_consulta.py` | `--impacto` sobre `hec_emergencia_etapa_mision`: 89 relaciones en 5.354 tokens, **más completo** que Claude con grep (223.602 tokens) y ~170x más barato que leer el mapa (EVAL §8.7) |
| El índice declara sus huecos en vez de mentir | `--huecos nexus_dwh`: 168 unidades sin linaje, nombradas |
| Acumulación: `nexus-bugs`, `familias.yaml`, tabla `bugs` (26 filas), decisiones en `_state.yaml` | existen y se versionan; lo que falta es consultarlos (D16, D17) |
| Concentrado entre proyectos: FTS, CORE §12.5, `nexus-design` P.3b | `--buscar "normaliza texto"` cruza proyectos (prueba T2) |
| La app como consumidor humano | Atlas con 9 páginas, catálogo de skills, grafo. Es lo que Berenice pidió ver |
| Los bancos y el juez ciego (`banco_promesa.py`, `banco_juez.py`) | instrumento reutilizable: regla antes de medir, veredicto por clase |

### 1.3 Los huecos, por verbo

**MAPEAR (objetivo 1: taxonomía completa)**

| # | Hueco | Medido | Causa verificada | Fuente |
|---|---|---|---|---|
| D1 | Lo que no tiene perfil desaparece | eshop 457/457 (100%), datahub 14.938/18.799 (79,5%) invisibles; 9.155 archivos de código | inventory 2.6 etiqueta `other`; discover, map y extract no mencionan `other`; la cognición sin perfil (contrato §6) se activa por PROYECTO, no por archivo | EVAL §2 P1, §7.6 |
| D2 | No existe el nivel de símbolo ni de llamada | ninguna tabla de funciones, clases, llamadas | nunca se construyó. Spike viable: 2.701 símbolos de eshop en 3,4 s; 303.100 de datahub en 154 s, cero tokens, 13 gramáticas verificadas en crates.io | EVAL §4 |
| D3 | Artefactos rotos que nadie reporta | 3 no parseables, 6 con codificación rota, 11 de 12 mapas sin `sequence[]`, `python-fastapi` aplicado a datahub por error | pilares que escriben YAML sin validar el parse; detección por manifest sin confirmación | MEJORAS T-28, plan §2 |
| D4 | Linaje incompleto en el almacén del equipo | 168 unidades sin linaje; `flujos` 0, `reglas` 0 | extract y registry nunca corrieron: el pipeline se detuvo en revisión (D13) | `--huecos nexus_dwh` |

**CONECTAR (objetivo 2: rodilla y cadera)**

| # | Hueco | Medido | Causa | Fuente |
|---|---|---|---|---|
| D5 | Puntas sin resolver en las aristas | en `--impacto` muchas relaciones terminan en `externo` | el mapa no resuelve la unidad de staging o externa; `carga` es una heurística por archivo compartido, etiquetada como tal | salida real de `--impacto`, 2026-09-04 |
| D6 | Sin grafo de llamadas, sin tests, sin "qué comparte este patrón" | `unidades.kind` no tiene `test`; no hay relación test↔unidad; no hay llamadas | depende de D2 (símbolos) | esquema v3 |
| D7 | Entre proyectos: solo búsqueda por texto | ninguna relación explícita "misma capacidad en dos proyectos"; ningún caso real de reuso probado de punta a punta | P.3b existe, no se ha ejercitado | contrato §6 |

**LEER (que la sesión consulte lo que existe)**

| # | Hueco | Medido | Causa | Fuente |
|---|---|---|---|---|
| D8 | Ninguna instrucción llega a una sesión real | 1 lectura de `.nexus/` en 12 corridas, 0 skills | el bloque de routing se escribe solo al READY y solo si `CLAUDE.md` existe (prepare 4.1 :35, :67, :407); el hook `knowledge_first` habla de editar; CORE no se carga | EVAL §7.6 |
| D9 | El índice no tiene consumidor para preguntas de proyecto | `indice_consulta.py` lo llaman solo `nexus-design` P.3b y `nexus-entrypoint` | nunca se cableó a preguntas de comprensión ni de impacto | contrato §6 |
| D10 | Leer los artefactos es imposible por tamaño | 1.174.000 tokens el DWH, 467.000 calitp; el banco entero costó 2,19M | forma de escritura pensada para leer, no para consultar | EVAL §8.1 |
| D11 | Costo fijo de toda sesión con NEXUS | 45.700 tokens de contexto contra 21.700 limpio; +40% tokens en el banco sin beneficio | reglas globales que se cargan y no se usan para consultar | EVAL §2 P2b, §7.3 |

**ESCRIBIR (que el pipeline produzca lo consultable)**

| # | Hueco | Medido | Causa | Fuente |
|---|---|---|---|---|
| D12 | La capa consultable la escribe SOLO la app | no hay indexador en `nexus/tools`; prepare 1.0d llama `app.exe --indexar` solo si la app está instalada, y si no, calla | decisión implícita del architect (la app es el motor). Falta hacerla explícita: sin app, no hay consulta | verificado 2026-09-04 |
| D13 | El pipeline se detiene a preguntar y no llega a READY | 2 pausas fijas + 2 por cada flujo; dwh en `review_pending`, calitp en `pending` | gates de prepare 1.5; cada pausa ya trae `recomendado` (CORE §22.5) pero espera igual | EVAL §2 P3, plan §3 |
| D14 | Costo y tiempo del pipeline | 94.500 tokens de instrucciones antes del primer archivo; tiempo real nunca medido | CORE 36,6k + 6 skills + 3 contratos | EVAL §2 P2, P5 |
| D15 | Proyectos ilegibles para el indexador | 3 de 12 (`agents_template`, `adv`, `cogniqa_clean`) | artefactos rotos (D3) | `--proyectos` |

**ACUMULAR (objetivo 3)**

| # | Hueco | Medido | Causa | Fuente |
|---|---|---|---|---|
| D16 | Los bugs están indexados y son invisibles | tabla `bugs` con 26 filas; `--buscar` tiene 0 referencias a ella | el FTS se pobló con unidades, flujos, reglas y datos; los bugs llegaron en v3 y no entraron | grep 2026-09-04 |
| D17 | Las decisiones no se indexan | calitp tiene 4 en `_state.yaml#decisions`; el índice no tiene tabla | nunca se diseñó | verificado |
| D18 | Las reglas solo existen si registry corrió | registry está dormido por defecto; dwh: 0 reglas | D13 | esquema v3 |

**MOSTRAR (la app, consumidor humano)**

| # | Hueco | Medido | Fuente |
|---|---|---|---|
| D19 | Sin refresco automático; reindexar solo en Proyectos | `Proyectos.tsx`, `Inicio.tsx` | EVAL §2 P6 |

### 1.4 La lectura del diagnóstico

Diecinueve huecos, pero **tres causas raíz** los explican casi todos:

1. **Se escribió para leer, no para consultar** (D8, D9, D10, D11, D16, D17). El conocimiento
   existe; la forma consultable existe a medias (el índice); nada la conecta con la sesión.
2. **El pipeline no llega al final** (D4, D13, D18, y por tanto D8: el routing se escribía al
   final). Las pausas no son una molestia de UX: son la razón de que el conocimiento quede
   incompleto y de que nadie lo lea.
3. **Lo que no tiene perfil no existe** (D1, D2, D5, D6). La cobertura se resuelve con símbolos
   deterministas, no con más perfiles ni con el modelo leyendo.

D3, D12, D14, D15 y D19 son deuda concreta, con dueño claro, que no depende de una causa raíz.

---

## 2. Decisiones

### 2.1 Tomadas por el architect el 2026-09-04 (no se reabren)

| # | Decisión | Consecuencia en este plan |
|---|---|---|
| A1 | Sin herramientas externas: la capacidad se trae a NEXUS | tree-sitter compilado en la app, no codegraph ni nada en PATH |
| A2 | Consultar, no leer: el objetivo 1 dice "consultable" | todo lo nuevo alimenta el índice SQLite; nada nuevo pretende que el modelo lea un YAML |
| A3 | Cuando una respuesta diferida invalida lo hecho, NEXUS avisa y espera | las pausas diferidas (fase C) nunca re-corren solas |
| A4 | Sonnet en los bancos, Fable en lo indeciso | fase H |
| A5 | Medir al final, ya corregido; las pruebas son caras y valen la pena | una sola corrida del pipeline y un banco, en la fase H; cero bancos intermedios |
| A6 | Nada de lo construido se tira | el índice, la app, los bancos y el pipeline se completan; no se reemplazan |

### 2.2 Propuestas de este plan (el architect aprueba o corrige antes de ejecutar)

| # | Propuesta | Por qué | Alternativa descartada |
|---|---|---|---|
| P1 | El índice SQLite es la capa de consulta de TODO el conocimiento: datos, símbolos, bugs, decisiones, reglas. El YAML sigue siendo la fuente de verdad versionada | es la única forma medida que cabe en una sesión (5.354 vs 912.000 tokens) | un YAML "resumen" legible: seguiría creciendo con el repo y volvería a no caber |
| P2 | La app es requisito de instalación y el único indexador; prepare **falla en voz alta** si no está | ya es así de hecho (D12); hoy calla y el compañero no sabe que no tiene consulta | un indexador paralelo en Python: dos verdades del mismo esquema, el modo de fallo que B54 previene |
| P3 | El routing llega a la sesión por dos vías: un hook `SessionStart` que inyecta una línea corta cuando el repo tiene `.nexus/` con índice, y el bloque NEXUS del `CLAUDE.md` del proyecto escrito desde el **primer artefacto** (post-inventory), creando el archivo si no existe | D8: hoy no llega por ninguna. El hook cubre el arranque sin depender de archivos; el bloque persiste y viaja con el repo | solo el bloque: no cubre repos sin CLAUDE.md ni sesiones `-p`. Solo el hook: no viaja con el repo |
| P4 | Las pausas se difieren al final (diseño del plan vivo §3): preguntas con el `recomendado`, detenciones avisan por la app | D13 bloquea D4, D8 y D18. Sin llegar a READY no hay flujos, ni reglas, ni routing | dejar las pausas: el conocimiento sigue incompleto en todo proyecto real |
| P5 | Símbolos y llamadas con tree-sitter en Rust dentro de la app, esquema v4 con tablas `simbolos` y `llamadas`, integrado en `--indexar` | D2, D6; medido viable (§4 del EVAL) | perfiles a mano por lenguaje: no escala (D1) |
| P6 | Todo archivo del inventario lleva `visto_por: perfil:<id> \| simbolos \| residuo:<motivo>` | D1: se acabó el `other` silencioso | seguir reportando familias sin perfil: declara, no cubre |
| P7 | Bugs y decisiones entran al FTS y ganan comando propio | D16, D17 | nada |

### 2.3 Pendientes del architect (se preguntan cuando la fase las necesita)

- **DP1** Qué repo nuevo para la prueba final. Recomendación: **eshop** (nunca corrido por NEXUS,
  100% invisible hoy, chico: itera en minutos) más la **re-corrida del DWH del equipo** (el caso
  real). datahub solo si sobra presupuesto (estrés: 19.238 archivos).
- **DP2** Si la app se instala en la máquina de Berenice antes de la prueba (P2 la vuelve requisito).
- **DP3** Presupuesto del banco final (fase H): estimado 10 a 25 USD con Sonnet, más 5 a 15 con
  Fable en las clases indecisas.

---

## 3. Arquitectura (después de este plan)

```
  repo del proyecto                      máquina                          sesión
  ─────────────────                      ───────                          ──────
  código ──► pipeline (skills) ──► .nexus/*.yaml ──► app --indexar ──► indice.sqlite
                 │                  (versionado,       (Rust: YAML +        │
                 │                   fuente de verdad)  tree-sitter)        │
                 │                                                          ▼
                 └── prepare escribe el bloque NEXUS                indice_consulta.py
                     en CLAUDE.md desde el 1er artefacto    ◄────── (única vía de lectura)
                                                                     ▲            ▲
                                                        hook SessionStart      la app (atlas)
                                                        "para preguntas, consulta"   para personas
```

**Frontera de escritura (no cambia, se hace explícita):** solo el pipeline escribe `.nexus/`;
solo la app escribe `indice.sqlite`; solo `indice_consulta.py` lee el índice desde una skill o una
sesión. La app lee `.nexus/` y el índice; nunca escribe `.nexus/`.

---

## 4. Contratos que cambian

### 4.1 Esquema del índice: v3 → v4 (`nexus/indice.contract.md` §2, fila B54)

Tablas nuevas:

```sql
CREATE TABLE simbolos (
  project_id TEXT, simbolo_id TEXT, kind TEXT,          -- funcion | metodo | clase | ruta | componente | interfaz
  nombre TEXT, nombre_calificado TEXT, file TEXT, line_start INTEGER, line_end INTEGER,
  lenguaje TEXT, visibilidad TEXT, PRIMARY KEY (project_id, simbolo_id));
CREATE TABLE llamadas (
  project_id TEXT, origen TEXT, destino TEXT, tipo TEXT,  -- llama | importa | hereda | implementa | prueba
  file TEXT, line INTEGER, confianza TEXT);              -- EXPLICITA | INFERIDA
CREATE TABLE decisiones (
  project_id TEXT, decision_id TEXT, fecha TEXT, skill TEXT, gate TEXT, opcion TEXT,
  motivo TEXT, reversible INTEGER, PRIMARY KEY (project_id, decision_id));
```

`busqueda` (FTS) cubre además `bug` y `decision` como clases. `unidades.kind` admite `test`.
`inventory.yaml#files[].visto_por` es obligatorio (contrato de inventory).

### 4.2 Comandos nuevos de `indice_consulta.py`

| Comando | Responde | Fase |
|---|---|---|
| `--impacto <p> <unit_id>` | construido: aguas arriba y abajo en `aristas_datos` | hecha |
| `--buscar --clase bug\|decision` | acumulado por texto | B |
| `--decisiones <p>` | qué se decidió, cuándo, por qué, si es reversible | B |
| `--simbolo <p> <nombre>` | dónde está definido, con archivo:línea | D |
| `--llamadores <p> <simbolo>` / `--llamados` | quién lo usa / a quién usa | E |
| `--impacto` extendido | símbolos + datos en una sola respuesta; tests que cubren | E |

### 4.3 El routing (P3)

Línea que inyecta el hook y que prepare escribe en el bloque NEXUS del `CLAUDE.md` del proyecto:

```
Este repo tiene conocimiento NEXUS indexado. Para preguntas sobre el código o los datos, antes
de buscar con grep: `python ~/.claude/nexus/tools/indice_consulta.py --buscar "<términos>"`,
`--impacto <proyecto> <unidad>`, `--simbolo <proyecto> <nombre>`, `--decisiones <proyecto>`.
Lo que devuelve son pistas con ancla (archivo:línea): verifícalas en el código antes de afirmar.
```

CORE §24.1 gana una fila: intención "entender qué se rompe / dónde está / qué decidimos" → el
índice, antes que cualquier skill de análisis. Se mide en la fase A que la línea no repita D11:
cuesta menos de 300 tokens y se inyecta solo cuando el índice del proyecto existe.

### 4.4 Las pausas (P4, diseño del plan vivo §3)

| Gate | Clase | Comportamiento nuevo |
|---|---|---|
| Profile Review, Map Review, `flow_kind` por flujo, revisión por flujo, Registry Promotion | pregunta | se toma el `recomendado`, se registra `decidiste: (diferido) <opción>` y se encola en `review_queue[]`; el pipeline sigue |
| esqueleto < 0,85 con `pending_completion` resoluble, `halt`/`done_corrupted` de skill hija | detención | se detiene y **avisa por la app** (notificación); no espera en silencio |
| Al cerrar | | prepare rinde el cuestionario: cada pregunta diferida con su recomendado, qué cambiaría otra respuesta, y qué etapas habría que rehacer (A3: avisa y espera) |

---

## 5. Fases

Cada fase: repo, tareas, criterio medible, costo en modelo. El orden sigue las causas raíz de §1.4:
primero leer (A), luego acumular (B) y no detenerse (C), después cubrir (D, E), mostrar (F),
sanear (G), y al final probar y medir (H).

### Fase A · Leer: que la consulta llegue a la sesión (repo: framework) · costo en modelo: 1 corrida

1. Hook `SessionStart` (`hooks/`; hoy fuera del alcance del contrato de tarea: pedir la
   ampliación) que inyecta la línea de §4.3 solo si `<repo>/.nexus/` existe y el proyecto está en
   el índice (`indice_consulta.py --vigencia <p>` responde `ok`).
2. `nexus-prepare` 4.1: el bloque NEXUS se escribe **después de inventory** (no al READY) y crea
   `CLAUDE.md` si no existe (hoy :407 lo declara fuera de alcance; deja de estarlo).
3. CORE §24.1: la fila nueva. `framework_coupling.md`: fila que ata hook + bloque + CORE + contrato §6.
4. `indice.contract.md` §6: consumidores nuevos (hook, bloque, sesión).

**Criterio:** en calitp (tiene `.nexus/` e índice, no tiene `CLAUDE.md`), una sesión `claude -p`
con la pregunta Q12 del banco invoca `indice_consulta.py` al menos una vez (medido con
`stream-json`, `banco_promesa.py --solo Q12 --brazos B`), acierta, y el contexto inicial crece
menos de 300 tokens respecto al de hoy. Una corrida con Sonnet.

### Fase B · Acumular: bugs y decisiones consultables (repos: app y framework) · costo: 0

1. App: esquema v4 parcial: tabla `decisiones` (de `_state.yaml#decisions`), y `busqueda` con
   clases `bug` y `decision`. `flexible.rs` tolera los tipos de `decisions` como ya hace con el resto.
2. Framework: `indice_consulta.py --buscar --clase bug|decision`, `--decisiones <p>`;
   `fixture_indice.py` con un bug y dos decisiones; `check_indice.py` sube a v4; pruebas T12, T13.
3. `bench_indice.py` de la app: un caso que falsa (una decisión con fecha como `date` de YAML).

**Criterio:** `--buscar "carga duplica"` encuentra el bug del fixture; `--decisiones calitp`
devuelve 4; `check_indice.py` verde en v4 tras haber estado rojo con el fixture en v3 (falsación).

### Fase C · Escribir sin detenerse (repo: framework) · costo en modelo: 1 corrida del pipeline

1. `nexus-prepare` 1.5 y Fase 1: la tabla de §4.4. Las cinco skills declaran en su `nexus_contract`
   si cada gate es `pregunta` o `detencion`.
2. El cuestionario final (1.0c) y el aviso a la app para detenciones (`app.exe --avisar` o el
   canal que la app ya tenga; si no tiene, se agrega en F).
3. prepare falla en voz alta si la app no está instalada (P2) en vez de callar (1.0d).
4. CORE §22.5 gana el párrafo de diferimiento; `framework_coupling.md`, fila.

**Criterio:** el pipeline completo sobre **eshop** (repo nuevo, sin `.nexus/`) llega a READY sin
una sola pausa evitable, con el cuestionario al final, y con reloj por etapa (P5 queda medido por
primera vez). Sonnet. Es la única corrida cara antes de la fase H, y es necesaria: sin ella la
fase D no tiene un `.nexus/` fresco sobre el cual medir la cobertura.

### Fase D · Mapear: símbolos y cobertura total (repo: app, luego framework) · costo: 0

1. App: módulo `src-tauri/src/simbolos/` con `tree-sitter` 0.27 y las gramáticas
   (c-sharp, java, typescript, javascript, python, go, rust, ruby, php, kotlin-ng, scala, bash;
   `sequel` se prueba y se descarta si no da tablas en wwi). Consultas `.scm` por lenguaje para:
   definiciones (función, método, clase, interfaz, componente), rutas HTTP (atributos y
   decoradores), imports, llamadas. Tablas `simbolos` y `llamadas` (v4 completo). `--indexar` lo
   corre; `--simbolos <repo>` lo corre solo.
2. Framework: `indice_consulta.py --simbolo`; `inventory.yaml#visto_por` (P6): inventory consulta
   el índice de símbolos si existe para asignar `kind` (ruta → `endpoint`, método en carpeta de
   handlers → `handler`) y marca el residuo con motivo.

**Criterio:** sobre eshop, `simbolos` alcanza al menos lo que codegraph midió (33 rutas, 239
clases, 467 métodos) con archivo:línea; **0 archivos de código con `visto_por: residuo`** en
eshop; datahub indexa en menos de 5 minutos. `bench_indice.py` falsa un caso (una gramática
apagada debe bajar el conteo).

### Fase E · Conectar: la rodilla y la cadera completa (repos: app y framework) · costo: 0

1. `llamadas` con `tipo: prueba` (archivo de test → símbolo que ejercita, por convención de
   nombre e import) y `unidades.kind = test`.
2. `--llamadores`, `--llamados`, y `--impacto` que une datos y código: "si cambio X" devuelve
   tablas afectadas, funciones que la usan, y tests que la cubren.
3. `externo` (D5): donde el archivo de origen esté en el repo, resolver la unidad; donde no,
   dejar `externo` con el archivo que lo declara.

**Criterio:** en eshop, `--impacto eshop <un endpoint>` devuelve el handler, sus llamados y el
test que lo cubre, con líneas; en el DWH, `--impacto` sobre `hec_emergencia_etapa_mision` reduce
las puntas `externo` respecto a la salida del 2026-09-04 (13 arriba, 88 abajo; contar cuántas
quedan sin resolver).

### Fase F · Mostrar: la app al día (repo: app) · costo: 0

1. Refresco del índice cada 5 minutos con la ventana abierta; botón Reindexar en toda pantalla
   de proyecto (D19).
2. El atlas consulta el índice (símbolos, impacto, decisiones) en vez de derivar del YAML.
3. Notificación del sistema para las detenciones de la fase C.

**Criterio:** medido en la app real con Selenium (como las veces anteriores): tras correr el
pipeline en otra ventana, la app refleja el cambio en menos de 5 minutos sin tocar nada; el botón
está en las 9 páginas del atlas.

### Fase G · Sanear (repo: framework) · costo: 0

T-28 (3 artefactos no parseables, 6 con codificación rota) con un barrido que los encuentre;
`sequence[]` en los mapas viejos al re-correr `/nexus-map`; la detección de `python-fastapi`
exige el import además del manifest. **Criterio:** `--proyectos` con 0 ilegibles.

### Fase H · Probar en repo nuevo y medir, ya corregido · costo en modelo: el banco completo

1. Pipeline completo sobre **eshop** (fase C ya lo corrió: se usa ese `.nexus/`) y sobre el
   **DWH del equipo** (re-corrida, local, sin commits), ambos con reloj por etapa y tokens por
   etapa: **el costo de construir el conocimiento queda medido por primera vez** (D14).
2. El banco extendido: las 12 preguntas de EVAL §6.4 más tres clases nuevas, con verdad de
   terreno sacada del código antes de correr:
   - C7 acumulación: "¿ya resolvimos algo parecido?" (sobre un proyecto con bugs: asistente-voz)
   - C8 reuso: "¿otro proyecto tiene una función que normaliza texto?" (asistente-voz vs DWH)
   - C9 edición multi-archivo: tres tareas de cambio real en eshop, medidas por "primera acción
     útil" (el primer diff correcto) en tiempo y tokens; es donde los tres trabajos citados en
     EVAL §3 ven la ganancia grande
3. Brazos: A = Claude limpio; B = NEXUS corregido (routing de la fase A, índice completo).
   **Los dos brazos se corren con la configuración nueva del instrumento** (Bash permitido, sin
   escrituras): las corridas del 2026-09-04 por la mañana prohibían Bash y no son comparables una
   a una. Regla de decisión: EVAL §6.5 sin cambios. Juez ciego.
4. **Tres modelos, no uno** (architect, 2026-09-04): el banco corre con **Sonnet, Opus y Haiku**.
   Consumen y razonan distinto, y el punto donde "consultar y además verificar" (decisión de
   EVAL §9.4) deja de compensar puede caer distinto en cada uno. La pregunta que esto responde y
   que ninguna otra medición responde: **¿un modelo barato con el índice rinde más por dólar que
   uno caro barriendo el repo?** No cuesta construir nada (`banco_promesa.py --modelo` ya existe);
   cuesta corridas, y por eso el presupuesto de DP3 se multiplica por tres.
5. Se compara además **la primera corrida contra su validación** dentro de cada respuesta: si lo
   que la verificación con grep agrega no cambia la respuesta que dio el índice, el segundo paso
   sobra y la opción 2 o 3 de EVAL §9.4 pasa a estar respaldada por evidencia.
6. Resultado: EVAL §10 con la tabla por clase, por modelo, y el veredicto. Si una clase sigue en "no se
   consume", se nombra la causa y este plan gana una fase, no una excusa.

**Criterio de éxito del plan entero (el del architect):** en B, tokens y tiempo hasta la
primera acción útil menores que en A en al menos las clases C1, C2, C6, C7 y C9, con acierto
igual o mayor, y `.nexus/` (vía el índice) consultado en al menos 75% de las corridas.

---

## 6. Costo del plan en corridas del modelo

| Fase | Corridas | Estimado (Sonnet) |
|---|---|---|
| A | 1 pregunta, 1 brazo | < 1 USD |
| C | 1 pipeline sobre eshop | 3 a 10 USD (primera medición real de D14) |
| H | 2 pipelines (eshop reusa el de C; DWH nuevo) + banco de ~15 preguntas × 2 brazos + 3 tareas × 2 | 15 a 40 USD, más Fable en indecisas |
| B, D, E, F, G | 0 | 0 |

Todo lo demás se verifica con fixtures, pruebas unitarias y bancos deterministas (`bench_indice.py`,
`test_indice_consulta.py`, Selenium), sin gastar tokens.

---

## 7. Riesgos declarados

| Riesgo | Mitigación |
|---|---|
| Las gramáticas tree-sitter compiladas suben el tamaño del binario y el tiempo de build | medir en D; aceptable hasta +30 MB (contra 252 MB de codegraph) |
| La app como requisito deja fuera a quien no la instale | P2 lo hace explícito y prepare lo dice; DP2 lo resuelve para Berenice |
| Diferir pausas cambia la semántica de gates que otras skills leen | cada skill declara su clase en el contrato; `check-consistency.py` valida que ningún gate quede sin clase |
| El routing suma tokens a toda sesión (repite D11) | se mide en A: menos de 300 tokens y solo cuando hay índice |
| `sequel` (SQL con tree-sitter) puede no servir | se prueba en wwi y se descarta sin costo; SQL sigue en perfiles |
| El DWH es un repo ajeno | re-corrida local, sin commits ni push; `.nexus/` previo se respalda antes |
| Verdad de terreno con artefactos propios (pasó en Q5) | cada verdad se verifica con dos métodos antes de sellar el banco |

---

## 8. Obligaciones de sincronización (`framework_coupling.md`)

| Fase | Fila nueva |
|---|---|
| A | routing: hook `SessionStart` + bloque NEXUS de prepare 4.1 + CORE §24.1 + `indice.contract.md` §6 cambian juntos |
| B, D | B54 se extiende: esquema v4 en contrato, `indice_consulta.py`, `esquema.rs`, `fixture_indice.py`, `check_indice.py` |
| C | clase de cada gate (`pregunta`/`detencion`) en los 6 `nexus_contract` + prepare 1.5 + CORE §22.5 |
| D | `inventory.yaml#visto_por` en el contrato de inventory y en la skill |

---

## 9. Relación con lo anterior

- `DESIGN_conocimiento-vivo.md`: sus fases 4 (vigencia en vivo), 5 (reuso) y 6 (exportación) se
  absorben en F, E/H y quedan pendientes respectivamente. No se reabren ahí.
- `EVAL_promesa-de-nexus.md`: es la medición que causó este plan; la fase H escribe su §9.
- `.nexus/_plan-cobertura-y-pausas.md`: plan vivo de sesión; sus pasos 9 a 14 son las fases de
  este documento. Al aprobarse este DESIGN, el plan vivo apunta aquí.
