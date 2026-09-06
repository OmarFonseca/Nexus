# DESIGN · Correcciones tras el pipeline sobre un repo nuevo (fases Y–AE)

Nace de `EVAL_pipeline-repo-nuevo.md` (cierre del 2026-09-06): `spring_petclinic` corrido de punta
a punta, 9 de 12 filas cumplen, 3 parciales, 0 regresiones, veredicto **verde con reservas** y H
autorizada. Continúa la numeración de `DESIGN_correcciones-pendientes.md` (que terminó en X).
**Nada de esto está hecho**: es el plan, con archivo:línea, para confirmar antes de tocar.

Regla de este documento: cada causa se leyó en el código o en la corrida cruda
(`nuevo/spring_petclinic/01_corrida.json`), no se supuso. Donde algo sigue siendo hipótesis, se
dice.

## 1. Lo pendiente, con su causa leída en el código

| Defecto | Causa exacta | Dónde |
|---|---|---|
| VER-spring_petclinic-004 (B no consultó el índice en C7 riesgos / C8 decisiones) | La Regla 0 **no ofrece** ningún comando para hallazgos ni decisiones: `comandos()` arma `--impacto/--tabla` si hay datos, `--usos/--simbolo` si hay símbolos, y siempre `--buscar/--huecos`. Nada más. `indice_consulta.py` sí tiene `--decisiones` y `--bugs`, pero **no tiene consulta de hallazgos de audit**: la tabla `hallazgos` solo se lee para drift. Un modelo al que la regla no le ofrece la herramienta, no la busca: fue directo a `audit.yaml` y `_decision_log.yaml` | `regla_cero.py:64-75` (`comandos`), `:56-61` (`disparadores`, sin «qué riesgos» ni «qué decidió»); `indice_consulta.py:455-471` (los 10 comandos), `:255` (único `SELECT` sobre `hallazgos`, para drift) |
| VER-spring_petclinic-002 (0/5 Tarjetas con la fila del validador) | Dos causas encadenadas. (a) `bitacora.py append` se invocó **una sola vez**, a los 2407 s, después de REGISTRY (2290 s): las 7 entradas de `bitacora.md` se escribieron en lote al final, con la misma hora y todas con `[ ]Registro`. La instrucción «después de cada Tarjeta» es prosa que se cumplió al cierre. (b) `append` recibe el texto que el modelo decide (`--texto`/`--archivo -`) y no calcula nada: la fila del validador depende de que el modelo la recuerde, y al final ya no tenía las Tarjetas de cada skill. El validador **sí corrió 10 veces** (t=228, 951, 1243, 1374…2243): el dato existe, la Tarjeta no lo declara | `01_corrida.json` (Bash `bitacora.py` en t=2407.3, única); `bitacora.py:106-125` (`append` guarda el texto tal cual); `nexus-prepare/SKILL.md:647-652` (la instrucción, en prosa); `check_validacion.py:61-64` exige la fila en el **SKILL.md**, no en lo que la corrida escribe |
| VER-spring_petclinic-003 (`sql` aplicado sin `matched_in`) | El contrato manda registrar `matched_in` por perfil (cuatro veces) y la skill lo repite, pero la **forma del resultado** que ambos prescriben es `stack_profiles_applied[]` como lista de `profile_id`: no hay lugar declarado donde quepa `matched_in`. El modelo escribió lo único que la forma permite. El lector de la app ya tolera un objeto (`PerfilFlexible::Objeto { profile_id }`), así que agregar campos no lo rompe; el registry sigue en `Vec<String>` | `stack_profile.contract.md:261,282,304,317`; `nexus-inventory/SKILL.md:297-313` («Resultado: lista `stack_profiles_applied[]`»); `inventory.yaml:44-45` (`- sql`); `flexible.rs:25-28`; `lectura.rs:29` (registry, strings) y `:75` (inventory, flexible) |
| VER-spring_petclinic-001 (17,40 USD; EXTRACT 1000 s) | EXTRACT corre **una invocación por flujo**: 5 `Skill nexus-extract` (t=1096, 1497, 1630, 1800, 1922) con 40, 18, 17, 14 y 17 herramientas. La parte fija de cada una: releer `flows.yaml`, copiar a preview, editar, validar, mover, editar `_state.yaml` 2–3 veces, anexar al decision log, **y escribir un script Python ad hoc para actualizar el ledger** (`solo_temporal/update_ledger_extract.py`, `…2`, `…3`, `…4`; antes `build_ledger.py`, `update_ledger_discover.py`, `update_ledger_map.py`: **7 scripts en una corrida para la misma operación**). El paso 7.5 dice «UPDATE del ledger» y no dice con qué; no existe `nexus/tools/*ledger*`. La skill acepta un solo `flow_name` (o `--next`), no una lista | `01_corrida.json` (conteo por invocación); `nexus-extract/SKILL.md:42-43` (`inputs.flow_name`, singular), `:386-390` (7.5, sin herramienta); `nexus-prepare/SKILL.md:413-421` (M6 ofrece «los k más críticos» pero los encadena de a uno); `coverage_ledger.contract.md:132` (UPDATE lo ejecutan tres skills, ninguna herramienta nombrada) |
| Bug del `scope_guard` (hallado al ejecutar) | `rel_of` convierte toda ruta a relativa del `repo_root`; una ruta fuera del repo queda `../../../Proyectos_MOFV/…` y `matches` la compara contra globs absolutos (`C:/Proyectos_MOFV/Nexus_bancos/**`) que nunca van a coincidir con un `../`. Bash con heredoc no pasa por ahí. El contrato listaba la ruta; el guard la negó igual, dos veces (Write y Edit) | `scope_guard.py:99-106` (`rel_of`), `:108-113` (`matches`) |
| Barrido en ROJO en 7 proyectos (preparación §2.2) | Estado pre-existente, dos familias: **claves repetidas** (`fix_log.yaml#status` en 3 proyectos, `command_contracts_*.yaml#user` ×4 en `adv`) y **artefactos sin encabezado** `schema_version`/`artifact_type` (los que el barrido exige por estar en `NUCLEO`). Ninguno tocado por S–X ni por G. **La tabla del EVAL atribuyó archivos al proyecto equivocado** — la correcta está en la fase AD | salida cruda de `barrido_artefactos.py` (21 líneas `x`, en orden por proyecto); `barrido_artefactos.py:70-71` (`NUCLEO`) |

Dos patrones atraviesan los cuatro defectos numerados:

1. **Prosa que se cumple a veces** (002, 003): la instrucción existe en el SKILL.md, el gate en frío
   la encuentra ahí y da verde, y la corrida real no la ejecuta o no tiene dónde escribirla. Es
   la misma clase que VER-spring_rw-002 (fase Q). La corrección no es más prosa: es que la
   herramienta **calcule** lo que hoy se le pide recordar al modelo, o que la **forma** tenga el
   campo.
2. **Lo que el índice tiene y la regla no ofrece** (004), y **lo que se repite y no es
   herramienta** (001): el conocimiento estaba (hallazgos indexados, el ledger con contrato) y el
   camino para usarlo no.

## 2. Decisiones

1. **Y y Z van antes de la corrida de H.** H mide qué hace brazo B con el índice disponible; si
   la Regla 0 sigue sin ofrecer hallazgos/decisiones, H medirá la regla vieja. Y cuesta ~1 USD
   en modelo; Z cuesta 0 y su falsación en vivo la da la propia corrida de H.
2. **La fila del validador la calcula `bitacora.py`, no la recuerda el modelo.** `append` conoce
   la skill: corre `validar_artefacto.py` sobre los artefactos que esa skill produce y antepone la
   fila. Además estampa cuándo la entrada llegó tarde (avance del pipeline más allá de la etapa de
   la skill), para que «anexado en lote al final» quede visible en vez de pasar por cumplimiento.
3. **`matched_in` tiene un lugar en la forma**, y la forma cambia solo donde el lector la tolera:
   objetos en `inventory.yaml` (que `PerfilFlexible` ya acepta), strings donde el registry y
   `_state.yaml` esperan strings (`lectura.rs:29`). No se rompe un lector para arreglar una traza.
4. **El ledger se actualiza con una herramienta, y EXTRACT acepta un lote.** Siete scripts ad hoc
   por corrida es la evidencia de que la operación pide una herramienta; y la parte fija por
   invocación es la evidencia de que k flujos elegidos en M6 deberían ser una invocación. Lo
   primero es cierto por construcción; lo segundo se mide, no se promete.
5. **El `scope_guard` y el saneamiento del parque exigen autorización aparte.** `hooks/**` está
   fuera del scope de toda tarea normal (`framework_guard`), y cada `.nexus/` ajeno es de su
   proyecto. Se dejan escritos con el cambio exacto para que la autorización sea un «sí» y no un
   análisis.
6. **Lo que no se corrige ahora** y por qué, en §5: linaje por ORM (perfil nuevo, diseño propio),
   app instalada (elevación), T-29/T-32/T-33 (independientes de H).

## 3. Fases

### Fase Y · La Regla 0 ofrece lo que el índice tiene: hallazgos y decisiones · modelo: ~1 USD

**Causa comprobada:** `regla_cero.py:64-75`; `indice_consulta.py:455-471`.

1. `indice_consulta.py`: nuevo `--hallazgos <proyecto> [--severidad critica,alta] [--fuente audit]`
   sobre la tabla `hallazgos` (`project_id, fuente, hallazgo_id, severidad, texto, estado, file,
   line` — ya existe, esquema v7, sin cambio de DDL), ordenado por severidad y con
   `archivo:línea`. Mismo formato JSON que `--bugs`. Registrar en `indice.contract.md` §consultas.
2. `regla_cero.py#que_tiene` devuelve además `n_hallazgos` (fuente `audit`) y `n_decisiones`
   (`decisions` del `_state.yaml` ya indexadas — esquema v4). `comandos()` agrega
   `--hallazgos <pid>` si hay hallazgos y `--decisiones <pid>` si hay decisiones, **después** de
   los de datos/símbolos y antes de `--buscar`. `disparadores()` agrega «qué riesgos o hallazgos
   tiene este sistema» y «qué decidió NEXUS solo y qué quedó pendiente de mí». Una sola fuente: el
   hook y la plantilla de prepare la heredan sin tocarlos (B62).
3. `test_regla_cero.py`: dos casos nuevos (índice con hallazgos → aparece el comando; sin
   hallazgos → no aparece). `check_routing.py` (B58/B62): la lista de comandos que exige coincide
   con `regla_cero.comandos()` para un proyecto de fixture con todo (evita que el check tenga su
   propia lista).
4. Refrescar a mano el fence de `CLAUDE.md` en `spring_petclinic` con `regla_cero.py
   spring_petclinic --formato comandos` (es lo que E5 dejó pendiente para después de indexar).

**Falsación:** `test_regla_cero` ROJO antes del cambio en los dos casos → VERDE. Repetir **Q37 y
Q38 solo brazo B** (`banco_promesa.py --solo Q37,Q38 --brazos B`): `herramientas[]` trae al menos
una llamada a `indice_consulta.py` en cada una (hoy: 0 y 0). Costo ≈ 0,55 USD. **Lo que no
prueba:** que B lo prefiera cuando el YAML directo es igual de barato — eso lo dirá H con más
repos.

**Acoplamiento (framework_coupling.md):** B62 (Regla 0), B58 (routing), fila nueva del contrato
del índice para `--hallazgos`.

### Fase Z · La bitácora calcula la fila del validador y estampa lo tardío · modelo: 0

**Causa comprobada:** `bitacora.py:106-125`; `01_corrida.json` t=2407.3; `check_validacion.py:61-64`.

1. `bitacora.py`: tabla `ARTEFACTOS_POR_SKILL` — `nexus-inventory: [inventory, coverage_ledger]`,
   `nexus-discover: [project, architecture, project_profile]`, `nexus-map: [operational_map]`,
   `nexus-extract: [flows]`, `nexus-audit: [audit]`. `append --skill X` corre
   `validar_artefacto.validar()` sobre cada uno que exista en `<repo>/.nexus/` y **antepone** al
   texto la fila `artifact_validates_mech  validar_artefacto.py -> <rc> (<n>/<n> artefactos)`.
   Si algún artefacto no valida, la fila lo nombra y `append` termina con código 1 **después** de
   escribir (la bitácora registra, no bloquea: es lo que decidió la fase C sobre gates).
2. `append` compara la etapa de la skill (posición en `ETAPAS`) con `avance()["actual"]`: si el
   pipeline ya va más de una etapa adelante, la entrada lleva `anexada_tarde: etapa <n> de 6 al
   escribirse`. Con eso, las 7 entradas de esta corrida habrían dicho «tarde» en vez de parecer
   cumplimiento.
3. `check_validacion.py` (B60): además de la regla y la fila en el SKILL.md, exige que
   `bitacora.py#ARTEFACTOS_POR_SKILL` contenga las 5 skills — la fila pasa de prosa verificada a
   cómputo verificado.
4. `nexus-prepare/SKILL.md:647-652`: la instrucción se mueve al bloque de handoff de cada skill
   (1.x, junto a `avance`) y dice «inmediatamente después de la Tarjeta de <skill>, antes de
   invocar la siguiente». Sigue siendo prosa; lo que ya no es prosa es la fila (paso 1) ni el
   retraso (paso 2), que se ven aunque la instrucción se cumpla tarde.
5. Reescribir las 7 entradas de `spring_petclinic/.nexus/bitacora.md`: **no**. La bitácora solo
   crece (docstring). Se anexa una entrada `nexus-prepare · nota` con la fila calculada hoy para
   los 9 artefactos, como evidencia de que el mecanismo ya existe.

**Falsación:** test unitario con un `.nexus/` de fixture: `append --skill nexus-map` con
`operational_map.yaml` válido → fila `-> 0`; con el YAML roto a propósito → fila nombra el error y
rc 1; entrada de `nexus-inventory` con `_state.yaml` en etapa 6 → `anexada_tarde`. **En vivo:** la
corrida de H (o la próxima `nexus-prepare`) debe dar 5/5 filas en `bitacora.md` sin depender del
modelo. Costo 0 ahora.

**Acoplamiento:** B57 (forma de la bitácora: `derivacion.rs` deriva `corridas.hallado/.hecho`
de las líneas 1–3 de la Tarjeta — la fila antepuesta **desplaza esas líneas**; hay que anteponerla
**después** de la línea 3 o enseñarle a `derivacion.rs` a saltarla; bench I8 lo mide), B60.

### Fase AA · `matched_in` tiene dónde escribirse · modelo: ~1,5 USD

**Causa comprobada:** `nexus-inventory/SKILL.md:297-313`; `stack_profile.contract.md:317`;
`flexible.rs:25-28`; `lectura.rs:29,75`.

1. `stack_profile.contract.md` §4, párrafo final («Resultado…»): la forma pasa a ser
   ```yaml
   stack_profiles_applied:
     - profile_id: sql
       matched_in: [src/main/resources/db]
       basis: path_signal          # dependency | signature | presence | path_signal
   ```
   en `inventory.yaml`; en `_state.yaml` y en el registry sigue la lista de `profile_id` (strings),
   porque `lectura.rs:29` y quien lea `_state` esperan strings. Un solo párrafo declara ambas.
2. `nexus-inventory/SKILL.md:311-313`: cita ese párrafo en vez de decir «lista» — B37 ya cruza
   perfil↔contrato; la skill deja de tener su propia copia de la forma.
3. `validar_artefacto.py --tipo inventory --exigir-perfiles`: si `stack_profiles_applied` no
   está vacía, cada entrada debe ser un mapa con `profile_id` y `matched_in` no vacío. **Solo lo
   usa la skill** en su `objective_check` (`artifact_validates_mechanically` gana el flag); el
   barrido **no** lo pasa, para no volver rojos los 20 inventarios viejos que son strings.
4. `flexible.rs:27`: `Objeto { profile_id: Option<String> }` ya ignora campos extra; **sin
   cambio**. `bench_indice.py` I1: el fixture gana un perfil en forma de objeto con `matched_in` y
   el conteo de `perfiles` sigue siendo `["sql"]`.

**Falsación:** `validar_artefacto.py … --exigir-perfiles` sobre el `inventory.yaml` actual de
`spring_petclinic` → ROJO. Correr **solo `nexus-inventory`** sobre `spring_petclinic` (borrando
`inventory.yaml` y `coverage_ledger.yaml`, no el resto; ~5 min, ~1,5 USD) → `matched_in:
[src/main/resources/db]`, `basis: path_signal`, y el flag en VERDE. `app.exe --indexar` → I1 en
verde, `proyectos.perfiles = ["sql"]`.

**Acoplamiento:** B37 (perfiles), B60 (validador), B61 (forma nueva de un campo que el índice lee).

### Fase AB · El ledger es una herramienta y EXTRACT acepta un lote · modelo: ~3 USD

**Causa comprobada:** `01_corrida.json` (5 invocaciones, 106 herramientas, 7 scripts ad hoc);
`nexus-extract/SKILL.md:42-43,386-390`; `coverage_ledger.contract.md:132`.

1. `nexus/tools/ledger.py update --repo <r> --skill <s> --unit <ID> [--understanding …]
   [--behavior-modeled] [--confidence …] [--crear]`: implementa la operación UPDATE del contrato
   (§132) y solo esa; escribe a `.tmp`, valida con `validar_artefacto`, mueve; idempotente. Las
   tres skills que hoy hacen UPDATE (discover 4.x, map, extract 7.5) lo invocan en vez de
   describirlo. El contrato §132 lo nombra como **la** forma de UPDATE.
2. `nexus-extract`: `inputs.flow_names: {required: false}` (lista) además de `flow_name`;
   `--lote a,b,c` en la invocación. Con lote: **una** lectura de `flows.yaml`, **una** copia a
   preview, **una** validación y promoción, **una** edición de `_state.yaml`, **una** llamada a
   `ledger.py` con N unidades; el decision log sigue con una entrada por flujo (es lo que el
   architect revisa). Las dos preguntas por flujo (`flow_kind`, revisión) se difieren igual, en
   bloque.
3. `nexus-prepare/SKILL.md:413-421` (M6): el «recomendado: los k más críticos» se ejecuta como
   `--lote` con esos k slugs, no como k invocaciones.

**Falsación:** `ledger.py`: test unitario (UPDATE sobre fixture; segunda corrida idéntica no cambia
el archivo). Lote: `/nexus-extract --lote` con **3 de los 12 GET pendientes** de `spring_petclinic`
y comparar contra la corrida: hoy 16,5 herramientas/flujo de promedio en las invocaciones 2–5; el
criterio es **≤ 10 herramientas/flujo** y 0 scripts en `solo_temporal/` al terminar. Costo ≈ 3 USD.
**Declarado:** el ahorro total en USD de una corrida completa solo se sabe en la próxima corrida
completa (la de H o un tercer repo); el ahorro por flujo sí se mide acá.

**Acoplamiento:** `framework_coupling.md` fila nueva: `ledger.py` ↔ `coverage_ledger.contract.md`
§UPDATE ↔ las tres skills que lo llaman (con verificador: un grep de que las tres lo invocan).

### Fase AC · El `scope_guard` acota rutas absolutas fuera del repo · modelo: 0 · **exige autorización** (`hooks/**`)

**Causa comprobada:** `scope_guard.py:99-113`.

1. `rel_of` devuelve, además del relativo, el absoluto normalizado con `/`; `matches(rel, abs,
   globs)` prueba el relativo contra los globs relativos y el absoluto contra los globs que
   `os.path.isabs()` reconoce (los `C:/…` del contrato). Sin eso, todo `scope_in` absoluto es
   decorativo y el ejecutor termina rodeando por Bash, que es justo lo que el guard no acota.
2. Test en `skills/nexus-anclaje/hooks/tests/`: contrato con `C:/x/y/**` → Write a `C:/x/y/z.md`
   permitido, a `C:/x/w/z.md` negado; los relativos siguen igual.
3. **No se toca** lo que `framework_coupling.md:224` deja anotado (`out_deny` sin registrar en 5
   de 5 sitios): es otro defecto, con su propia fila; se cita, no se mezcla.

**Falsación:** los dos Write de la Etapa 1 (`00_candidato.md`) y E8 (`banco_promesa.py`) que hoy
fallan → pasan; un Write a `C:/Proyectos_MOFV/otro/` → sigue negado.

### Fase AD · Saneamiento del parque (barrido ROJO) · modelo: 0 · **exige autorización por proyecto**

La atribución correcta, leída de la salida cruda (21 líneas `x`, en el orden en que el barrido las
imprime por proyecto); **reemplaza la tabla de `EVAL_pipeline-repo-nuevo.md` §Sanidad previa, que
está mal**:

| Proyecto | Archivo:línea | Qué tiene | Corrección exacta (cada una es una decisión) |
|---|---|---|---|
| `agents_template` | `fix_log.yaml:585` | clave `status` repetida en `FIX-20260709-001` | conservar la copia más reciente, borrar la otra |
| `asistente_fiscalia` | `builds/BUILD-20260618-001.yaml:13` | `: ` sin comillas en un valor de texto | entrecomillar el valor |
| `asistente_fiscalia` | `fix_log.yaml:139` | `status` repetido en `FIX-20260626-001` | idem agents_template |
| `adv` | `_state.yaml`, `audit.yaml` | sin `schema_version`/`artifact_type` | agregar encabezado (forma anterior a 1.20) |
| `adv` | `captures/turn_distribution_observed.yaml:74` | mapeo mal cerrado | cerrar el bloque |
| `adv` | `command_contracts_{BI,CDD,LPR,SARO}.yaml:194,59,60,235` | clave `user` repetida en un ejemplo | convertir el segundo `user:` en un ítem nuevo de la lista |
| `cogniqa_clean` | `flows.yaml:122`, `operational_map.yaml:137` | valores sin comillas (T-28, ya conocido) | entrecomillar |
| `pronostico_incidentes` | `audit.yaml`; `fix_log.yaml:178` | sin encabezado; `status` repetido | encabezado; una copia |
| `simulacro` | `architecture.yaml`, `flows.yaml`, `project.yaml`, `project_profile.yaml` | sin encabezado | encabezado |
| `microdemo` | `architecture.yaml`, `project.yaml`, `project_profile.yaml` | sin encabezado | encabezado |

Tres familias, no siete casos: (1) **`fix_log.yaml#status` repetido en 3 proyectos** — el escritor
es `nexus-fix`; la corrección de fondo es que valide antes de escribir (regla Q aplicada a esa
skill), y eso es un cambio de framework, no de proyecto; (2) **sin encabezado** en 4 proyectos —
artefactos anteriores a la 1.20; `barrido_artefactos.py` podría distinguir «viejo sin encabezado»
de «roto» si `NUCLEO` se aplicara solo cuando `nexus_core_version >= 1.20` está presente en algún
artefacto hermano — evitaría rojos que no son defectos; (3) **comillas y bloques mal cerrados** —
casos sueltos, a mano.

**Propuesta:** (a) `nexus-fix` gana `artifact_validates_mechanically` para `fix_log.yaml` (framework,
sin autorización externa); (b) el barrido distingue «anterior al esquema» de «ilegible»
(framework); (c) las 17 ediciones de la tabla, **una autorización por proyecto**, con respaldo en
`%LOCALAPPDATA%/Temp/claude_barrido/<pid>/` como en G. Sin (c) el barrido sigue ROJO y no bloquea.

**Falsación:** `barrido_artefactos.py` VERDE en los proyectos autorizados; para (a), un
`fix_log.yaml` con `status` repetido en fixture → `nexus-fix` no lo promueve.

### Fase AE · Pendientes heredados que no dependen de H · modelo: 0 salvo donde se dice

| Pendiente | Qué se haría | Cuándo |
|---|---|---|
| Cablear `check_perfiles`, `check_validacion`, `check_routing` en el gate de commit | `hooks/pre-commit:55` recorre solo `check_acoplamiento check_guia check_firmas`; antes de agregar, confirmar qué cubre ya `check-consistency.py` (el commit imprime `[NEXUS consistency] OK`) para no correr dos veces lo mismo | tras AC (misma autorización de `hooks/**`) |
| T-29 registry reescrito y comentarios perdidos — **reproducido el 2026-09-06** al correr `nexus-inventory` sobre `_falsacion_petclinic`: `registry_of_projects.yaml` con 409 líneas nuevas y 380 borradas para dar de alta UN proyecto, y **11 comentarios → 0**; se restauró con `git checkout` | `nexus-inventory` anexa la entrada en vez de serializar el archivo (como `ledger.py` hace con el ledger: una herramienta `registry.py alta` que preserve el texto); verificador: los comentarios existentes sobreviven | independiente de H; **sube de prioridad**: pasó dos veces |
| T-32 `llamadas.tipo=importa` con la línea cruda | `simbolos/mod.rs`: una arista por módulo importado | independiente; app |
| T-33 `inventory.yaml#visto_por` nunca construido | exige corrida del modelo; medirlo en la corrida de H sobre un repo nuevo | con H |
| Linaje por ORM (JPA, MyBatis, Prisma) | perfil aditivo `orm-jpa` con `data_rules` sobre `@Table(name=…)`/`@Entity` y `mapper/*.xml`; es un DESIGN propio (contrato §3 v3), no una fase de este | después de H: H ya cuenta con el hueco declarado y B lo maneja bien (Q39) |
| `--tabla` sugiere la unidad más cercana; `--usos` acepta un archivo | `indice_consulta.py`: `LIKE` sobre `nombre` al no encontrar el id; `--usos` con `--archivo` | con Y (misma herramienta, mismo commit) |
| App instalada vieja (T-31) | actualizar `Program Files` — requiere elevación | decisión del architect, fuera del plan |
| `orderflow` sin `repo_root` en el registry | dar de alta o retirar | decisión del architect |

**Hallados al ejecutar Y–AD (2026-09-06), no corregidos, todos fuera del scope autorizado o menores:**

| Hallazgo | Evidencia | Dónde iría |
|---|---|---|
| **Las decisiones no se indexan**: la Regla 0 ya ofrece `--decisiones`, pero `spring_petclinic` da `n: 0` con 14 decisiones escritas | `_decision_log.yaml` tiene 14 entradas; `_state.yaml` no tiene clave `decisions`; `lectura.rs:45` solo lee `_state.yaml#decisions` | app (`src-tauri`, fuera de scope): leer también `_decision_log.yaml`, o prepare copia a `_state.yaml#decisions` |
| `nexus-extract` invocada sola escribe `bitacora.md` **a mano** (heredoc), saltando `bitacora.py append` y su fila calculada | `03_extract_lote_ab.json` t=483: `cat >> .nexus/bitacora.md << 'EOF'` | las 5 skills del pipeline: «la bitácora se anexa solo con `bitacora.py append`» (hoy solo prepare lo dice) |
| El modelo encadenó `discover` pese a «solo nexus-inventory, no sigas la cadena» | `02_inventory_aa.json`: etapas vistas inventory, discover; 2,35 USD en vez de ~1,5 | instrumento: `corrida_pipeline.py` podría cortar al ver la segunda Skill cuando se pide una sola |
| `basis` salió con texto libre tras el enum (`presence (7 archivos .sql >= min_files:3)`) y `_state.yaml` no trae `stack_profiles_applied` | `_falsacion_petclinic/.nexus/inventory.yaml:42`; `_state.yaml` sin la clave | `validar_artefacto --exigir-perfiles` podría exigir `basis` en el enum; `_state` es de la skill |
| El lote de EXTRACT no llegó a ≤ 10 herramientas/flujo: 15/flujo (45 en 3) | `03_extract_lote_ab.json` | con más flujos por lote la parte fija se amortiza más; el costo por flujo sí bajó a la mitad (0,67 vs ~1,4 USD) |

## 4. Orden de ejecución y relación con H

```
 Y  Regla 0 ofrece hallazgos/decisiones  ─┐
 Z  bitácora calcula la fila               ├─ ANTES de la corrida de H (H mide la regla que exista)
 AA matched_in con lugar en la forma      ─┘   ~2,5 USD, ~1 h
 AB ledger.py + extract --lote            ── antes de la PRÓXIMA corrida completa (la de H, si H corre
                                              prepare sobre un repo nuevo) · ~3 USD
 AC scope_guard rutas absolutas           ── cuando el architect autorice hooks/**; no bloquea H
 AD saneamiento del parque                ── cuando el architect autorice por proyecto; no bloquea H
 AE heredados                             ── después de H, salvo lo que comparte commit con Y
```

Total en modelo: **≈ 6 USD** (Y 0,55 · AA 1,5 · AB 3 · el resto 0). Nada de esto repite el plan
del pipeline entero: cada falsación re-corre **solo lo que la fase toca**.

## 5. Lo que este plan NO hace

- No corrige el hueco de linaje por ORM: es un perfil nuevo con contrato propio, y H ya lo tiene
  como hueco declarado (B lo dijo solo en Q39).
- No baja el costo del pipeline por decreto: AB hace herramienta lo que se repetía y mide el
  ahorro por flujo; el ahorro por corrida se lee en la siguiente corrida completa.
- No toca `hooks/**` ni ningún `.nexus/` ajeno sin la autorización que cada fase declara.
- No reescribe la bitácora de `spring_petclinic`: solo crece.

## 6. Lo que exige decisión del architect antes de ejecutar

1. **Aprobar Y, Z, AA, AB** (framework y una herramienta nueva; ~6 USD; van antes de H).
2. **Autorizar AC** (`skills/nexus-anclaje/hooks/scope_guard.py`, fuera de scope normal).
3. **Autorizar AD por proyecto** — cuáles de los 7 (las ediciones exactas están en la tabla).
4. **Autorizar corregir la tabla de `EVAL_pipeline-repo-nuevo.md` §Sanidad previa** con la
   atribución de la fase AD (un solo reemplazo; el EVAL está fuera del scope de esta tarea).
5. **Decidir sobre `orderflow` y la app instalada**, que no son código.
