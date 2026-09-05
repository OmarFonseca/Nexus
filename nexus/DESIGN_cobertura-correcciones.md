# DESIGN · Correcciones tras la cobertura universal

```yaml
design_id: DESIGN-20260905-cobertura-correcciones
status: approved_for_execution
fuente: nexus/EVAL_cobertura-universal.md (5 proyectos: microdemo, agentes, react_rw, spring_rw, jaffle)
precede_a: fases G y H de DESIGN_conocimiento-consultable.md (pospuestas hasta cerrar este plan)
regla: cada fase se mide sobre AL MENOS uno de los 5 proyectos que la disparo, antes de darse por cerrada
```

## 1. Diagnóstico, medido (no repetido aquí en detalle: ver EVAL §consolidación)

Cinco proyectos, cinco arquitecturas sin perfil salvo una (jaffle, el control). 17 defectos
registrados, agrupados en 7 familias. Dos son sistémicas al 100% (aparecen en los 5 proyectos),
una es sistémica y es la más grave del plan porque destruyó conocimiento ya bien modelado, no
solo conocimiento que faltaba modelar.

| # | Familia | Alcance medido | Gravedad |
|---|---|---|---|
| 1 | `registry_of_projects.yaml` requerido para indexar | 5/5 proyectos | baja (rodeo simple) |
| 2 | Perdida muda por esquema (struct rígida vs forma real de MAP) | 3 variantes de campo, 61 unidades perdidas | **crítica** |
| 3 | La consulta no invoca el índice | 5/5 proyectos, 0/15 preguntas al 3-de-3 | media-alta |
| 4 | Desborde visual sistémico (pill de verificación) | 5/5 proyectos de este plan | baja |
| 5 | Fallos transitorios no reproducibles en la app | 2/5 proyectos | baja, sin evidencia suficiente |
| 6 | Datos falla con y sin perfil | 3/5 proyectos (combinada con #2) | alta |
| 7 | Credencial cacheada del banco sin revalidar | recurrió 3 veces en la sesión | media (afecta solo la medición, no NEXUS) |
| — | Reuso cross-proyecto no se demuestra (`--buscar`) | 1 medición, ataca la promesa central | alta |

## 2. Decisiones

- **D1.** La familia 2 se corrige con un mecanismo genérico, no parcheando campo por campo.
  Cada vez que apareció (`command_id` en eshop, `route` en react_rw, `written_by`/`read_by` en
  jaffle) fue un campo *distinto*; parchear el próximo caso particular deja el problema abierto
  para el campo número cuatro. La corrección tiene que atacar la CLASE del problema: una
  struct Rust que exige un tipo único para un campo que el modelo cognitivo de MAP escribe en
  formas legítimamente distintas según el contexto.
- **D2.** El detector genérico de pérdida (EVAL §15 de la sesión anterior) se extiende para
  atrapar pérdida PARCIAL, no solo total. Es un cambio de una comparación (`== 0`) a dos
  (`aplanar().len()` vs `lista::<T>().len()`, y declarar hallazgo si difieren).
- **D3.** No se agregan perfiles de stack nuevos en este DESIGN. Los cinco proyectos midieron
  que la ausencia de perfil degrada la clasificación fina (residuo a nivel inventario) pero
  **no** impide un mapeo correcto por cognición (microdemo, agentes, react_rw, spring_rw lo
  demostraron). Agregar perfiles es trabajo real pero no es lo que esta corrida encontró como
  bloqueante — es una mejora incremental que se prioriza aparte, no aquí.
- **D4.** La familia 3 (consulta no invoca) no se resuelve forzando la invocación: forzar un
  paso que no aporta valor en un repo de 45 archivos sería peor que el problema. Se investiga
  si la Regla 0 puede condicionar la recomendación al tamaño del repo, sin prometer una solución
  todavía — es un `## Supuestos abiertos`, no una fase.
- **D5.** La familia 7 (credencial del banco) se corrige porque el banco es una herramienta que
  el propio framework sigue necesitando para medir fases futuras (H). No corregirla vuelve a
  costar tiempo la próxima vez que se use.
- **D6.** COB-reuso-001 se investiga con una medición más amplia antes de tocar código: una
  sola búsqueda no alcanza para diagnosticar si el problema es el ranking de FTS5, el límite de
  resultados, o ambos.

## 3. Fases (revisadas el 2026-09-05 con las causas COMPROBADAS: EVAL, «Comprobación de causas»)

Cada fase nombra el archivo y la línea que se toca, el cambio, y la falsación que lo prueba.
Ninguna fase corre el modelo (salvo la falsación de P, ~2 USD): todas se verifican contra
artefactos que ya existen en disco.

### Fase I · Pérdida muda por esquema (repo: app) · costo en modelo: 0 · **HECHA 2026-09-05** (`6be67ec`; react_rw 9, jaffle 5, calitp 817)

**Causa comprobada (C1):** `lectura.rs:174` `Comando.route: Option<String>` rechaza el objeto
`{method, path}`; `lectura.rs:247-248` `UnidadDato.written_by/read_by: Vec<Arista>` rechazan el
string plano que escribe el perfil `dbt`. `flexible::lista` tira el elemento entero.

1. `Comando.route` pasa a un tipo tolerante: string **o** `{method, path}` (enum `untagged` en
   `flexible.rs`, con accesor `ruta_texto()` que devuelve `"METHOD PATH"` en ambos casos).
   `Comando::id()` deriva de ese accesor.
2. `Arista` acepta string **o** objeto (enum `untagged` `AristaOTexto`): el string se interpreta
   como `file` si parece ruta, como `source_unit` si empieza por `DATA:`.
3. Todo campo que ya apareció en dos formas en artefactos reales (`command_id`/`id`,
   `kind`/`command_kind`, `finding_id`/`id`, `title`/`summary`, `route`, `written_by`/`read_by`,
   `data_units` lista/dict) queda listado en `indice.contract.md` como «formas aceptadas».

**Falsación:** `--indexar react_rw` da comandos 9 (hoy 1); `--indexar jaffle` da datos 5 (hoy
0); `--indexar calitp` da datos 817 (hoy 0). `bench_indice.py` gana un fixture por forma: rojo
con el binario actual, verde con el corregido.

### Fase J · El detector de pérdida ve lo parcial (repo: app) · costo: 0

**Causa comprobada:** el detector de EVAL §15 compara `extraidas == 0`; en react_rw sobrevivió
1 de 9 y no disparó.

1. En `mod.rs`, junto a `en_artefacto > 0 && extraidas == 0`, la condición
   `extraidas < en_artefacto` también genera hallazgo `fuente: indexador` («N en el artefacto,
   M extraídos»; `high` si M = 0, `medium` si 0 < M < N).
2. Colecciones vigiladas: además de `commands`/`paths`/`data_units`, `findings` y `flows`.

**Falsación:** fixture con 5 comandos, 2 con `route` de tipo inválido a propósito, produce el
hallazgo «5 en el artefacto, 3 extraídos».

### Fase K · El banco no se rompe por una credencial vieja (repo: banco) · costo: 0 · **HECHA 2026-09-05** (dentro del paso 1, con brazo C y CLAUDE.md oculto)

**Causa comprobada (C10):** `banco_promesa.py:88` copia una sola vez, sin mirar `expiresAt`.

1. Antes de cada corrida del brazo A: si la copia está vencida, es `0`, o difiere de la viva,
   recopiar.

**Falsación:** con `expiresAt: 0` puesto a mano en la copia, una pregunta del brazo A responde
en vez de fallar con el error de sesión expirada.

### Fase L · Reuso cross-proyecto (repo: framework) · costo: 0

**Causa comprobada (C3):** `indice_consulta.py:150` ordena por `rank` con un solo límite
global, sin agrupar por proyecto.

1. `--buscar` devuelve siempre un resumen `proyectos: {id: n_hits}` con todos los proyectos que
   tuvieron coincidencias, aunque la lista esté recortada (un `GROUP BY project_id` aparte).
2. Opción `--por-proyecto N`: los N mejores de cada proyecto. El default no cambia; el resumen
   de 1 es la medición que D6 pedía antes de tocar el ranking.

**Falsación:** `--buscar JWT` muestra en `proyectos` a agents_template, spring_rw y react_rw.

### Fase M · `--indexar` no falla en silencio (repo: app) · costo: 0

1. `reindexar(Some(filtro))` sin coincidencias devuelve `error` con el filtro y la instrucción
   de darlo de alta, en vez de `proyectos_indexados: 0` mudo.

**Falsación:** un filtro inexistente devuelve el mensaje; `bench_indice.py` gana un caso.

### Fase N · El grafo de llamadas de Java (repo: app) · costo: 0 · **HECHA 2026-09-05** (`59a47dd`; 1.170 llamadas Java en spring_rw, `--usos` 4)

**Causa comprobada (C4):** `simbolos/mod.rs:168-173` `nombre_llamado()` solo lee los campos
`function` y `callee`; tree-sitter-java expone `name`. Medido: **0 aristas `llama` en todos
los archivos `.java` de la máquina** (113 archivos Java indexados solo en spring_rw).

1. `nombre_llamado()` prueba en orden `function`, `callee`, `name`, `method` (Ruby). El destino
   sigue siendo el último segmento; el receptor (`object`) se guarda en un campo opcional
   `receptor` de `Llamada` para que `--usos` pueda desambiguar después.

**Falsación:** `--usos spring_rw findUserFeedWithCursor` da 4 llamadores en
`ArticleDatafetcher.java` (hoy 0); `llama` en `.java` > 0 en spring_rw y microdemo.
`bench_indice.py` gana un fixture Java de tres líneas.

### Fase O · Identidad y ciclo de vida del proyecto en el índice (repo: app) · costo: 0 · NUEVA

**Causas comprobadas (C7, C8):** `mod.rs:47` prefiere `_state.yaml#project_id` sobre el
registry, y nada borra las filas de un proyecto que salió del registry.

1. Manda el id del registry; si difiere del de `_state.yaml`, hallazgo «id del registry
   distinto del de _state.yaml», sin pisar filas.
2. Al final de un reindex completo se borran las filas de todo `project_id` ausente del
   registry, con el conteo en `hallazgos`.

**Falsación:** dos copias del mismo `.nexus/` bajo ids distintos dan dos filas; quitar una del
registry y reindexar la hace desaparecer.

### Fase P · Datos sin perfil, y la Regla 0 con las herramientas correctas (repo: framework) · costo: ~2 USD · NUEVA

**Causas comprobadas (C5, C2):** `stack_profiles/sql.yaml:29` `min_files: 3` excluye a todo
backend con una sola migración; la Regla 0 del hook solo ofrece comandos de tablas.

1. `sql.yaml`: además de `min_files`, la señal de ruta (`db/migration/`, `migrations/`,
   `flyway`, `liquibase`, `alembic`) basta con un solo archivo.
2. `hooks/indice_sessionstart.py`: la Regla 0 lista `--usos` y `--simbolo` para preguntas de
   código, y muestra los ejemplos `DATA:` solo si el proyecto tiene unidades de datos en el
   índice (un `count(*)` más al mismo SQLite).

**Falsación:** `/nexus-inventory` + `/nexus-map` sobre spring_rw dan 7 o más unidades de datos
(única corrida de modelo del DESIGN); el hook sobre react_rw muestra `--usos` y no `DATA:`.

### Fase Q · La validación de artefactos se ejecuta, no se lee (repo: framework) · costo: 0 · NUEVA

**Causa comprobada (C6):** `nexus-inventory` 4.2 prescribe «validar» sin herramienta.

1. `nexus/tools/validar_artefacto.py <ruta>`: parsea el YAML, verifica `schema_version` y
   `artifact_type`, sale con código distinto de 0 si falla. Las cinco skills del pipeline lo
   invocan como paso mecánico del `objective_check` antes del `rename`, y comando y salida
   quedan en la Tarjeta.

**Falsación:** el `inventory.yaml` de agentes tal como quedó da código distinto de 0 con la
línea del error.

### Fase R · Cosmético: la etiqueta que se sale (repo: app) · costo: 0 · NUEVA

**Causa comprobada (C9):** `app.css:76` `.pill { white-space: nowrap }`.

1. En Mapa y Flujos la etiqueta larga usa texto corto («verificado») con `title` completo, o
   admite `white-space: normal` dentro de esas dos listas.

**Falsación:** `bench/probar_atlas.py` en los 5 proyectos da 0 desbordes.

## 4. Lo que este DESIGN NO hace

- No agrega perfiles de stack nuevos (Go, Kotlin, Rust, GraphQL, crewAI) — es una mejora real,
  distinta, y se prioriza aparte de esta corrección.
- No corrige el desborde visual (familia 4): cosmético, se agenda como tarea de bajo costo sin
  fase propia.
- No fuerza que la consulta invoque el índice siempre (familia 3): abierto como supuesto, no
  como fase, hasta decidir si el criterio debe depender del tamaño del repo.
- No re-corre el pipeline completo de los 5 proyectos: las fases I y J se falsan contra los
  artefactos que ya existen en disco.

## 5. Orden de ejecución y relación con las fases G/H pendientes

Orden por conocimiento recuperado: **I** (61 unidades del plan más 817 de calitp), **N** (todo
el grafo de llamadas de Java), **J, O, M** en la app; **P, Q, L, K** en framework y banco;
**R** al final. Todas costo 0 en modelo salvo la falsación de P (~2 USD). Con eso cerrado: retomar **fase G** (sanear los 3 artefactos no
parseables y 6 con codificación rota, ya conocidos antes de este plan) y **fase H** (medir con
Sonnet/Opus/Haiku), esta vez sobre una versión de NEXUS donde las familias 1 y 2 ya no
contaminan la medición.
