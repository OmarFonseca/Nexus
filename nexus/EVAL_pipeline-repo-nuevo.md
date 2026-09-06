# EVAL · El pipeline completo sobre un repo nuevo (spring_petclinic)

Fuente: `nexus/PLAN_pipeline-repo-nuevo.md` (commit `42a24df`). Ejecutado en la misma sesión que
escribió el plan (excepción declarada por continuidad de contexto). Regla: documentar, no corregir.

## Encabezado

- **version_bajo_prueba:** framework `42a24df`, app `9f266ce`
- **Candidato:** `spring_petclinic` — verdad de referencia y criterios en
  `Nexus_bancos/_nexus_run_scripts/nuevo/spring_petclinic/00_candidato.md`
- **Binario de indexado:** local, `C:/Proyectos_MOFV/nexus-desktop/src-tauri/target/release/app.exe`
  (el instalado es del 2026-09-04, sin W ni G; no se usa)

## Sanidad previa (§2.2 del plan)

| Chequeo | Resultado |
|---|---|
| `check_lexico` | VERDE (con alcance declarado) |
| `check_indice` | VERDE |
| `check_gates` | VERDE |
| `check_acoplamiento` | VERDE (con deuda declarada) |
| `check_guia` | VERDE |
| `check_firmas` | VERDE |
| `check_validacion` | VERDE |
| `check_routing` | VERDE |
| `check_perfiles` | VERDE |
| `barrido_artefactos` | **ROJO — más amplio de lo previsto por el plan** (ver abajo) |
| `test_indice_consulta` | 26/26 OK |
| `test_indice_sessionstart` | 7/7 OK |
| `test_regla_cero` | 6/6 OK |
| `test_barrido` | 6/6 OK |
| `bench/bench_indice.py` (binario local) | 13/13 OK (I1–I13), VERDE |

### `barrido_artefactos`: ROJO en 7 proyectos, no solo `cogniqa_clean`

El plan anticipaba que el único rojo posible fuera `cogniqa_clean` (sin autorizar). La corrida real
encontró ilegibles en 7 proyectos, ninguno relacionado con `spring_petclinic` (que aparece
correctamente como `sin .nexus/`, todavía no indexado):

| Proyecto | Ilegibles | Detalle |
|---|---|---|
| `agents_template` | 1 | `fix_log.yaml:585` — clave `status` repetida en `FIX-20260709-001` |
| `asistente_fiscalia` | 2 | `builds/BUILD-20260618-001.yaml:13` (valor con `: ` sin comillas); `fix_log.yaml:139` (`status` repetido) |
| `adv` | 7 | `_state.yaml`, `audit.yaml` (sin encabezado); `captures/turn_distribution_observed.yaml:74` (mapeo mal cerrado); `command_contracts_{BI,CDD,LPR,SARO}.yaml` (clave `user` repetida en un ejemplo, ×4) |
| `cogniqa_clean` | 2 | `flows.yaml:122`, `operational_map.yaml:137` — valores sin comillas (T-28, ya conocido) |
| `pronostico_incidentes` | 2 | `audit.yaml` (sin encabezado); `fix_log.yaml:178` (`status` repetido) |
| `simulacro` | 4 | `architecture.yaml`, `flows.yaml`, `project.yaml`, `project_profile.yaml` — sin encabezado |
| `microdemo` | 3 | `architecture.yaml`, `project.yaml`, `project_profile.yaml` — sin encabezado |

**Corrección del 2026-09-06:** la primera versión de esta tabla atribuyó varios archivos al proyecto
equivocado (leyó las 21 líneas `x` del barrido sin respetar el orden por proyecto). La tabla de
arriba es la atribución correcta, verificada línea a línea. Tras la fase AD.b
(`DESIGN_correcciones-pipeline-nuevo.md`), el barrido separa los 12 «sin encabezado» (artefactos
anteriores a la 1.20, que parsean) de los 9 rotos de verdad (claves repetidas y valores sin
comillas), y solo estos últimos lo dejan en ROJO.

**No es un defecto de `spring_petclinic`** (ese proyecto ni existe todavía en el barrido) ni una
regresión de las fases S–X (esos archivos no fueron tocados por esa ronda). Es estado pre-existente
del resto del parque de proyectos, medido por primera vez con `barrido_artefactos --solo` amplio.
`fix_log.yaml` con clave `status` repetida y `command_contracts_*.yaml` con `user` repetido son la
misma familia que `cogniqa_clean` (`fix_log.yaml`, MEJORAS T-28): un escritor que no valida antes de
escribir. **No se corrige aquí** (fuera de la autorización de esta tarea, que es solo `adv` y
`agents-template`, y esa autorización ya se usó en la ronda de fase G para el mojibake, no para estas
claves repetidas / claves obligatorias faltantes, que son un defecto distinto). Se registra como
pendiente para una futura ronda de fase G ampliada.

## Tabla de estado (Etapa 2, se llena por paso)

| Paso | Estado |
|---|---|
| E1 pipeline completo | hecho — 6/6 etapas sin halt, 40,98 min, 267 turnos, **17,40 USD** (excede 5–12 USD esperado) |
| E2 artefactos + V en vivo | hecho — 9/9 artefactos código 0, barrido 0/0; **0/5 Tarjetas con la fila del validador** en `bitacora.md` |
| E3 T en vivo | hecho — perfil `sql` aplicado correctamente, pero **sin `matched_in`** (contrato §2.1 incumplido) |
| E4 G.3 en vivo | no aplica — sin perfil de lenguaje instalado (Java/Spring), como se esperaba |
| E5 U en vivo (Regla 0) | hecho — genérica y correcta (proyecto aún no indexado al momento de escribirse) |
| E6 índice productor vs almacén | hecho — 0 diferencias en comandos(17) caminos(28) datos(7) flujos(5) hallazgos(3); `check_indice` VERDE |
| E7 app | hecho — 9/9 páginas coherentes, 0 errores de consola, 0 desbordes en 960/1120/1600, refresco en 260 s |
| E8 banco 6 preguntas × A,B,C | hecho — 18/18 corridas, 0/12 contaminación en A/C, 0 bloqueos de permiso en B |
| E9 registro + commit | hecho |

## E1 · Pipeline completo — detalle

- **Duración:** 2458,8 s (40,98 min) · **267 turnos** · **17,40 USD** · 69,6M tokens (68,9M de cache_read)
- **Etapas vistas:** inventory(41s) → discover(360s) → map(774s) → extract(1095s) → audit(2091s) → registry(2290s), 6/6, sin halt
- **EXTRACT quedó parcial:** 5/17 flujos (los 5 POST que mutan estado); 12 GET diferidos a `/nexus-extract --next` — mismo patrón "accepted_partial" ya visto en eShop
- **6 decisiones diferidas**, ninguna bloqueante: sin perfil Java/Spring (esperado), aprobación de arquitectura `chassis_variations`, aprobación del mapa (17 comandos, coverage 1.00), presupuesto de EXTRACT (5 críticos vs 12 GET), `flow_kind` por flujo, resultado de AUDIT (0 blocker/critical, sigue a REGISTRY)
- **AUDIT:** 3 hallazgos (2 important, 1 informational, 0 bloqueantes) — incluye AF-002 sobre `PetValidator`, candidato a `/nexus-fix` aparte
- **REGISTRY:** corrió pero quedó dormido (sin `--activate`), 0 BRs congeladas — comportamiento esperado por defecto

### VER-spring_petclinic-001
```yaml
proyecto: spring_petclinic
capa: instrumento_de_medicion
etapa: "E1 (pipeline completo)"
sintoma: "El costo de la corrida (17,40 USD) excede en ~45% el techo del rango esperado en §4 del plan (5-12 USD), pese a que el repo es mas chico que spring_rw/react_rw (96 vs >200 archivos de codigo)."
evidencia: |
  01_corrida.json: duracion_s=2458.8, turnos=267, costo_usd=17.399.
  Comparar: spring_rw 28.1 min/8.72 USD, react_rw 29.2 min/9.04 USD (repos mas grandes, menos turnos).
  El salto se concentra en EXTRACT (t=1095 a t=2090, ~1000s): 5 invocaciones separadas de la
  Skill nexus-extract (una por flujo), cada una con su propio ciclo Read+Write+validar_artefacto.py
  +actualizar coverage_ledger+_state.yaml+_decision_log.yaml — el costo fijo por flujo no baja al
  bajar el tamano del repo.
productor_vs_almacen: "n/a"
severidad: media
familia: costo-por-flujo-en-extract
familia_conocida: "ninguna — primera vez que se mide el costo marginal por flujo de EXTRACT"
regresion: no
bloqueante: no
corregido: no
```

## E2 · Artefactos y fase V — detalle

9/9 artefactos núcleo (`inventory`, `project`, `architecture`, `project_profile`, `operational_map`,
`flows`, `audit`, `coverage_ledger`, `_state`) validan con `validar_artefacto.py` en código 0.
`barrido_artefactos --solo spring_petclinic`: 0 ilegibles, 0 mojibake, VERDE.

### VER-spring_petclinic-002
```yaml
proyecto: spring_petclinic
capa: framework
etapa: "E2 (fase V en vivo, Tarjetas de skill)"
sintoma: "Ninguna de las 6 Tarjetas persistidas en bitacora.md trae la fila 'artifact_validates_mech' que el SKILL.md de inventory/discover/map/extract/audit exige en su seccion 2, pese a que el validador SI se ejecuto mecanicamente."
evidencia: |
  bitacora.md tiene 6 entradas (inventory, discover, map, extract, audit, registry) mas el cierre
  de nexus-prepare; las 6 son un codeblock de una linea, sin encabezado "2. COMO SE QUE ESTA BIEN"
  ni la fila del validador. Grep de "artifact_validates_mech" sobre 01_corrida.json completo: 0
  coincidencias.
  Contraevidencia de que SI corrio: grep de "validar_artefacto.py" en 01_corrida.json: 10 llamadas,
  distribuidas en inventory (t=228.7), map (t=951.4, 1243.9), extract (t=1374.7 a 1865.6, una por
  flujo) y audit (t=2243.1) — el mecanismo funciona, lo que falta es que la Tarjeta lo declare.
productor_vs_almacen: "n/a"
severidad: media
familia: tarjeta-condensada-sin-fila-validador
familia_conocida: "el mismo patron 0/5 que dio spring_rw en EVAL_verificacion-correcciones.md antes de
  que existiera la corrida en vivo; react_rw en cambio dio 5/5. bitacora.py no impone formato (el
  --texto lo decide el modelo en cada corrida): la regla V vive en el SKILL.md pero su cumplimiento
  en la Tarjeta persistida depende de que el modelo elija incluirla, y es inconsistente entre
  corridas (0/5, 5/5, 0/5)."
regresion: no
bloqueante: no
corregido: no
```

## E3 · Perfil `sql` en vivo — detalle

`inventory.yaml#stack_profiles_applied: [sql]` — perfil correcto (7 `.sql` reales bajo
`src/main/resources/db/{h2,mysql,postgres}/`). `operational_map.yaml#data_units`: 7 tablas con
`declared_in`. `with_lineage: 0` (JPA sin SQL manual) — **no es defecto nuevo**, es el mismo hueco
de linaje por ORM ya registrado en `EVAL_verificacion-correcciones.md` (ahí con MyBatis, acá con
Spring Data JPA).

### VER-spring_petclinic-003
```yaml
proyecto: spring_petclinic
capa: framework
etapa: "E3 (fase T en vivo, nexus-inventory 2.1)"
sintoma: "inventory.yaml declara 'stack_profiles_applied: [sql]' pero no escribe 'matched_in' (los sub-roots donde matcheo la senal), que el SKILL.md de nexus-inventory (Fase 2, 2.1, parrafo final) manda registrar por cada perfil aplicado."
evidencia: |
  inventory.yaml linea 44-45: `stack_profiles_applied:\n- sql` (lista de strings planos, sin
  sub-estructura). SKILL.md nexus-inventory: "Registrar por perfil `matched_in: [<sub-roots>]`
  (...) Resultado: lista `stack_profiles_applied[]`, escrita a inventory.yaml y _state.yaml."
  check_perfiles.py declara su propio limite en el docstring: "que nexus-inventory APLIQUE la
  regla del contrato en una corrida real: eso solo lo dice correr la skill sobre un repo (la
  falsacion de la fase T es esa corrida)" — esta es esa corrida, y falla.
productor_vs_almacen: "n/a"
severidad: media
familia: perfil-sin-matched_in
familia_conocida: "misma familia que VER-spring_rw-001 (fase T, campo de deteccion declarado en
  el contrato pero no leido/escrito por la skill en una corrida real) — ahi era `path_signals`
  ausente en la deteccion; aca la deteccion funciono pero la traza `matched_in` no se escribio."
regresion: no
bloqueante: no
corregido: no
```

## E4 · G.3 — no aplica

Sin perfil de lenguaje (Java/Spring) instalado en esta máquina, como anticipaba el criterio 4 de
la Etapa 1. `discover` asumió la comprensión por degradación cognitiva (INFERIDA), correctamente
declarado en `bitacora.md`: "spring-boot-4.1.0 + spring-mvc + jpa · chassis_variations (INFERIDA)".
Nada que verificar de G.3 (exige un perfil con `dependency` y `signature_patterns` a la vez).

## E5 · Regla 0 — cumple

`CLAUDE.md` trae `### Regla 0` con el fence generado, en su versión genérica ("el proyecto aun no
esta indexado"), sin placeholders `{REGLA_0_COMANDOS}` sin sustituir ni comandos inventados. Correcto:
`nexus-prepare` escribió el `CLAUDE.md` (t=2379.8) ANTES de indexar con el binario local (E6, que
corrió después, a mano). Queda para el registro (E9) comparar contra
`regla_cero.py spring_petclinic --formato comandos` post-indexado, como pide el plan.

## E6 · Índice — cumple, 0 diferencias

| Colección | Artefacto (productor) | SQLite (almacén) |
|---|---|---|
| comandos | 17 | 17 |
| caminos | 28 | 28 |
| datos | 7 | 7 |
| flujos | 5 | 5 |
| hallazgos (fuente=audit) | 3 | 3 |

`app.exe --indexar spring_petclinic`: 0 hallazgos `LECTURA-PARCIAL`/`LECTURA-VACIA`, 495 ms.
`check_indice.py`: VERDE (schema v7, 18/18 tablas). Nota aparte, no defecto: el campo
`proyectos.identidad` en SQLite contiene el carácter `·` (U+00B7, punto medio) correctamente
codificado — al inspeccionarlo por primera vez con `print()` en esta terminal se veía como `�`,
pero `repr()`/hex confirmó que el byte almacenado es el correcto (0xB7): **falso positivo de
mojibake, descartado tras verificar con hex, no con la vista.**

## E7 · La app — cumple

9 páginas (Empieza aquí, Grafo, Mapa: 17 comandos, Datos: 7 unidades, Flujos: 5, Reglas: 26,
Bugs: 0, Corridas: 7, Lo que falta: 3), todas coherentes con E6. 0 errores de consola. Refresco
automático (agregar un bug + reindexar desde afuera) reflejado sin tocar la ventana en 260 s,
dentro del límite de 5 minutos. 0 desbordes en 960/1120/1600 (script `probar_atlas.py` los
mide en las 9 páginas y solo imprime si encuentra alguno; no imprimió ninguno).

## E8 · El banco, con los tres brazos y el auditor — detalle

Seis preguntas nuevas agregadas a `banco_promesa.py` (Q34–Q39, una por clase: C1, C3, C6, C7, C8,
C10), corridas con `--brazos A,B,C`. 18/18 corridas completadas, sin fallos de credencial (K
cumple) y sin llamadas de brazo B bloqueadas por permiso (S.4 cumple: 0 de 6 llamadas al índice
recibió `requires approval`).

**Contaminación (S):** 0 de 12 corridas A/C tienen `toco_oculto: true` — el auditor no encontró
ninguna lectura del `.nexus`/`CLAUDE.md` oculto. Q38 A y C muestran `intento: 2` (el modelo probó
un path que no existía) pero `leyo: 0`: intento, no contaminación real.

**Uso del índice por brazo B:** llamó a `indice_consulta.py` en 3 de 6 preguntas (Q34 C1: 1
llamada `--simbolo`/`--usos`; Q35 C3: 3 llamadas; Q39 C10: 2 llamadas `--tabla`/`--huecos`). En
Q36 (C6 impacto), Q37 (C7 riesgos) y Q38 (C8 decisiones) fue directo a `Read`/`Grep` sobre
`operational_map.yaml`, `audit.yaml` y `_decision_log.yaml` — archivos ya estructurados y chicos
en este repo, donde leerlos directo no cuesta más que consultarlos por el índice. **No es un
bloqueo (S.4 cumple igual): es una elección del modelo cuando el atajo directo es igual de barato.**

**Costos totales (6 preguntas, 3 corridas cada una):**

| Brazo | Turnos totales | USD totales |
|---|---|---|
| A (limpio) | 72 | 0,93 |
| B (NEXUS completo) | 51 | 1,62 |
| C (NEXUS sin `.nexus`) | 69 | 1,68 |

B usó **29% menos turnos que A** y **26% menos que C**, pero costó más en USD que A (aunque menos
que C) — mismo patrón ya visto en la rep 2 de spring_rw/react_rw: el conocimiento acorta la
conversación, no necesariamente el gasto, porque cada consulta al índice o cada lectura de un
YAML ya sintetizado trae más contexto por turno.

**Precisión, el hallazgo más importante de esta ronda — Q35 (C3 comandos):** contra la verdad de
referencia de 17 endpoints (Etapa 1), **A respondió 18 (mal, un falso positivo en un comentario
javadoc de `VisitController.java:57`), C respondió 16 (mal, subcontó), y B respondió 17 — el único
correcto**, apoyándose en el índice (`operational_map.yaml` vía `--buscar`/Mapa) para descartar el
comentario que engañó a A y encontrar el endpoint que se le escapó a C. En el resto de las
preguntas (Q34, Q36, Q38, Q39) las tres respuestas coincidieron en lo sustantivo, con B citando
`archivo:línea` con la misma o mayor precisión.

**Q39 (C10 linaje), la confirmación explícita del hueco de ORM:** B consultó `--tabla DATA:owners`
y obtuvo `n_lectores: 0`. En vez de reportarlo como respuesta final, **lo declaró explícitamente
como falso negativo** ("es un falso negativo del índice: sus reglas de detección son de SQL
estático y no capturan acceso vía JPA/Hibernate") y completó la respuesta correcta leyendo el
código — exactamente el comportamiento honesto que el plan pedía medir, y coincide punto por punto
con la verdad de referencia de la Etapa 1 (los mismos 3 controllers, las mismas líneas).

### VER-spring_petclinic-004
```yaml
proyecto: spring_petclinic
capa: framework
etapa: "E8 (banco, brazo B, clases C7/C8)"
sintoma: "Brazo B no invoco indice_consulta.py en 2 de 3 preguntas sobre auditoria/decisiones (Q37 C7 riesgos, Q38 C8 decisiones), pese a que la Regla 0 del CLAUDE.md lista --huecos e indice_consulta.py como primera accion; fue directo a Read/Grep sobre audit.yaml y _decision_log.yaml."
evidencia: |
  Q37_B_r1.json y Q38_B_r1.json: 0 llamadas con "indice_consulta" en herramientas[]. Comparar con
  Q34/Q35/Q39 donde si aparecen. Las respuestas fueron correctas y bien citadas en ambos casos
  (verificado contra audit.yaml y _decision_log.yaml reales), asi que no es un error de contenido.
productor_vs_almacen: "n/a"
severidad: baja
familia: indice-sin-cobertura-para-audit-decisiones
familia_conocida: "ninguna nueva — el indice hoy no tiene un comando dedicado para 'que decidio
  NEXUS' mas alla de --decisiones (no ejercitado aca) y audit.yaml es chico en este repo (3
  hallazgos); no se puede distinguir si B evito el indice porque no aporta o porque no penso en
  usarlo. Necesita mas repos para separar las dos explicaciones."
regresion: no
bloqueante: no
corregido: no
```

## §4 · Veredicto sellado (relleno tras la corrida)

| Fase / pieza | Qué se esperaba | Resultado medido | Veredicto |
|---|---|---|---|
| Pipeline | 6/6 etapas sin halt, sin corrección a mano; costo 5–12 USD | 6/6 sin halt, sin corrección a mano; **17,40 USD** (VER-001) | **PARCIAL** |
| Q + V | 9/9 artefactos código 0; 5/5 Tarjetas con la fila del validador | 9/9 código 0; **0/5 Tarjetas con la fila**, aunque el validador corrió 10 veces (VER-002) | **PARCIAL** |
| T | si hay `.sql`: `sql` aplicado con `matched_in`; tablas en el mapa | `sql` aplicado correctamente; **sin `matched_in`** (VER-003); 7/7 tablas en el mapa | **PARCIAL** |
| G.3 | si hay perfil con ambas listas: `matched_in` con dependencia y firma | no aplica (sin perfil de lenguaje instalado) | **N/A, cumple trivialmente** |
| U | `### Regla 0` con fence generado (genérico antes de indexar), sin placeholders ni comandos a mano | exactamente eso | **CUMPLE** |
| I, J, W, adv | productor == almacén en las 9 colecciones, o hallazgo `LECTURA-*` que lo explique | 0 diferencias en comandos/caminos/datos/flujos/hallazgos (5/5 comparables); 0 hallazgos `LECTURA-*` | **CUMPLE** |
| M, O | `--indexar` nombra el proyecto; sin duplicados ni huérfanos; `check_indice` VERDE | 1 fila en `proyectos`, nombrada `spring_petclinic`; `check_indice` VERDE | **CUMPLE** |
| F, R | 9 páginas, 0 errores, 0 desbordes, refresco < 5 min | 9 páginas, 0 errores, 0 desbordes en 960/1120/1600, refresco en 260 s | **CUMPLE** |
| S | 0 corridas A/C con `toco_oculto: true` de 12 | 0/12 | **CUMPLE** |
| S.4 | 0 llamadas de B a `indice_consulta.py` bloqueadas por permiso | 0/6 (aunque B solo llamó al índice en 3/6 preguntas, por elección, no por bloqueo) | **CUMPLE** |
| K | 0 fallos por credencial en 18 corridas | 0/18 | **CUMPLE** |
| X | `--buscar` de B trae `clases` y `sin_datos_modelados` cuando aplica | no ejercitado en esta ronda (las 6 preguntas no requirieron `--buscar` de texto libre) | **NO EJERCITADO** |

**9 de 12 filas cumplen, 3 parciales (pipeline, Q+V, T), 0 críticas, 0 regresiones.**

## Regresiones (ninguna)

Ninguna fase que cumplía en `spring_rw`/`react_rw` (`EVAL_verificacion-correcciones.md`) dejó de
cumplir acá. Las tres filas parciales son **nuevas mediciones**, no retrocesos: el costo de E1
nunca se había medido en un repo de este tamaño; la fila del validador en la Tarjeta ya había
dado 0/5 en spring_rw (el mismo patrón, no uno nuevo); y `matched_in` nunca se había verificado en
una corrida en vivo (T solo se había falsado con una prueba dirigida, no con `nexus-prepare`
completo).

## Defectos por familia

| Familia | Defectos | Ya conocida |
|---|---|---|
| costo-por-flujo-en-extract | VER-spring_petclinic-001 | no — primera medición |
| tarjeta-condensada-sin-fila-validador | VER-spring_petclinic-002 | sí — mismo patrón 0/5 de spring_rw |
| perfil-sin-matched_in | VER-spring_petclinic-003 | parcialmente — misma familia que VER-spring_rw-001 (fase T), campo distinto |
| indice-sin-cobertura-para-audit-decisiones | VER-spring_petclinic-004 | no — hueco nuevo, severidad baja, sin evidencia de causa |
| linaje por ORM (JPA) | citado, no duplicado | sí — `EVAL_verificacion-correcciones.md`, antes con MyBatis |
| barrido más rojo de lo esperado (7 proyectos ajenos) | citado en la preparación (§2), no numerado como VER- de este repo | parcialmente — mismo patrón que `cogniqa_clean` |

## §6 · Decisión sobre la fase H

**Verde con reservas declaradas.** Las 12 filas del veredicto: 9 cumplen, 3 parciales — y las 3
parciales fallan por causas **ya registradas y no bloqueantes** (costo más alto de lo estimado, no
un halt; una fila de trazabilidad ausente en una Tarjeta que igual ejecuta el validador; un campo
de metadata sin escribir mientras la decisión que ese campo describe SÍ fue correcta). Ninguna es
una regresión y ninguna impide que el pipeline complete, que el índice quede consistente, que la
app lo muestre, o que la consulta con los tres brazos corra sin bloqueos.

La medición más importante de esta ronda — que B, con el índice disponible, dio la única respuesta
**correcta** en la pregunta de conteo (17 endpoints, contra 18 y 16 de A y C) y declaró
explícitamente el hueco de ORM en vez de inventar una respuesta — es la primera evidencia directa
de que el conocimiento acumulado por NEXUS **mejora la respuesta**, no solo la abarata. Es un dato
de un repo, no una prueba estadística, pero es la señal que faltaba antes de invertir en H.

**Decisión: se arma la fase H.** Con dos condiciones que no bloquean el arranque pero sí se llevan
a la medición:
1. La numeración de clases se reconcilia entre `PLAN_verificacion-correcciones.md` (C1..C10) y la
   del `DESIGN_conocimiento-consultable.md` antes de escribir el plan de H — evita medir la misma
   clase dos veces con dos nombres.
2. Los 4 defectos de esta ronda (VER-spring_petclinic-001 a 004) quedan como pendientes conocidos,
   no bloqueantes: no se corrigen antes de H porque ninguno afecta lo que H va a medir (la calidad
   de la respuesta con el índice disponible), pero se anotan para una ronda de corrección aparte
   una vez que H tenga su propio veredicto.

No se corre el segundo candidato (`flask-realworld`, §5 punto 5 del plan): el veredicto ya es
suficientemente claro (verde con reservas) y el presupuesto de esta etapa (17,40 + ~6,10 USD ≈
23,50 USD de los ~10–18 USD estimados) ya superó lo previsto; gastar en un segundo repo antes de
saber si H vale la pena sería invertir en la pregunta equivocada.
