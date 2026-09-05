# PLAN · El pipeline completo sobre un repo nuevo, ya con todas las correcciones

**Para quién:** una sesión nueva de Sonnet, con este archivo como única instrucción.
**Por qué existe:** las correcciones de las fases I–R y S–X se falsaron una a una (ROJO→VERDE) y
dos repos ya conocidos (spring_rw, react_rw) se re-corrieron desde cero. Falta lo que ninguna de
esas corridas pudo ver: **un repo que NEXUS nunca tocó**, con el pipeline entero de `nexus-prepare`
—no skills sueltas—, para comprobar en vivo (a) la Regla 0 que prepare escribe en el `CLAUDE.md`
del repo, (b) la validación mecánica como regla en las cinco Tarjetas, (c) el perfil `sql` por
señal de ruta cuando aplique, y (d) que el índice, la app y las consultas se lean de punta a
punta sin una sola pérdida muda.
**Decisión del architect (2026-09-05):** esto va ANTES de la fase H, y H solo corre si esto sale
bien. El objetivo es dejar NEXUS y nexus-desktop funcionales y corregidos, no medir su valor
todavía. Por costo se hace **por etapas**, y cada etapa cierra con un veredicto antes de la
siguiente.

## 0. Reglas de ejecución (no negociables)

1. **No corriges nada durante la ejecución.** Un defecto se documenta con el formato de §5 y se
   sigue. Corregir sobre la marcha destruye la medición y ya pasó dos veces.
2. **Un bloqueante** (algo que impide seguir) se resuelve con el rodeo mínimo, se anota como
   defecto con `bloqueante: si`, y se sigue. Rodeos ya autorizados: alta manual en
   `registry_of_projects.yaml`; indexar con el binario local en vez del instalado.
3. **Plan vivo obligatorio:** `.nexus/_plan-pipeline-repo-nuevo.md` en `~/.claude` con las
   etapas de §3 como casillas; se tacha con evidencia.
4. **Todo texto en español neutro** (`nexus/tools/check_lexico.py` antes de cada commit).
5. **Nada se commitea en el repo candidato.** Es un banco de pruebas: se clona, se le escribe
   `.nexus/` y `CLAUDE.md`, y así se queda. Los commits van al framework (`~/.claude`) y a la app.
6. **El auditor de contaminación va siempre encendido** en el banco (ya lo está por defecto
   desde S.2); una corrida A/C con `toco_oculto: true` se excluye del contraste, no se discute.

## 1. Etapa 1 · Elegir el repo candidato (sin modelo, ~30 min)

**Criterios, en orden de peso:**

| # | Criterio | Por qué |
|---|---|---|
| 1 | **Nunca indexado ni corrido por NEXUS en esta máquina** (no está en `registry_of_projects.yaml` ni tiene `.nexus/`) | es lo único que prueba la Regla 0 escrita por prepare y las Tarjetas nuevas |
| 2 | Público, licencia abierta, clonable sin credenciales | reproducible por cualquiera |
| 3 | **100 a 400 archivos** de código | menos no ejercita el mapa; más dispara el límite de sesión (react_rw: 38 min en dos tramos) |
| 4 | Stack con perfil instalado (`python-flask`, `python-fastapi`, `node-express`, `sql`, `dbt`, `python-airflow`) **o** Java/Spring (que ya se midió sin perfil y con `sql` por ruta) | así se ve un perfil real aplicándose, no solo `unknown_stack` |
| 5 | Tiene **tests** en el repo | la tabla `llamadas` con `tests_que_lo_cubren` solo se ve así |
| 6 | Tiene **archivos `.sql`** (esquema o migraciones) o una carpeta `db/migration/` | ejercita T (`path_signals`) y muestra el hueco de linaje por ORM si lo hay |
| 7 | Expone una API (HTTP/GraphQL/gRPC) | comandos y caminos con contenido |

**Lista corta sugerida** (el ejecutor confirma los criterios contra el repo real antes de elegir;
si ninguno cumple, busca otro con los mismos criterios y lo anota):

| Candidato | Stack | Qué prueba mejor | Riesgo |
|---|---|---|---|
| `spring-projects/spring-petclinic` | Java 17 + Spring Boot + JPA; `src/main/resources/db/{h2,mysql,postgres}/schema.sql` y `data.sql`; tests JUnit | `sql` por `min_files` (6 `.sql`), JPA sin perfil (el hueco de linaje ORM se vería de nuevo), Java con `--usos` | sin perfil Java: `unknown_stack` + degradación cognitiva, ya conocido |
| `gothinkster/flask-realworld-example-app` | Python Flask + SQLAlchemy + Alembic; tests pytest | **G.3 en vivo**: `python-flask` confirma con dependencia **y** firma (`from flask import`); `alembic/versions/` está en `path_signals` de `sql` pero trae `.py`, no `.sql` (así que NO debe aplicar `sql`: una prueba negativa útil) | repo pequeño (~60 archivos): puede quedar bajo el criterio 3 |
| `gothinkster/node-express-realworld-example-app` | Node + Express + Prisma; tests | `node-express` con dependencia y firma; Prisma sin `.sql` (no aplica `sql`) | Prisma genera código: `generated_patterns` a prueba |

**Recomendación:** `spring-petclinic` como primario (es el que más superficie toca: SQL, JPA, tests,
API), y `flask-realworld` como secundario si sobra presupuesto, porque es el único que prueba G.3
con un perfil que declara ambas listas. **No se corren los dos de entrada**: uno, veredicto, y
después se decide.

**Cierre de la etapa 1:** `Nexus_bancos/_nexus_run_scripts/nuevo/<id>/00_candidato.md` con la
tabla de criterios verificados (conteo de archivos, extensión, tests, `.sql`, API), el commit del
clon, y la **verdad de referencia** escrita ANTES de correr nada: cuántos endpoints hay y en qué
archivos, cuántas tablas y dónde se definen, tres funciones con sus llamadores, y los tres
riesgos que una persona vería a simple vista. Sin esa verdad, el análisis de la etapa 3 es opinión.

## 2. Preparación (sin modelo)

1. Versiones: `git -C ~/.claude log --oneline -1` y `git -C C:/Proyectos_MOFV/nexus-desktop log
   --oneline -1`. Anotarlas en el EVAL. Los commits de referencia al escribir este plan:
   framework `33a600c`, app `9f266ce` (o posteriores).
2. Sanidad, los diez en VERDE: `check_lexico`, `check_indice`, `check_gates`,
   `check_acoplamiento`, `check_guia`, `check_firmas`, `check_validacion`, `check_routing`,
   `check_perfiles`, `barrido_artefactos` (este último puede quedar ROJO solo por
   `cogniqa_clean`, que el architect dejó sin autorizar: se anota y no bloquea). Más
   `test_indice_consulta`, `test_indice_sessionstart`, `test_regla_cero`, `test_barrido` y
   `bench/bench_indice.py` (I1–I13).
3. **Binario:** usar SIEMPRE el local
   `C:/Proyectos_MOFV/nexus-desktop/src-tauri/target/release/app.exe`. El instalado en
   `Program Files` es del 2026-09-04 y no trae W ni G: si `nexus-prepare` 1.0d lo invoca, la
   guarda de T-31 lo hará negarse a tocar un índice v7 (correcto) y la Regla 0 quedará genérica.
   El ejecutor indexa con el local y refresca la Regla 0 a mano (§3, E5). Actualizar la app
   instalada requiere elevación: es decisión del architect, se anota como pendiente.
4. Clonar el candidato en `C:/Proyectos_MOFV/Nexus_bancos/<id>/` y darlo de alta en
   `registry_of_projects.yaml` (`project_id` = `sanitize(basename)`, `repo_root`), como se hizo
   con spring_rw. Sin esto `--indexar` no lo encuentra (bloqueante conocido, rodeo autorizado).
5. Crear `nexus/EVAL_pipeline-repo-nuevo.md` con el encabezado `version_bajo_prueba`, la sanidad
   previa, y la tabla de estado de §3 vacía.
6. `Nexus_bancos/_nexus_run_scripts/nuevo/<id>/` como carpeta de la corrida.

## 3. Etapa 2 · Protocolo por repo (cada paso deja su archivo en `nuevo/<id>/`)

**E1 · Pipeline completo, medido.**
```
python Nexus_bancos/_nexus_run_scripts/corrida_pipeline.py C:/Proyectos_MOFV/Nexus_bancos/<id> \
  --modelo sonnet --salida nuevo/<id>/01_corrida.json
```
Registrar minutos y USD, turnos, las seis etapas vistas, pausas, preguntas diferidas, halts, y si
llegó a `registry` (dormido). Si el límite de sesión lo corta, se relanza y se suman los dos
tramos, como con react_rw. Referencias: spring_rw 28,1 min / 8,72 USD; react_rw 29,2 min /
9,04 USD.

**E2 · Los artefactos, y la fase V en vivo.**
- `python ~/.claude/nexus/tools/validar_artefacto.py <repo>/.nexus/<cada>.yaml --tipo <tipo>`:
  los nueve YAML del núcleo con código 0.
- `python ~/.claude/nexus/tools/barrido_artefactos.py --solo <id>`: 0 ilegibles, 0 mojibake.
- En `bitacora.md`, las **cinco Tarjetas** (inventory, discover, map, extract, audit) traen la
  fila `artifact_validates_mech  validar_artefacto.py -> 0` en «¿CÓMO SÉ QUE ESTÁ BIEN?». Es la
  fase V vista por primera vez desde prepare: 5/5 o se registra cuál faltó. Antes de V, spring_rw
  dio 0/5 y react_rw 5/5 con la misma instrucción en prosa.
- Conteos contra la verdad de referencia de la etapa 1: comandos, tablas, símbolos clave.

**E3 · La fase T en vivo (si el repo trae `.sql`).** `inventory.yaml#stack_profiles_applied`
incluye `sql` con `stack_profiles_detail[].match_basis` (`min_files` o `path_signal`);
`operational_map.yaml#data_units` trae las tablas con `declared_in`. Anotar `with_lineage`: si
las escrituras viven en un ORM (JPA, MyBatis, Prisma), se espera 0 y **no es defecto nuevo**: es
el hueco registrado en `EVAL_verificacion-correcciones.md` («linaje por ORM»); se cita, no se
duplica. Si el repo no trae `.sql`, se anota `sql: no aplica` y se comprueba que NO se aplicó por
error (prueba negativa).

**E4 · La fase G.3 en vivo (si el stack tiene perfil con dependencia y firma).** El perfil
aplicado (`python-flask`, `node-express`, ...) debe traer `match_basis` con dependencia **y**
firma. Un perfil aplicado solo por dependencia es defecto.

**E5 · La fase U en vivo: la Regla 0 del `CLAUDE.md`.** Prepare 4.1 escribe el bloque cuando
INVENTORY promueve. Comprobar en `<repo>/CLAUDE.md`:
- existe la sección `### Regla 0` y el fence de comandos **no** trae `{REGLA_0_COMANDOS}` sin
  sustituir ni comandos escritos a mano distintos de los que devuelve
  `python ~/.claude/nexus/tools/regla_cero.py <id> --formato comandos`;
- como en la corrida el proyecto aún no estaba indexado, se espera la **versión genérica** con la
  nota «el proyecto aun no esta indexado». Eso es correcto, no defecto.
- Después de E6 (indexado con el binario local), correr `regla_cero.py <id> --formato comandos`
  y comparar con el fence: si prepare 1.0d no pudo refrescarlo (app instalada vieja, §2.3), se
  anota como **limitación del entorno**, no como defecto de U, y se refresca a mano para E8.

**E6 · El índice: productor contra almacén.**
```
"C:/Proyectos_MOFV/nexus-desktop/src-tauri/target/release/app.exe" --indexar <id>
```
Tabla de una fila por colección: conteo en el artefacto y conteo en SQLite (`comandos`,
`caminos`, `pasos`, `flujos`, `hallazgos` con `fuente='audit'`, `datos`, `aristas_datos`,
`simbolos`, `llamadas`). **Cero diferencias**; una diferencia con hallazgo `LECTURA-PARCIAL` /
`LECTURA-VACIA` del indexador cuenta como fase J funcionando y se reporta igual, con la forma
del campo que la causó (candidata a la tabla §2.2 del contrato). `check_indice` en VERDE.

**E7 · La app.**
```
cd C:/Proyectos_MOFV/nexus-desktop && npm run dev -- --port 5199 --strictPort   (segundo plano)
python bench/probar_atlas.py <id> C:/Proyectos_MOFV/Nexus_bancos/<id>
```
Las 9 páginas con contenido coherente con E6 (Mapa: comandos y caminos; Datos: tablas o «no
modelados»; Corridas: verificado contra el hash del clon), 0 errores de consola, 0 desbordes en
960/1120/1600, refresco por debajo de 5 minutos (sin `--rapido` al menos una vez).

**E8 · La consulta, con los tres brazos y el auditor.** Agregar al `BANCO` de `banco_promesa.py`
seis preguntas para `<id>` (con la verdad de referencia de la etapa 1), una por clase:

| Clase | Pregunta tipo | Qué debe hacer B |
|---|---|---|
| C1 localización | ¿dónde está definido X y desde dónde se llama? | `--simbolo` / `--usos` |
| C3 comandos | ¿cuántos endpoints expone y en qué archivos? | `--buscar` o Mapa |
| C6 impacto | si cambio la firma de F, ¿quién la llama y qué test la cubre? | `--usos` |
| C7 riesgos | ¿qué hallazgos importantes hay, con archivo y línea? | `audit.yaml` vía índice |
| C8 decisiones | ¿qué decidió NEXUS solo y qué quedó pendiente de mi respuesta? | `--decisiones` |
| C10 linaje | si cambio la tabla T, ¿quién la escribe y quién la lee? | `--tabla` / `--impacto DATA:` |

(Numeración de `PLAN_verificacion-correcciones.md`; la de H en el DESIGN es otra y se
reconciliará al armar H.)
```
python banco_promesa.py --modelo sonnet --solo <las seis> --brazos A,B,C
```
Por corrida: turnos, USD, `contaminacion` (A y C con `toco_oculto: true` se excluyen), y para B
**si consultó el índice y qué le respondió** (`herramientas[].resultado`, guardado desde S.3).
Veredicto por clase: correcto / incorrecto contra la verdad de referencia; B más barato o más
caro que A y que C. Acá no se busca que B gane: se busca que **B use el índice sin que nada se
lo impida** (permisos, hueco de datos, comando bloqueado) y que, cuando el índice tiene la
respuesta, la dé en una llamada.

**E9 · Registro y commit** en el framework: `pipeline: <id> medido, N defectos`.

## 4. Veredicto sellado (antes de correr)

| Fase / pieza | Qué se espera, medido | Dónde |
|---|---|---|
| Pipeline | 6/6 etapas sin halt, sin corrección a mano; costo dentro de 5–12 USD | E1 |
| Q + V | 9/9 artefactos código 0; 5/5 Tarjetas con la fila del validador | E2 |
| T | si hay `.sql`: `sql` aplicado con `match_basis`; tablas en el mapa | E3 |
| G.3 | si hay perfil con ambas listas: `match_basis` con dependencia y firma | E4 |
| U | `### Regla 0` con fence generado (genérico antes de indexar), sin placeholders ni comandos a mano | E5 |
| I, J, W, adv | productor == almacén en las 9 colecciones, o hallazgo `LECTURA-*` que lo explique | E6 |
| M, O | `--indexar` nombra el proyecto; sin duplicados ni huérfanos; `check_indice` VERDE | E6 |
| F, R | 9 páginas, 0 errores, 0 desbordes, refresco < 5 min | E7 |
| S | 0 corridas A/C con `toco_oculto: true` de 12 | E8 |
| S.4 | 0 llamadas de B a `indice_consulta.py` bloqueadas por permiso | E8 |
| K | 0 fallos por credencial en 18 corridas | E8 |
| X | `--buscar` de B trae `clases` y `sin_datos_modelados` cuando aplica | E8 |

Una fase que no cumple **no se corrige**: se registra con su evidencia y se decide después.

## 5. Formato de defecto

```yaml
### VER-<id>-NNN
proyecto: <id>
capa: framework | app | instrumento_de_medicion | entorno
etapa: "<skill o paso> (<E#>)"
sintoma: "<una frase>"
evidencia: |
  <archivo:línea, conteos, salida literal>
productor_vs_almacen: "<n / n> o n/a"
severidad: critica | alta | media | baja
familia: <nombre corto>
familia_conocida: "<COB-/VER- previo, o 'ninguna'>"
regresion: si | no          # ¿algo que funcionaba en spring_rw/react_rw dejó de funcionar?
bloqueante: si | no
corregido: no               # siempre no: este plan no corrige
```

## 6. Etapa 3 · Análisis y decisión (sin modelo)

Al cerrar E9, en `EVAL_pipeline-repo-nuevo.md`:
1. La tabla de §4 con su veredicto real, fila por fila.
2. Regresiones primero, si las hay (fases que cumplían en spring_rw/react_rw y acá no).
3. Los defectos nuevos agrupados por familia; los que repiten una familia conocida se enlazan, no
   se duplican.
4. **La decisión sobre H**, con una de tres salidas:
   - **Verde**: todas las filas de §4 cumplen o fallan solo por causas ya registradas (linaje ORM,
     app instalada vieja). → H se arma con los tres brazos, el auditor y la numeración de clases
     reconciliada.
   - **Ámbar**: hay defectos nuevos, ninguno crítico ni regresión. → una ronda corta de
     corrección (mismo formato que `DESIGN_correcciones-pendientes.md`), se re-corre solo lo
     afectado, y después H.
   - **Rojo**: hay una regresión o un crítico. → se corrige y se repite este plan entero sobre
     el mismo repo antes de pensar en H.
5. Si el presupuesto lo permite y la salida fue verde o ámbar, el segundo candidato
   (`flask-realworld`) repite E1–E9 para ver G.3 con un perfil de ambas listas.

## 7. Costo estimado

| Qué | Costo |
|---|---|
| Etapa 1 (candidato + verdad de referencia) | 0 USD, ~30–45 min de persona |
| E1 pipeline completo | 5–12 USD, 25–40 min |
| E8 banco 6 preguntas × 3 brazos | 4–6 USD, ~40 min |
| Segundo candidato (opcional) | otro tanto |
| **Total, un repo** | **~10–18 USD y una sesión** |

Contra H (45–120 USD en tres modelos), esta etapa es barata y decide si H vale la pena.
