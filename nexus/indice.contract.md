# indice — Contrato canónico

```yaml
contract: indice
schema_version: 12
nexus_core_version: 1.29.0
artefacto: ~/.claude/nexus/.indice/indice.sqlite
lo_escribe: NEXUS Desktop (indexador en Rust)
lo_leen: la app (vistas) · nexus/tools/indice_consulta.py (skills y personas)
```

> Contrato del **índice de máquina**: la base SQLite derivada de los `.nexus/` de los proyectos
> registrados en `nexus/registry_of_projects.yaml`. Existe por dos motivos medidos: el conocimiento
> que NEXUS produce no era legible para quien no lo escribió, y no había forma de saber si otro
> proyecto ya resolvió algo (CORE §12.5). Plan: `nexus/DESIGN_conocimiento-vivo.md`.

---

## 1. Lo que el índice NO es

Esta sección va primera a propósito, porque el modo de fallo más caro de esta pieza es que alguien
la trate como fuente de verdad.

- **No es verdad.** La verdad vive en `<repo>/.nexus/`, versionada en git, escrita por las skills.
  El índice es una proyección. Si se borra, se regenera y no se perdió nada.
- **No es editable.** Ninguna persona, skill o vista escribe en él salvo el indexador de la app.
  Una carencia se pide (`/nexus-solicitar`, pantalla de Solicitudes), no se corrige aquí.
- **No es evidencia.** Lo que devuelve una consulta es una **pista con ancla**. Antes de reusar o
  de afirmar algo sobre otro proyecto, se verifica en el código de ese proyecto y se cita su
  `file:line` (CORE §12.5).
- **No cruza la frontera de escritura.** El indexador lee `.nexus/` y `registry_of_projects.yaml`;
  jamás escribe en un proyecto ni corre git más allá de `rev-parse` y `rev-list --count`.
- **No lee código fuente.** Solo artefactos de `.nexus/`. Por eso no puede filtrar un secreto que
  el scrubbing de NEXUS (NEXUS-INV-005) no haya visto ya.

---

## 2. Esquema (versión 12)

Todas las tablas llevan `project_id` salvo `meta`. Los nombres son parte del contrato: cambiarlos
obliga a la fila B54 del manifiesto de acoplamiento.

```sql
CREATE TABLE meta (clave TEXT PRIMARY KEY, valor TEXT);
-- claves: schema_version · indexado_en · app_version · nexus_core_version

CREATE TABLE proyectos (
  project_id TEXT PRIMARY KEY, nombre TEXT, repo_root TEXT, rama TEXT, modo TEXT,
  repo_hash_indexado TEXT, head_actual TEXT, commits_adelante INTEGER,
  indexado_en TEXT, etapa INTEGER, etapas_total INTEGER, porcentaje INTEGER,
  perfiles TEXT,            -- JSON: ["python-fastapi","python-airflow","sql"]
  identidad TEXT,           -- una frase derivada de project_profile.yaml; null si no hay
  duenos TEXT,              -- JSON: de CODEOWNERS o de git shortlog; null si no hay
  legible INTEGER,          -- 0 si algun artefacto no parseo (el detalle va en hallazgos)
  state_hash TEXT,
  -- v8 (2026-09-06): vigencia con o sin git (CORE §13-HE, git es opcional)
  ancla_tipo TEXT,          -- git | arbol: de que es `repo_hash_indexado`
  archivos_cambiados INTEGER, -- distintos del ancla: con git, commits ancla..HEAD + arbol de trabajo;
                            --   sin git, content_hash del inventario vs el arbol. null: no se pudo saber
  commits_remotos INTEGER,  -- HEAD..@{upstream} tras `git fetch` con tope de 5 s; null sin upstream
  autores_pendientes TEXT,  -- JSON: autores de esos commits distintos de `user.email`; null si ninguno
  -- v9 (2026-09-07): la ficha — de qué está hecho el proyecto y de qué trata. La tarjeta decía
  --   cuánto proceso lleva y no qué ES; el dato ya estaba en los artefactos y no lo leía nadie.
  tipo TEXT,                -- la etiqueta cruda de DISCOVER (`web_service`); la interfaz la traduce
  lenguajes TEXT,           -- JSON: [["csharp",0.88],["css",0.1]] de `nexus/lenguajes.yaml` (B71)
                            --   sobre `inventory.files[].path`, NO de `language_distribution`
  framework TEXT,           -- `project.yaml#frameworks.primary.name`: "dbt", "FastAPI"
  dominio TEXT,             -- JSON: `project_profile.domain_signals` — catalog, basket, order
  rasgos TEXT,              -- JSON: `project_profile.architecture_traits`
  stack_sin_perfil TEXT,    -- `inventory.unknown_stack_reason`: nombra el stack cuando no hay perfil
  remoto_host TEXT,         -- host de `origin`, sin usuario ni ruta; null sin remoto
  nexus_versionado INTEGER  -- archivos de `.nexus/` en git; 0 y null son distintos (null = sin git)
);

CREATE TABLE corridas (
  id INTEGER PRIMARY KEY, project_id TEXT, skill TEXT, paso TEXT, outcome TEXT, run_id TEXT,
  inicio TEXT, fin TEXT, duracion_s INTEGER, hallado TEXT, hecho TEXT, decision TEXT, avance TEXT
);

CREATE TABLE unidades (
  project_id TEXT, unit_id TEXT, kind TEXT, path TEXT, nombre TEXT, modulo TEXT,
  understanding TEXT, stale INTEGER, confidence TEXT, content_hash TEXT,
  PRIMARY KEY (project_id, unit_id)
);

CREATE TABLE comandos (
  project_id TEXT, command_id TEXT, kind TEXT, entry_file TEXT, line INTEGER, criticidad TEXT,
  PRIMARY KEY (project_id, command_id)
);

CREATE TABLE caminos (
  project_id TEXT, path_id TEXT, command_id TEXT, confidence TEXT, pasos INTEGER, hipotesis INTEGER,
  PRIMARY KEY (project_id, path_id)
);

CREATE TABLE pasos (
  project_id TEXT, path_id TEXT, orden INTEGER, node TEXT, kind TEXT, file TEXT, line INTEGER,
  dispatch TEXT, conditional INTEGER,
  etiqueta TEXT   -- v7: el nombre del paso cuando `step` viene como texto (flujos de UI)
);  -- v2: la secuencia de cada camino, para dibujar el grafo de codigo (nodo = comando, handler,
    -- validador, resultado; arista = dos pasos consecutivos; dispatch dynamic = hipotesis)

CREATE TABLE bugs (
  project_id TEXT, bug_id TEXT, titulo TEXT, estado TEXT, severidad TEXT, origen TEXT,
  componente TEXT, familia TEXT, ref_externa TEXT, ref_fix TEXT, fix_sha TEXT,
  descubierto TEXT, actualizado TEXT, resumen TEXT, avance INTEGER
);  -- v3: el registro de defectos de `nexus-bugs` (docs/bugs/BUG-*.md, versionado en el repo).
    -- `avance` es la posicion en la cadena reportado(1) -> cerrado(6); 0 = descartado o diferido

CREATE TABLE designs (
  project_id TEXT, design_id TEXT, titulo TEXT, estado TEXT, severidad TEXT, alcance TEXT,
  actualizado TEXT, resumen TEXT, formato TEXT, ruta TEXT, avance INTEGER
);  -- v11: los diseños de `nexus-design` (.nexus/designs/DESIGN-*.md). `formato` distingue el
    -- front-matter de la plantilla 1.29.1 del formato viejo (`status:` y `blast_radius:` sueltos,
    -- titulo en el H1), que se lee con su estado mapeado. `avance`: borrador(1) -> espera-decision(2)
    -- -> aprobado(3) -> cerrado(4); 0 = estado desconocido

CREATE TABLE simbolos (
  project_id TEXT, simbolo_id TEXT, kind TEXT, nombre TEXT, nombre_calificado TEXT,
  file TEXT, line_start INTEGER, line_end INTEGER, lenguaje TEXT,
  PRIMARY KEY (project_id, simbolo_id));

CREATE TABLE llamadas (
  project_id TEXT, origen TEXT, destino TEXT, tipo TEXT, file TEXT, line INTEGER,
  confianza TEXT);

CREATE TABLE decisiones (
  project_id TEXT, decision_id TEXT, fecha TEXT, quien TEXT, tipo TEXT, detalle TEXT,
  PRIMARY KEY (project_id, decision_id));

CREATE TABLE datos (
  project_id TEXT, data_unit_id TEXT, state_kind TEXT, esquema TEXT, nombre TEXT,
  scd2 INTEGER, confidence TEXT, dialectos TEXT,
  n_declaraciones INTEGER, n_escritores INTEGER, n_lectores INTEGER, n_fk INTEGER,
  modelada INTEGER,          -- 1 si algun flujo la cita en map_linkage.data_unit_ids
  PRIMARY KEY (project_id, data_unit_id)
);

CREATE TABLE aristas_datos (
  project_id TEXT, origen TEXT, destino TEXT, tipo TEXT, file TEXT, line INTEGER, rule_id TEXT
);  -- tipo: writes | reads | fk | versioned_by | carga
    -- `carga` es DERIVADA por el indexador (rule_id DERIVADA-ARCHIVO-COMPARTIDO): si el archivo F
    -- escribe A y lee B, entonces B -> A. Es la arista que el mapa no trae y un almacen necesita.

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

-- v10 (2026-09-07): cada corrida de revisión, prueba, deuda o auditoría que el pipeline dejó
-- escrita en una carpeta. `puntaje` tiene ESCALA POR TIPO y la vista lo formatea según `tipo`,
-- nunca en crudo: code_review 0..1 (calidad), debt entero (26 = deuda elevada), testing 0..1.
CREATE TABLE informes (
  project_id TEXT, tipo TEXT,        -- code_review | testing | debt | audit
  informe_id TEXT, fecha TEXT, resumen TEXT,
  decision TEXT,                     -- APPROVED… | elevated | "1 fallaron"
  puntaje REAL, n_hallazgos INTEGER,
  ruta TEXT,                         -- el archivo, para abrir el detalle
  PRIMARY KEY (project_id, tipo, informe_id)
);

CREATE TABLE hallazgos (
  project_id TEXT, fuente TEXT,      -- audit | drift | indexador | code_review (v10)
  hallazgo_id TEXT, severidad TEXT,
  texto TEXT, estado TEXT, file TEXT, line INTEGER
);  -- fuente: audit | drift | indexador

CREATE TABLE huecos (project_id TEXT, tipo TEXT, n INTEGER, detalle TEXT,
  comando TEXT, bloquea INTEGER);  -- v12: el comando que lo cierra y si impide ver resultados (§2.3)
-- tipo: unidades_sin_modelar | familia_sin_perfil | caminos_con_hipotesis | flujos_pendientes

CREATE VIRTUAL TABLE busqueda USING fts5(project_id UNINDEXED, clase, id, texto, path);
-- clase: unidad | flujo | regla | dato | bug
```

### 2.3 Los tipos de hueco y su comando (v12)

`huecos` es la lista única de lo que falta en un proyecto: la leen la app (tarjeta, «Empieza
aquí», «Lo que falta») y la sesión de Claude Code (`indice_consulta.py --huecos`), en este orden:
primero `bloquea = 1`, después los tipos «para terminar», al final la profundidad por `n`.

| tipo | clase | comando | quién lo cierra |
|---|---|---|---|
| `artefacto_ilegible` | bloquea | la skill que escribe ese archivo (`inventory.yaml` → `/nexus-inventory`, `audit.yaml` → `/nexus-audit`, ...) | la app, sola |
| `pipeline_incompleto` | para terminar | `/nexus-prepare` | la app, sola |
| `conocimiento_desfasado` | para terminar | `/nexus-sentinel` | la app, sola, si hay commits de código |
| `reconciliacion_pendiente` | para terminar | el `comando` literal del paso en `_state.yaml#reconciliation[].pending_steps` | la app, sola, si el paso es de una skill sin persona |
| `diseno_espera_decision` | para terminar | `/nexus-design <id>` | la persona |
| `preguntas_sin_responder` | para terminar | `/nexus-prepare` | la persona |
| `pendientes_declarados` | para terminar | `/nexus-prepare` | la app, sola |
| `unidades_sin_modelar` | profundidad | `/nexus-extract DATA:<la mayor>` | la persona, a pedido |
| `flujos_sin_extraer` | profundidad | `/nexus-extract --next` | la persona, a pedido |
| `comandos_sin_camino` | profundidad | `/nexus-map` | la persona, a pedido |
| `caminos_con_hipotesis` | profundidad | `/nexus-map` | la persona, a pedido |
| `familia_sin_perfil` | profundidad | `/nexus-solicitar` | el equipo de NEXUS |

«La app, sola» es la cola de NEXUS Desktop (`DESIGN_desktop-autonomo.md`): corre la skill sin
terminal, un proyecto a la vez, solo si la persona lo aceptó y dentro de sus topes. La lista vive
también en `autonomo.rs#TIPOS_SOLOS` y en `cascara.ts#TIPOS_SOLOS` (fila B84).

Un tipo nuevo entra aquí, en `derivacion`/`mod.rs#huecos` del indexador y en
`indice_consulta.py#PARA_TERMINAR` si es «para terminar» (fila B84 del manifiesto).

### 2.1 De qué artefacto sale cada tabla

| Tabla | Fuente |
|---|---|
| `proyectos` | `registry_of_projects.yaml` + `_state.yaml` + `project_profile.yaml` + `git rev-parse`/`rev-list` |
| `corridas` | `.nexus/bitacora.md` (una Tarjeta por fila) e `invocations.log` |
| `unidades` | `inventory.yaml#files` + `coverage_ledger.yaml` (understanding, stale) |
| `comandos`, `caminos`, `pasos` | `operational_map.yaml#commands`, `#paths` (y su `sequence[]`), `#criticality_ranking` |
| `datos`, `aristas_datos` | `operational_map.yaml#data_units` (v3) |
| `flujos` | `flows.yaml#flows` (incluye `data_semantics` y `flow_target_kind`) |
| `reglas` | `flows.yaml#business_logic` (fuente `flows`) y `registry/business_rules.yaml` (fuente `registry`) |
| `hallazgos` | `audit.yaml`, `drift.yaml`, y los errores del propio indexador |
| `bugs` | `docs/bugs/BUG-*.md` del repositorio (frontmatter + primera frase del cuerpo) |
| `designs` | `.nexus/designs/DESIGN-*.md` (front-matter, o `status:`/`blast_radius:`/H1 en el formato viejo; `resumen` = la línea «En una línea») |
| `llamadas` | **el codigo del repo**: quien llama a que, que importa que, y que archivo de prueba ejercita que simbolo. `confianza` distingue lo EXPLICITO (un import) de lo INFERIDO (una llamada resuelta por nombre) |
| `simbolos` | **el codigo del repo**, parseado con tree-sitter por el indexador. Es la unica tabla que NO sale de `.nexus/`, y por eso ve lo que ningun perfil de stack cubre |
| `decisiones` | `_state.yaml#decisions` (el porqué de cada gate: quién, cuándo, qué se eligió) |
| `huecos` | derivado: `datos` sin modelar, `caminos` con hipótesis, familias sin perfil de `inventory.yaml`, flujos pendientes |
| `busqueda` | una fila por unidad, flujo, regla y dato: `texto` = nombre más descripción, normalizado |

---

### 2.2 Formas aceptadas por campo

MAP y AUDIT escriben el mismo campo en más de una forma según el perfil y el proyecto. El
índice acepta **todas las medidas en repos reales**, y esta tabla es la lista cerrada: un campo
que aparezca en una forma nueva se agrega aquí antes que en el código, y el detector de
pérdida (EVAL_cobertura-universal.md, fase J) avisa cuando una colección trae entradas que no
llegan a la base.

| Artefacto · campo | Formas aceptadas | Medido en |
|---|---|---|
| `commands[].command_id` / `id` | cualquiera de los dos; sin ambos, se deriva de `method`+`route`, `action` o `entry_point.file` | eshop, react_rw |
| `commands[].kind` / `command_kind` | cualquiera de los dos | eshop, microdemo |
| `commands[].route` | texto `"/x"` · objeto `{method, path}` | react_rw |
| `paths` | lista · mapa nombre → camino (`paths: {pipeline_principal: {...}}`; sin `path_id`, el id es `PATH:<nombre>`) | asistente-voz |
| `drift_events[].file_drift.changed` | lista de archivos · entero (conteo, cuando el sentinel resume un lote grande) | asistente-voz |
| `paths[].sequence[].step` | entero (el orden en el camino) · texto (el nombre del paso en un flujo de UI: va a `pasos.etiqueta` y el orden es la posición) | react_rw |
| `commands[].entry_point.line` / `line_start` | cualquiera de los dos | varios |
| `data_units` | lista · dict `{units: [...], edges, unresolved_references}` | jaffle, calitp |
| `data_units[].written_by` / `read_by` | objeto `{file, line, rule_id, source_unit, handler_id}` · texto: ruta → `file`, prefijo `DATA:`/`HND:`/`CMD:`/`EP:` → `source_unit` | dwh (objeto), jaffle y calitp (texto) |
| `findings[].finding_id` / `id` | cualquiera de los dos | eshop |
| `findings[].title` / `summary` / `description` | el primero presente, en ese orden | eshop |
| `coverage_ledger.units` | lista · map por id | eshop |
| `findings[].evidence` | lista · objeto · texto | eshop |
| decisiones | `_state.yaml#decisions[]` (`id, at, by, type, detail`) · `_decision_log.yaml#entries[]` en dos formas: `{id, run_id, skill, type, at, detail, taken}` y `{id, ts, actor, type, summary, detail}`. Se funden por `id` (gana `_state`); `fecha` ← `at`/`fecha`/`ts`, `quien` ← `by`/`quien`/`skill`/`actor`, `detalle` ← `summary — detail` | spring_petclinic (14 en el log, 0 en `_state`, 2026-09-06), eshop |

Lo que NO se acepta a propósito: un elemento cuyo `data_unit_id`/`command_id` no se puede ni
derivar. Se descarta **contando**, y el conteo es un hallazgo de `fuente: indexador`.

## 3. Reglas de derivación

1. **Derivación total por proyecto.** Reindexar borra todas las filas de ese `project_id` y las
   reescribe en una transacción. No hay actualización parcial: una fila vieja que sobrevive a un
   artefacto reescrito es una mentira silenciosa.
2. **Ancla obligatoria.** `proyectos.repo_hash_indexado` sale de `repo_hash_at_update` del artefacto
   más reciente. Si dos artefactos del mismo proyecto traen hashes distintos, gana el de
   `_state.yaml` y se escribe un hallazgo `indexador/desfase_interno`.
3. **Lo ilegible se cuenta, no se inventa.** Un YAML que no parsea deja `proyectos.legible = 0` y un
   hallazgo con el error y la línea. Las demás tablas se llenan con lo que sí parseó. Nunca se
   rellena un campo ausente con un valor plausible.
4. **Rutas relativas.** Todo `path` y `file` es relativo a `proyectos.repo_root`. La única ruta
   absoluta del índice es `repo_root`.
5. **Normalización para búsqueda.** `busqueda.texto` va en minúsculas, sin acentos, y con
   `snake_case` y `camelCase` partidos en palabras. Es lo que hace que "normaliza texto" encuentre
   `fn_normaliza_texto` y `normalizarTexto`.
5b. **Búsqueda por prefijo desde 4 letras.** Al consultar, cada término de cuatro o más letras se
   busca como prefijo (`normaliza*`). Medido el 2026-09-02 al escribir la prueba T2: con búsqueda
   exacta, "normaliza texto" encontraba `fn_normaliza_texto` en un proyecto y **no**
   `normalizar_texto` en el otro, que es justo el caso que el reuso entre proyectos existe para
   resolver. Dos equipos rara vez eligen la misma forma verbal. Por debajo de cuatro letras no se
   prefija, porque `de*` trae el índice entero. Esta regla vive en `indice_consulta.py` y cualquier
   otro consumidor debe replicarla o quedará ciego a las variantes.
6. **Sin excerpts.** Los fragmentos de código de `flows.yaml` no se indexan: no hacen falta para
   buscar y agrandan el archivo.

---

## 4. Vigencia (dos granos)

El índice dice **contra qué commit** se verificó cada proyecto, y **qué quedó en duda** dentro de él.

| Grano | Campo | Cómo se calcula |
|---|---|---|
| Proyecto | `proyectos.commits_adelante` | `git rev-list --count <repo_hash_indexado>..HEAD` |
| Proyecto | `proyectos.archivos_cambiados` / `commits_remotos` / `autores_pendientes` | con git: `git diff --name-only <ancla>..HEAD` ∪ `status --porcelain`, `rev-list --count HEAD..@{upstream}` tras `fetch` (tope 5 s), `log --format=%ae%x09%an` menos `user.email`; sin git (`ancla_tipo: arbol`): sha256 de cada archivo contra `inventory.yaml#files[].content_hash` (mismo cálculo que `nexus/tools/ancla.py --cambios`) |
| Nodo | `unidades.stale` | del `coverage_ledger.yaml`, que SENTINEL invalida |
| Nodo | `hallazgos` de fuente `drift` | los `file_drift.changed` de `drift.yaml` marcan en duda las unidades cuyo `path` coincide |

`commits_adelante > 0` no invalida el índice: lo cualifica. La app muestra "verificado contra
`<hash>`, el repositorio va N commits adelante" y ofrece `/nexus-sentinel`. Esta es la contramedida
al desfase que la prueba A midió en el piloto (41 % de citas rotas): un índice sin ancla repite ese
defecto a escala de equipo.

---

## 5. Versión del esquema

`meta.schema_version` sube cuando cambia una tabla o una columna. Historial: **1** (2026-09-02,
inicial) · **2** (2026-09-02, tabla `pasos`: sin la secuencia de cada camino no había grafo de código) ·
**3** (2026-09-03, tabla `bugs`: el registro de defectos existía en el repositorio y ninguna vista lo mostraba) · **4** (2026-09-04, tabla `decisiones`: el porqué de cada gate ya se escribía en `_state.yaml#decisions` y no lo leía nadie; sin él, saber por qué un mapa quedó con caminos en hipótesis exigía abrir un YAML de miles de líneas) · **5** (2026-09-04, tabla `simbolos`: funciones, clases y metodos parseados del codigo; sin ella, un archivo sin perfil de stack no existia para NEXUS) · **6** (2026-09-04, tabla `llamadas`: sin ella el indice decia donde esta algo pero no quien lo usa, que es la mitad del objetivo 2) · **7** (2026-09-05, columna `pasos.etiqueta`: un flujo de UI nombra sus pasos en vez de numerarlos; con `step` tipado como entero, un solo paso textual tumbaba el camino entero, 11 -> 0 en react_rw). · **11** (2026-09-10, tabla `designs`: un día entero de nexus-design + nexus-build sobre asistente-voz dejó cuatro diseños que la app no podía mostrar; los diseños son el porqué y el plan de cada función nueva, y solo existían para quien abriera `.nexus/designs/`). · **12** (2026-09-10, `huecos.comando` y `huecos.bloquea` y cinco tipos nuevos: el estado de un proyecto estaba repartido en cuatro pantallas y el arranque de sesión, y solo los huecos de conocimiento traían su comando). Si la app abre un indice cuya version no coincide con la suya, reconstruye completo en vez de migrarlo: es derivado, y reconstruir cuesta segundos. `nexus/tools/check_indice.py` verifica que la versión declarada en este
contrato, la que espera `indice_consulta.py` y la del índice presente (si lo hay) coinciden.

---

## 6. Consumidores

| Quién | Cómo | Para qué |
|---|---|---|
| NEXUS Desktop | comandos IPC sobre la base | vistas de Proyectos, atlas y reuso |
| `nexus-design` P.3b | `indice_consulta.py --buscar` | responder "¿otro proyecto ya lo tiene?" (CORE §12.5) |
| `nexus-entrypoint` | `indice_consulta.py --proyectos` | una línea de estado en el tablero |
| El architect | `indice_consulta.py` a mano | consultar sin abrir la app |
| **Cualquier sesión de Claude** (2026-09-04) | `hooks/indice_sessionstart.py` inyecta la vía al arrancar; el bloque NEXUS del `CLAUDE.md` del proyecto (Regla 0) la repite | responder "dónde está / de qué depende / qué se rompe" consultando en vez de barrer. Es el consumidor que faltaba: medido, el conocimiento no se usaba (`EVAL_promesa-de-nexus.md` §7) |

Ninguna skill abre el SQLite directamente: la única vía es `indice_consulta.py`. Es lo que hace
auditable el permiso de CORE §12.5, porque concentra en un archivo qué se puede preguntar.
