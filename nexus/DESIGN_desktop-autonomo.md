# DESIGN · Que NEXUS Desktop cierre solo lo que falta, sin que nadie escriba comandos

Escrito el 2026-09-11. Nace del pedido del architect al terminar la guía 0.4.0: «hay que entregar
una versión estable, pero no deberían ellos ejecutar comandos claude code y nexus deberían saber
qué falta, identificarlo y ejecutar los comandos automáticamente al iniciar nexus-desktop».
Antecedentes: `nexus/DESIGN_desktop-guia.md` (construido, app 0.4.0) y `nexus/EVAL_instalacion-lider.md`.

> **En una línea.** La 0.4.0 ya sabe qué le falta a cada proyecto y con qué comando; lo que
> falta es que alguien lo escriba en una terminal. Este diseño hace que la app lance ella misma
> las skills que no necesitan a una persona, una a la vez y con tope de consumo, y deje a la
> persona solo lo que de verdad es suyo: decidir un diseño y guardar el conocimiento en git.

**Estado: construido el 2026-09-11, en NEXUS Desktop 0.5.0** (plan `.nexus/_plan-desktop-autonomo-build.md`). Lo medido al construir cambió dos cosas: el tope por corrida quedó en 6 USD porque prepare costó 4.52 USD en un proyecto chico, y la cola ganó tres salvaguardas para no repetir corridas que no cierran su hueco. **Aprobado el 2026-09-11.** El architect aprobó las decisiones 1 a 4 como se sugerían y
cambió la 5: «nexus-desktop solo es para ver la información del proyecto [...] no me gustaría
convertir nexus-desktop en una especie de control de cambios, pero sí ciertos procesos como los
que identificamos del pipeline principal, sentinel, cosas que nexus necesita para que
nexus-desktop funcione correctamente».

## Decisiones (5 tomadas · 0 esperan tu respuesta)

| # | decisión | recomendación |
|---|---|---|
| 1 | **La app corre las skills sola.** Al abrir y tras cada refresco, una cola lanza `claude -p "<comando>"` en el repo, sin ventana, un proyecto a la vez. Revierte tu decisión del 2026-09-04 («NEXUS avisa qué hay que rehacer y espera; no re-corre por iniciativa propia», `skills/nexus-prepare/SKILL.md` 1.0c) solo dentro de la app. | sí |
| 2 | **Qué entra a la cola.** Solo lo que impide ver o terminar y lo cierra una skill sin persona: artefacto ilegible, cambios sin analizar, pasos del centinela, pipeline incompleto y pendientes declarados. La profundidad (545 flujos sin extraer en 19 proyectos) queda en un botón «Profundizar» por proyecto. Diseños, preguntas diferidas y perfiles faltantes quedan para la persona. | sí |
| 3 | **Consentimiento, modelo y tope.** La primera vez, la app muestra la cola y pregunta una sola vez «¿Mantengo tus proyectos al día yo sola?». Después corre sin preguntar, con el modelo fijado por la app, tope por corrida (`--max-budget-usd`) y por día, y un interruptor en Ajustes para apagarlo. | sí; Opus 5, 4 USD por corrida y 15 USD por día |
| 4 | **Permisos de la corrida sin terminal.** Nunca `--dangerously-skip-permissions`. Lista cerrada: leer y escribir en el repo, leer la carpeta de NEXUS, `python` y `git` solo de lectura. Sin escribir en la carpeta de NEXUS, sin guardar memoria, sin `git commit`, sin `git push`, sin red. | sí |
| 5 | **La app no toca git.** Lo que escriben las skills queda en el árbol de trabajo, como cualquier archivo que el usuario edita, y viaja al repo cuando él haga su commit habitual. La app no ofrece commit, no muestra cambios pendientes y no hace push. | tomada: la eligió el architect |

Y una condición que no es decisión: **la versión que se entrega es la 0.5.0 con esto, no la
0.4.0**. La 0.4.0 le dice al compañero qué comando escribir, que es justo lo que no quieres pedirle.

### Decisión 1 · ¿La app corre NEXUS sola, o solo avisa?

| opción | qué ve el compañero |
|---|---|
| **a. Corre sola** (sugerida) | abre la app y sus proyectos pasan a «al día» sin hacer nada |
| b. Un botón abre Claude Code con el comando escrito | un clic, pero tiene que mirar una terminal mientras corre |
| c. Como hoy | lee «→ /nexus-sentinel» y lo escribe él |

**Por qué a.** Del camino que hoy cierra un pendiente, lo único que falta automatizar es el paso 3:
que una persona abra una terminal y escriba el comando. Las skills que cierran lo pendiente ya
corren sin preguntar. La b deja al compañero frente a una terminal, que es lo que pediste evitar.

**Qué cambia.** Tu regla del 2026-09-04, «NEXUS avisa y espera; no re-corre por iniciativa
propia», deja de aplicar dentro de la app. En Claude Code sigue igual. El costo es que la app
consume la cuenta del compañero y escribe en sus repos; eso lo acotan las decisiones 3, 4 y 5.

**Lo que midió el paso 0.** Funciona, con una condición: la app tiene que decirle a la skill que la
corrida es desatendida. Sin esa instrucción, el centinela analizó todo y terminó preguntando
«¿Escribo estos 6 archivos?», sin escribir nada. Con ella, escribió su conocimiento y dejó en el
reporte las decisiones que no le tocaban.

### Decisión 2 · ¿Qué corre sola?

| opción | qué entra | cuánto trabajo es hoy en tu máquina |
|---|---|---|
| **a. Lo que impide terminar** (sugerida) | cambios sin analizar, artefactos ilegibles, pasos del centinela, pipeline incompleto, pendientes declarados | 29 proyectos con cambios, 12 con pipeline incompleto, 4 ilegibles, 4 con pasos del centinela |
| b. Todo, también la profundidad | además, extraer flujos, mapear comandos, modelar tablas | suma 545 flujos en 19 proyectos y 382 tablas en 4 |
| c. Solo el centinela | cambios sin analizar | 29 proyectos |

**Por qué a.** Con eso cada proyecto llega a «al día» y la app muestra la verdad. La profundidad
no impide ver nada y cuesta horas de modelo por proyecto: queda en un botón «Profundizar». La c
deja sin cerrar los 12 pipelines incompletos y los 4 ilegibles.

**Qué no entra nunca.** Lo que es de una persona: decidir un diseño, revisar las preguntas que
NEXUS resolvió con su recomendación, y pedir un perfil de stack. Las preguntas diferidas dejan de
contar como «por resolver» y se muestran como «decisiones que NEXUS tomó por ti».

### Decisión 3 · ¿Quién autoriza el consumo, con qué modelo, y cuánto puede gastar?

| opción | qué pasa |
|---|---|
| **a. Pregunta una vez, con tope** (sugerida) | la primera vez la app muestra la cola y pide un sí; después corre sola, con tope por corrida y por día |
| b. Encendida sin preguntar | corre desde el primer arranque |
| c. Pregunta cada vez | pide confirmación antes de cada corrida |

**Por qué a.** La corrida usa la cuenta de Claude del compañero, no la tuya. Gastarla sin decirle
sería consumir su cuota a escondidas. Preguntar cada vez vuelve a pedirle atención, que es lo que
quieres evitar. El tope evita que un proyecto grande o una skill atorada se coma el día.

**Modelo: Opus 5, fijado por la app.** Sonnet 5 costó menos de la mitad, pero en su única
corrida contó como resueltas tres preguntas diferidas, contra la regla de prepare «diferir no es
decidir». Un número de deuda equivocado es justo lo que haría que la app muestre algo falso. Con
más corridas de banco se puede volver a medir.

**Topes: 4 USD por corrida y 15 USD por día.** Un centinela en un repo chico costó 2.23 USD con
Opus 5, así que un tope de 2 USD lo habría cortado a la mitad. Con 15 USD al día caben unos seis
proyectos chicos. Los repos grandes costarán más, y el tope diario los reparte en varios días.

### Decisión 4 · ¿Con qué permisos corre, si nadie está mirando?

| opción | qué puede hacer la skill |
|---|---|
| **a. Lista cerrada** (sugerida) | leer y escribir en el repo, leer la carpeta de NEXUS, correr `python` y `git` de solo lectura; nada de escribir en la carpeta de NEXUS ni guardar memoria |
| b. Sin permisos (`--dangerously-skip-permissions`) | cualquier cosa en la máquina |
| c. Los permisos que el compañero tenga configurados | lo que no esté preaprobado detiene la corrida |

**Por qué a.** Sin una persona que apruebe, lo que la lista permite es lo que puede pasar. Una
skill lee código y documentos que escribieron otros; si algo trae instrucciones escondidas, con la
b podría ejecutar cualquier cosa. Con la a, lo peor es escribir mal archivos de `.nexus/`, y git
los recupera. La c no sirve sin terminal: la primera petición de permiso detiene la corrida.

**Lo que midió el paso 0.** La skill necesita leer la carpeta de NEXUS, y abrirla con edición
aceptada también permite escribir ahí, así que la app debe prohibir esa escritura de forma
explícita. Los comandos encadenados como «cd … && git …» no entran en la lista: con la instrucción
de usar comandos simples, los permisos negados bajaron de 5 a 1. El único que quedó fue guardar
memoria, y debe seguir negado, porque esa memoria cruza proyectos y no es conocimiento del repo.

### Decisión 5 · ¿Qué pasa con lo que NEXUS escribe? · tomada

**Elegida por el architect: la app no toca git.** NEXUS Desktop es para ver el proyecto y lo que
NEXUS hace en él, no un control de cambios. Las skills escriben su conocimiento en `.nexus/`, y
ese conocimiento viaja con el commit que la persona haga por su cuenta. La sugerencia anterior,
un botón «Guardar en git», queda descartada.

**Qué implica.** Hasta que la persona haga commit, el conocimiento actualizado vive solo en su
máquina. Su app lo muestra igual, porque lee el árbol de trabajo; quien clone el repo no lo verá
hasta ese commit. Es el mismo trato que cualquier otro archivo sin commitear.

## Hallazgos (11 · 4 severidad alta)

| severidad | hallazgo | evidencia |
|---|---|---|
| alta | Los 32 proyectos indexados tienen algo pendiente, y en 29 hay cambios de código sin analizar. Todo se cierra hoy con una persona escribiendo un comando en Claude Code. | consulta al índice real tras reindexar, 2026-09-11 |
| alta | Sin terminal, una skill se detiene a pedir confirmación y no escribe nada, salvo que la app le diga que la corrida es desatendida. Con esa instrucción el centinela terminó solo. | «Medición sin terminal», corridas 1 y 2 |
| alta | Las skills corren con la cuenta de Claude del compañero: un centinela en un repo chico costó 2.23 USD con Opus 5 y 0.98 USD con Sonnet 5. Sonnet contó mal la deuda de conocimiento en su única corrida. | «Medición sin terminal», corridas 2 y 3 |
| alta | La 0.4.0 mostraba comandos inválidos: los pasos del centinela escritos como `discover` o `re_extract_for` salían como «/nexus-prepare  (discover)». Hay 18 nombres de paso distintos en los repos. Corregido. | app f4083cd; banco I24 rojo con el binario anterior, verde con el nuevo |
| media | La app ya tiene las piezas para lanzar Claude Code: lo encuentra en el PATH o en `~/.local/bin`, revisa `claude auth status`, lo instala y dispara el login. | `src-tauri/src/lib.rs#rutas_claude`, `#correr_claude`, `#claude_estado_sync` |
| media | `nexus-prepare` ya corre sin detenerse en sus preguntas: toma la opción recomendada, la encola en `review_queue` y sigue. Solo para ante una detención, y entonces avisa por la app con `app.exe --avisar`. | `skills/nexus-prepare/SKILL.md` 1.5, 1.7 y la tabla de gates |
| media | Una corrida de prepare dura de 13 a 40 minutos por proyecto, y una llegó a unas 2 horas. Es `[I]`: sale de restar la hora del id de corrida a la hora de cierre en la bitácora, no de un cronómetro. | `.nexus/bitacora.md` de asistente-voz, eshop y spring_petclinic |
| media | La página Corridas daba 12 avisos de React por claves repetidas: usaba el tipo de hueco como clave, y desde el esquema 12 cada paso pendiente del centinela es una fila del mismo tipo. Regresión de la 0.4.0, corregida. | Chrome real, página por página sobre asistente-voz |
| media | Las reglas BR-047 y BR-078 de asistente-voz y de sus 4 clones llevan un bloque entero de flujo dentro de su descripción, y el atlas lo muestra como YAML crudo. Es del artefacto, no de la app. | `.nexus/registry/business_rules.yaml` línea 2532; destino `/nexus-registry` en ese repo |
| baja | El banco del atlas esperaba 9 páginas, y son 12. Su bug de prueba usaba el estado «abierto», que no está en la cadena, y por eso nunca contaba como «sin cerrar»: la falla de refresco era del banco, la app sí se releyó a los 5 minutos. Corregido. | `bench/probar_atlas.py` |
| — | «Preguntas sin responder» cuenta hoy como «por resolver», pero prepare ya decidió con el recomendado. Para el compañero no es falta: es una decisión que puede revisar. Pasa a informativo. | derivado a la decisión 2 |

## Reproducción

`reproducción:` índice real de la máquina del architect tras `app.exe --indexar` con el binario
de f4083cd → 32 proyectos, los 32 con al menos un hueco que bloquea o es «para terminar». Por
tipo: cambios sin analizar en 29, pipeline incompleto en 12, preguntas diferidas en 12, pendientes
declarados en 12, pasos del centinela en 4, artefacto ilegible en 4, diseño que espera en 1. El
síntoma que describe el architect, «el compañero tendría que escribir comandos», se ve en la 0.4.0
abriendo cualquier tarjeta: cada pendiente termina en «→ /nexus-…», que hay que copiar a una
terminal.

`reproducción:` la corrida de una skill sin terminal, sobre tres copias limpias de jaffle, con
permiso del architect el 2026-09-11. Ver «Medición sin terminal».

## Medición sin terminal

El mismo `/nexus-sentinel` sobre tres copias limpias del repo de banco jaffle, lanzado con
`claude -p`, edición aceptada, lista de herramientas cerrada y tope de 5 USD.

| corrida | modelo | instrucción desatendida | resultado | segundos | costo USD | permisos negados |
|---|---|---|---|---|---|---|
| 1 | Opus 5 | no | analizó todo y terminó preguntando «¿Escribo estos 6 archivos?»; no escribió conocimiento | 200 | 1.52 | 5: comandos con «cd … &&» y búsquedas fuera del repo |
| 2 | Opus 5 | sí, y lectura de la carpeta de NEXUS | completa: estado, drift, deuda y Tarjeta en la bitácora; todo parsea; decisiones ajenas listadas en el reporte | 261 | 2.23 | 1: guardar memoria |
| 3 | Sonnet 5 | igual que la 2 | completa, pero dio deuda 1 en vez de 4: contó como resueltas 3 preguntas diferidas | 238 | 0.98 | 1: guardar memoria |

El costo es el que reporta Claude Code a precio de lista. En una cuenta de suscripción se
descuenta de la cuota, y si `--max-budget-usd` también la frena sigue sin medir. Ninguna corrida
tocó el framework, y la única escritura fuera de `.nexus/` fue un script en `solo_temporal/`, que
git ignora.

## Camino actual — cómo se cierra hoy un pendiente

| paso | resultado | va a |
|---|---|---|
| 1. La app abre y refresca el índice por huella | cada proyecto con sus huecos y el comando de cada uno | 2 |
| 2. La tarjeta y «Empieza aquí» muestran «N por resolver → /nexus-…» | la persona sabe qué comando falta | 3 |
| 3. La persona abre Claude Code en el repo y escribe el comando | **aquí se pierde**: exige terminal, sesión y saber NEXUS | 4 |
| 4. La skill corre, escribe `.nexus/` y anexa su Tarjeta a la bitácora | el conocimiento cambia en el repo, sin commitear | 5 |
| 5. El refresco de fondo, cada 5 minutos, relee el proyecto | la tarjeta baja su «por resolver» | fin |

Todas las salidas, por tipo de hueco, con quién puede cerrarlo:

| tipo | proyectos | cuántos | comando | ¿lo cierra una skill sin persona? |
|---|---|---|---|---|
| conocimiento_desfasado | 29 | 167 commits | `/nexus-sentinel` | sí, es de gobierno |
| pipeline_incompleto | 12 | 22 etapas | `/nexus-prepare` | sí; difiere preguntas y avisa si para |
| pendientes_declarados | 12 | 45 | `/nexus-prepare` | sí, `[I]`: prepare los retoma si son resolubles |
| reconciliacion_pendiente | 4 | 17 pasos | el literal del paso | sí |
| artefacto_ilegible | 4 | 4 | la skill que lo escribe | sí, la vuelve a correr |
| preguntas_sin_responder | 12 | 44 | `/nexus-prepare --revisar` | no: ya decidió; la persona revisa si quiere |
| diseno_espera_decision | 1 | 1 | `/nexus-design <id>` | no: decide el architect |
| familia_sin_perfil | 3 | 3 | `/nexus-solicitar` | no: lo hace el equipo de NEXUS |
| flujos_sin_extraer | 19 | 545 | `/nexus-extract --next` | sí, pero es profundidad y cuesta: botón |
| comandos_sin_camino | 15 | 275 | `/nexus-map` | igual que el anterior |
| unidades_sin_modelar | 4 | 382 | `/nexus-extract DATA:<unidad>` | igual que el anterior |
| caminos_con_hipotesis | 1 | 2 | `/nexus-map` | igual que el anterior |

## Requerimientos

- El compañero instala la app, inicia sesión en Claude y ve sus proyectos llegar solos a «al día»,
  sin abrir una terminal.
- La app dice en cada tarjeta qué está haciendo NEXUS en ese proyecto: en cola, analizando,
  al día, o detenido y por qué.
- Lo que requiere a una persona se muestra como tal, con un botón que abre Claude Code en el repo
  con el comando ya escrito, no como un comando para copiar.
- No se escribe nada fuera de `.nexus/`, `docs/bugs/` y `solo_temporal/`, y la app no toca git:
  ni commit, ni push, ni vista de cambios.
- **Fuera de alcance:** que la app edite código del proyecto, que corra skills interactivas
  (`fix`, `build`, `design`, `correct`), y la profundidad automática.

## Arquitectura

**Cola en el backend de la app.** Un módulo nuevo `src-tauri/src/autonomo.rs`:

1. Tras cada refresco del índice, arma la cola con los huecos de la decisión 2, ordenada igual
   que la guía: lo que bloquea, lo que falta para terminar, y por tamaño. Un solo proceso a la vez
   en toda la máquina.
2. Antes de lanzar comprueba tres cosas: la sesión de Claude iniciada (`claude auth status`), el
   tope del día disponible, y que el repo no tenga el candado de otra corrida (`.nexus/.lock`,
   CORE §13). El candado es lo que evita pisar una sesión que la persona tenga abierta.
3. Lanza `claude -p "<comando>" --model claude-opus-5 --append-system-prompt <instrucción
   desatendida> --add-dir <carpeta de NEXUS> --output-format json --max-budget-usd <tope>
   --no-session-persistence --permission-mode acceptEdits --allowedTools <lista de la decisión 4>
   --disallowedTools <escritura en la carpeta de NEXUS y memoria>` con el repo como carpeta de
   trabajo y sin ventana. Reusa `correr_claude` de `lib.rs`. La instrucción desatendida es la de
   la corrida 2: no pedir confirmación, no tomar decisiones humanas, y usar comandos simples.
4. Lee el JSON de salida: costo, turnos y error. Lo guarda en `~/.claude/nexus/.autonomo/`, una
   línea por corrida con proyecto, comando, inicio, duración, costo y resultado.
5. Al terminar refresca ese proyecto y emite `indice-actualizado`, y la tarjeta se renueva.
6. Una detención de la skill, un tope alcanzado o un error dejan el proyecto «detenido: <por qué>»
   y la cola sigue con el siguiente. Nunca reintenta en bucle: un proyecto detenido no vuelve a la
   cola hasta que su huella cambie.

**Pantalla.** La tarjeta gana un estado: «al día», «en cola», «analizando cambios…», «detenido:
<motivo>». Una página «Lo que NEXUS hizo» lista
las corridas con su costo. En Ajustes van el interruptor y los dos topes.

**Lo de la persona.** Diseños y preguntas diferidas llevan un botón «Abrir en Claude Code» que
abre una terminal en el repo con el comando escrito. Ese botón sí exige a la persona, porque la
decisión es suya.

## Alcance de archivos

App: `src-tauri/src/autonomo.rs` (nuevo) · `src-tauri/src/lib.rs` · `src/cascara.ts` ·
`src/pantallas/{Proyectos,Atlas,Ajustes}.tsx` · una pantalla nueva de actividad · `bench/` con
una corrida simulada · `README.md`.
Framework: `nexus/indice.contract.md` §2.3, con una columna «quién lo cierra» en la tabla de
tipos · `skills/nexus-prepare/SKILL.md` 1.0c, la decisión del 2026-09-04 ·
`nexus/framework_coupling.md` fila B84 · `nexus/requisitos.yaml` con `app_min 0.5.0`.

## Conflictos

| con qué | confianza | cómo se resuelve |
|---|---|---|
| Decisión del 2026-09-04 en prepare 1.0c: «NEXUS avisa qué hay que rehacer y espera; no re-corre por iniciativa propia» | [E] | la decisión 1 la revierte solo cuando la persona aceptó la cola en la app; en Claude Code sigue igual |
| El pie de Proyectos: «La app los lee; no los modifica» | [E] | cambia a «La app los lee, y con tu permiso corre NEXUS para ponerlos al día» |
| CORE §3 y §18.1: el commit es acto del architect | [E] | la app no toca git; el commit lo hace la persona cuando quiera |
| CORE §13, candado por repo | [E] | la cola respeta el candado; si la persona tiene una sesión corriendo, ese proyecto espera |
| Seguridad: una skill sin persona lee contenido del repo que un tercero pudo escribir | [I] | la lista cerrada de la decisión 4 acota el peor caso a escribir mal archivos de `.nexus/`, que git recupera |

## Supuestos abiertos

| supuesto | confianza | confirmar con |
|---|---|---|
| `claude -p "/nexus-sentinel"` corre la skill completa sin terminal, con los hooks de NEXUS activos | [E] con instrucción desatendida; sin ella se detiene | corridas 1 y 2 |
| Una corrida del centinela en un repo chico cuesta unos 2 USD con Opus 5 y dura unos 4 minutos | [E] en un repo; los grandes costarán más | corrida 2 |
| `--max-budget-usd` también frena en una cuenta de suscripción, no solo con API | [H] | runtime, paso 0 |
| Los hooks de NEXUS no bloquean la escritura de `.nexus/` en una corrida sin terminal | [E] | corridas 2 y 3 |
| Cuánto cuestan prepare y extract sin terminal | [H] | una corrida de prepare en el paso 1 |
| El compañero quiere que su cuota de Claude se use en esto | [H] | architect, decisión 3 |

## Plan de construcción

0. **Hecho el 2026-09-11 para el centinela.** Falta prepare. Correr sin terminal `/nexus-sentinel` y `/nexus-prepare` sobre
   copias de dos repos chicos. Anotar si termina, cuánto dura, cuánto cuesta, qué archivos escribe
   y qué hooks bloquearon. Si no termina, el diseño vuelve aquí. Este es el comando, para correrlo
   tú o para darme permiso de hacerlo sobre la copia que ya está en el scratchpad:
   ```
   claude -p "/nexus-sentinel" --permission-mode acceptEdits --output-format json --max-budget-usd 5 --no-session-persistence --allowedTools "Bash(git *)" "Bash(python *)" Read Edit Write Glob Grep
   ```
1. La cola, sus comprobaciones y el registro de corridas, con un banco que simula `claude`.
2. Los estados en la tarjeta, la página de actividad y Ajustes.
3. «Abrir en Claude Code» para lo que es de la persona.
4. Estabilidad: bancos verdes, instalación limpia en una máquina sin NEXUS, versión 0.5.0 y MSI.

## Alternativas descartadas

- **Un botón por pendiente que abre Claude Code con el comando escrito.** Riesgo mínimo y ningún
  consumo por iniciativa, pero la persona sigue frente a una terminal viendo correr la skill. Se
  conserva solo para lo que es de la persona.
- **Que el hook de sesión corra los comandos al abrir Claude Code.** Exige abrir Claude Code, que
  es justo lo que el pedido quiere evitar.
- **Volver mecánicas las skills.** La primera fase del centinela ya es mecánica
  (`ancla.py --cambios`), y si ningún cambio toca algo modelado podría cerrarse sin modelo. Ahorra
  consumo, pero clasificar e invalidar sí necesita al modelo. Queda como mejora posterior.
