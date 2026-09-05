# PLAN · Cobertura universal: NEXUS y nexus-desktop sobre cinco arquitecturas distintas

```yaml
plan_id: PLAN-20260904-cobertura-universal
status: approved_for_execution        # el architect lo pidió el 2026-09-04; lo ejecuta otro modelo
ejecuta: una sesión nueva con Sonnet (recomendado) u Opus, NO la que lo escribió
repos: framework (~/.claude), app (C:/Proyectos_MOFV/nexus-desktop), banco (C:/Proyectos_MOFV/Nexus_bancos)
antecede_a: fases G y H de DESIGN_conocimiento-consultable.md (se posponen hasta cerrar este plan)
regla_central: LOS DEFECTOS SE DOCUMENTAN, NO SE CORRIGEN. Se corrigen todos juntos al final.
```

> Pedido del architect (2026-09-04): "me interesa que nexus funcione con cualquier tipo de proyecto
> (en verdad cualquiera, agentes, front, back, con o sin bd, dwh, etc) y que identifique y documente
> todo, absolutamente todo. [...] correr nexus con al menos 5 proyectos con arquitecturas diferentes,
> si se encuentran errores no actuaremos en el momento, se va a ir documentando todo para revisar y
> corregir al final, se debe medir nexus y nexus-desktop a la par".

---

## 0. Cómo usar este documento (léelo completo antes de la primera acción)

1. **Eres una sesión nueva.** No tienes el contexto de quien escribió esto. Lo que necesitas está
   en: `~/.claude/CLAUDE.md` (las reglas), `nexus/EVAL_promesa-de-nexus.md` §11 (cómo se corrió el
   pipeline sobre eshop y qué costó), §15 y §16 (las familias de defectos ya conocidas: léelas para
   reconocerlas cuando vuelvan a aparecer, no para corregirlas).
2. **No corriges nada durante la ejecución.** Ni en el framework, ni en la app, ni en las skills.
   Cada defecto se registra con el formato de §5 y se sigue. La única excepción es un
   **bloqueante**: algo que impide que la corrida continúe. Ahí se aplica el rodeo mínimo, se
   marca `bloqueante: sí` y `rodeo:` en el registro, y el rodeo también es un defecto.
   Corregir sobre la marcha contamina la medida: el proyecto 5 se mediría con un NEXUS distinto
   al del proyecto 1.
3. **Se mide NEXUS y la app a la par, sobre el mismo proyecto, en la misma sesión de trabajo.**
   El protocolo de §4 alterna: pipeline, artefactos, índice, app, consulta. No se corren los
   cinco pipelines primero y las apps después.
4. **Todo lo que se afirma se mide.** Cada celda de las tablas de §6 sale de un comando o de un
   archivo. "Se ve bien" no es un dato.
5. **Commit por proyecto** en el repo del framework (el registro `nexus/EVAL_cobertura-universal.md`
   y la carpeta de corridas). Sin push. Los clones del banco no se commitean ni se pushean
   (`Nexus_bancos/` es banco de pruebas, ver `nexus-dwh-repo-ajeno-sin-push` en memoria).
6. **Plan vivo.** Antes del primer paso, copia §4 y §8 a `~/.claude/.nexus/_plan-cobertura-universal.md`
   con el formato de `GUIA-PLAN-VIVO.md` y tacha con evidencia. Este documento no se edita durante
   la ejecución salvo la columna "estado" de §8.

---

## 1. La pregunta que responde este plan

**¿NEXUS identifica y documenta todo lo que hay en un proyecto, sea cual sea su arquitectura, y
la app lo muestra sin que nada quede vacío o mudo?**

Hasta hoy NEXUS se midió sobre un DWH en SQL, un proyecto Python con Airflow, y un monolito C#
(eshop). Tres arquitecturas, dos de ellas con perfil de stack. Lo que falta medir es exactamente lo
que el architect nombra: agentes, front puro, back con y sin base de datos, móvil, políglota,
herramientas sin web. Y hay un dato ya medido que obliga a esta prueba: **eshop no tenía perfil de
C# y el pipeline igual produjo 52 comandos, pero 0 caminos y 0 unidades de datos**. No sabemos si
eso es lo mejor que NEXUS puede hacer sin perfil o un defecto. Con cinco proyectos sin perfil lo
vamos a saber.

**"Documentar todo" se define así, para que sea medible** (las reglas de veredicto van en §7):

| Capa | "Todo" significa |
|---|---|
| Inventario | cada archivo del repo está en `inventory.yaml` con un `kind` distinto de `other` si es código, configuración, datos o prueba |
| Identidad | el stack, la arquitectura y las dependencias reales, con evidencia por archivo |
| Mapa | cada punto de entrada (endpoint, comando CLI, job, handler de agente, pantalla) enumerado con archivo:línea, y su camino trazado |
| Datos | cada unidad de datos (tabla, colección, archivo, cola, vector store) con quién la escribe y quién la lee, o declarada externa con su archivo |
| Flujos | al menos los comandos críticos con su comportamiento y sus reglas extraídas |
| Auditoría | hallazgos con evidencia archivo:línea |
| Huecos | todo lo que NEXUS no supo modelar, declarado con su motivo y su comando de cierre |
| Índice | cada colección del artefacto llega entera al índice (productor = almacén) |
| App | las 9 páginas del atlas con contenido, o con un vacío que explica por qué |

---

## 2. Los proyectos

Se eligen por lo que **NEXUS no tiene**: los perfiles instalados son `dbt`, `node-express`,
`python-airflow`, `python-fastapi`, `python-flask`, `python` y `sql`. Ninguno de los cinco
obligatorios tiene perfil completo, a propósito. Todos son públicos, con licencia abierta, y de
tamaño acotado para que cada pipeline cueste del orden de eshop (459 archivos, 23,8 min, 7,03 USD
con Sonnet).

| # | id | Repositorio | Arquitectura que prueba | Qué no tiene NEXUS | Tamaño esperado |
|---|---|---|---|---|---|
| 1 | `microdemo` | `GoogleCloudPlatform/microservices-demo` | **políglota**: 11 microservicios en Go, Python, Node, C#, Java; gRPC; Redis; Kubernetes | perfil de Go, Java, C#, gRPC, k8s | ~600 archivos |
| 2 | `spring_rw` | `gothinkster/spring-boot-realworld-example-app` | **back con BD**: Java, Spring Boot, MyBatis, SQLite, JWT | perfil de Java/JVM | ~150 |
| 3 | `react_rw` | `gothinkster/react-redux-realworld-example-app` | **front puro**: React + Redux, sin backend, consume una API externa | perfil de front (React/TS/JS de navegador) | ~80 |
| 4 | `jaffle` | `dbt-labs/jaffle_shop_duckdb` | **DWH con dbt**: modelos, seeds, tests, DuckDB | tiene perfil `dbt`: **es el control** de que un perfil funciona en un repo nuevo | ~40 |
| 5 | `agentes` | `crewAIInc/crewAI-examples` | **agentes**: decenas de ejemplos con crews, tools, tasks; sin BD, sin web | perfil de agentes (LLM, tools, prompts como código) | ~300 |
| 6 | `android_arch` | `android/architecture-samples` | **móvil con BD local**: Kotlin, Room, Hilt, Compose | perfil de Kotlin/Android | ~250 |
| 7 | `bat` | `sharkdp/bat` | **herramienta CLI**: Rust, sin web, sin BD, con muchos tests | perfil de Rust | ~150 |

**Obligatorios: 1 a 5.** 6 y 7 se corren si el presupuesto de §8 alcanza; son los que más se
alejan de todo lo medido (móvil y CLI compilada).

Reglas de selección que el ejecutor aplica **antes** de correr cada uno:
- `git ls-files | wc -l` ≤ 1.500. Si un repo creció por encima, se corre sobre el subárbol
  principal (`src/`) y se anota. Si aun así supera, se sustituye por la alternativa de la lista de
  abajo y se anota el motivo.
- Alternativas, en orden: front → `gothinkster/angular-realworld-example-app`; back JVM →
  `gothinkster/kotlin-spring-realworld-example-app`; agentes → `langchain-ai/chat-langchain`
  (agente + Next.js: cuenta también como front); móvil → `flutter/samples` subárbol `veggieseasons`;
  CLI → `junegunn/fzf` (Go).
- Un proyecto ya registrado en NEXUS (eshop, DWH, calitp, datahub) **no cuenta** para los cinco:
  la pregunta es qué pasa con lo que NEXUS nunca vio.

---

## 3. Preparación (una vez, antes del primer proyecto)

Paso 0 promueve a lugares durables las herramientas que hoy viven en estado de sesión. Sin esto,
la sesión nueva no las encuentra.

| Hoy (efímero) | Destino (versionado) | Qué hace |
|---|---|---|
| `~/.claude/.nexus/_parte-corrida-pipeline.py` | `Nexus_bancos/_nexus_run_scripts/corrida_pipeline.py` (ya existe una copia: verificar que sea la misma con `fc`) | corre `claude -p "/nexus-prepare"` con reloj por etapa y guarda el JSON crudo |
| `~/.claude/.nexus/_parte-probar-atlas-eshop.py` | `nexus-desktop/bench/probar_atlas.py`, parametrizado por `project_id` (hoy tiene `eshop` fijo) | las 9 páginas del atlas en Chrome real contra el índice real, más el refresco de 5 minutos |
| `Nexus_bancos/_nexus_run_scripts/banco_promesa.py` | queda donde está; se le agregan las preguntas de §4 P6 por proyecto | consulta con dos brazos y juez a ciegas |

Después de promover:
1. **Blocante real, resuelto 2026-09-04 noche**: reinstalar el `.msi` exige elevación interactiva
   (UAC) que este entorno automatizado no tiene; Windows Installer rechaza el `REINSTALL` de un
   paquete per-machine sin admin (`1625`, log: "Recache/Reinstall... will require elevation
   approval"). Verificado con bytes crudos del binario: la app de `Program Files` sigue sin la
   corrección de hoy (`comandos_sin_camino` ausente), el binario local sí la tiene. **Decisión**:
   todos los comandos de este plan (`--indexar`, `--simbolos`, `--avisar`) usan
   `C:/Proyectos_MOFV/nexus-desktop/src-tauri/target/release/app.exe` — el binario que el propio
   ejecutor compila con `cargo build --release`, sin instalador de por medio. Es la misma versión
   con la que la app de escritorio ya fue probada hoy (EVAL §14-16). El chequeo de P5 que abre
   la "app instalada de verdad" queda como verificación **informativa**: si el architect no
   actualiza `Program Files` a mano, ese chequeo mostrará una versión vieja por esta causa
   conocida, no por un defecto nuevo — anotarlo así en el registro, no como hallazgo.
2. Sanidad: `check_indice.py`, `check_lexico.py`, `check-consistency.py`, `check_gates.py`,
   `check_routing.py` en verde; `bench_indice.py` de la app en verde; `indice_consulta.py
   --proyectos` responde. Anotar en el registro la versión de CORE, el commit del framework y el
   de la app: **son la versión bajo prueba y no cambian durante el plan**.
3. Crear `nexus/EVAL_cobertura-universal.md` con la cabecera de §5 y una fila por proyecto en
   estado `pendiente`. Crear `Nexus_bancos/_nexus_run_scripts/cobertura/`.

---

## 4. Protocolo por proyecto (P1 a P8, siempre en este orden)

Cada paso deja un archivo en `Nexus_bancos/_nexus_run_scripts/cobertura/<id>/`. Los comandos van
tal cual; `<id>` y `<repo>` se sustituyen.

**P1 · Clonar y medir el repo sin NEXUS.**
```
git clone --depth 1 <url> C:/Proyectos_MOFV/Nexus_bancos/<id>
cd C:/Proyectos_MOFV/Nexus_bancos/<id> && git remote set-url --push origin no_push
git ls-files | wc -l  → archivos
git ls-files | sed 's/.*\.//' | sort | uniq -c | sort -rn | head -20  → extensiones
```
Guardar en `<id>/00_repo.txt`. Es la línea base contra la que se mide la cobertura del inventario.
Después, **la verdad de referencia** (`<id>/01_verdad.md`): la lista a mano de los puntos de
entrada reales del sistema (endpoints, comandos, jobs, pantallas, crews) y de sus unidades de
datos, hecha leyendo el repo **antes** de correr NEXUS. Es el único trabajo manual del plan y no se
salta: sin ella el "90%" de §7 no significa nada.

**P2 · Pipeline completo, medido.**
```
python Nexus_bancos/_nexus_run_scripts/corrida_pipeline.py C:/Proyectos_MOFV/Nexus_bancos/<id> --modelo sonnet --salida cobertura/<id>/02_corrida.json
```
Registrar: minutos totales y por etapa, turnos, herramientas, tokens, USD, **pausas** (cualquier
detención que haya esperado a una persona), preguntas diferidas, si llegó a READY, y el
cuestionario de cierre completo (copiarlo al registro: son las decisiones que el pipeline tomó
solo). Si se detiene y no continúa: es un defecto `bloqueante`; se anota y se reanuda con
`/nexus-prepare` de nuevo, contando la segunda corrida aparte.

**P3 · Los artefactos: qué escribió y si se puede leer.**
Para cada archivo de `.nexus/`: ¿parsea? (`python -c "import yaml; yaml.safe_load(open(f, encoding='utf-8'))"`),
¿codificación limpia? (`hooks/check-encoding.py`). Luego los conteos, con el comando exacto que
los produce guardado en `<id>/03_artefactos.md`:
- inventario: archivos totales vs `git ls-files`; unidades por `kind`; **% de archivos de código
  en `other`** (esta es la medida de "documenta todo" en la primera capa);
- identidad: stack detectado vs stack real (a mano, a partir de los manifiestos del repo);
- mapa: comandos, caminos, unidades de datos, comandos **sin** camino, unidades sin escritor;
  cruce contra `01_verdad.md`;
- flujos: extraídos / declarados; reglas; hallazgos de audit; huecos; `pending_completion`;
  `review_queue`.

**P4 · El índice: productor contra almacén.**
```
BIN="C:/Proyectos_MOFV/nexus-desktop/src-tauri/target/release/app.exe"
"$BIN" --indexar C:/Proyectos_MOFV/Nexus_bancos/<id>
python ~/.claude/nexus/tools/indice_consulta.py --proyectos
python ~/.claude/nexus/tools/indice_consulta.py --huecos <id>
"$BIN" --simbolos C:/Proyectos_MOFV/Nexus_bancos/<id> | tail -3
```
(el binario local, no el de `Program Files`: ver el bloqueo de elevación en §3)
La tabla que más defectos ha encontrado en este proyecto (§15 del EVAL): **una fila por
colección, conteo en el artefacto y conteo en la base**. Comandos, caminos, pasos, unidades de
datos, flujos, reglas, hallazgos, huecos, corridas, símbolos (el CLI contra la tabla), llamadas.
Cualquier diferencia es un defecto, aunque el proyecto diga `legible: 1`. Guardar en
`<id>/04_indice.md` junto con los hallazgos de fuente `indexador`.

**P5 · La app, en pantalla.**
```
cd C:/Proyectos_MOFV/nexus-desktop && npm run dev -- --port 5199 --strictPort   (en segundo plano)
python bench/probar_atlas.py <id>            (las 9 páginas + refresco de 5 minutos)
```
Registrar por página: líneas de contenido, botón Reindexar presente, texto esperado (§7),
desbordes en 960/1120/1600, errores de consola; el grafo: qué modos ofrece (datos, código,
símbolos) y cuántos nodos dibuja; Corridas: que el resumen sea texto de la Tarjeta y no el marco;
Lo que falta: cada hueco con su comando de cierre. Capturas a `<id>/05_capturas/`. Después,
**abrir la app instalada de verdad** (no solo Chrome) y comprobar si muestra lo mismo: el puente
de desarrollo y el IPC de Tauri son dos caminos distintos y ya divergieron una vez. Si difiere y
la causa es la app vieja de `Program Files` (§3), anotarlo como conocido, no como hallazgo nuevo.
No edites archivos de `src/` mientras el guion corre: el servidor recarga en caliente y reinicia
el temporizador del refresco.

**P6 · La consulta: ¿una sesión nueva arranca sabiendo?**
Tres preguntas fijas por proyecto, adaptadas a su arquitectura, con los dos brazos del banco
(A: Claude solo con el repo; B: Claude con la Regla 0 e `indice_consulta.py`) y juez a ciegas:
- C1 localización: "¿dónde está el código que hace X?" (X = el comando más crítico del mapa);
- C3 comandos: "¿qué puntos de entrada tiene este sistema?";
- C6 impacto: "si cambio Y, ¿qué se ve afectado y qué prueba lo cubre?" (Y = una unidad con
  llamadores según `--usos`).
Registrar tokens, USD, acierto por brazo y si el brazo B invocó el índice **sin instrucción
especial** (esa es la fase A bajo prueba en un repo nuevo). Guardar en `<id>/06_consulta.md`.

**P7 · Reuso entre proyectos.** Una consulta transversal después del tercer proyecto y otra al
final: `indice_consulta.py --buscar "<concepto que exista en dos proyectos>"` (autenticación,
carrito, migración, tarea programada). ¿Encuentra en varios? ¿Con archivo:línea? Es la parte de
la promesa ("el concentrado de todos los proyectos") que nunca se ha medido.

**P8 · Registro y commit.** Fila del proyecto en `EVAL_cobertura-universal.md` con el veredicto de
§7, los defectos nuevos con el formato de §5, y commit en el framework:
`cobertura: <id> medido, N defectos registrados`. Sin corregir nada.

---

## 5. El registro de defectos

Archivo: `nexus/EVAL_cobertura-universal.md`, sección "Defectos", uno por bloque. Formato fijo,
para que al final se puedan agrupar por familia sin releer todo:

```yaml
- id: COB-<id>-NNN              # COB-microdemo-001
  proyecto: microdemo
  capa: pipeline | artefacto | indice | app | consulta | doctrina
  etapa: nexus-map                # skill, módulo de la app o página del atlas
  sintoma: "0 caminos para 41 comandos gRPC"
  evidencia: "operational_map.yaml#paths: null; comandos con entry_point.file en 41/41"
  productor_vs_almacen: "n/a | comandos 41 en artefacto, 41 en base"
  severidad: bloqueante | alta | media | baja
  familia: schema_mismatch | perdida_muda | sin_perfil | gate_interrumpe | no_parsea | codificacion | app_vacia | app_layout | consulta_no_invoca | otra
  familia_conocida: T-30           # si ya existe en MEJORAS.md; si no, vacío
  bloqueante: no
  rodeo: ""                        # solo si fue bloqueante
  corregido: no                    # SIEMPRE "no" durante este plan
```

Las familias vienen de lo ya medido, para reconocerlas rápido: `schema_mismatch` y
`perdida_muda` (§15 del EVAL: el lector exige un campo que el productor no escribe, y descarta
callado); `sin_perfil` (eshop: comandos sin caminos ni datos); `gate_interrumpe` (fase C);
`no_parsea` y `codificacion` (T-28); `app_vacia` y `app_layout` (§16); `consulta_no_invoca`
(el brazo B no usó el índice). Si un defecto no cabe en ninguna, es `otra` y se describe: una
familia nueva es un hallazgo en sí mismo.

---

## 6. Qué se mide, a la par

Una tabla por proyecto con estas filas. La columna "fuente" es obligatoria: es el comando o
archivo del que salió el número.

**NEXUS (el conocimiento)**

| Métrica | Definición | Fuente |
|---|---|---|
| Costo del pipeline | min, turnos, tokens, USD, por etapa | `02_corrida.json` |
| Pausas | detenciones que esperaron a una persona | traza de la corrida |
| Preguntas diferidas | las del cuestionario de cierre | `_state.yaml#review_queue` |
| Cobertura del inventario | archivos en inventory / archivos en `git ls-files` | P1 y P3 |
| Residuo | % de archivos de código con `kind: other` | `inventory.yaml` |
| Identidad correcta | stack detectado = stack real (sí/parcial/no) | `project_profile.yaml` vs manifiestos |
| Comandos | total; con archivo:línea; con camino; contra la verdad de referencia | `operational_map.yaml`, `01_verdad.md` |
| Unidades de datos | total; con escritor; externas con archivo; contra la verdad | `operational_map.yaml`, `01_verdad.md` |
| Flujos | extraídos / declarados; reglas por flujo | `flows.yaml`, `_state.yaml#pending_completion` |
| Hallazgos de audit | total, con evidencia archivo:línea | `audit.yaml` |
| Huecos declarados | cuántos, de qué tipo, con comando de cierre | `--huecos <id>` |
| Artefactos legibles | parsean / total; codificación limpia | P3 |

**nexus-desktop (la vista y el índice)**

| Métrica | Definición | Fuente |
|---|---|---|
| Tiempo de indexado | segundos de `--indexar` | reloj |
| Productor vs almacén | por colección: artefacto = base (sí/no, diferencia) | P4 |
| Símbolos | CLI `--simbolos` vs tabla; por kind; lenguajes detectados / lenguajes del repo | P4 |
| Llamadas | por tipo; % con las dos puntas resueltas por nombre | consulta SQL |
| Hallazgos del indexador | los de fuente `indexador` (pérdida declarada) | `hallazgos` |
| Páginas con contenido | 9 páginas: contenido / vacío explicado / vacío mudo | P5 |
| Botón Reindexar | presente en 9/9 | P5 |
| Grafo | modos disponibles; nodos y aristas dibujados | P5 |
| Corridas | resumen real (no marco ni rótulo) en todas | P5 |
| Refresco | segundos hasta reflejar un cambio externo sin tocar la ventana | P5 |
| Consola y desbordes | 0 y 0 | P5 |
| App instalada = puente dev | mismas cifras en las dos | P5 |

**La consulta (la promesa)**

| Métrica | Definición | Fuente |
|---|---|---|
| Brazo B invoca el índice | sin instrucción especial, en las 3 preguntas | P6 |
| Acierto por brazo | juez a ciegas | P6 |
| Tokens por brazo | A vs B | P6 |
| Reuso transversal | `--buscar` encuentra en ≥2 proyectos con archivo:línea | P7 |

---

## 7. Reglas de veredicto, selladas antes de correr

Por proyecto, un veredicto por capa y uno global. Se fijan ahora para que el resultado no se
acomode a lo que salga.

| Capa | CUMPLE | PARCIAL | NO |
|---|---|---|---|
| Inventario | cobertura 100% y residuo ≤ 10% | cobertura ≥ 95% o residuo ≤ 25% | lo demás |
| Identidad | stack y arquitectura correctos con evidencia | stack correcto, arquitectura vaga | stack incorrecto o sin evidencia |
| Mapa | ≥ 90% de los puntos de entrada de la verdad de referencia enumerados con archivo:línea, y ≥ 50% con camino | ≥ 90% enumerados, sin caminos | < 90% enumerados |
| Datos | todas las unidades de la verdad de referencia con escritor, o externas con archivo | unidades enumeradas, escritores incompletos | sin unidades habiendo BD, colas o archivos de datos |
| Flujos | los 5 comandos más críticos extraídos con reglas | ≥ 1 extraído | 0 |
| Huecos | cada carencia de arriba aparece declarada con motivo y comando | declaradas sin comando | carencias no declaradas |
| Índice | productor = almacén en todas las colecciones; 0 hallazgos del indexador | diferencias declaradas por el propio indexador | diferencias mudas |
| App | 9/9 páginas con contenido o vacío explicado; 0 consola; 0 desbordes; refresco < 5 min | 1 página muda o 1 desborde | más |
| Consulta | brazo B invoca el índice 3/3 y acierta ≥ brazo A con menos tokens | invoca ≥ 1/3 | 0/3 |

**Global del proyecto:** CUMPLE si todas las capas cumplen; NO si alguna es NO; PARCIAL en el
resto. **Global del plan:** NEXUS "funciona con cualquier tipo de proyecto" solo si los cinco
obligatorios dan CUMPLE o PARCIAL sin ninguna capa en NO. Un solo NO en un solo proyecto es una
arquitectura que NEXUS no cubre, y eso es lo que el plan existe para encontrar.

---

## 8. Orden, presupuesto y estado

El orden va del más distinto al más parecido a lo ya medido, para que si el presupuesto se acaba
lo medido sea lo más informativo.

| # | id | Modelo | Pipeline estimado | Consulta (6 corridas) | Tiempo de pared | Estado |
|---|---|---|---|---|---|---|
| 1 | microdemo | Sonnet | 8 a 12 USD, 30 a 40 min | 2 USD | 1,5 h | pendiente |
| 2 | agentes | Sonnet | 4 a 7 USD | 2 USD | 1 h | pendiente |
| 3 | react_rw | Sonnet | 2 a 4 USD | 2 USD | 45 min | pendiente |
| 4 | spring_rw | Sonnet | 3 a 5 USD | 2 USD | 1 h | pendiente |
| 5 | jaffle | Sonnet | 1 a 3 USD | 2 USD | 45 min | pendiente |
| 6 | android_arch | Sonnet | 4 a 7 USD | 2 USD | 1 h | opcional |
| 7 | bat | Sonnet | 3 a 5 USD | 2 USD | 1 h | opcional |
| R | microdemo, repetido | **Opus** | 5x el de Sonnet (40 a 60 USD) | — | 1 h | opcional, solo si 1 dio NO en alguna capa |

Estimación calibrada con eshop (459 archivos = 7,03 USD, 23,8 min con Sonnet), escalando por
archivos. **Total obligatorio: 30 a 45 USD y unas 5 horas de pared con Sonnet.** La repetición
con Opus responde una sola pregunta, y por eso es condicional: ¿lo que NEXUS no cubrió es
límite de la doctrina o límite del modelo? Si Opus tampoco lo cubre, es doctrina.

Tiempo de pared incluye el refresco de 5 minutos de P5 y la verdad de referencia de P1.

---

## 9. Cierre: lo que se hace cuando terminan los cinco

1. **Consolidar por familia.** Contar defectos por `familia` y por `capa`. Una familia con
   ≥ 3 apariciones en ≥ 2 proyectos es sistémica y se corrige en la causa, no en el caso
   (`barrer-la-familia-no-solo-el-caso`).
2. **Escribir el DESIGN de corrección** (`nexus/DESIGN_cobertura-correcciones.md`) con el mismo
   formato que `DESIGN_conocimiento-consultable.md`: diagnóstico medido, causas raíz, fases con
   criterio y costo. Ahí se decide qué es perfil nuevo (Java, Go, front, agentes, Kotlin, Rust),
   qué es degradación cognitiva que debe mejorar, qué es defecto del lector y qué es doctrina.
3. **Reordenar G y H.** La fase G (sanear) y la H (medir con tres modelos) se ejecutan después
   de las correcciones, sobre la versión corregida, y con estos cinco proyectos sumados al banco.
4. **Reportar al architect** con el control de cambio antes y después: la tabla de §7 por
   proyecto, la lista de defectos por familia, y el costo real contra el estimado de §8.

---

## 10. Lo que este plan NO hace

- No corrige defectos (§0.2). No agrega perfiles de stack. No toca skills ni CORE.
- No mide el pipeline con Opus en los cinco: una sola repetición condicional (§8).
- No mide el registro de reglas (`nexus-registry` queda dormido, como en eshop, porque así lo
  decidió el architect en la fase C); si un proyecto lo necesita para su veredicto de Flujos, se
  anota como hueco, no se activa.
- No sustituye la verdad de referencia por lo que diga el propio mapa (P1 y §7).
- No pushea nada: ni el framework, ni la app, ni los clones.
