# EVAL · Cobertura universal (PLAN_cobertura-universal.md)

Registro de la ejecución. No se corrige nada aquí; cada hallazgo se documenta y se sigue.
Formato de defecto y reglas de veredicto: ver el plan, §5 y §7.

```yaml
version_bajo_prueba:
  framework_commit: 69c7b27
  app_commit: 9a0155c
  core_version: "1.29.0"
  binario_usado: "C:/Proyectos_MOFV/nexus-desktop/src-tauri/target/release/app.exe"
  nota: "no el .msi instalado en Program Files: reinstalar exige elevacion que este entorno no
         tiene (ver plan §3). El binario local ya contiene las correcciones de la sesion previa,
         verificado por bytes crudos (comandos_sin_camino presente)."
sanidad_previa: "check_indice, check_lexico, check-consistency, check_gates, check_routing,
                 test_indice_consulta, bench_indice — los seis en VERDE antes del primer proyecto"
```

### Nota operativa (no es un defecto de NEXUS): limite de sesion de Claude Code

Corrida 1 sobre react_rw se detuvo a los 18,8 min / 4,45 USD con "You've hit your session
limit — resets 12am (America/Mexico_City)", en medio de nexus-extract (escribiendo
flows.yaml). Es un limite de cuenta de Claude Code, no un fallo de NEXUS ni del pipeline.
Se espero al reset (~00:01 hora local) y se relanzo con exito. Documentado aqui solo para
que el costo total de react_rw se lea correctamente (dos corridas, como en microdemo).

### COB-react_rw-001

```yaml
proyecto: react_rw
capa: indice
etapa: "app.exe --indexar (P4)"
sintoma: "operational_map.yaml tiene 9 comandos; el indice solo guardo 1 (comandos=1, caminos=0)"
evidencia: |
  El unico comando que sobrevivio (`app_bootstrap`) es el UNICO de los 9 que NO tiene campo
  `route`. Los otros 8 tienen:
    route:
      method: "Route exact"
      path: "/"
  es decir, un OBJETO ANIDADO {method, path}. La struct `Comando` en lectura.rs:174 declara
  `pub route: Option<String>` -- espera un STRING plano, no un mapping. serde_yaml falla el
  tipo para esos 8 elementos de la lista y los DESCARTA en silencio (no hay hallazgo de
  `fuente: indexador` para esto, a diferencia de COB-microdemo-001/T-30, porque el detector
  generico de EVAL S15 cuenta "coleccion con N entradas y 0 extraidas", y aqui 1/9 SI se
  extrajo -- el detector no dispara con perdida PARCIAL, solo con perdida TOTAL).
  Ademas el campo del identificador es `id` en este artefacto (no `command_id` como en otros
  proyectos): otra variante de esquema mas para la misma familia.
productor_vs_almacen: "comandos: 9 en el artefacto, 1 en la base (89% de perdida); caminos: 0
  (dependen de comandos, tambien se pierden en cascada)"
severidad: alta
familia: perdida_muda
familia_conocida: "T-30 (nadie cruza lo que el pipeline escribe contra lo que el indexador
  lee); MISMA familia que COB-microdemo (command_id) pero un campo distinto (route anidado)"
bloqueante: no
corregido: no
```

**Consecuencia para el detector generico de EVAL S15**: el detector solo atrapa perdida TOTAL
(coleccion con entradas, 0 extraidas). Esta es la primera vez que el plan mide una **perdida
PARCIAL** (1 de 9 sobrevive) y confirma que el detector generico tiene un punto ciego real: no
alcanza a ver que "extraidas > 0 pero << que las del artefacto" tambien es sospechoso. Vale la
pena anotarlo para el DESIGN de correccion (S9 del plan).

### COB-spring_rw-001

```yaml
proyecto: spring_rw
capa: artefacto
etapa: "nexus-map (P3)"
sintoma: "0 unidades de datos para un repo con 7 tablas SQL reales, explicitas, en un unico
  archivo de migracion trivial de leer"
evidencia: |
  `src/main/resources/db/migration/V1__create_tables.sql` tiene 7 `create table` sin
  ambiguedad (users, articles, article_favorites, follows, tags, article_tags, comments).
  `operational_map.yaml` NI SIQUIERA TIENE la clave `data_units` (no es una lista vacia, la
  clave esta ausente del esquema completo). `project.yaml` (capa de identidad) SI reconoce que
  hay una base de datos ("manifest + .../V1__create_tables.sql presente", confidence INFERIDA,
  evidence con archivo:linea) -- el reconocimiento paso por DISCOVER pero nunca llego a MAP.
  A diferencia de microdemo (3 backends intercambiables, un caso genuinamente dificil), aqui
  el esquema es un solo archivo SQL de 50 lineas sin ninguna ambiguedad: es el caso MAS FACIL
  de "documentar todo" en materia de datos que el plan ha medido, y es el que peor salio.
productor_vs_almacen: "n/a (el artefacto nunca produjo la coleccion)"
severidad: alta
familia: sin_perfil
familia_conocida: "microdemo Datos=NO, mismo sintoma con causa mas grave (aqui no habia
  ambiguedad que justifique el 0)"
bloqueante: no
corregido: no
```

### COB-spring_rw-002 (inconsistencia de esquema, no perdida de datos)

```yaml
proyecto: spring_rw
capa: artefacto
etapa: "nexus-map, representacion de caminos (P4)"
sintoma: "el indice muestra caminos=0 para un mapa que declara paths_total: 100"
evidencia: "el propio artefacto lo explica: `paths_note: 'MAP documenta paths a nivel de
  outcome (breadth-first, shallow) dentro de cada comando (arriba, outcomes[]); el trazado
  profundo por branch queda para EXTRACT'`. No hay una lista `paths: [...]` con objetos
  (path_id/command_id/sequence) como en otros proyectos -- solo un conteo `paths_total: 100`
  sin datos estructurados detras. El indexador refleja correctamente que no hay NADA que
  extraer (no es una perdida: no hay objetos que perder)."
productor_vs_almacen: "caminos: artefacto declara un TOTAL (100) sin lista de objetos; indice 0"
severidad: baja
familia: otra   # inconsistencia de representacion entre corridas de la misma skill, no un bug de lectura
familia_conocida: "misma raiz que T-30: el esquema de MAP no es estable entre corridas"
bloqueante: no
corregido: no
```

### COB-spring_rw-003

```yaml
proyecto: spring_rw
capa: indice
etapa: "extraccion de llamadas Java, tree-sitter (P4/P6)"
sintoma: "--usos findUserFeedWithCursor devuelve 0 llamadores, pese a que el metodo se invoca
  4 veces en ArticleDatafetcher.java (articleQueryService.findUserFeedWithCursor(...))"
evidencia: "el simbolo SI esta definido en el indice (linea 80, ArticleQueryService.java). La
  tabla llamadas tiene 62 aristas con origen=ArticleDatafetcher.java, TODAS tipo `importa`,
  CERO tipo `llama`. El propio mapa cognitivo (operational_map.yaml#commands[].calls) SI
  capturo la relacion ('ArticleQueryService.findUserFeedWithCursor') -- el gap es especifico
  del extractor de simbolos/llamadas (tree-sitter para Java), no del razonamiento de MAP."
productor_vs_almacen: "n/a (el extractor nunca genero la arista, no es una perdida de lectura)"
severidad: alta
familia: otra   # gramatica de llamadas Java no captura invocaciones via campo/variable (obj.metodo())
familia_conocida: ""
bloqueante: no
corregido: no
```

### COB-jaffle-001 (el hallazgo mas claro del plan: EL CONTROL tambien falla)

```yaml
proyecto: jaffle
capa: indice
etapa: "app.exe --indexar, data_units (P4)"
sintoma: "datos=0 en el indice pese a que operational_map.yaml modelo las 5 unidades de datos
  con linaje PERFECTO (staging->marts via ref(), verificado contra 01_verdad.md sin diferencias)"
evidencia: |
  Causa exacta encontrada: el artefacto escribe `written_by`/`read_by` como LISTAS DE STRINGS
  PLANOS:
    written_by: ["models/staging/stg_customers.sql"]
    read_by: ["DATA:customers"]
  pero la struct Rust `UnidadDato` (lectura.rs:247-248) declara:
    pub written_by: Vec<Arista>,
    pub read_by: Vec<Arista>,
  donde `Arista` es un STRUCT (`{file, line, rule_id, source_unit, handler_id}`), no un string.
  serde_yaml no puede deserializar un string plano como struct: el TIPO no matchea, y
  `flexible::lista()` filtra el elemento entero con `.ok()` -- las 5 unidades se pierden
  COMPLETAS, en silencio, sin que el detector generico de EVAL S15 lo note (esa deteccion mira
  si la coleccion tiene 0 items tras aplanar, pero aca `data_units` es un dict {units, edges,
  unresolved_references} que SI aplana a 5 items -- el fallo ocurre un paso despues, en el
  deserialize de CADA item a UnidadDato, que el detector generico no instrumenta).
  Es la MISMA familia que command_id/route en microdemo/react_rw, pero en la coleccion de
  DATOS, y en el proyecto CONTROL (el unico con perfil `dbt` instalado): confirma que ni
  siquiera el mejor caso posible (perfil instalado + modelado perfecto por MAP) sobrevive si
  el esquema de esa corrida especifica no coincide con lo que el indexador espera.
productor_vs_almacen: "datos: 5 en el artefacto (linaje verificado correcto a mano), 0 en la base"
severidad: critica
familia: perdida_muda
familia_conocida: "T-30, misma raiz que COB-microdemo-001/COB-react_rw-001, tercera variante
  de campo distinta (aqui: tipo struct vs string en written_by/read_by)"
bloqueante: no
corregido: no
```

**Por que esto es lo mas importante que el plan encontro**: microdemo y spring_rw fallaron en
Datos por FALTA DE PERFIL (MAP nunca intento modelar la BD). Aqui SI hay perfil, MAP SI modelo
todo perfecto, y el conocimiento se pierde de todos modos en la capa siguiente. El problema no
es (solo) "faltan perfiles" -- es que el INDEXADOR es demasiado estricto para la variedad real
de formas que MAP produce, incluso en su mejor dia.

## Estado de los proyectos

| # | id | P1 | P2 | P3 | P4 | P5 | P6 | P7 | P8 | Veredicto |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | microdemo | ok | ok+resume | ok | ok (2 defectos) | ok (parcial) | ok (2 defectos) | pendiente | ok | **PARCIAL** |
| 2 | agentes | ok | ok | ok (1 defecto) | ok (degradacion graciosa) | ok (2 defectos) | ok (1 defecto) | pendiente | ok | **PARCIAL** |
| 3 | react_rw | ok | ok (2 corridas, limite de sesion en medio) | ok | ok (1 defecto grave) | ok (1 defecto) | ok (NO) | pendiente | ok | **PARCIAL** |
| 4 | spring_rw | ok | ok | ok (Mapa: doble API CUMPLE; Datos: NO grave) | ok (comandos 48/48 ok, caminos 0 explicado) | ok | ok (NO) | pendiente | ok | **PARCIAL** |
| 5 | jaffle | ok | ok | ok (Datos EXCELENTE por cognicion, linaje perfecto) | ok (COB-jaffle-001 CRITICO: 5 datos perdidos por tipo) | ok | ok (NO) | ok | ok | **PARCIAL** |

## Defectos

### Observación, no defecto: la primera corrida se detuvo por diseño

```yaml
proyecto: microdemo
etapa: pipeline (P2)
que_paso: |
  Corrida 1 (7,55 USD, 27,7 min, 142 turnos): inventory/discover/map/extract(parcial)/audit
  completadas, outcome final "halted (finding_blocker_critical en audit)". registry no llego
  a correr. review_queue con 5 entradas (4 diferidas normales + esta).
causa: |
  nexus-audit encontro AF-001 (severity: critical, real, sobre microdemo): en
  CheckoutService.PlaceOrder el pago se cobra ANTES de shipOrder, y si el envio falla no hay
  compensacion/reembolso. Es EXACTAMENTE lo que la doctrina manda: SKILL.md de nexus-prepare,
  tabla de gates, fila "Hallazgo blocker/critical (AUDIT)" -> clase DETENCION, no pregunta.
  El pipeline paro, avisando por consola (no habia app corriendo), tal como especifica el
  parrafo siguiente a la tabla.
veredicto: NO es un defecto de NEXUS. Es la doctrina funcionando como esta escrita.
accion: |
  Se resume con una segunda corrida (02b_corrida_resume.json) pasando la decision del
  architect (defer AF-001, sin tocar codigo de microdemo ni de NEXUS), tal como pide el
  PLAN S4 P2 para toda detencion que no continua sola. Se cuenta aparte en el costo total.
familia: n/a (doctrina confirmada, no una familia de defecto)
corregido: no aplica
```

### COB-microdemo-001

```yaml
proyecto: microdemo
capa: indice
etapa: "app.exe --indexar (P4)"
sintoma: "--indexar <ruta_del_repo> devuelve 0 proyectos indexados para un repo con .nexus/ recien creado"
evidencia: "indice::reindexar() en mod.rs:390 lee SIEMPRE registry_of_projects.yaml y filtra por
  lo que ya esta ahi; no existe una via para indexar un repo por su ruta si no esta dado de alta.
  registry queda 'dormant' por diseno en TODO proyecto nuevo (decision de Fase C, DESIGN
  conocimiento-consultable). El PLAN_cobertura-universal.md mismo escribe el comando
  '--indexar <ruta>' asumiendo que funciona asi, y no funciona."
productor_vs_almacen: "n/a"
severidad: alta
familia: otra   # "indexado exige alta previa en el registro, y el registro no se activa por defecto"
familia_conocida: "relacionada con T-29/T-30 (el registry no se sincroniza solo)"
bloqueante: si
rodeo: "alta manual de microdemo en registry_of_projects.yaml (mismo patron ya usado para eshop
  en la sesion anterior a este plan). Se repetira para los 4 proyectos restantes: se documenta
  aqui una vez y se aplica sin volver a explicarlo."
corregido: no
```

### COB-microdemo-002

```yaml
proyecto: microdemo
capa: indice
etapa: "simbolos (P4)"
sintoma: "app.exe --simbolos <ruta> cuenta 1720 simbolos; la tabla simbolos del indice tiene 1719"
evidencia: "diferencia de 1, no investigada a fondo (el plan pide documentar, no depurar cada
  discrepancia menor); posible colision de clave primaria como la ya conocida de EVAL S12.3."
productor_vs_almacen: "simbolos: 1720 (CLI) vs 1719 (indice)"
severidad: baja
familia: perdida_muda
familia_conocida: "EVAL S12.3 (simbolo_id sin linea perdia sobrecargas)"
bloqueante: no
corregido: no
```

### COB-microdemo-003

```yaml
proyecto: microdemo
capa: app
etapa: "paginas Mapa y Flujos (P5)"
sintoma: "una etiqueta 'ok - verificado en el codigo' se sale 28px del contenedor a 960px de ancho"
evidencia: "Selenium, bench/probar_atlas.py: 1 desborde en Mapa, 6 en Flujos (contando los tres
  anchos probados: 960/1120/1600). Es la primera vez que aparece este texto exacto en las pruebas
  de la app: microdemo es el primer proyecto con reglas EXTRACT que llevan esa clasificacion."
productor_vs_almacen: "n/a"
severidad: media
familia: app_layout
familia_conocida: ""
bloqueante: no
corregido: no
```

### COB-microdemo-004

```yaml
proyecto: microdemo
capa: consulta
etapa: "banco_promesa.py brazo A (P6)"
sintoma: "las 3 preguntas del brazo A (Claude limpio, sin .nexus) fallan con 'OAuth session
  expired and could not be refreshed', 0 turnos, 0 tokens, sin respuesta"
evidencia: "banco_promesa.py copia ~/.claude/.credentials.json a un directorio limpio
  (CLAUDE_CONFIG_DIR) UNA SOLA VEZ ('if os.path.isfile(destino): no recopiar'). La copia tenia
  expiresAt=0 (invalida/placeholder) mientras la credencial viva tiene un expiresAt futuro real.
  Nada en el script revalida ni refresca la copia; una vez mala, queda mala para siempre."
productor_vs_almacen: "n/a"
severidad: alta
familia: otra   # "credencial cacheada sin verificacion de vigencia"
familia_conocida: ""
bloqueante: si
rodeo: "se borro la copia danada ($LOCALAPPDATA/Temp/claude_banco_limpio/.credentials.json)
  para forzar una recopia fresca en la siguiente corrida. Esto bloqueaba el brazo A para TODAS
  las preguntas de TODOS los proyectos del plan, no solo microdemo -- se documenta aqui una
  vez y no vuelve a repetirse en los proyectos 2 a 5 salvo que la credencial vuelva a vencer."
corregido: no
```

### COB-microdemo-005

```yaml
proyecto: microdemo
capa: consulta
etapa: "brazo B, Q15 (P6)"
sintoma: "brazo B (NEXUS activo, Regla 0 presente) no invoco indice_consulta.py en la pregunta
  de impacto; resolvio con Grep directo"
evidencia: "Q15_B_r1.json: lecturas_nexus=0, herramientas=[Grep,Read...]. Acerto igual que
  --usos prepOrderItems (1 llamador, 0 tests), pero no via el indice."
productor_vs_almacen: "n/a"
severidad: baja
familia: consulta_no_invoca
familia_conocida: "fase A del DESIGN, 'routing duplica el costo'"
bloqueante: no
corregido: no
```

## Veredicto final · microdemo

| Capa | Veredicto | Motivo |
|---|---|---|
| Inventario | CUMPLE | 363/364 (99,7%), 0% en `other` para codigo |
| Identidad | CUMPLE | 5 lenguajes con version/paquete/framework; domino correcto pese al nombre del path |
| Mapa | PARCIAL | 29/28 puntos de entrada enumerados; 72% con archivo+linea (no llega al 90%); 100% con camino |
| Datos | NO | el carrito con sus 3 backends de persistencia real es invisible; 0 unidades de datos |
| Flujos | PARCIAL | 1/29 comandos con flujo extraido (presupuesto de sesion, declarado) |
| Huecos | CUMPLE | las 4 carencias arriba estan declaradas con motivo y comando de cierre |
| Indice | PARCIAL | productor=almacen en todo salvo 1 simbolo (COB-002); requirio alta manual en registry (COB-001) |
| App | PARCIAL | 9/9 con contenido, refresco en 261s, 1 desborde (COB-003) |
| Consulta | PARCIAL | brazo B invoco el indice 2/3; ambos brazos acertaron en las 3 |

**Global: PARCIAL.** Ninguna capa en NO salvo Datos -- que es precisamente el caso mas dificil
que la verdad de referencia proponia a proposito. Costo total del proyecto: pipeline 8,36 USD
(dos corridas) + banco 2,05 USD = **10,41 USD**, dentro del rango estimado (8-12 + 2).

5 defectos registrados (COB-microdemo-001 a 005), 1 observacion de doctrina confirmada, 1
observacion metodologica (fuga de comportamiento en brazo A, sin invalidar datos).

### COB-agentes-001

```yaml
proyecto: agentes
capa: artefacto
etapa: "nexus-inventory (P3)"
sintoma: "inventory.yaml no parsea: 'while parsing a block mapping... expected <block end>,
  but found -' en la linea 19"
evidencia: |
  El productor escribio la clave `exclusions_applied:` (linea 6) SIN su valor inmediato despues.
  En su lugar, todo el bloque `totals:` (lineas 7-18) quedo insertado ENTRE la clave y su lista,
  y la lista de exclusiones aparece recien en la linea 19, a la misma indentacion que `totals:`
  pero sin clave propia -- el parser YAML la lee como continuacion del mapping de `totals` y
  falla porque una lista sin clave no es valida ahi. Texto exacto:
    exclusions_applied:
    totals:
      files: 296
      ...
      structural_units: 0
    - "node_modules"
    - ".git"
    ...
  Deberia haber sido: `exclusions_applied:` seguido DIRECTO de su lista, y `totals:` despues.
productor_vs_almacen: "n/a (bloquea el parseo antes de llegar al indice)"
severidad: alta
familia: no_parsea
familia_conocida: "T-28 (3 artefactos no parseables + 6 con codificacion rota, ya conocido antes de este plan)"
bloqueante: no   # no impide continuar leyendo el resto a mano ni indexar (se observa como maneja el indexador)
corregido: no
```

### COB-agentes-002 (baja confianza, no reproducido en el reintento)

```yaml
proyecto: agentes
capa: app
etapa: "primera carga del atlas tras un reindexado grande (P5)"
sintoma: "la PRIMERA vez que se abrio el atlas de agentes (justo despues de reindexar 14
  proyectos), las 9 paginas mostraron 0 en todo (Mapa: 0 comandos, Flujos: 0, Corridas: 0,
  Lo que falta: 0) pese a que la consulta SQL directa devuelve los numeros correctos (40, 1,
  4, 5, 3). El guion incluso fallo despues al no encontrar .atlas-refrescado (layout distinto
  del esperado, consistente con un estado de carga que nunca completo)."
evidencia: "el reintento INMEDIATO con el mismo guion, mismo proyecto, misma sesion de Chrome
  nueva, mostro los numeros correctos a la primera. No se pudo reproducir una segunda vez."
productor_vs_almacen: "n/a (dato correcto en la base, ausente en la UI solo la primera vez)"
severidad: baja
familia: app_vacia
familia_conocida: ""
bloqueante: no
corregido: no
```

### COB-agentes-003 (patron que se repite, ver COB-microdemo-005)

```yaml
proyecto: agentes
capa: consulta
etapa: "brazo B, Q16 y Q18 (P6)"
sintoma: "brazo B invoco el indice solo en 1/3 preguntas (peor que microdemo, que fue 2/3);
  brazo A (config limpia) igual intento tocar .nexus/el indice en 2/3, repitiendo la fuga de
  comportamiento ya vista en microdemo"
evidencia: "Q16_B, Q18_B: lecturas_nexus=0; Q16_A, Q18_A: lecturas_nexus=1. Segunda vez
  consecutiva que se mide este patron, en un proyecto mas chico (313 vs 364 archivos)."
productor_vs_almacen: "n/a"
severidad: baja
familia: consulta_no_invoca
familia_conocida: "COB-microdemo-005, fase A del DESIGN"
bloqueante: no
corregido: no
```

## Veredicto final . agentes

| Capa | Veredicto | Motivo |
|---|---|---|
| Inventario | PARCIAL | 296/313 archivos enumerados en un artefacto que NO PARSEA (COB-001); el numero mismo no se puede confirmar por YAML valido |
| Identidad | CUMPLE | reconocio crewAI, @agent/@task/@crew, y la relacion codigo-config, sin perfil instalado |
| Mapa | CUMPLE | 40/40 comandos EXPLICITA, 100% resueltos de forma estatica -- la mejor senal del plan hasta ahora |
| Datos | CUMPLE | 0 es correcto: no hay base de datos real en este repo |
| Flujos | PARCIAL | 1 flujo extraido, presupuesto de sesion (igual que microdemo) |
| Huecos | CUMPLE | declarados con comando de cierre |
| Indice | PARCIAL | alta manual requerida (COB-001 del plan); degradacion graciosa confirmada (positivo) pese al artefacto roto |
| App | PARCIAL | mismo desborde sistemico (COB-microdemo-003) + ceros transitorios no reproducidos (COB-002) |
| Consulta | PARCIAL | brazo B invoco 1/3, empeorando respecto a microdemo |

**Global: PARCIAL.** Ninguna capa en NO. El defecto mas serio es COB-agentes-001 (artefacto
raiz que no parsea) -- distinto en naturaleza a los de microdemo (ahi eran huecos de cobertura,
aqui es un bug de escritura). Costo: pipeline 7,19 USD + banco 1,47 USD = **8,66 USD**.

5 defectos (COB-agentes-001 a 003, mas 2 heredados por familia sin numero nuevo: el desborde
de la app y el patron de invocacion de consulta).

### COB-react_rw-002 (cierre del patron, ver COB-microdemo-005 y COB-agentes-003)

```yaml
proyecto: react_rw
capa: consulta
etapa: "brazo B, las 3 preguntas (P6)"
sintoma: "brazo B no invoco el indice NI UNA VEZ (0/3), y aun asi costo entre 2 y 3 veces mas
  que brazo A en las 3 preguntas"
evidencia: "Q19: A 0.08 USD / B 0.27 USD. Q20: A 0.07 / B 0.16. Q21: A 0.08 / B 0.21. Tercera
  medicion consecutiva del mismo patron, con una tendencia clara por tamano de repo: 364
  archivos -> 2/3 invocaciones; 313 -> 1/3; 45 -> 0/3."
productor_vs_almacen: "n/a"
severidad: media   # sube de baja a media: aqui el costo extra SIN beneficio es medible y claro
familia: consulta_no_invoca
familia_conocida: "COB-microdemo-005, COB-agentes-003"
bloqueante: no
corregido: no
```

## Veredicto final . react_rw

| Capa | Veredicto | Motivo |
|---|---|---|
| Inventario | CUMPLE | 45/45, sin residuo |
| Identidad | CUMPLE | React+Redux+react-router identificados con evidencia, sin perfil de SPA |
| Mapa | CUMPLE | 9/9 puntos de entrada, con un agrupamiento mas preciso que mi propia verdad de referencia |
| Datos | CUMPLE | 0 es correcto: no hay persistencia real |
| Flujos | CUMPLE | 10/10 flujos extraidos con 31 reglas -- el mejor resultado de flujos del plan |
| Huecos | CUMPLE | sin carencias sin declarar |
| Indice | **NO** | perdida del 89% de los comandos (COB-react_rw-001), el defecto mas grave medido hasta ahora en esta capa |
| App | PARCIAL | mismo desborde sistemico; refresco a confirmar (P5 en curso al momento de este cierre parcial) |
| Consulta | **NO** | brazo B no invoco el indice ninguna vez, y costo mas sin beneficio |

**Global: PARCIAL** (ninguna capa domina al resto, pero 2 de 9 en NO -- el peor balance de los
tres proyectos medidos). El pipeline en si (inventory/discover/map/extract/audit) funciono
excelente en un repo chico; los defectos estan en la CAPA DE INDICE (esquema) y en el USO de
la consulta (comportamiento del modelo), no en el conocimiento que NEXUS genero.

### COB-react_rw-003 (baja confianza, no reproducido; segunda vez, ver COB-agentes-002)

```yaml
proyecto: react_rw
capa: app
etapa: "refresco automatico, primera corrida (P5)"
sintoma: "el atlas no reflejo un cambio externo en 6,5 minutos; el reintento inmediato
  (mismo guion, mismo proyecto) si funciono, en 261 s, igual que los otros 3 proyectos"
evidencia: "se verifico por separado que el reindexado dirigido por CLI funciona bien
  (app.exe --indexar <ruta> -> proyectos_indexados: 1). El fallo parece de timing/Selenium,
  no del mecanismo de indexado. Segunda vez que se mide este tipo de fallo aislado no
  reproducible (la primera fue COB-agentes-002, en la primera carga tras un reindexado grande)."
productor_vs_almacen: "n/a"
severidad: baja
familia: app_vacia
familia_conocida: "COB-agentes-002"
bloqueante: no
corregido: no
```

## Veredicto final . react_rw (cierre)

| Capa | Veredicto |
|---|---|
| Inventario | CUMPLE |
| Identidad | CUMPLE |
| Mapa | CUMPLE |
| Datos | CUMPLE |
| Flujos | CUMPLE |
| Huecos | CUMPLE |
| Indice | **NO** (COB-react_rw-001) |
| App | PARCIAL (desborde sistemico + COB-003 no reproducido) |
| Consulta | **NO** (0/3, mas costoso sin beneficio) |

**Global: PARCIAL, con 2 de 9 capas en NO** -- el peor balance de los tres proyectos medidos
hasta ahora, pero por razones opuestas a lo esperado: el CONOCIMIENTO que NEXUS genero sobre
este repo chico es excelente (6/9 capas CUMPLEN sin margen de duda); lo que falla es la
CAPA DE INDICE (bug de esquema real) y el COMPORTAMIENTO DE CONSULTA del modelo (no usa la
herramienta que tiene disponible cuando el repo es chico). Costo total: pipeline 8,94 USD +
banco 0,87 USD = **9,81 USD**.

## Veredicto final . spring_rw

| Capa | Veredicto | Motivo |
|---|---|---|
| Inventario | CUMPLE | 142/142, sin residuo relevante |
| Identidad | CUMPLE | doble API + framework DGS especifico, sin perfil instalado -- el mejor del plan |
| Mapa | CUMPLE | 48/48 comandos (19 http + 29 graphql), mejor cobertura del plan |
| Datos | **NO** | 7 tablas SQL triviales, invisibles (COB-spring_rw-001), el caso mas facil y el peor resultado |
| Flujos | PARCIAL | 1 flujo extraido, presupuesto de sesion |
| Huecos | CUMPLE | declarados con comando de cierre |
| Indice | PARCIAL | comandos 48/48 perfecto; caminos explicado (COB-002); llamadas Java con gap real (COB-spring_rw-003, grave) |
| App | PARCIAL | mismo desborde sistemico; refresco OK (261s, quinta vez) |
| Consulta | **NO** | brazo B 0/3, aunque verifico bien sin el indice (Q24) |

**Global: PARCIAL, con 2 de 9 capas en NO** (Datos, Consulta) -- mismo patron que react_rw: el
CONOCIMIENTO que genera el pipeline es excelente (identidad y mapa, los mejores del plan), y lo
que falla son capas especificas y corregibles (el modelado de datos SQL, y un gap puntual en
el extractor de llamadas Java). Costo: pipeline 8,11 USD + banco 1,17 USD = **9,28 USD**.

---

## P7 (S4): la promesa de reuso entre proyectos, primera medicion (tras el proyecto 4)

Concepto compartido elegido: **JWT**, presente en `react_rw` (persistencia del token en
localStorage) y `spring_rw` (`JwtTokenFilter`, `JwtService`, `DefaultJwtService`, con simbolos
YA indexados: verificado con SQL directo, 788 filas en `busqueda` para spring_rw).

```yaml
id: COB-reuso-001
capa: consulta
etapa: "indice_consulta.py --buscar (P7)"
sintoma: "--buscar 'JWT' devuelve 10 resultados, TODOS de un unico proyecto preexistente en
  la maquina (agents_template); ni react_rw ni spring_rw aparecen, pese a tener simbolos JWT
  realmente indexados. --buscar 'JWT' --clase simbolo tampoco los muestra."
evidencia: "select count(*) from busqueda where busqueda match 'JWT' sin limite = 32 filas
  totales; spring_rw SI esta entre ellas (verificado por SQL directo), pero la ranking/limite
  por defecto del CLI las deja fuera de los primeros 10."
severidad: media
familia: otra   # el ranking de FTS + limite por defecto oculta el reuso cross-proyecto que
                # es precisamente la promesa que este punto del plan queria medir
bloqueante: no
corregido: no
veredicto: "la promesa de reuso NO se demuestra en esta primera medicion: --buscar encuentra
  el concepto en la base, pero no lo MUESTRA a quien pregunta, por un limite/ranking que
  favorece coincidencias densas de un solo proyecto sobre relevancia distribuida entre varios."
```

## Veredicto final . jaffle (EL CONTROL)

| Capa | Veredicto | Motivo |
|---|---|---|
| Inventario | CUMPLE | 36/36, sin residuo |
| Identidad | CUMPLE | dbt/DuckDB correctamente identificado, con perfil |
| Mapa | CUMPLE | 0 comandos es correcto (dbt no tiene codigo ejecutable tradicional) |
| Datos | CUMPLE (en el artefacto) / **NO (en el indice)** | ver COB-jaffle-001: la mejor modelacion del plan, perdida completa despues |
| Flujos | CUMPLE | 5/5 flujos, 10 reglas |
| Huecos | CUMPLE | declarados |
| Indice | **NO** | COB-jaffle-001, critico: 5 de 5 datos perdidos por tipo (Vec<Arista> vs strings) |
| App | PARCIAL | mismo desborde sistemico; refresco OK (sexta vez) |
| Consulta | **NO** | brazo B 0/3, quinta vez consecutiva; igual acerto por Grep directo |

**Global: PARCIAL, con 2 de 9 capas en NO** (Indice, Consulta) -- pero con el matiz mas
importante del plan: la capa de Datos CUMPLE en el artefacto y falla SOLO en el indice. Este
es el proyecto que prueba que el problema de fondo no es "faltan perfiles" sino que el
INDEXADOR es fragil ante la variedad real de formas que MAP produce, incluso en su mejor
resultado. Costo: pipeline 4,16 USD + banco 1,32 USD = **5,48 USD** (el mas barato del plan).

---

# Consolidacion por familia (PLAN S9), tras los 5 proyectos obligatorios

Total: 16 entradas registradas (COB-001 a COB-017 contando reuso), mas la observacion de
doctrina de microdemo (AF-001, que no cuenta como defecto). Se agrupan por familia; una familia
con >=3 apariciones en >=2 proyectos se trata como SISTEMICA (se corrige en la causa).

## Familia 1 -- SISTEMICA: `registry_of_projects.yaml` requerido para indexar (5/5 proyectos)

Cada uno de los 5 proyectos necesito alta manual porque `indice::reindexar()` siempre filtra
contra el registry, y `registry` queda `dormant` por diseno en TODO proyecto nuevo (decision
de la Fase C). **Se disparo en el 100% de las corridas del plan.** Es el hallazgo mas
consistente de los cinco, aunque de bajo impacto individual porque el rodeo es simple y
conocido. Causa raiz: el "reindexar" de la app y el "registrar" de NEXUS son dos conceptos que
deberian ser independientes y no lo son.

## Familia 2 -- SISTEMICA, LA MAS GRAVE: perdida muda por esquema (T-30), 3 variantes en el plan

| Proyecto | Coleccion | Campo que no coincidio | Perdida |
|---|---|---|---|
| react_rw | comandos | `route` como objeto anidado vs `Option<String>` | 9 -> 1 (89%) |
| jaffle | datos | `written_by`/`read_by` como strings vs `Vec<Arista>` | 5 -> 0 (100%) |
| (sesion previa) eshop | comandos | `command_id` ausente | 52 -> 0 (ya corregido) |

Tres proyectos, tres campos distintos, un mismo patron: **la struct Rust asume una unica forma
para un campo que MAP produce en varias formas legitimas segun el contexto** (a veces un
string, a veces un objeto; a veces una lista, a veces un dict con la lista adentro). El
`#[serde(default)]` protege contra CAMPOS AUSENTES, no contra TIPOS DISTINTOS -- ahi es donde
se pierde todo el elemento en silencio. Es la familia que mas conocimiento real hizo
desaparecer del plan (61 unidades perdidas entre los dos casos nuevos).

**Consecuencia para el detector generico (EVAL S15)**: el detector solo atrapa perdida TOTAL
(N entradas, 0 extraidas). react_rw fue perdida PARCIAL (1/9 sobrevivio) y el detector no lo
vio. Necesita una segunda senal: comparar el conteo aplanado (`aplanar(v).len()`) contra el
conteo tras deserializar (`lista::<T>(v).len()`) y declarar hallazgo si difieren, no solo si el
segundo es cero.

## Familia 3 -- SISTEMICA: la consulta no usa el indice (5/5 proyectos, sin excepcion)

| Proyecto | Archivos | Brazo B invoco el indice |
|---|---|---|
| microdemo | 364 | 2/3 |
| agentes | 313 | 1/3 |
| react_rw | 45 | 0/3 |
| spring_rw | 142 | 0/3 |
| jaffle | 36 | 0/3 |

**En NINGUN proyecto del plan el brazo B llego a 3/3.** No correlaciona limpio con tamano
(spring_rw tiene 142 archivos y aun asi 0/3). En los 5 casos donde SI se verifico la respuesta
a mano, brazo B acerto igual usando Grep/Read directo -- la ausencia del indice no genero
respuestas peores, pero si mas caras en al menos un caso medido (react_rw, brazo B costo 2-3x
brazo A sin usar la herramienta). El patron dice que la Regla 0 (fase A del DESIGN anterior)
no esta logrando que el modelo prefiera el indice sobre el grep cuando el repo es abarcable.

## Familia 4 -- app_layout: el mismo desborde en 5/5 proyectos de este plan

Una etiqueta "verificado en el codigo" se sale 28px del contenedor a 960px de ancho, en Mapa
y/o Flujos, identica en microdemo/agentes/react_rw/spring_rw/jaffle. Reproducible al 100%,
bajo impacto (visual, no pierde datos).

## Familia 5 -- app_vacia: fallos transitorios no reproducibles (2 ocurrencias, BAJA prioridad)

agentes (primera carga tras reindexado grande) y react_rw (primera corrida del refresco): en
ambos casos el reintento inmediato funciono. No hay evidencia suficiente para tratarlo como
sistemico -- se recomienda instrumentar (log de timing) si vuelve a aparecer, no corregir a
ciegas.

## Familia 6 -- sin_perfil: Datos falla sin perfil instalado, PERO tambien falla CON perfil

microdemo (sin perfil, 3 backends validos) y spring_rw (sin perfil, SQL trivial) dieron Datos
NO. jaffle (CON perfil dbt) dio Datos CUMPLE en el artefacto pero NO en el indice (familia 2).
**Conclusion combinada de las familias 2 y 6**: instalar mas perfiles ayudaria a los casos SIN
perfil, pero no alcanza -- el indexador necesita tolerar la variedad de formas incluso cuando
el modelado rio arriba es perfecto.

## Familia 7 -- credencial cacheada sin revalidar (herramienta de medicion, no NEXUS)

`banco_promesa.py` broke tres veces en la sesion (microdemo, y de nuevo en spring_rw) por el
mismo motivo: la copia de `.credentials.json` del brazo "limpio" no se revisa de nuevo tras la
primera copia. Bug del INSTRUMENTO DE MEDICION, no de NEXUS -- pero bloqueo la mitad del plan
dos veces y merece su propio arreglo si el banco se vuelve a usar.

## Hallazgo transversal -- COB-reuso-001: la promesa central no se demostro

`--buscar "JWT"` no mostro ni react_rw ni spring_rw (que SI tienen el simbolo indexado) porque
un tercer proyecto preexistente domino el ranking de los primeros 10 resultados. Una sola
medicion, pero ataca directamente la promesa de NEXUS ("el concentrado de todos los
proyectos") -- amerita una segunda medicion con mas conceptos antes de la fase H.

## Resumen de prioridad para el DESIGN de correccion

1. **Familia 2 (perdida muda por esquema)** -- la mas grave, la que mas conocimiento real
   destruyo. Corregir con una via generica (validar contra JSON Schema o tipos mas laxos en
   los campos historicamente inestables: comandos.route, datos.written_by/read_by) en vez de
   parchear campo por campo cada vez que aparece una variante nueva.
2. **Familia 3 (consulta no invoca)** -- revisar si la Regla 0 necesita ser mas directiva, o si
   el criterio deberia ser "invocar cuando el repo supera N archivos" en vez de siempre.
3. **COB-reuso-001** -- revisar el ranking/limite de `--buscar` para que no oculte proyectos
   relevantes detras de uno con coincidencias densas.
4. Familia 1 (alta manual) -- de menor urgencia (rodeo simple), pero vale la pena que
   `--indexar <ruta>` de un proyecto NUEVO ofrezca dar de alta automaticamente en vez de fallar
   en silencio con "0 proyectos indexados".
5. Familia 4 (desborde) -- cosmetico, bajo costo de arreglo, bajo impacto.
6. Familia 7 -- arreglar solo si el banco se vuelve a usar como herramienta de medicion.

---

# Comprobacion de causas (2026-09-05, tras cerrar los 5 proyectos)

El plan documento sintomas. Esta seccion COMPRUEBA cada causa contra codigo y artefactos, con
un experimento que la confirme o la refute. Donde mi registro anterior estaba equivocado, se
corrige aqui y no se borra.

## C1. Perdida muda por esquema (familia 2) -- CONFIRMADA por falsacion, con una correccion

**Experimento**: copiar los `.nexus/` reales de react_rw y jaffle a repos temporales, reescribir
el campo sospechoso en la forma que la struct espera, indexar, comparar.

| Copia | Cambio | Antes | Despues |
|---|---|---|---|
| react_rw | `route: {method, path}` -> `route: "METHOD PATH"` (string) | comandos 1 | **comandos 9** |
| jaffle | `written_by: ["archivo"]` -> `written_by: [{file: "archivo"}]` (objeto) | datos 0 | **datos 5** |

Ambas hipotesis quedan confirmadas: `Comando.route: Option<String>` (lectura.rs:174) y
`UnidadDato.written_by/read_by: Vec<Arista>` (lectura.rs:247-248) rechazan la forma que MAP
escribe en esos proyectos, y `flexible::lista` descarta el elemento entero en silencio.

**Correccion a mi propio registro**: durante el experimento vi "jaffle datos=5" con el artefacto
ORIGINAL y crei refutada la causa. Era un artefacto del experimento: la copia temporal conservaba
`_state.yaml#project_id: jaffle`, y el indexador toma el id de ahi (`mod.rs:47`, `estado.project_id
.or_else(reg.project_id)`), asi que la copia se escribio ENCIMA del original. Reindexando el
original solo, vuelve a 0. La causa de COB-jaffle-001 se sostiene. El desvio dejo dos hallazgos
nuevos (C7, C8).

**Alcance mayor del que se creia**: `calitp` (perfil dbt, medido desde la fase A del DESIGN
anterior) tiene **817 unidades de datos en el artefacto y 0 en el indice**, con la misma forma
de string. El perfil `dbt` escribe aristas como strings; el perfil `sql` (DWH) las escribe como
objetos `{file, line, ...}`; una sola struct no acepta las dos. Es decir: el unico proyecto de
la maquina con datos en el indice (nexus_dwh, 2068) lo es porque su perfil coincide por
casualidad con la struct.

## C2. La consulta no invoca el indice (familia 3) -- causa parcial encontrada en la Regla 0

Salida real del hook `indice_sessionstart.py` para react_rw (lo que recibe el brazo B):
los cuatro comandos que ofrece son `--impacto <p> "DATA:esquema.tabla"`, `--tabla`, `--buscar` y
`--huecos`. **No menciona `--usos` ni `--simbolo`**, que son exactamente los que responden
"quien llama a X" para una funcion, y los ejemplos son de TABLAS en un proyecto que tiene 0
unidades de datos. La regla le dice al modelo que consulte primero, pero le da las herramientas
equivocadas para las preguntas de codigo: es razonable que las 15 preguntas del plan (todas
sobre codigo, no sobre tablas) terminaran en Grep. No explica el 100% (spring_rw tampoco invoco
con `--buscar` disponible), pero es la parte corregible.

## C3. Reuso cross-proyecto (COB-reuso-001) -- causa encontrada en el ranking

`indice_consulta.py:150`: `ORDER BY rank LIMIT ?` -- un unico limite global sobre el rank bm25
de FTS5. Un proyecto con coincidencias densas (agents_template, con "jwt" en nombres de archivo,
clases y reglas) ocupa los 10 lugares. Verificado: 32 hits totales, spring_rw entre ellos (788
filas propias en `busqueda`), ninguno visible. No hay agrupacion por proyecto ni resumen de
"en cuantos proyectos aparece".

## C4. Llamadas Java en cero (COB-spring_rw-003) -- causa raiz exacta, alcance total

`simbolos/mod.rs:168-173`, `nombre_llamado()`: lee `child_by_field_name("function")` o
`("callee")`. En tree-sitter-java, `method_invocation` tiene los campos `object`, `name`,
`arguments` -- **no `function`**. Devuelve `None` para TODA invocacion Java. Verificado en la
base: aristas `llama` en archivos `.java` = **0 en spring_rw, 0 en microdemo (adservice), 0 en
toda la maquina**, con 113 archivos Java indexados en spring_rw. El grafo de llamadas de Java
nunca existio; el de C#, Python, Go, JS y Rust si (esas gramaticas usan `function`). Ruby usa
`method` y probablemente esta igual de vacio (no medido: no hay Ruby en los 5 proyectos).

## C5. Datos invisibles en spring_rw (COB-spring_rw-001) -- causa: umbral del perfil sql

`stack_profiles/sql.yaml:29`: `detection.min_files: 3`. spring_rw tiene UN archivo `.sql`
(`V1__create_tables.sql`). Por debajo del umbral, el perfil no se aplica
(`stack_profiles_applied: []`), y MAP solo modela unidades de datos con un perfil de datos
aplicado (el propio texto de vacio de la app lo dice: "Solo aparecen con un perfil de stack de
datos, como `sql`"). No es cognicion que fallo: es una regla determinista que excluye a
cualquier proyecto con pocas migraciones, que es la mayoria de los backends con ORM.

## C6. inventory.yaml malformado en agentes (COB-agentes-001) -- la validacion es doctrina, no mecanica

`skills/nexus-inventory/SKILL.md:408`: "**4.2 Atomic write** `.tmp` -> validar -> rename.
Falla -> halt." La validacion esta prescrita pero no hay una herramienta que la ejecute: el
modelo "valida" leyendo, y un bloque `totals:` intercalado entre una clave y su lista pasa a la
vista. Es la misma leccion de `validar-html-en-navegador-real`: lo que no se ejecuta no se
verifico.

## C7. NUEVO -- dos repos con el mismo `_state.yaml#project_id` se pisan en el indice

`mod.rs:47`: el `project_id` que manda es el de `_state.yaml`, y el del registry es respaldo.
Un clon, una copia de banco, o dos checkouts del mismo repo escriben sobre las mismas filas y
el ultimo gana, sin aviso. Reproducido en el experimento de C1.

## C8. NUEVO -- el indexador no purga proyectos que salen del registry

Al quitar las entradas temporales del registry, sus filas siguieron en `proyectos` y en las
tablas hijas hasta borrarlas a mano. Un proyecto dado de baja sigue apareciendo en la app.

## C9. Desborde (familia 4) -- causa: `.pill { white-space: nowrap }` (app.css:76)

Con texto largo y un contenedor de 960 px la etiqueta no puede partirse y se sale. Cosmetico.

## C10. Credencial del banco (familia 7) -- causa ya leida: copia unica sin revalidar

`banco_promesa.py:88`: `if isfile(CREDENCIALES) and not isfile(destino): copy2(...)`. Sin
comparar `expiresAt`. Recurrio tres veces en la sesion, siempre tras horas de uso.

---

# Revisión antes de corregir (2026-09-05): ¿esto corrige NEXUS, y por qué Claude solo lo hizo bien?

Pregunta del architect: «revisa antes si en verdad esto va a corregir nexus y por qué claude
code sin nexus podría hacerlo bien, no podemos perder algo que posiblemente no estamos viendo».
Tres verificaciones nuevas, y una conclusión que reordena lo que conviene hacer.

## R1. El brazo «sin NEXUS» no era limpio en 4 de los 5 proyectos

`banco_promesa.py#esconder_nexus` renombra `.nexus/` y `.nexus_preview/`, **y nada más**. El
`CLAUDE.md` que `nexus-prepare` deja en la raíz del repo (con el bloque NEXUS y la Regla 0, 15
menciones a NEXUS o al índice) quedó visible para el brazo A en microdemo, agentes, spring_rw
y jaffle. Eso explica la «fuga de comportamiento» que registré tres veces: el brazo A no
adivinó que existía un índice, **lo leyó en el CLAUDE.md del repo**, lo buscó, no lo encontró
(estaba escondido) y siguió con Grep. Consecuencias:

- El brazo A fue «Claude con la Regla 0 pero sin el índice», no «Claude solo». Sus turnos
  incluyen los intentos fallidos de invocar el índice; su costo está **sobreestimado**.
- El único proyecto con brazo A limpio es react_rw (prepare no le dejó `CLAUDE.md`, a revisar
  aparte). Ahí A costó 0,08 / 0,07 / 0,08 USD contra 0,27 / 0,16 / 0,21 de B: **de 2 a 3
  veces menos**, con la misma exactitud.
- La dirección de la conclusión se sostiene y se refuerza: en repos chicos, para preguntas de
  localización, Claude solo es igual de exacto y más barato. Pero la magnitud medida en los
  otros cuatro proyectos no es confiable y el banco necesita un tercer brazo explícito
  («Regla 0 sin índice») o esconder también el `CLAUDE.md`.

## R2. Lo que sí es confiable: el costo agregado y de dónde sale

Quince preguntas, brazos que respondieron: A 2,36 USD, 4,6 M tokens, 191 turnos; B 3,93 USD,
6,1 M tokens, 156 turnos. **B hizo menos turnos y gastó 1,66 veces más.** El sobrecosto de B
no es trabajo: es contexto por turno (hook de sesión, `CLAUDE.md` global, catálogo de skills:
las ~94.500 tokens de instrucciones por corrida ya medidas en el EVAL anterior). NEXUS instalado
hace más cara cada sesión aunque el índice no se use. Este número es el que hay que amortizar.

## R3. Por qué Claude solo lo hizo bien, dicho sin rodeos

Las quince preguntas eran de **localización y conteo** (dónde está X, cuántos puntos de entrada,
quién llama a Y) sobre repos de 36 a 364 archivos. Grep las contesta en 3 a 20 llamadas. El
índice fue diseñado para lo que grep no hace: un DWH de 1,17 M tokens, un linaje de datos que
cruza 800 unidades, el impacto de una tabla en 88 vistas. **El banco midió el índice en el
régimen donde menos importa.** No es que NEXUS no sirva: es que no se le preguntó lo que sabe.

## R4. Lo que las pruebas produjeron y una sesión suelta no produce (esto es lo que no hay que perder)

| Proyecto | Hallazgos de auditoría | críticos + importantes | Reglas | Decisiones |
|---|---|---|---|---|
| microdemo | 4 | 3 | 7 | 0 |
| agentes | 4 | 2 | 4 | 7 |
| react_rw | 9 | 4 | 31 | 0 |
| spring_rw | 6 | 5 | 11 | 6 |
| jaffle | 3 | 2 | 10 | 3 |

Tres críticos reales que nadie preguntó y que una sesión de «¿dónde está X?» jamás habría
dicho: el pago que se cobra sin compensación si el envío falla (microdemo), el `jwt.secret`
hardcodeado y versionado (spring_rw), y una columna documentada que el modelo no produce
(jaffle). Más 63 reglas de negocio con archivo:línea, 16 decisiones registradas, y la
identidad de cinco arquitecturas sin perfil (DGS, crewAI, doble API) correcta. **Esa es la
diferencia entre NEXUS y Claude solo, y el banco no la midió**: midió recuperación, y el
diferencial está en producción y acumulación.

## R5. Entonces, ¿las correcciones corrigen NEXUS?

Separadas por lo que arreglan:

- **I, N, J, O, M, K, R corrigen la verdad del almacén**, no la utilidad: hoy el índice
  pierde 878 unidades de datos (61 del plan + 817 de calitp) y todo el grafo de llamadas de
  Java. Sin esas correcciones, cualquier medición de valor está midiendo un índice roto. Son
  necesarias, no suficientes, y no cambian que en un repo chico grep gane.
- **P y L tocan el consumo** (qué comandos ofrece la Regla 0, cómo se muestra el reuso). Son
  las únicas que podrían mover el número de R2, y **pueden empeorarlo**: si la Regla 0 empuja
  al modelo a invocar el índice donde grep alcanza, el 1,66x sube. No se aplican sin medir.
- **Q corrige la fábrica** (artefactos que no parsean). Es la única que protege el valor de R4.
- **Ninguna corrige el hueco más grande del pipeline**: extract dejó 1 de 29 y 1 de 23 flujos
  por presupuesto de sesión (M6). La app lo declara honesto («51 comandos sin flujo»), pero el
  conocimiento de comportamiento no existe para 9 de cada 10 comandos. No está en el DESIGN
  porque no es un defecto: es una decisión de presupuesto, y hay que tomarla a propósito.

## R6. Lo que recomiendo hacer, en este orden

1. **Arreglar el instrumento antes que el sistema**: `esconder_nexus` esconde también
   `CLAUDE.md`, y el banco gana un brazo C («Regla 0 sin índice»). Costo: 0 en modelo.
2. **I y N de inmediato**: recuperan 878 unidades y el grafo de Java; se falsan contra
   artefactos en disco; no tocan el comportamiento del modelo. Son verdad, no política.
3. **Antes de P y L, un banco con las preguntas correctas** (~3 USD): clases nuevas
   C7 «riesgos» (¿qué críticos tiene este flujo?), C8 «decisiones» (¿qué decidimos sobre X y
   por qué?), C9 «acumulación» (registrar un bug, preguntar en una sesión nueva), C10 «linaje
   grande» (impacto de una tabla en calitp con sus 817 unidades ya visibles). Con brazo A
   limpio. Si ahí B no gana, la Regla 0 se acota a repos grandes y preguntas de impacto, y el
   valor de NEXUS se declara donde está: producción y app, no recuperación.
4. **Decidir el presupuesto de extract** a propósito: hoy el 90 % del comportamiento no se
   modela, y ninguna corrección lo cambia.

---

# Pasos 1 y 2 aplicados (2026-09-05): el instrumento, y las fases I y N

## Paso 1 · El instrumento (banco_promesa.py)

1. `esconder_nexus` esconde también `CLAUDE.md` y `CLAUDE.local.md` del repo (R1).
2. Brazo **C**: configuración normal de NEXUS, sin `.nexus/` ni `CLAUDE.md` del repo. Aísla el
   costo de la instalación del valor del conocimiento: **B − C es el conocimiento, C − A es el
   impuesto**.
3. La credencial del brazo A se revalida en cada corrida (`expiresAt` vencido, `0`, o distinto
   de la viva: se recopia). Cierra la fase K del DESIGN.
4. `restaurar` tolera que un hook vuelva a crear `.nexus/` durante la corrida (medido: el
   `verificador_sessionstart.py` escribió `.nexus/_skills.json` en jaffle durante el brazo A y el
   rename de vuelta fallaba dejando el repo a medias).

**Tres comprobaciones sobre el aislamiento del brazo A**, hechas con sesiones mínimas:

| Prueba | Resultado |
|---|---|
| cwd dentro del home del usuario, config aislada | el modelo SÍ ve el `CLAUDE.md` global (lo carga como memoria de carpeta ancestro) |
| cwd fuera del home (`C:/Proyectos_MOFV/...`, donde viven los repos del banco), config aislada | **NO** lo ve; `cache_creation` 9.475 tokens contra 35.613 con la config normal |
| misma pregunta, config normal | SÍ lo ve |

Conclusión: los repos del banco están fuera del home, así que **el brazo A de todas las
mediciones estuvo limpio del `CLAUDE.md` global**; su única contaminación fue el `CLAUDE.md`
del repo (R1), ya corregida. Y queda medido el **impuesto de la instalación de NEXUS: unos
26.000 tokens de contexto por sesión** (35.613 − 9.475), que se cobran aunque no se consulte nada.

**Verificación final del instrumento** (jaffle, Q25, brazos A y C, mismo modelo, 3 turnos cada uno):

| Brazo | Tokens | USD | Intentos de tocar el índice | Repo restaurado |
|---|---|---|---|---|
| A (limpio) | 98.955 | 0,027 | 0 | sí |
| C (instalación sin conocimiento) | 167.352 | 0,039 | 0 | sí |

C/A = 1,69 en tokens con exactamente el mismo trabajo: es el impuesto, medido en una pregunta real.

## Paso 2 · Fases I y N (app, commits `6be67ec` y `59a47dd`)

Falsación primero: los casos nuevos del banco de la app (I9 formas alternas, I10 llamada Java)
en **rojo** con el binario anterior; después de las correcciones, **verde**, con los ocho casos
previos intactos.

| Medición en repos reales | Antes | Después |
|---|---|---|
| react_rw comandos | 1 | **9** |
| jaffle datos | 0 | **5** |
| calitp datos | 0 | **817** (1.916 aristas, todas con archivo y regla) |
| nexus_dwh datos (no debía cambiar) | 2.068 | 2.068 |
| eshop comandos (no debía cambiar) | 52 | 52 |
| datos en toda la máquina | 2.068 | **2.890** |
| aristas `llama` en `.java`, spring_rw | 0 | **1.170** |
| aristas `llama` en `.java`, microdemo | 0 | **118** |
| `--usos spring_rw findUserFeedWithCursor` | 0 llamadores | **4** |

Una tercera forma apareció al medir calitp (`declared_in` y aristas como texto compuesto
`ruta:línea [REGLA] DATA:unidad`) y se cubrió en la misma fase, parseando ruta, línea, regla y
unidad del texto en vez de perderlos. Las formas aceptadas quedan listadas en
`indice.contract.md` §2.2. Gates, pruebas y banco: todo en verde.

## Lo que sigue (paso 3, pendiente de tu aprobación)

El banco con las preguntas que grep no contesta y los tres brazos: riesgos (C7), decisiones (C8),
acumulación entre sesiones (C9) y linaje grande en calitp con sus 817 unidades ahora visibles
(C10). Costo estimado: 3 a 4 USD. Es la medición que responde la pregunta de fondo.
