# DESIGN · Correcciones pendientes tras la verificación (fases S–X)

Nace de `EVAL_verificacion-correcciones.md` (cierre del 2026-09-05): dos repos corridos desde
cero con las fases I–R aplicadas, 7 de 10 fases cumplen, cero regresiones, y quedan seis
defectos abiertos. Continúa la numeración de `DESIGN_cobertura-correcciones.md` (que terminó
en R). **Nada de esto está hecho**: es el plan para hacerlo, con los archivos exactos, para
confirmar antes de tocar.

## 1. Lo pendiente, con su causa leída en el código (no supuesta)

| Defecto | Causa exacta | Dónde |
|---|---|---|
| VER-spring_rw-003 / VER-react_rw-002 (instrumento, **crítico**) | `esconder_nexus()` renombra dentro del repo (`.nexus` → `.nexus_banco_oculto`); un modelo con Glob/Grep/Read lo encuentra igual. 10 de 24 corridas A/C leyeron el contenido real | `banco_promesa.py:163-178` |
| VER-spring_rw-001 (fase P, mitad 1) | Se agregó `path_signals` al DATO (`sql.yaml`) pero el ALGORITMO que confirma un perfil `base` sigue contando solo archivos por extensión, y ningún documento le dice a la skill que lea esa clave | `stack_profile.contract.md:285-286` (regla 3, `base`); §2 línea 58 (schema sin la clave); `nexus-inventory/SKILL.md:297-298`; `CORE.md` §20.3 |
| VER-react_rw-003 (fase P, mitad 2) | La Regla 0 vive en dos lugares. Se corrigió el hook (`que_tiene()`), no la plantilla que prepare escribe en el `CLAUDE.md` del repo, que sigue ofreciendo `DATA:` sin datos y sin `--usos`. `check_routing.py` solo mira el encabezado | `nexus-prepare/SKILL.md:505-508`; `check_routing.py:79-83` |
| VER-spring_rw-002 (fase Q inconsistente) | El bloque de validación dice «comando y salida van en el objective_check», pero **no es un `rule:` de la lista declarada** (`objective_check:` línea 54) ni una fila de la Tarjeta (445-450). Es prosa al lado de la lista: react_rw la reportó 5/5, spring_rw 0/5 | `nexus-inventory/SKILL.md:54, 415-425, 445-450` y las otras 4 skills |
| VER-react_rw-001 (app) | `Paso.step: Option<i64>` no deserializa `"componentWillMount"`; un `Paso` malo tumba el `Vec<Paso>` y con él el `Camino` entero: 11 → 0. La fase J lo detectó y reportó (eso sí funciona) | `lectura.rs:263`; `escritura.rs:161` (`s.step.unwrap_or(i+1)`); `esquema.rs:44-46` (`pasos` sin columna para la etiqueta) |
| Q30/Q33: el índice sale caro en linaje | Hipótesis (el banco no guarda la salida de las herramientas, así que no se puede confirmar): brazo B reintentó `--buscar "articles"` 4 veces porque la respuesta traía 54 coincidencias y ninguna de clase `dato`, sin decir que el proyecto **no tiene** datos modelados | `indice_consulta.py:180-189` (la salida de `--buscar`); `banco_promesa.py` (descarta los `tool_result` del stream) |

Un patrón atraviesa cuatro de los seis: **se corrigió una copia y no la otra** (dato sin
algoritmo, hook sin plantilla, prosa sin `rule:`). Es la misma clase que B37 del manifiesto de
acoplamiento nombra para los perfiles. Donde se pueda, la corrección deja UNA fuente y un gate
que la cruce, no dos copias sincronizadas a mano.

## 2. Decisiones

1. **El instrumento va primero.** Ninguna medición posterior vale si el brazo "sin
   conocimiento" puede leer el conocimiento. Es costo 0 en modelo y desbloquea todo lo demás.
2. **La fase P se termina donde vive el algoritmo**, no donde vive el dato: el contrato. Y se
   agrega el gate que faltaba: un perfil no puede declarar una clave de `detection` que el
   contrato no conoce.
3. **La Regla 0 pasa a tener una sola fuente.** Un script la genera para el proyecto; el hook
   y prepare lo llaman. Se elimina la clase, no el caso.
4. **La validación mecánica es un `rule:`**, con su fila en la Tarjeta, y el check B60 exige
   la regla, no la prosa.
5. **`Paso.step` acepta entero o texto** y la etiqueta se guarda: schema v7. Perder el texto
   sería "resolver" el defecto tirando el dato que un flujo de UI sí trae.
6. **El umbral «spring_rw ≥ 40 comandos» de la fase I no se persigue.** 37/37 consistentes
   productor-almacén es lo que la fase I prometía arreglar; el 40 era aspiracional y el conteo
   varía entre corridas del modelo. Se documenta, no se corrige.

## 3. Fases

### Fase S · El instrumento esconde de verdad, y se audita solo (repo: banco) · costo en modelo: 0

**Causa comprobada:** `banco_promesa.py:163-178`, renombrado dentro del repo.

1. `esconder_nexus(repo)`: mover `.nexus`, `.nexus_preview`, `CLAUDE.md`, `CLAUDE.local.md` a
   `%LOCALAPPDATA%/Temp/claude_banco_oculto/<sujeto>/` — **fuera del árbol del repo** —, no
   renombrar. `restaurar()` los devuelve con la misma tolerancia de hoy (lo que un hook creó
   mientras tanto se funde adentro, nada se pisa). El `find_nexus(cwd)` del hook ya no
   encuentra nada (medido: en brazo C nunca disparó con la carpeta renombrada; fuera del repo,
   menos).
2. **Auto-auditoría por corrida.** Cada JSON de salida gana `contaminacion: {toco_oculto,
   rutas, cita_artefacto}` calculado por el script: cualquier herramienta cuya ruta o comando
   nombre la carpeta temporal, `.nexus`, `_state.yaml`, `audit.yaml`, `_decision_log.yaml` o
   `bitacora.md`, o una respuesta que los cite. Hoy esto se descubrió a mano leyendo 36 JSON;
   el banco tiene que decirlo él.
3. **Guardar la salida de las herramientas.** El stream ya trae los `tool_result`; el script
   los descarta. Se guarda un resumen (primeros 300 caracteres) por llamada. Sin esto la
   pregunta «¿por qué B reintentó 4 veces?» no tiene respuesta, y la fase X queda en hipótesis.

4. **S.4, hallado al ejecutar S.3:** el banco corría `claude -p` sin `--permission-mode`, y toda
   llamada de Bash a `indice_consulta.py` en brazo B volvía con «requires approval» (3/3 en Q30).
   B nunca pudo usar el índice. Los tres brazos pasan a `bypassPermissions`; escritura sigue
   prohibida por `--disallowedTools` y por el prompt.

**Falsación:** repetir Q28/Q29 (spring_rw) y Q31/Q32 (react_rw) en brazos A y C — las 8
corridas que hoy están contaminadas — y que `contaminacion.toco_oculto` sea `false` en las 8.
Además, un `claude -p "git status"` en brazo A durante la ventana no debe listar nada de NEXUS
(hoy lista `.nexus_banco_oculto/` como sin trackear, y así lo encontraba el modelo).

**Archivos:** `Nexus_bancos/_nexus_run_scripts/banco_promesa.py`.

### Fase T · La fase P completa: el algoritmo lee la señal de ruta (repo: framework) · costo: ~3 USD

**Causa comprobada:** `stack_profile.contract.md:285-286` cuenta archivos por extensión; la
clave `path_signals` no existe en el schema (§2) ni en la regla (§4); `nexus-inventory` Paso 3
la ignora porque sigue el contrato.

1. `stack_profile.contract.md` §2 (tras la línea 58): declarar `path_signals: [<fragmento de
   ruta>…]` y `path_signals_min_files: <int>` (v3, solo `base` sin `manifest_files`).
2. `stack_profile.contract.md` §4 regla 3, `base`: «confirma por presencia de al menos
   `min_files` archivos de sus `language_extensions`, **o** de al menos `path_signals_min_files`
   (default 1) de esos archivos cuya ruta relativa contiene alguno de `path_signals`. En el
   segundo caso `matched_in` es el directorio que contiene la señal». §7 tabla: la fila `sql`
   pasa a decir «presencia (`min_files`) o señal de ruta (`path_signals`)».
3. `skills/nexus-inventory/SKILL.md` Paso 3 (línea 297-298): «ambas listas vacías confirman por
   presencia (`min_files`) o por señal de ruta (`path_signals`, contrato §4 regla 3)».
4. `nexus/CORE.md` §20.3: una frase — los lenguajes sin manifest confirman por presencia de
   archivos o por señal de ruta (contrato §4). Lo exige B37.
5. `nexus/stack_profiles/sql.yaml`: ya tiene la clave; agregar `liquibase/` si falta y dejar
   el comentario apuntando a la regla del contrato, no a un EVAL.
6. **Gate nuevo**, `nexus/tools/check_perfiles.py`: por cada `stack_profiles/*.yaml`, toda clave
   bajo `detection:` debe estar declarada en el §2 del contrato. Hoy da ROJO (`path_signals`
   sin declarar) — esa es su falsación en frío — y VERDE tras T.1. Se cablea en el pre-commit
   junto a los demás checks, y `framework_coupling.md` B37 gana la columna «check mecánico».
   `acoplamiento_verificadores.yaml`: `B37: {verifica: check_perfiles.py}`.

**Falsación con modelo (la única corrida cara del DESIGN):** `/nexus-inventory` + `/nexus-discover` +
`/nexus-map` (MAP exige el handoff de DISCOVER: `failure_gate discover_not_done`; sin discover se
detiene, medido el 2026-09-05 en la primera corrida de esta falsación) sobre spring_rw → `stack_profiles_applied: [sql]` y ≥ 7 unidades de datos en
`operational_map.yaml`; `--indexar spring_rw` → `datos ≥ 7`; `--tabla spring_rw DATA:articles`
responde con `written_by`/`read_by`. Y la prueba de valor que hoy falla: repetir Q30 con los
3 brazos — B debe usar `--tabla`/`--impacto` en ≤ 2 llamadas y costar menos que A (hoy 2,5×).

**Archivos:** `nexus/stack_profile.contract.md`, `skills/nexus-inventory/SKILL.md`,
`nexus/CORE.md` (§20.3), `nexus/stack_profiles/sql.yaml`, `nexus/tools/check_perfiles.py`
(nuevo), `nexus/framework_coupling.md` (B37), `nexus/acoplamiento_verificadores.yaml`,
`nexus/tools/check-consistency.py` o el pre-commit (cableado).

### Fase U · La Regla 0 tiene una sola fuente (repo: framework) · costo: 0

**Causa comprobada:** `nexus-prepare/SKILL.md:505-508` ofrece `DATA:` sin condición y no
ofrece `--usos`; el hook ya decide por conteos. Dos copias, una corregida.

1. `nexus/tools/regla_cero.py <project_id>`: emite el bloque «### Regla 0» completo leyendo el
   índice (misma `que_tiene()` del hook, que se mueve acá): `--buscar` y `--huecos` siempre;
   `--usos`/`--simbolo` si hay símbolos; `--tabla`/`--impacto DATA:` si hay datos; si el
   proyecto no está indexado, la versión genérica con la nota «indexa con `app.exe --indexar`».
2. `hooks/indice_sessionstart.py`: `texto()` llama al script en vez de armar el bloque.
3. `skills/nexus-prepare/SKILL.md` 505-508: la plantilla deja el bloque fijo y pone `{REGLA_0}`,
   que prepare llena ejecutando `regla_cero.py {PROJECT_ID}` **después** de indexar (hoy
   prepare escribe el CLAUDE.md antes de que exista el índice; si el índice no está, va la
   versión genérica y la Tarjeta lo declara).
4. `nexus/tools/check_routing.py:79-83`: además del encabezado, exige que la plantilla use
   `{REGLA_0}` y que `regla_cero.py` exista; y un test (`nexus/tools/tests/test_regla_cero.py`)
   con dos fixtures de SQLite: proyecto con símbolos y sin datos → hay `--usos`, no hay `DATA:`;
   con datos → hay `DATA:`.
5. `framework_coupling.md`: fila nueva B62 «la Regla 0 se genera en un solo lugar; el hook y
   prepare la llaman» con verificador `test_regla_cero.py` + `check_routing.py`.

**Falsación:** `regla_cero.py react_rw` muestra `--usos` y ningún `DATA:`; `regla_cero.py
spring_rw` tras T muestra `DATA:articles`; el `CLAUDE.md` que prepare escribe en la corrida de
falsación de T trae el bloque generado, no la plantilla. `check_routing` ROJO con la plantilla
vieja, VERDE con la nueva.

**Archivos:** `nexus/tools/regla_cero.py` (nuevo), `nexus/tools/tests/test_regla_cero.py`
(nuevo), `hooks/indice_sessionstart.py`, `skills/nexus-prepare/SKILL.md`,
`nexus/tools/check_routing.py`, `nexus/framework_coupling.md`, `nexus/acoplamiento_verificadores.yaml`,
`nexus/tools/tests/test_indice_sessionstart.py` (si el refactor lo mueve).

### Fase V · La validación mecánica es un `rule:` (repo: framework) · costo: 0

**Causa comprobada:** la instrucción es prosa junto a la lista `objective_check:` y no tiene fila
en la Tarjeta; se cumple cuando el modelo se acuerda (react_rw 5/5, spring_rw 0/5).

1. En las 5 skills (inventory, discover, map, extract, audit): agregar a `objective_check:` la
   regla `artifact_validates_mechanically` — «`validar_artefacto.py <ruta>.tmp --tipo <tipo>`
   devuelve 0; el comando y su primera línea de salida se transcriben» — y su fila fija en la
   plantilla de la Tarjeta (`✓ artifact_validates_mechanically  validar_artefacto.py -> ok`).
   El bloque de prosa de hoy se reduce a la referencia a la regla.
2. `nexus/tools/check_validacion.py` (B60): además de la llamada, exige la regla en la lista
   `objective_check:` y la fila en la Tarjeta, en las 5. Falsación en frío: ROJO hoy, VERDE
   después.
3. Revisar si `check-consistency.py` valida los nombres de `objective_check` contra algún
   contrato (`*.contract.md` §objective_check) y, si lo hace, agregar la regla ahí también —
   se decide leyendo el check, no adivinando.

**Falsación:** `check_validacion` ROJO→VERDE; y en la corrida de falsación de T (inventory +
map en spring_rw) la bitácora trae la fila en 2/2 tarjetas. Las otras 3 skills quedan
verificadas por el check, no en vivo — se declara así.

**Archivos:** `skills/nexus-{inventory,discover,map,extract,audit}/SKILL.md`,
`nexus/tools/check_validacion.py`, posiblemente `nexus/tools/check-consistency.py` y los
`*.contract.md` de los 5 artefactos.

### Fase W · `Paso.step` acepta entero o texto (repo: app) · costo: 0

**Causa comprobada:** `lectura.rs:263` `step: Option<i64>`; react_rw escribe el nombre del
evento (`"componentWillMount"`, `"HOME_PAGE_LOADED"`). `escritura.rs:161` usa
`s.step.unwrap_or(i+1)` como `orden`.

1. `lectura.rs`: `step` pasa a un enum `#[serde(untagged)] PasoStep { Entero(i64), Texto(String) }`
   con `orden(&self, i) -> i64` (el entero, o la posición `i+1`) y `etiqueta(&self) -> Option<&str>`.
   Mismo patrón que `Comando.route` en la fase I.
2. `esquema.rs`: columna `etiqueta TEXT` en `pasos`; `SCHEMA_VERSION` 6 → 7 (la migración que
   `I6_version_esquema` / `I6b_no_degrada` ya vigilan). `escritura.rs:151-161`: escribe
   `orden` y `etiqueta`.
3. `nexus/indice.contract.md` §2.2: fila `paths[].sequence[].step` — entero (orden) o texto
   (etiqueta del paso), medido en react_rw. `nexus/tools/check_validacion.py` `FORMAS`:
   `("step", "Paso")`.
4. `bench/bench_indice.py`: `I11_paso_texto` con un `operational_map.yaml` de dos caminos con
   `step` textual → 2 caminos, sus pasos con `etiqueta`, y **ningún** hallazgo `LECTURA-VACIA`.
   ROJO contra el binario actual (0 caminos + hallazgo), VERDE tras W.
5. Sugerencia fuera de alcance (no se hace acá): que Mapa/Grafo de la app muestren `etiqueta`
   cuando exista; hoy nada la lee.

**Falsación:** I11 ROJO→VERDE; `--indexar react_rw` → `caminos 11`, sin `LECTURA-VACIA`;
`probar_atlas.py react_rw` → Mapa deja de decir «0 caminos» en los 9 comandos.

**Archivos:** `src-tauri/src/indice/{lectura,escritura,esquema}.rs`, `bench/bench_indice.py`,
`nexus/indice.contract.md`, `nexus/tools/check_validacion.py`.

### Fase X · `--buscar` dice qué clases tiene el proyecto (repo: framework) · costo: 0 · condicionada a S.3

**Hipótesis** (se confirma o descarta con la salida de herramientas que S.3 empieza a guardar):
B reintentó porque el resultado no decía «este proyecto no tiene unidades de datos».

1. `indice_consulta.py` `--buscar`: por proyecto, `clases: {unidad, simbolo, regla, dato, …}`
   además del total; y si la consulta parece una tabla (una palabra, sin coincidencias `dato` en
   un proyecto con `datos = 0`), un `aviso` explícito: «este proyecto no tiene unidades de datos
   modeladas; para linaje ir al código». `test_indice_consulta.py`: un caso por cada rama.
2. Si S.3 muestra que la causa fue otra (p. ej. el comando fallaba en la shell del modelo), esta
   fase se reescribe con esa causa, no se ejecuta como está.

**Falsación:** Q30 B tras T y X: ≤ 1 llamada a `--buscar` antes de `--tabla`.

**Archivos:** `nexus/tools/indice_consulta.py`, `nexus/tools/tests/test_indice_consulta.py`.

## 4. Lo que este DESIGN NO hace

- No persigue el umbral de 40 comandos de la fase I (decisión 6).
- No corrige el desfase menor de que el modelo *note* que hay algo escondido: al moverlo fuera
  del repo (S.1) desaparece de `git status` y con eso la señal.
- No toca hooks fuera de `indice_sessionstart.py`, ni instaladores, ni `nexus-health`.
- No re-mide las 12 preguntas viejas del banco original (Q1-Q18): la fuga del instrumento las
  pone en duda, pero repetirlas es una decisión de presupuesto del architect, no de este plan.

## 5. Orden, costo y qué se mide al final

```
S (instrumento, 0 USD)  →  W (app, 0)  →  V (skills, 0)  →  T (contrato + 1 corrida, ~3 USD)
→  U (Regla 0, 0)  →  X (si S.3 la confirma, 0)  →  re-medir: las 8 corridas contaminadas
   + Q30/Q33 con los 3 brazos (~30 corridas, ~5 USD)
```

Total estimado: **~8 USD y una sesión.** Cada fase se falsa en frío antes de tocar código
(ROJO) y después (VERDE), y ninguna se da por hecha sin su verificador en el pre-commit o en
`bench_indice`. Al cerrar, `EVAL_verificacion-correcciones.md` gana una sección «Tras S–X» con
la misma tabla de veredicto, y recién con eso se decide sobre G/H de
`DESIGN_conocimiento-consultable.md`.
