# DESIGN — Conocimiento vivo: índice, atlas y reuso entre proyectos en NEXUS Desktop

status: approved_for_execution
fecha: 2026-09-02
architect: Omar Fonseca
ejecuta: otro modelo, en sesiones separadas, una fase por vez
predecesor: `nexus/DESIGN_app-escritorio.md` (la app existe; este plan la extiende)
registro: T-27 en `nexus/MEJORAS.md` · propuestas en `.nexus/_plan-conocimiento-legible.md`
maquetas: Figma «NEXUS Desktop», página «04 Conocimiento legible» (marcos 21:3, 22:2, 23:2, 25:2)

---

## 0. Cómo usar este documento (léelo completo antes de la primera acción)

1. Este plan se ejecuta **fase por fase**, en el orden escrito. Cada fase termina con sus criterios de
   aceptación cumplidos y medidos, o con una nota honesta de qué quedó fuera y por qué. No se abre la
   fase siguiente con la anterior a medias.
2. Hay **dos repositorios**: el framework en `~/.claude` (Python de librería estándar, skills en prosa,
   gates de pre-commit) y la app en `C:/Proyectos_MOFV/nexus-desktop` (Tauri 2, Rust, React, TypeScript).
   Cada tarea dice en cuál va. Nunca se commitea en los dos con un mismo mensaje.
3. Antes de tocar el framework, leer `nexus/framework_coupling.md`: dice qué más hay que sincronizar.
   Al cerrar una fase, agregar ahí la fila nueva que este plan obliga (§10).
4. Reglas que no se negocian y que el `CLAUDE.md` del architect ya impone: español neutro sin voseo;
   sin guiones largos; commits de una línea de hasta 72 caracteres, sin firma de IA; listar los archivos
   que se van a tocar y esperar confirmación; los archivos de trabajo van a `solo_temporal/`, nunca a la raíz.
5. **Lo que se afirma se mide.** Cada criterio de aceptación tiene un comando o un número. Si no se corrió,
   se dice "construido, no verificado". Un verde sin fallo previo registrado no prueba nada: cada
   verificador nuevo se falsa una vez a propósito antes de confiar en él.
6. El repositorio `C:/Proyectos_MOFV/Nexus_DWH` es un clon ajeno: prohibido `push`, sin commits. Sirve
   como banco de medición y nada más.
7. Las **cuatro decisiones pendientes** de §2.3 se preguntan al architect cuando la fase las necesita,
   no antes ni todas juntas.

---

## 1. Contexto y decisión

### 1.1 Lo que pasó y lo que se midió

El 1 de septiembre de 2026 una compañera del equipo de datos (Berenice) corrió `nexus-prepare` sobre el
almacén de datos del equipo. Dijo dos cosas: que no veía qué hacía cada skill, y que no veía que NEXUS
identificara nada de SQL. Se midió el 2 de septiembre:

| Hecho | Medida |
|---|---|
| El perfil de SQL estaba en su instalación | `nexus/stack_profiles/sql.yaml` entró el 29 de agosto (commit `1d5833f`) y es ancestro del primer push al equipo del 31 (`e39d94a`) |
| El perfil se aplicó solo | Es `composition: base`, se confirma por presencia de archivos `.sql` y convive con el primario `python-fastapi` |
| Lo que NEXUS modeló del almacén | 2068 unidades de datos, 178 tablas, 81 con historia versionada (SCD2), 1141 escrituras y 6417 lecturas, en `operational_map_summary.md` |
| Dónde se lo decía a la persona | Solo en ese resumen y en la pausa de revisión del mapa. El tablero de `/nexus`: 0 menciones. El arranque de sesión: 0. Las Tarjetas de prepare e inventory: 0 |
| Tamaño de los artefactos | `.nexus/` del almacén: 4.6 MB; `operational_map.yaml`: 3.5 MB; `inventory.yaml`: 0.9 MB |
| Proyectos con NEXUS en la máquina del architect | 15 registrados en `~/.claude/nexus/registry_of_projects.yaml`; 12 con `.nexus/` legible |
| Lo que la app tiene hoy | Tauri 2.11 con `serde`, `serde_json`, `tauri-plugin-log`; React 19 con `lucide-react`. Sin base de datos, sin librería de diagramas, sin observador de archivos |

La conclusión: NEXUS trabaja y no se ve. Los artefactos son para herramientas y modelos; no hay una
lectura para personas, y no hay ningún lugar donde el conocimiento de varios proyectos se junte.

### 1.2 Lo que este plan construye

Tres cosas, en este orden, cada una usando lo que deja la anterior:

1. **Un índice de máquina.** Una base SQLite derivada de los `.nexus/` de todos los proyectos registrados,
   escrita solo por la app, de solo lectura para personas y skills, con el commit verificado en cada fila.
2. **Un atlas en la app.** Vistas que leen el índice: Proyectos, parte de cada corrida, «empieza aquí»,
   mapa, datos, flujos, reglas y «lo que falta». Con diagramas derivados, nunca dibujados a mano, y con
   vigencia: la app dice contra qué commit se verificó cada cosa y qué quedó en duda.
3. **Reuso entre proyectos.** Una búsqueda sobre el índice que responde "¿algún proyecto ya tiene esto?",
   disponible en la app y para `nexus-design`, con la enmienda a CORE que la habilita sin romper el
   aislamiento de escritura.

### 1.3 Lo que este plan NO construye

- No reemplaza `.nexus/` como fuente de verdad. La base es un índice. Si se borra, se regenera.
- No corre skills desde la app. La app refleja lo que hay en `.nexus/`; lo que necesita cognición espera
  a una sesión de Claude Code.
- No hace linaje a nivel columna (F1-A), ni verdad fuera del repositorio (F1-B), ni cambia el ledger para
  contar unidades de datos (F1-H). Se declaran, no se resuelven.
- No monta un servidor. El paso a equipo usa la carpeta compartida que el motor ya usa para reportes.

---

## 2. Decisiones

### 2.1 Decisiones tomadas (no se reabren durante la ejecución)

| # | Decisión | Por qué |
|---|---|---|
| D1 | **La verdad vive en `.nexus/` de cada repositorio, versionada en git.** El índice es derivado, se regenera desde cero en cualquier momento y nadie lo edita a mano | Sin esto se pierde historia, diff y revisión por PR, y alguien "arregla" el conocimiento en la base sin tocar el repo. Regla ya vigente: el conocimiento se versiona |
| D2 | **El índice vive en `~/.claude/nexus/.indice/indice.sqlite`**, ignorado por git como `nexus/.installed/` | Un solo archivo que la app escribe y que una skill puede leer con `sqlite3` de la librería estándar de Python, sin PyYAML ni dependencia nueva. Fuera del clon del framework y fuera de `%APPDATA%`, para que un script lo encuentre siempre en el mismo lugar |
| D3 | **El indexador es Rust dentro de la app** (`serde_yaml` para leer, `rusqlite` con `bundled` para escribir) y se expone también como línea de comandos del mismo ejecutable: `app.exe --indexar [ruta_proyecto]` | Ver no debe depender de Python (P-14 sigue abierto). Leer 3.5 MB de YAML en Rust toma décimas de segundo. El modo de línea de comandos permite que `nexus-prepare` y el banco lo invoquen sin abrir la ventana |
| D4 | **Cada fila del índice lleva `repo_hash_indexado`** y cada proyecto lleva `head_actual` y `commits_adelante` | La prueba A del piloto midió 41 % de citas rotas por desfase. Un índice sin ancla repite eso a escala de equipo (F2-02) |
| D5 | **Vigencia en dos granos:** proyecto (commit indexado frente a HEAD) y nodo (`understanding` y `stale` del ledger, más los eventos de `drift.yaml`) | El centinela ya calcula qué unidades quedaron inválidas; la app lo muestra como "en duda" en vez de dar por viejo todo el atlas |
| D6 | **Diagramas: React Flow (`@xyflow/react` 12) con layout ELK (`elkjs`) para linaje y mapas interactivos; Mermaid (`mermaid` npm) para diagramas chicos exportables como texto.** Todo empaquetado con la app, sin CDN | La app corre sin internet. React Flow con ELK es lo que usan dbt Explorer y OpenMetadata. Mermaid ya lo usa el tablero de `/nexus` |
| D7 | **Regla de alcance del contrato del grafo (`project_graph.contract.md` §5) aplica a toda vista:** máximo 50 nodos, un nivel por lado, la vista de sistema colapsada a módulos. Truncar sin decirlo está prohibido | Un grafo de 2068 nodos no informa. La regla ya existe; la app la hereda |
| D8 | **Enmienda a CORE §12 sin cambiar la prohibición:** una skill sigue sin leer `.nexus/` de otro repositorio. Se agrega la vía sancionada: el índice de máquina, de solo lectura, con ancla, consultable para reuso y nunca para heredar reglas sin verificar | Es lo que el architect pidió: saber si otro proyecto ya tiene una función reciclable. La vía pasa por un derivado con ancla, no por leer el repo ajeno |
| D9 | **El parte de la corrida se deriva de la bitácora y de `_state.yaml`;** no se inventa una fuente nueva | `nexus/tools/bitacora.py` ya anexa cada Tarjeta con su línea de avance. El informe es una lectura de eso |
| D10 | **Los seis pasos ganan nombre en español para personas:** Inventario, Identidad, Mapa, Flujos, Auditoría, Registro. Los nombres de skill no cambian | Aparecen en el parte, en el atlas y en la app. Se fijan una vez en `nexus/tools/bitacora.py#ETAPAS` (D-P2 los confirma) |
| D11 | **La app es de solo lectura sobre el conocimiento.** Toda carencia va a Solicitudes, como ya es regla de la app | Regla de producto del plan anterior: ninguna vista invita a modificar NEXUS |
| D12 | **Observar archivos solo en rutas locales;** las carpetas de red se sondean cada 10 minutos | La observación de carpetas de red en Windows no es confiable |

### 2.2 Alternativas descartadas

| Alternativa | Por qué no |
|---|---|
| Sitio estático generado por Python (la propuesta 2 original) como producto principal | Duplica la derivación: una en Python para el sitio y otra en la app para la vista. Queda como exportación opcional (fase 6, decisión D-P4) |
| Base de datos como fuente de verdad, editable desde la app | Rompe D1 y la regla del framework de que el conocimiento se versiona. Sin historia ni PR |
| Postgres o cualquier servidor desde el inicio | Con 15 proyectos por máquina y menos de 20 personas es infraestructura sin demanda. La carpeta compartida y DuckDB leyendo JSON cubren el paso a equipo |
| Structurizr Lite, Kroki, Graphviz en servidor | Exigen Java, Docker o un servidor. La app debe funcionar sola |
| Cytoscape.js o Sigma.js para dibujar todo el grafo | Prohibido por D7. Se evalúa solo para la vista de sistema colapsada a módulos, si hace falta (D-P3) |
| Un indexador en Python dentro de `engine.py` | Obliga a PyYAML en cada máquina y mantiene la dependencia de Python para ver. `engine.py` es librería estándar a propósito |
| Embeddings o búsqueda semántica para el reuso | Fuera de alcance. FTS5 de SQLite con normalización de nombres cubre el primer caso real; se mide antes de pedir más |

### 2.3 Decisiones pendientes del architect (se preguntan cuando la fase las necesita)

| # | Decisión | Se pregunta en | Recomendación |
|---|---|---|---|
| D-P1 | La enmienda a CORE §12: ¿con bump a 1.30.0 (cambia el texto de un invariante) o como cláusula aditiva sin bump? | Fase 0 | Sin bump. La prohibición no cambia; se nombra la vía. Un bump obliga a re-estampar 33 skills (costo medido en `.nexus/_costo-pieza-3.md`) |
| D-P2 | Los nombres en español de los seis pasos (D10) | Fase 0 | Inventario, Identidad, Mapa, Flujos, Auditoría, Registro |
| D-P3 | A dónde apunta una cita `archivo:línea` en la app: permalink al GitLab del commit verificado, el editor local (`vscode://file/...`), o los dos | Fase 3 | Los dos: el permalink cuando el proyecto tiene remoto y el editor cuando el archivo existe en la máquina |
| D-P4 | Si el índice se exporta a la carpeta compartida como copia del SQLite o como JSON por proyecto, y si alguien lo consulta con DuckDB | Fase 6 | JSON por proyecto (mismo patrón que el reporte); DuckDB solo si alguien lo pide |

---

## 3. Arquitectura

### 3.1 Componentes y responsabilidades

```
~/.claude/nexus/registry_of_projects.yaml   qué proyectos hay en esta máquina (ya existe; lo escribe INVENTORY)
<repo>/.nexus/*.yaml + bitacora.md          la verdad de cada proyecto (ya existe; lo escriben las skills)
        │
        │  lee (nunca escribe)
        ▼
nexus-desktop (Rust)  ── indexador ──►  ~/.claude/nexus/.indice/indice.sqlite   (solo la app escribe)
        │                                        │
        │  comandos IPC                          │  sqlite3 (stdlib)
        ▼                                        ▼
vistas React: Proyectos · Parte · Atlas · Reuso   nexus/tools/indice_consulta.py  ◄── nexus-design P.3b, ENTRYPOINT
        │
        │  exporta (fase 6)
        ▼
carpeta compartida del equipo: <equipo>.indice.json  (mismo receptor que el reporte del motor)
```

| Componente | Repo | Responsabilidad | Lo que NO hace |
|---|---|---|---|
| Indexador (`src-tauri/src/indice/`) | app | Leer registry y `.nexus/` de cada proyecto, derivar filas, escribir SQLite, calcular vigencia | No escribe en `.nexus/`, no corre git salvo `rev-parse` y `rev-list --count` |
| Observador (`src-tauri/src/vigilia.rs`) | app | Detectar cambios en `.nexus/` locales y reindexar ese proyecto | No observa el código del proyecto; no observa rutas de red |
| Vistas (`src/pantallas/Proyectos.tsx`, `Atlas/*.tsx`, `Reuso.tsx`) | app | Leer el índice por IPC y dibujar | No leen YAML; no escriben nada |
| `nexus/indice.contract.md` | framework | Esquema del índice, derivación, vigencia, lo que no es verdad | No define vistas |
| `nexus/tools/indice_consulta.py` | framework | Consultas de solo lectura para skills y personas (`--proyectos`, `--buscar`, `--tabla`, `--vigencia`) | No escribe; si el índice falta, lo dice y apunta a la app |
| `nexus-prepare` (prosa) | framework | Anunciar el plan, una línea por paso, y al cerrar invocar `--indexar` si la app está instalada | No depende de la app para funcionar |
| `nexus-design` P.3b (prosa) | framework | Consultar el índice para reuso entre proyectos antes de diseñar | No hereda reglas ajenas sin verificar en el código |

### 3.2 Frontera de escritura

| Quién | Escribe | Nunca escribe |
|---|---|---|
| Skills de NEXUS | `<repo>/.nexus/` y `.nexus_preview/`, `registry_of_projects.yaml` | El índice |
| App (indexador) | `~/.claude/nexus/.indice/`, su propio log | `.nexus/` de ningún proyecto, `~/.claude/nexus/` fuera de `.indice/` |
| Persona | Nada del índice. Solicitudes desde la app | |

### 3.3 Flujo de una actualización

1. Una skill promueve `.nexus_preview/operational_map.yaml` a `.nexus/`.
2. El observador ve el cambio, espera 2 s de silencio y reindexa ese proyecto.
3. El indexador lee `repo_hash_at_update` del artefacto, corre `git rev-parse HEAD` y
   `git rev-list --count <hash>..HEAD`, escribe las filas con ese ancla y borra las filas viejas del
   proyecto en una transacción.
4. Las vistas abiertas reciben el evento `indice:cambio` y se refrescan.
5. Si `commits_adelante > 0`, la vista muestra "verificado contra `<hash>`, el repositorio va N commits
   adelante" y ofrece el comando `/nexus-sentinel`.

---

## 4. Contratos

### 4.1 Esquema del índice (`nexus/indice.contract.md`, versión 1)

Todas las tablas llevan `project_id` salvo `meta`. Tipos SQLite. Los nombres son definitivos; cambiarlos
es cambiar el contrato (§10).

```sql
CREATE TABLE meta (clave TEXT PRIMARY KEY, valor TEXT);
-- schema_version=1 · indexado_en · app_version · nexus_core_version

CREATE TABLE proyectos (
  project_id TEXT PRIMARY KEY, nombre TEXT, repo_root TEXT, rama TEXT, modo TEXT,
  repo_hash_indexado TEXT, head_actual TEXT, commits_adelante INTEGER,
  indexado_en TEXT, etapa INTEGER, etapas_total INTEGER, porcentaje INTEGER,
  perfiles TEXT,            -- JSON: ["python-fastapi","python-airflow","sql"]
  identidad TEXT,           -- una frase de project_profile.yaml (o null)
  legible INTEGER           -- 0 si algún artefacto no parseó; el detalle va en hallazgos
);

CREATE TABLE corridas (
  id INTEGER PRIMARY KEY, project_id TEXT, skill TEXT, paso TEXT, outcome TEXT, run_id TEXT,
  inicio TEXT, fin TEXT, duracion_s INTEGER, hallado TEXT, hecho TEXT, decision TEXT, avance TEXT
);  -- de .nexus/bitacora.md e invocations.log; `paso` es el nombre en español (D10)

CREATE TABLE unidades (
  project_id TEXT, unit_id TEXT, kind TEXT, path TEXT, nombre TEXT, modulo TEXT,
  understanding TEXT, stale INTEGER, confidence TEXT, content_hash TEXT,
  PRIMARY KEY (project_id, unit_id)
);  -- de inventory.yaml#files y coverage_ledger.yaml

CREATE TABLE comandos (project_id TEXT, command_id TEXT, kind TEXT, entry_file TEXT, line INTEGER,
  criticidad TEXT, PRIMARY KEY (project_id, command_id));

CREATE TABLE caminos (project_id TEXT, path_id TEXT, command_id TEXT, confidence TEXT,
  pasos INTEGER, hipotesis INTEGER, PRIMARY KEY (project_id, path_id));

CREATE TABLE datos (
  project_id TEXT, data_unit_id TEXT, state_kind TEXT, esquema TEXT, nombre TEXT,
  scd2 INTEGER, confidence TEXT, dialectos TEXT,
  n_declaraciones INTEGER, n_escritores INTEGER, n_lectores INTEGER, n_fk INTEGER,
  modelada INTEGER,          -- 1 si algún flujo la cita en map_linkage.data_unit_ids
  PRIMARY KEY (project_id, data_unit_id)
);

CREATE TABLE aristas_datos (project_id TEXT, origen TEXT, destino TEXT, tipo TEXT,
  file TEXT, line INTEGER, rule_id TEXT);   -- tipo: writes | reads | fk | versioned_by

CREATE TABLE flujos (
  project_id TEXT, slug TEXT, target_kind TEXT, flow_kind TEXT, clasificacion TEXT,
  data_unit_ids TEXT, n_reglas INTEGER, scd TEXT, clave_natural TEXT, grano TEXT,
  PRIMARY KEY (project_id, slug)
);

CREATE TABLE reglas (
  project_id TEXT, regla_id TEXT, fuente TEXT,      -- fuente: flows | registry
  descripcion TEXT, confidence TEXT, verification_status TEXT, severity TEXT,
  flujo TEXT, file TEXT, line_start INTEGER, line_end INTEGER,
  PRIMARY KEY (project_id, regla_id, fuente)
);

CREATE TABLE hallazgos (project_id TEXT, fuente TEXT, hallazgo_id TEXT, severidad TEXT,
  texto TEXT, estado TEXT, file TEXT, line INTEGER);   -- fuente: audit | drift | indexador

CREATE TABLE huecos (project_id TEXT, tipo TEXT, n INTEGER, detalle TEXT);
-- tipo: unidades_sin_modelar | familia_sin_perfil | caminos_con_hipotesis | flujos_pendientes

CREATE VIRTUAL TABLE busqueda USING fts5(project_id UNINDEXED, clase, id, texto, path);
-- clase: unidad | flujo | regla | dato · una fila por cosa buscable; `texto` = nombre + descripción
```

Reglas del contrato:

- **Derivación total.** Reindexar un proyecto borra todas sus filas y las reescribe en una transacción.
  No hay actualización parcial de filas.
- **Ancla obligatoria.** `proyectos.repo_hash_indexado` sale de `repo_hash_at_update` del artefacto más
  reciente. Si dos artefactos del mismo proyecto traen hashes distintos, gana el de `_state.yaml` y se
  escribe un hallazgo `indexador/desfase_interno`.
- **Lo ilegible se cuenta, no se inventa.** Un YAML que no parsea deja `proyectos.legible = 0` y un
  hallazgo con el error. Las demás tablas de ese proyecto se llenan con lo que sí parseó.
- **Rutas nunca absolutas fuera de `proyectos.repo_root`.** Todo `path` y `file` es relativo al repo.
- **Nada de secretos.** El indexador no lee código fuente, solo `.nexus/`. Los `excerpt` de flows no se
  indexan (ya pasaron por scrubbing, pero no hacen falta para buscar).
- **Versión del esquema.** `meta.schema_version` sube cuando cambia una tabla o una columna. La app
  rehace el índice completo si la versión no coincide.

### 4.2 Consultas para skills (`nexus/tools/indice_consulta.py`)

Librería estándar (`sqlite3`, `argparse`, `json`). Salida JSON siempre. Si el índice no existe:
`{"ok": false, "error": "sin indice", "camino": "abrir NEXUS Desktop o correr app.exe --indexar"}`.

| Comando | Devuelve |
|---|---|
| `--proyectos` | lista de proyectos con etapa, porcentaje, `commits_adelante`, `legible` |
| `--buscar "<texto>" [--clase unidad\|flujo\|regla\|dato] [--excepto <project_id>]` | filas de `busqueda` ordenadas por rango FTS5, con proyecto, id, path, `repo_hash_indexado` y `commits_adelante` |
| `--tabla <project_id> <data_unit_id>` | la fila de `datos`, sus aristas un nivel por lado, sus reglas y sus flujos |
| `--vigencia <project_id>` | `repo_hash_indexado`, `head_actual`, `commits_adelante`, unidades `stale`, hallazgos de drift abiertos |
| `--huecos <project_id>` | filas de `huecos` |

### 4.3 Comandos IPC de la app (Rust → React)

| Comando | Entrada | Salida |
|---|---|---|
| `indice_estado` | ninguna | `{existe, schema_version, indexado_en, proyectos, ilegibles}` |
| `indice_reindexar` | `project_id \| null` | `{ok, proyectos_indexados, duracion_ms, hallazgos}` |
| `indice_consultar` | `{sql, params}` **solo SELECT**, validado en Rust (rechaza todo lo que no empiece con `SELECT` o contenga `;`) | filas como JSON |
| `indice_abrir_cita` | `{project_id, file, line}` | abre según D-P3; devuelve qué abrió |
| evento `indice:cambio` | | `{project_id}` cada vez que el observador reindexa |

Línea de comandos del mismo ejecutable: `app.exe --indexar` (todos), `app.exe --indexar <repo_root>`
(uno), `app.exe --indice-estado`. Salen por stdout en JSON con `sys.stdout` en UTF-8 (misma regla que
el motor) y terminan sin abrir ventana.

### 4.4 El parte de la corrida (contrato de datos)

Fuente: `<repo>/.nexus/bitacora.md` (una Tarjeta por corrida, con fecha, skill, outcome, `run_id` y la
línea de avance) e `invocations.log` (inicio y fin). El indexador deriva una fila de `corridas` por
Tarjeta. Los campos `hallado`, `hecho` y `decision` se toman de las líneas 1 a 3 de la Tarjeta
(«¿Qué hice?», «¿Cómo sé que está bien?», «¿Qué no sé?») y de la decisión registrada en
`_decision_log.yaml` con el mismo `run_id`, si existe. Si la Tarjeta no trae `run_id`, la fila lleva
`run_id = null` y no se cruza con decisiones.

### 4.5 Extensión del reporte del motor (fase 6)

`engine.py report` gana en `proyectos[]` dos campos: `repo_hash_indexado` y `commits_adelante`, leídos
del índice si existe (con `sqlite3` de la librería estándar). Si no existe, los campos van en `null`. El
receptor `file://` no cambia.

---

## 5. La enmienda a CORE (Project Isolation, NEXUS-INV-001)

### 5.1 Qué cambia y qué no

No cambia: una skill nunca lee `.nexus/` de otro repositorio, nunca escribe fuera del suyo, y nunca
ramifica por dominio. Cambia: se nombra la vía por la que el conocimiento de otros proyectos llega a una
skill, que hoy no existe y por eso `nexus-design` no puede saber que otro proyecto ya tiene la función.

### 5.2 Texto a agregar en CORE §12 (punto 5, después del 4)

```
5. **Reuso entre proyectos (vía sancionada).** El índice de máquina
   (`~/.claude/nexus/.indice/indice.sqlite`, `indice.contract.md`) es un DERIVADO de solo lectura
   de los `.nexus/` de los proyectos registrados, escrito por NEXUS Desktop, con
   `repo_hash_indexado` y `commits_adelante` por proyecto. Una skill PUEDE consultarlo, solo a
   través de `nexus/tools/indice_consulta.py`, para responder «¿otro proyecto ya tiene esto?».
   Lo que devuelve es una PISTA con ancla, nunca evidencia: antes de reusar, se verifica en el
   código del proyecto origen (o se pide al equipo que lo verifique) y se cita con `file:line` de
   ESE repositorio. Prohibido: escribir en el índice, heredar una BR ajena al registry propio, o
   leer `.nexus/` del otro repositorio para "confirmar". Sin índice, la skill lo dice y sigue sin
   él: el reuso entre proyectos es opcional; el aislamiento, no.
```

### 5.3 Los lugares que se tocan (todos, o ninguno)

| Archivo | Cambio |
|---|---|
| `nexus/CORE.md` §12 | punto 5 (arriba) |
| `nexus/CORE.md` tabla de guardarraíles (la fila «Project Isolation») | "una skill nunca lee `.nexus/` de otro repo; el reuso pasa por el índice de máquina (§12.5)" |
| `nexus/CORE.md` §18 lista de prohibiciones | "Leer `.nexus/` de otro proyecto (el índice de máquina es la única vía, §12.5)" |
| `nexus/framework_invariants.yaml` NEXUS-INV-001 | `description` gana la frase de la vía sancionada; `enforced_by` gana `nexus/indice.contract.md` y `nexus/tools/indice_consulta.py` |
| `skills/nexus-design/SKILL.md` | P.3b nuevo (ver 5.4) y la plantilla del DESIGN gana la subsección «Reuso entre proyectos» dentro de `## Reuso` |
| `nexus/framework_coupling.md` | fila nueva (§10) |
| `nexus/docs/nexus-overview.html` | sección «Reuso entre proyectos» + republicar (B43, manual) |
| `nexus/MEJORAS.md` | F2-02 gana "el índice de máquina es el primer eslabón" |

Si D-P1 decide bump: además `minor_1_30_0` en CORE y `migrations/MINOR_CHANGES.md`, y las 33 skills
re-estampadas por el procedimiento de `VERSION_STAMP_DEBT.md`.

### 5.4 `nexus-design` P.3b: ¿Otro proyecto ya lo tiene?

Texto a insertar después de P.3:

```
### P.3b — ¿Otro proyecto de esta máquina ya lo tiene? (índice de máquina, CORE §12.5)
<!-- el guion largo del encabezado sigue la convención de los encabezados P.x de nexus-design -->

Solo si P.3 concluyó «No existe» o «Existe parcial». Correr
`python ~/.claude/nexus/tools/indice_consulta.py --buscar "<dos o tres palabras de la función>"
--excepto <project_id>` y leer las 10 primeras filas. Por cada candidato: proyecto, id, path,
commit indexado y cuántos commits va adelante ese repositorio.
- Sin índice o sin filas: decirlo en una línea y seguir. No es un halt.
- Con candidatos: listarlos en `## Reuso › Entre proyectos` con el grado [H] (es una pista,
  no evidencia), y proponer al architect UNA de tres salidas: (a) copiar y adaptar, citando
  el archivo del proyecto origen que el architect abrirá; (b) extraer a librería compartida,
  que es un DESIGN aparte; (c) descartar, con el motivo. Nunca se lee el `.nexus/` del otro
  repositorio y nunca se cita su BR como si fuera de este.
```

---

## 6. Diseño UX/UI

### 6.1 Principios (los de la app, más tres)

Los seis de la página Fundamentos del Figma siguen. Se agregan:

- **Cada afirmación lleva su grado y su cita.** Verificado, inferido, hipótesis, como pill con texto,
  y `archivo:línea` como chip que se abre (D-P3).
- **Vigencia siempre visible.** Toda vista de un proyecto lleva la línea "verificado contra `<hash>` ·
  hace N · el repositorio va M commits adelante". Los nodos en duda se marcan, no se esconden.
- **Lo que falta es contenido de primera clase.** «Lo que NEXUS no sabe» aparece en la portada de cada
  proyecto con el comando exacto para cerrarlo.

### 6.2 Mapa de navegación (nuevo en la barra: «Proyectos»)

```
Proyectos  ─►  <proyecto>: Empieza aquí  ─►  Mapa (comandos › caminos)
                                        ─►  Datos (tablas › una tabla)
                                        ─►  Flujos (lista › un flujo)
                                        ─►  Reglas
                                        ─►  Corridas (parte de cada una)
                                        ─►  Lo que falta
Buscar en todos los proyectos  (reuso; también desde la portada de cada proyecto)
```

### 6.3 Pantallas (Figma, página «04 Conocimiento legible», 1120×720)

**Regla dura: ninguna vista se codifica sin su marco.** Todos existen; el modelo que construye abre el
marco antes de escribir la vista y anota en el commit qué difiere y por qué. Los datos de los marcos son
los reales del almacén medido el 2 de septiembre de 2026.

| Pantalla | Marco | Qué muestra | Fuente en el índice |
|---|---|---|---|
| Proyectos (lista) | `30:2` (E) | tarjeta por proyecto: nombre, identidad en una frase, etapa N de 6 y porcentaje, vigencia, alertas de `huecos`, última corrida; botón «Buscar en todos los proyectos» | `proyectos`, `huecos`, `corridas` |
| Parte de una corrida | `22:2` (B) | cuatro cifras (encontró, hizo, decidiste, queda), un paso por fila, lo que NEXUS no sabe, siguiente paso | `corridas`, `huecos` |
| Corridas (lista) | `30:290` (F) | una fila por corrida: cuándo, paso, qué encontró, duración, resultado; abre el parte | `corridas` |
| Empieza aquí | `23:2` (C) | identidad con grado, cadena de carga, por dónde entrar, tablas más leídas, lo que no sabe, a quién preguntar | `proyectos.identidad`, `comandos`, `datos`, `huecos` |
| Mapa | `31:2` (G) | comandos por criticidad; el comando abierto con su descripción y cita; cada camino como cadena de pasos con envoltura; pie con «N de N pasos visibles, M quedaron fuera» | `comandos`, `caminos` |
| Una tabla | `25:2` (D) | grano, cuatro hechos, linaje un nivel por lado, reglas con cita, lo que no cuadra, código que la carga | `datos`, `aristas_datos`, `flujos`, `reglas`, `hallazgos` |
| Flujos | `32:2` (H) | lista con extraídos y pendientes; detalle con tipo de objetivo, tipo de flujo, clasificación, cuatro hechos y reglas candidatas con estado y cita | `flujos`, `reglas` |
| Reglas | `33:2` (I) | filtros por severidad y estado; una fila por regla: id, texto, severidad, estado (verificada, en duda, pendiente), cita | `reglas`, `unidades.stale`, `hallazgos` |
| Lo que falta | `33:317` (J) | un hueco por tarjeta con explicación, conteo y el comando para cerrarlo; si no es de este repositorio, «Crear solicitud» prellenada | `huecos` |
| Reuso | `34:2` (K) | búsqueda en todos los proyectos; resultados agrupados por proyecto con vigencia; las tres salidas como texto que se copia | `busqueda`, `proyectos` |
| Estados y piezas transversales | `35:2` (L) | sin índice, proyecto ilegible, nodo en duda, más de 50 nodos, tres variantes de vigencia, la barra con «Proyectos», la tarjeta «Índice de máquina» en Diagnóstico | |

La corrida en vivo (marco `21:3`, A) no es una pantalla de la app: es la salida de `nexus-prepare` en la
terminal (fase 2, tarea 2.1).

### 6.4 Textos fijos

- Vigencia: «Verificado contra `abc1234` · hace 2 h · el repositorio va 3 commits adelante».
- Nodo en duda: «En duda desde el cambio de `archivo` (centinela, 30 ago)».
- Hueco: «167 tablas con carga conocida y sin reglas · `/nexus-extract DATA:dwh.hec_emergencia`».
- Sin índice: «Todavía no hay índice en esta máquina. Se construye al abrir un proyecto con NEXUS o desde Diagnóstico › Reindexar».
- Ilegible: «`operational_map.yaml` no se pudo leer (línea 4172). El resto del proyecto sí. Crea una solicitud».

---

## 7. Fases

Cada tarea: repo, archivos, pasos, criterio de aceptación (medible), verificación (comando). Las tareas
de una fase se pueden hacer en cualquier orden salvo que se diga lo contrario.

### Fase 0 · Contrato, enmienda y consulta (repo: framework) — CONSTRUIDA 2026-09-02

> **Estado: construida en working-tree, sin commit.** Lo medido al cerrarla:
> `test_indice_consulta.py` 11 de 11 en verde con dos falsaciones (columna del contrato ausente y
> versión de esquema distinta), `check_indice.py` falsado dos veces antes de confiar en su verde,
> y los gates del framework (consistency, acoplamiento, guía, léxico, encoding, firmas) en verde.
> **Hallazgo de la construcción, ya corregido:** la búsqueda exacta de FTS5 no encontraba
> `normalizar_texto` al buscar «normaliza texto», que es exactamente el caso de reuso entre
> proyectos. Se agregó prefijo desde cuatro letras y quedó en el contrato §3.5b. Lo destapó la
> prueba T2, no la revisión: sin ella, el reuso habría salido a producción medio ciego.
> **Lo que NO se hizo:** republicar el artefacto de la guía (B43, manual) y correr `/nexus-design`
> de punta a punta contra un proyecto real; el comportamiento sin índice sí está probado (T9).

**0.1 Contrato del índice.** Crear `nexus/indice.contract.md` con §4.1 completo, las reglas de
derivación, vigencia, lo que el índice no es (D1) y la lista de artefactos fuente por tabla.
Aceptación: el archivo existe; `python hooks/check-consistency.py` sigue en verde; el contrato declara
`schema_version: 1`.

**0.2 Enmienda a CORE.** Aplicar §5.2 y §5.3 completos. Preguntar D-P1 antes de empezar.
Aceptación: `grep -n "12.5\|índice de máquina" nexus/CORE.md` devuelve las tres apariciones (punto 5,
tabla de guardarraíles, §18); `framework_invariants.yaml` parsea (`python -c "import yaml,sys;
yaml.safe_load(open('nexus/framework_invariants.yaml',encoding='utf-8'))"`); pre-commit en verde.

**0.3 `nexus/tools/indice_consulta.py`.** Librería estándar. Los cinco comandos de §4.2. Sin índice:
el JSON de error con `camino`. Docstring con la honestidad de garantía (qué NO verifica: que el índice
esté al día; eso lo dice `--vigencia`).
Aceptación: con un `indice.sqlite` de prueba creado por `nexus/tools/tests/fixture_indice.py` (se escribe
en esta tarea: crea las tablas de §4.1 y mete 2 proyectos, 6 unidades, 2 tablas, 3 reglas), los cinco
comandos devuelven JSON válido; `--buscar normaliza` devuelve 2 filas de 2 proyectos distintos;
`--excepto` quita uno. Verificación: `python nexus/tools/tests/test_indice_consulta.py` (nuevo, `unittest`),
que además falsa: borra una columna del fixture y comprueba que `--proyectos` reporta el error en vez de
reventar.

**0.4 `nexus-design` P.3b** (§5.4) y la subsección en la plantilla del DESIGN.
Aceptación: `check-consistency` en verde; `python nexus/tools/check_lexico.py skills/nexus-design/SKILL.md`
en verde; una corrida de `/nexus-design` sobre un pedido de prueba en un proyecto con `.nexus/` muestra la
línea «sin índice» cuando el índice no existe (se prueba a mano y se anota el resultado en el commit).

**0.5 ENTRYPOINT: línea de índice.** En el dashboard (contadores de una línea): «índice de máquina:
N proyectos · actualizado hace X» si existe; nada si no existe (no es un finding).
Aceptación: `check-consistency` en verde.

**0.6 Nombres de los pasos (D10, D-P2).** En `nexus/tools/bitacora.py#ETAPAS` agregar el nombre para
personas junto al nombre de skill, y usarlo en la línea de avance («Mapa, etapa 3 de 6»).
Aceptación: `python nexus/tools/bitacora.py avance <repo_del_DWH>` imprime el nombre en español;
el hook de arranque de sesión lo muestra.

**0.7 Ignorar el índice y registrar acoplamientos.** `.gitignore` del framework: `nexus/.indice/`.
`framework_coupling.md`: filas B54 (índice ↔ contrato ↔ consulta ↔ indexador de la app) y B55 (§12.5 ↔
design P.3b ↔ invariante). `acoplamiento_verificadores.yaml`: B54 con `nexus/tools/check_indice.py`
(nuevo: comprueba que el `schema_version` del contrato, de `indice_consulta.py` y de un índice presente
coinciden); B55 `ninguno`, declarado.
Aceptación: `python nexus/tools/check_acoplamiento.py` en verde; `check_indice.py` falsado una vez
(cambiar la versión en el contrato y ver el rojo).

**0.8 El Figma completo antes de construir vistas.** Comprobar que los doce marcos de §6.3 existen en
el archivo (`get_metadata` de la página «04 Conocimiento legible» o a ojo) y que el modelo que construye
puede abrirlos. Si una vista nueva aparece durante la ejecución y no tiene marco, se dibuja primero en esa
página, con los tokens de «00 Fundamentos», y se agrega a la tabla de §6.3. Ninguna vista se codifica sin
su marco; es la regla que evita que cada ejecutor invente la pantalla a su gusto.
Aceptación: la tabla de §6.3 no tiene ninguna fila «por dibujar».

**Cierre de fase 0:** commits en el framework, uno por tema (contrato y consulta; enmienda; prepare y
bitácora; registro). Sin push salvo instrucción.

### Fase 1 · El indexador (repo: app) — CONSTRUIDA 2026-09-02

> **Estado: construida y commiteada en la app** (`indice: la app lee los .nexus de la maquina`).
> Medido sobre los 12 proyectos reales: 8,7 s, y los conteos del almacen coinciden exactamente con
> `operational_map_summary.md` (2068 unidades de datos, 178 tablas, 81 con historia, 18 comandos,
> 57 caminos). Índice de 11,5 MB con 8232 unidades, 749 reglas y 11103 filas buscables.
> Banco `bench/bench_indice.py` I1 a I6 en verde, con I2 e I6 como falsación deliberada. Dos
> pruebas de Rust sobre la validación del comando de consulta.
>
> **HALLAZGO MAYOR, y es lo que más cambió el diseño:** la primera corrida dejó **8 de 12
> proyectos ilegibles**. Ninguno estaba roto: sus `.nexus/` los escribieron versiones de NEXUS
> que van de la 1.1 a la 1.29, y seis campos cambiaron de forma entre ellas (perfiles como lista
> de textos o de objetos; `pipeline` con claves que no son etapas; `commands` y `paths` como lista
> o como map por familia; `criticality_ranking` en dos formas; `changed` con rutas u objetos;
> `project_type` como texto o como objeto). Se agregó `flexible.rs` con lectura tolerante, y
> quedaron 3 ilegibles que son **defectos reales de artefactos**, no variaciones: una clave
> duplicada en un `_state.yaml`, un `changed` que es un entero, y un `operational_map.yaml` que no
> parsea. El indexador los nombra en vez de esconderlos.
>
> **Consecuencia para el framework, no resuelta aquí:** esos tres defectos existen en proyectos
> del architect y ninguna skill los había reportado. Es material para una fila de MEJORAS.

**1.1 Dependencias.** `Cargo.toml`: `rusqlite = { version = "0.32", features = ["bundled"] }`,
`serde_yaml = "0.9"`, `notify = "6"`, `sha2 = "0.10"`, `chrono = "0.4"`. Compilar desde PowerShell
(Git Bash sombrea `link.exe`).
Aceptación: `cargo build --release` termina; el `.msi` sigue armándose (`npm run tauri build`).

**1.2 Módulo `src-tauri/src/indice/`.** Archivos: `mod.rs` (API pública: `reindexar_todos`,
`reindexar(repo_root)`, `estado`), `esquema.rs` (DDL de §4.1 como constante y `schema_version`),
`lectura.rs` (structs `serde` para `_state.yaml`, `inventory.yaml`, `coverage_ledger.yaml`,
`operational_map.yaml`, `flows.yaml`, `registry/business_rules.yaml`, `audit.yaml`, `drift.yaml`,
`project_profile.yaml`, `bitacora.md`; TODO campo desconocido se ignora con `#[serde(default)]`),
`derivacion.rs` (de structs a filas), `git.rs` (`rev-parse HEAD`, `rev-list --count`, sin ventana:
`CREATE_NO_WINDOW`), `escritura.rs` (transacción por proyecto).
Reglas: leer el registry en `~/.claude/nexus/registry_of_projects.yaml` (respetar `NEXUS_CLAUDE_DIR`
como el motor); un proyecto cuyo `repo_root` no existe se salta con hallazgo `indexador/ruta_ausente`;
un YAML que no parsea deja `legible = 0` y un hallazgo con la línea del error; `flows.yaml` con
`intent_flows` se lee igual; `operational_map.yaml` de 3.5 MB se lee en menos de 1 s.
Aceptación: sobre la máquina del architect, `app.exe --indexar` indexa los 15 proyectos, reporta
cuántos son legibles, y `sqlite3` muestra para el DWH: `datos` = 2068 filas, `datos WHERE scd2=1` = 81,
`comandos` = 18, `caminos` = 57, `flujos` = 1 (o lo que haya en `.nexus/flows.yaml` promovido), tiempo
total < 10 s. Estos números se comparan contra `operational_map_summary.md` del mismo proyecto.

**1.3 Fixture y banco.** `bench/fixtures/proyecto-minimo/.nexus/` en el repo de la app: un `.nexus/`
sintético pero conforme a los contratos (2 comandos, 3 caminos, 4 unidades de datos con aristas, 1
flujo con 3 reglas, 1 audit, 1 drift, bitácora con 3 Tarjetas), más un `registry_of_projects.yaml` de
prueba. `bench/bench_indice.py` (Python de librería estándar, como el del motor): I1 indexa el fixture y
compara conteos exactos; I2 rompe un YAML y espera `legible=0` + hallazgo; I3 reindexa sin cambios y
espera que `indexado_en` cambie y los conteos no; I4 cambia `repo_hash_at_update` y espera
`commits_adelante` recalculado (el fixture es un repo git creado por el banco con dos commits); I5
`--buscar` devuelve la regla por una palabra de su descripción; I6 `schema_version` distinto obliga
reconstrucción completa.
Aceptación: I1 a I6 en verde y cada uno falsado una vez (el banco lo documenta como el del motor).

**1.4 Línea de comandos.** `app.exe --indexar`, `--indexar <ruta>`, `--indice-estado`, stdout UTF-8,
sin ventana, código de salida 0 o 1.
Aceptación: desde PowerShell, `& "C:\Program Files\NEXUS Desktop\app.exe" --indice-estado` imprime JSON
y no abre ventana (se prueba a mano y se anota).

**1.5 Comandos IPC** de §4.3 en `lib.rs`, con la validación de `indice_consultar` (solo `SELECT`, sin
`;`, con `params`).
Aceptación: prueba unitaria en Rust de la validación (rechaza `DELETE`, `SELECT 1; DROP`, acepta
`SELECT ... WHERE project_id = ?1`).

### Fase 2 · Proyectos y el parte de la corrida (repos: app y framework) — CONSTRUIDA 2026-09-02

> **Estado: construida y commiteada** (app `3c9af1b`, framework en el commit de registro).
> `nexus-prepare` gana el plan anunciado, una línea por paso con verbo alineado, las decisiones
> del architect bajo su paso, y el cierre con las dos cuentas separadas (hallado con ubicación,
> hecho con conteo). La app gana la vista Proyectos y el parte de cada corrida.
> **Medido en Chrome sobre los 12 proyectos reales:** 0 errores de consola, 0 desbordes a 960,
> 1120 y 1600 px, y el almacén mostrando por fin lo que tenía escondido: 2068 unidades de datos,
> 81 que versionan historia, y el hueco de 168 tablas con carga conocida y sin reglas.
> **Dos defectos que solo aparecieron con datos reales:** un proyecto sin bitácora mostraba
> «Hizo 0» y «Decidiste 0», que se lee como fallo cuando en realidad no hay registro (la bitácora
> existe desde la 1.29; lo anterior no dejó rastro), ahora dice un guion y lo explica; y el botón
> de volver heredaba el estilo del navegador porque su clase solo existía dentro del pie.
> **Se agregó lo que el plan no preveía:** un puente de solo lectura al índice en el servidor de
> desarrollo (`/__indice`), con la MISMA validación que la cáscara, para construir las vistas
> contra los datos reales de la máquina en vez de contra datos inventados.

**2.1 La corrida en vivo (framework, `nexus-prepare`).** Prosa nueva en Fase 1 CADENA: antes del primer
paso, la línea de plan («Plan: 6 pasos · inventariar, identificar el stack, mapear, extraer N flujos,
auditar; el registro queda dormido»); por cada paso, al empezar «Ahora  <Paso>» y al terminar
«Listo  <Paso>  <hallazgo en una línea> <duración>»; las decisiones de la persona como «decidiste: …»;
al cerrar, «Hallado hasta ahora» (con ubicación) y «Hecho hasta ahora» (con conteo); y si la app está
instalada (`~/.claude/nexus/.installed/manifest.json` existe), invocar `app.exe --indexar <repo_root>` y
decir «índice actualizado». Los nombres de paso salen de `bitacora.py#ETAPAS`.
Aceptación: `check-consistency` y `check_lexico` en verde; una corrida real de `nexus-prepare` sobre
`Nexus_bancos/simulacro` (o el fixture) muestra las líneas; se pega la salida en el commit.

**2.2 Vista Proyectos (app).** `src/pantallas/Proyectos.tsx` y entrada «Proyectos» en el menú, con
icono `FolderKanban` de lucide. Lista con tarjetas (§6.3). Si no hay índice, el texto fijo de §6.4 y el
botón «Reindexar». Vigencia en cada tarjeta.
Aceptación: con el índice de 1.2, la vista muestra los 15 proyectos, el DWH con «etapa 3 de 6 · 50 %» (o
el valor real de `bitacora.py avance`), y la alerta «168 unidades de datos escritas · 1 modelada» (o los
números reales). Cero errores en la consola del webview. Sin desbordes a 960 px (barrido con el script
de la sesión anterior, `solo_temporal/` de la app).

**2.3 Parte de la corrida (app).** `src/pantallas/atlas/Corridas.tsx`: lista de corridas por proyecto y
el detalle del marco 22:2. Los cuatro números salen de `corridas` y `huecos`; «Siguiente paso razonable»
usa la misma regla que ENTRYPOINT (la tabla no modelada con más lectores).
Aceptación: para el DWH, el parte muestra las Tarjetas reales de la bitácora (si la bitácora está vacía,
la vista lo dice y no inventa filas).

**2.4 Reindexar desde Diagnóstico (app).** Botón «Reindexar» que llama `indice_reindexar(null)` y
muestra duración y hallazgos.

### Fase 3 · El atlas (repo: app) — CONSTRUIDA EN PARTE 2026-09-02 (vistas sí, diagramas no)

> **Estado:** las siete páginas existen y leen el índice real (`src/pantallas/Atlas.tsx`, app
> `atlas: al abrir un proyecto se ve lo que NEXUS sabe`): Empieza aquí, Mapa, Datos con la
> página de una tabla y su linaje de un nivel por lado, Flujos, Reglas con filtros, Corridas y
> Lo que falta. Medido en Chrome sobre el almacén: 0 errores de consola, 0 desbordes a 960, 1120 y
> 1600 px, y la tarjeta ahora abre «Empieza aquí» como manda el marco 23:2.
> **Por qué se adelantó:** el architect probó la app tras la fase 2 y vio los proyectos vacíos por
> dentro. La causa fue una desviación del Figma: la tarjeta abría el parte de la corrida, y como
> ningún proyecto tiene bitácora todavía (existe desde la 1.29), todos parecían vacíos aunque el
> índice tuviera cientos de reglas de cada uno. La portada tiene que ser lo que SÍ hay.
> **Grafo (2026-09-02, tarde):** el architect pidió mostrar grafos «como Graphify». Se agregó la
> página Grafo del atlas con Cytoscape y layout fcose, empaquetados sin CDN: fuerza dirigida, color
> por comunidad (esquema en datos, tipo de nodo en código), tamaño por grado, lista aparte de «los
> nodos por los que todo pasa» (los god nodes de Graphify), búsqueda que apaga lo que no coincide, y
> expansión desde un nodo. Dos grafos: datos (tablas unidas por escritura, lectura y llaves; se abre
> por el modelo dimensional, no por las vistas) y código (comandos y sus pasos). Nunca el bosque
> entero: tope de 60 nodos y «N quedaron fuera» visible (D7). Para el grafo de código el índice subió a
> **esquema v2** con la tabla `pasos` (la secuencia de cada camino), en las cuatro copias de B54.
> Medido: solo 1 de 12 mapas de la máquina guarda `sequence[]`; los demás muestran por qué no hay
> grafo y qué comando lo trae. D6 cambia: Cytoscape en vez de React Flow para esta vista.
> **La arista que el mapa no traía:** en el índice las lecturas apuntaban a «externo» (quien lee es
> un archivo) y tabla con tabla solo se unían por llaves. El indexador deriva ahora la arista `carga`
> por archivo compartido (F escribe A y lee B, luego B alimenta a A), excluyendo los archivos que
> escriben más de dos tablas, que son scripts de inicialización: sin ese filtro salían 4100 cargas
> con `dim_catalogo_maestro` «cargando» a `dim_anio_vehiculo`; con él, 614, y `hec_emergencia` se
> carga desde `dim_fecha`, `dim_prioridad` y `dim_subcentro`, que es el modelo real.
> **Lo que NO está:** React Flow y ELK (3.1) no se instalaron; el linaje y las cadenas se dibujan
> con CSS y el mapa muestra los caminos como filas con su conteo de pasos, porque el índice no
> guarda la `sequence[]` de cada camino (exige `schema_version` 2 y una tabla `pasos`). D-P3 (a
> dónde apunta una cita) sigue sin preguntarse: las citas son texto. Tampoco `CODEOWNERS` (3.2):
> «a quién preguntar» sale solo de git.

**3.1 Dependencias de dibujo.** `@xyflow/react@12`, `elkjs`, `mermaid`. Empaquetadas por Vite; ningún
`<script src>` externo.
Aceptación: `npm run build` sin advertencias de tamaño que superen 2 MB por chunk (si supera, partir por
ruta); la app abre sin red.

**3.2 Empieza aquí** (`Atlas/Inicio.tsx`, marco 23:2). Identidad de `project_profile.yaml` con grado; la
cadena de carga solo si el proyecto tiene perfil de datos (si no, se omite la fila, no se rellena);
«por dónde entrar» = tres comandos por criticidad; «tablas más leídas» = tres por `n_lectores`; «lo que
NEXUS no sabe» = `huecos`; «a quién preguntar» = `CODEOWNERS` si existe y los tres autores de git con más
commits en 90 días sobre los directorios de las tablas más leídas (se calcula al indexar, `git shortlog`,
y se guarda en `proyectos` como JSON; si no hay git log, «sin dueños declarados»).

**3.3 Una tabla** (`Atlas/Tabla.tsx`, marco 25:2). Linaje con React Flow y ELK, un nivel por lado, botón
«+ N más» que expande un nivel; máximo 50 nodos visibles y el mensaje «N quedaron fuera» cuando trunca
(D7). Reglas con chip de cita; «lo que no cuadra» = reglas con `conflicts_with` o hallazgos de audit sobre
la tabla; «el código que la carga» = `aristas_datos` tipo `writes` agrupadas por archivo.

**3.4 Mapa** (`Atlas/Mapa.tsx`). Comandos por criticidad; un comando abre sus caminos; un camino se
dibuja como cadena (React Flow, layout en línea). Caminos con hipótesis marcados.

**3.5 Flujos y Reglas** (`Atlas/Flujos.tsx`, `Atlas/Reglas.tsx`). Lista y detalle; reglas con grado,
`verification_status` y cita; filtro por severidad.

**3.6 Lo que falta** (`Atlas/Faltantes.tsx`). Las filas de `huecos` con el comando para cerrar cada una,
y el botón «Crear solicitud» que prellena la solicitud con el hueco.

**3.7 Citas** (`indice_abrir_cita`, D-P3). Preguntar D-P3 antes. Implementar las dos salidas si el
architect elige las dos.
Aceptación de la fase: las seis vistas funcionan sobre el DWH y sobre `agents-template` (tiene registry
y audit); ninguna vista muestra más de 50 nodos; cero errores de consola; barrido de desbordes a 960,
1120 y 1600 px en verde; captura de cada vista guardada en `solo_temporal/` de la app y comparada a ojo
con los marcos del Figma (se anota qué difiere y por qué).

### Fase 3b · Catálogo de skills y controles del grafo (repo: app) — CONSTRUIDA 2026-09-03

> Pedido del architect tras probar el msi. Tres cosas, todas medidas en Chrome:
> **1. Controles del grafo.** Acercar, alejar, encuadrar y pantalla completa, sobre el lienzo;
> la rueda pasa de 0,2 a 0,55 de sensibilidad con límites de 0,08 a 4; Escape sale de pantalla
> completa. Defecto medido: los controles desaparecían porque vivían dentro del contenedor que
> Cytoscape administra y vacía al dibujar; ahora el lienzo es un hijo y los controles su hermano.
> **2. Skills de NEXUS.** Vista nueva que reemplaza «Solicitudes» en el menú y la absorbe como
> pestaña. Lee `nexus/skills.yaml` y los packs desde Rust (`src-tauri/src/catalogo.rs`, lectura
> pura) y muestra las 36 skills agrupadas por las CUATRO PUERTAS de intención, que ya existen en
> el framework: no se inventó una taxonomía nueva. Cada tarjeta trae nombre legible, propósito
> textual del manifiesto, si está instalada, su comando, y al abrirla el tipo, la capa, el modo de
> ejecución en palabras («razona sobre el código», «te pregunta mientras corre») y en qué paquete
> viene. Medido: 36 tarjetas en 6 grupos (6 roto, 8 construir, 11 entender, 6 revisar, 1 otras,
> 4 retiradas). **Por qué importa:** la app sabía instalar y mostrar el conocimiento de los
> proyectos, pero no respondía la primera pregunta de quien acaba de instalar NEXUS, que es qué
> puede pedirle.
> **3. Descripciones en todo.** 106 controles de las seis vistas, cero sin descripción (medido con
> un barrido que recorre cada vista y cuenta los `button`, `input` y `select` sin `title` ni
> `aria-label`). El texto dice la CONSECUENCIA, no repite la etiqueta: «Compara cada archivo
> instalado contra la huella de su versión» y no «Verificar». `Boton` de `ui.tsx` no aceptaba
> `title`; ahora sí.

### Fase 3c · Bugs del proyecto y el grafo que destaca (repo: app) — CONSTRUIDA 2026-09-03

> **Bugs.** El índice sube a **esquema v3** con la tabla `bugs`, leída de `docs/bugs/BUG-*.md`
> de cada repositorio, que es donde `nexus-bugs` los versiona. La página del atlas muestra cada
> defecto con su cadena de seis pasos como progreso, no como etiqueta: «diagnosticado» solo dice
> algo si se ve que faltan tres pasos. Filtros por abiertos, críticos, cerrados y todos.
> Medido en `asistente-voz`: 26 de 27 indexados, 19 cerrados, 1 abierto en el paso 3 de 6.
> **Tres variaciones de tipo, otra vez:** `ref_fix` es lista o texto, `fix_sha` puede ser un
> número (un sha que empieza con dígitos lo tipa YAML como entero) y las fechas vienen como
> fecha, no como texto. El bug 27 no se indexa porque su YAML es realmente inválido (dos puntos
> sin comillas en el título) y eso se reporta con archivo y línea, no se descarta en silencio.
> **Grafo.** De la investigación (documentación de Cytoscape.js más dbt Explorer, DataHub y
> Neo4j Bloom), aplicado por valor: pasar el puntero resalta el vecindario cerrado y atenúa el
> resto; el clic fija el nodo y pinta en colores distintos de qué depende y qué depende de él,
> que son dos preguntas diferentes; las etiquetas salen solo en los nodos de grado alto, en el
> foco y al pasar, con fondo para contraste; y hay dos trazados, agrupado por fuerzas y en
> cascada de izquierda a derecha, porque el mismo grafo cuenta dos historias. La rueda vuelve a
> su sensibilidad natural: Cytoscape avisa en consola que un valor propio la vuelve rara.
> **Skills.** Se quita el grupo «Retiradas»: el manifiesto las conserva por trazabilidad del
> framework, pero quien abre la vista quiere saber qué puede pedir hoy.
> **Defecto que el architect vio al probar, y su causa exacta:** al resaltar un nodo, los que
> conecta se aplastaban. En Cytoscape un selector de clase sin calificar alcanza a nodos Y
> aristas, y `width` significa cosas distintas en cada uno: grosor de línea en una arista, ancho
> en un nodo. Las reglas `.arriba` y `.abajo` llevaban `width: 2.4`, así que cada nodo resaltado
> pasaba de 37 píxeles de ancho a 2. Medido antes y después del clic; ahora los selectores dicen
> `edge.arriba` y `edge.abajo`, y quedan 0 nodos deformados en los tres grafos de prueba.
> **Aprendizaje de método:** `tsc --noEmit` pasó y `npm run build` falló, porque el build usa
> `tsc -b` con otra configuración. La comprobación válida antes de empaquetar es `npm run build`.

### Fase 4 · Vigencia en vivo (repos: app y framework)

**4.1 Observador** (`src-tauri/src/vigilia.rs`). `notify` sobre `<repo_root>/.nexus/` de cada proyecto
local (D12), con 2 s de silencio antes de reindexar; emite `indice:cambio`. Rutas UNC o unidades de red:
sondeo cada 10 minutos por `mtime` de `_state.yaml`.
Aceptación: editar a mano `.nexus/_state.yaml` del fixture (tocar `last_updated`) reindexa ese proyecto en
menos de 5 s y la vista Proyectos cambia sin recargar; lo mismo con una ruta de red simulada
(`\\localhost\c$\...`) cae en el sondeo y no en el observador.

**4.2 Vigencia por nodo.** `unidades.stale` desde el ledger; hallazgos de `drift.yaml` con
`file_drift.changed` marcan «en duda» a las unidades cuyo `path` coincide. Las vistas muestran el estado
(§6.4).
Aceptación: sobre `asistente-voz` (tiene `drift.yaml` con eventos), la vista Mapa muestra al menos una
unidad en duda con el archivo y la fecha del evento.

**4.3 Centinela y prepare avisan al índice (framework).** `nexus-sentinel` al cerrar y `nexus-prepare` al
promover invocan `app.exe --indexar <repo_root>` si la app está instalada; si no, nada (el observador
cubre cuando la app está abierta; si está cerrada, la próxima apertura reindexa lo que cambió por hash).
Aceptación: `check-consistency` en verde; una corrida de `/nexus-sentinel --mode=detect_only` sobre el
fixture actualiza `indexado_en`.

**4.4 Reindexado incremental al abrir.** Al arrancar, la app compara `sha256` de `_state.yaml` de cada
proyecto con el guardado en `proyectos` (columna nueva `state_hash`; `schema_version` sube a 2) y reindexa
solo los que cambiaron.
Aceptación: segunda apertura con nada cambiado: 0 proyectos reindexados y menos de 1 s.

### Fase 5 · Reuso entre proyectos (repos: app y framework)

**5.1 Búsqueda** (`src/pantallas/Reuso.tsx`, comando `indice_consultar` sobre `busqueda`). Normalización:
minúsculas, sin acentos, `snake_case` y `camelCase` partidos en palabras (se hace al indexar, en la
columna `texto`). Resultados agrupados por proyecto, con id, path, clase, commit indexado y vigencia, y
las tres salidas de P.3b como botones que solo copian el texto de la decisión al portapapeles (la app no
diseña; la decisión la registra la sesión de Claude Code).

**5.2 Caso real medido.** Buscar `normaliza texto`: el DWH tiene `dwh.fn_normaliza_texto`
(`api/sql/functions/`) y al menos otro proyecto de la máquina tiene una función de normalización de
texto (medir cuál con `--buscar` antes de afirmar). Si ningún otro proyecto la tiene, elegir otro caso
real y documentarlo.
Aceptación: `indice_consulta.py --buscar "normaliza texto"` devuelve filas de al menos dos proyectos con
`path` y `repo_hash_indexado`; la vista Reuso muestra lo mismo; `/nexus-design` en un tercer proyecto con
un pedido «normalizar nombres» lista el candidato en `## Reuso › Entre proyectos` con grado [H].

**5.3 Registro.** MEJORAS F2-01 y F2-02 se actualizan con lo medido; F3-02 gana la nota de que el reuso
entre proyectos ya tiene vía.

### Fase 6 · Equipo (repos: app y framework; depende de D-P4)

**6.1 Exportación.** `app.exe --exportar-indice <carpeta>` escribe `<equipo>.indice.json` (las tablas de
§4.1 como JSON, sin `busqueda`) en la carpeta compartida; el reporte del motor gana los dos campos de §4.5.

**6.2 Índice de equipo.** `nexus/tools/indice_equipo.py` (librería estándar) lee todos los
`*.indice.json` de la carpeta y responde `--buscar` sobre el equipo, con el nombre de la máquina en cada
fila. DuckDB solo si D-P4 lo pide.
Aceptación: con dos máquinas (o dos exportaciones de la misma con nombre distinto) en la carpeta,
`--buscar` cruza las dos.

---

## 8. Verificación transversal (se corre al cerrar cada fase)

| Qué | Cómo |
|---|---|
| Gates del framework | `python hooks/check-consistency.py`, `check_acoplamiento.py`, `check_guia.py`, `check_lexico.py` sobre lo tocado, `check_encoding.py` |
| Banco del índice | `python bench/bench_indice.py` en la app: I1 a I6 en verde |
| Banco del motor | `python hooks/install/bench/bench_maquina_limpia.py`: 13 de 13 siguen en verde (el índice no toca el motor salvo §4.5) |
| App | `npx tsc --noEmit`, `npm run build`, cero errores de consola en las vistas nuevas, barrido de desbordes a 960/1120/1600 |
| Honestidad | Cada Tarjeta de cierre de fase dice qué se corrió y qué no. «Construido, no verificado» es una respuesta válida; «verificado» sin comando no lo es |
| Lo que no cambia | El DWH sigue sin commits ni push; `.nexus/` de ningún proyecto se modifica por la app (se comprueba con `git status` en dos proyectos después de indexar) |

---

## 9. Riesgos

| Riesgo | Señal | Mitigación |
|---|---|---|
| Un `.nexus/` con esquema viejo (proyectos de julio con `nexus_core_version` 1.1 a 1.28) no parsea con las structs | `legible = 0` en varios proyectos | `#[serde(default)]` en todo; el indexador lee lo que hay y cuenta lo que no. La fase 1 mide cuántos de los 15 son legibles y lo registra |
| `serde_yaml` archivado | ninguna hoy; el crate funciona | Pinar `0.9.34`. Si falla, `serde_yml` es reemplazo directo |
| El índice se toma por verdad | alguien pide «corregir en la app» | D1 y D11; la app no tiene ningún control de edición sobre el conocimiento |
| Citas que envejecen | `commits_adelante > 0` | D4 y D5; se muestra, no se esconde |
| Grafo ilegible | vista con más de 50 nodos | D7; «N quedaron fuera» obligatorio |
| Observador en red | cambios que no se ven | D12; sondeo |
| La enmienda se lee como permiso para leer repos ajenos | una skill lee `.nexus/` de otro proyecto | El texto de §12.5 prohíbe explícitamente esa lectura; `indice_consulta.py` es la única vía y no devuelve rutas absolutas |
| Python ausente en una máquina | `indice_consulta.py` no corre | Solo afecta a las skills, que ya requieren Python; la app no lo necesita |

---

## 10. Sincronizaciones del framework que este plan obliga

Al cerrar cada fase, agregar en `nexus/framework_coupling.md`:

| Fila | Si tocas | Actualiza |
|---|---|---|
| B54 | el esquema del índice (`indice.contract.md` §4.1) | `indice_consulta.py`, `src-tauri/src/indice/esquema.rs` de la app, `check_indice.py`, `meta.schema_version` |
| B55 | CORE §12.5 o NEXUS-INV-001 | `nexus-design` P.3b, la tabla de guardarraíles, §18, `framework_invariants.yaml`, la guía HTML |
| B56 | los nombres de los pasos (`bitacora.py#ETAPAS`) | `nexus-prepare` (líneas en vivo), la vista Corridas de la app, la guía |
| B57 | la forma de la Tarjeta o de la bitácora | `derivacion.rs` (cómo se leen `hallado`, `hecho`, `decision`) y §4.4 |

Y en `acoplamiento_verificadores.yaml`: B54 con `check_indice.py`; B55, B56 y B57 con `ninguno`,
declarados como deuda.

---

## 11. Glosario

- **Índice de máquina:** el SQLite derivado en `~/.claude/nexus/.indice/`. Nunca verdad.
- **Ancla:** el commit (`repo_hash_at_update`) contra el que una skill verificó un artefacto.
- **Vigencia:** cuántos commits va adelante el repositorio respecto del ancla, y qué unidades marcó el
  centinela como inválidas.
- **En duda:** una unidad cuyo archivo cambió después del ancla, según `drift.yaml` o el ledger.
- **Hueco:** algo que NEXUS sabe que no sabe, con el comando para cerrarlo.
- **Parte de la corrida:** la lectura humana de una corrida de `nexus-prepare`: en vivo en la terminal y
  durable en la app.
- **Atlas:** las vistas de la app que leen el índice de un proyecto.
- **Reuso entre proyectos:** la consulta sancionada por CORE §12.5 que responde si otro proyecto de la
  máquina ya tiene algo parecido. Devuelve pistas con ancla, no evidencia.
