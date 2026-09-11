# DESIGN · Que NEXUS Desktop cierre solo lo que falta, sin que nadie escriba comandos

Escrito el 2026-09-11. Nace del pedido del architect al terminar la guía 0.4.0: «hay que entregar
una versión estable, pero no deberían ellos ejecutar comandos claude code y nexus deberían saber
qué falta, identificarlo y ejecutar los comandos automáticamente al iniciar nexus-desktop».
Antecedentes: `nexus/DESIGN_desktop-guia.md` (construido, app 0.4.0) y `nexus/EVAL_instalacion-lider.md`.

> **En una línea.** La 0.4.0 ya sabe qué le falta a cada proyecto y con qué comando; lo que
> falta es que alguien lo escriba en una terminal. Este diseño hace que la app lance ella misma
> las skills que no necesitan a una persona, una a la vez y con tope de consumo, y deje a la
> persona solo lo que de verdad es suyo: decidir un diseño y guardar el conocimiento en git.

## Decisiones (0 tomadas · 5 esperan tu respuesta)

| # | decisión | recomendación |
|---|---|---|
| 1 | **La app corre las skills sola.** Al abrir y tras cada refresco, una cola lanza `claude -p "<comando>"` en el repo, sin ventana, un proyecto a la vez. Revierte tu decisión del 2026-09-04 («NEXUS avisa qué hay que rehacer y espera; no re-corre por iniciativa propia», `skills/nexus-prepare/SKILL.md` 1.0c) solo dentro de la app. | sí |
| 2 | **Qué entra a la cola.** Solo lo que impide ver o terminar y lo cierra una skill sin persona: artefacto ilegible, cambios sin analizar, pasos del centinela, pipeline incompleto y pendientes declarados. La profundidad (545 flujos sin extraer en 19 proyectos) queda en un botón «Profundizar» por proyecto. Diseños, preguntas diferidas y perfiles faltantes quedan para la persona. | sí |
| 3 | **Consentimiento y tope.** La primera vez, la app muestra la cola y pregunta una sola vez «¿Mantengo tus proyectos al día yo sola?». Después corre sin preguntar, con tope por corrida (`--max-budget-usd`) y por día, y un interruptor en Ajustes para apagarlo. | sí; tope de 2 USD por corrida y 10 USD por día, a confirmar con la medición del paso 0 |
| 4 | **Permisos de la corrida sin terminal.** Nunca `--dangerously-skip-permissions`. Lista cerrada: leer y escribir en el repo, `python` solo sobre las herramientas de NEXUS y `git` solo de lectura. Sin `git commit`, sin `git push`, sin red. | sí |
| 5 | **Lo que escriben las skills se queda sin commitear.** La tarjeta dice «NEXUS actualizó N archivos de conocimiento» con un botón «Guardar en git» que hace commit solo de `.nexus/` y `docs/bugs/`, nunca push. Guardar en la historia sigue siendo un acto de la persona (CORE §3, §18.1), pero de un clic. | sí |

Y una condición que no es decisión: **la versión que se entrega es la 0.5.0 con esto, no la
0.4.0**. La 0.4.0 le dice al compañero qué comando escribir, que es justo lo que no quieres pedirle.

## Hallazgos (10 · 3 severidad alta)

| severidad | hallazgo | evidencia |
|---|---|---|
| alta | Los 32 proyectos indexados tienen algo pendiente, y en 29 hay cambios de código sin analizar. Todo se cierra hoy con una persona escribiendo un comando en Claude Code. | consulta al índice real tras reindexar, 2026-09-11 |
| alta | Las skills corren con la cuenta de Claude del compañero. Cuánto consume una corrida sin terminal **no está medido**: la sesión que escribió este diseño tiene bloqueado lanzar una sesión anidada de Claude Code. | clasificador de permisos, 2026-09-11 |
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

`no reproducido:` la corrida de una skill sin terminal. Queda como paso 0 de la construcción.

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
- No se escribe nada fuera de `.nexus/` y `docs/bugs/`, no se commitea sin un clic y nunca se
  hace push.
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
3. Lanza `claude -p "<comando>" --output-format json --max-budget-usd <tope>
   --no-session-persistence --permission-mode acceptEdits --allowedTools <lista de la decisión 4>`
   con el repo como carpeta de trabajo y sin ventana. Reusa `correr_claude` de `lib.rs`.
4. Lee el JSON de salida: costo, turnos y error. Lo guarda en `~/.claude/nexus/.autonomo/`, una
   línea por corrida con proyecto, comando, inicio, duración, costo y resultado.
5. Al terminar refresca ese proyecto y emite `indice-actualizado`, y la tarjeta se renueva.
6. Una detención de la skill, un tope alcanzado o un error dejan el proyecto «detenido: <por qué>»
   y la cola sigue con el siguiente. Nunca reintenta en bucle: un proyecto detenido no vuelve a la
   cola hasta que su huella cambie.

**Pantalla.** La tarjeta gana un estado: «al día», «en cola», «analizando cambios…», «detenido:
<motivo>», y «NEXUS actualizó N archivos · Guardar en git». Una página «Lo que NEXUS hizo» lista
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
| CORE §3 y §18.1: el commit es acto del architect | [E] | la app no commitea sola; «Guardar en git» es un clic explícito, y nunca hay push |
| CORE §13, candado por repo | [E] | la cola respeta el candado; si la persona tiene una sesión corriendo, ese proyecto espera |
| Seguridad: una skill sin persona lee contenido del repo que un tercero pudo escribir | [I] | la lista cerrada de la decisión 4 acota el peor caso a escribir mal archivos de `.nexus/`, que git recupera |

## Supuestos abiertos

| supuesto | confianza | confirmar con |
|---|---|---|
| `claude -p "/nexus-sentinel"` corre la skill completa sin terminal, con los hooks de NEXUS activos y sin quedarse esperando un permiso | [H] | runtime, paso 0 |
| Una corrida del centinela en un repo chico cuesta menos de 2 USD y dura menos de 15 minutos | [H] | runtime, paso 0 |
| `--max-budget-usd` también frena en una cuenta de suscripción, no solo con API | [H] | runtime, paso 0 |
| Los hooks de NEXUS no bloquean la escritura de `.nexus/` en una corrida sin terminal; el `proyecto_gate` registra «sin_charter» en repos de banco | [I] | runtime, paso 0 |
| El compañero quiere que su cuota de Claude se use en esto | [H] | architect, decisión 3 |

## Plan de construcción

0. **Medir antes de construir.** Correr sin terminal `/nexus-sentinel` y `/nexus-prepare` sobre
   copias de dos repos chicos. Anotar si termina, cuánto dura, cuánto cuesta, qué archivos escribe
   y qué hooks bloquearon. Si no termina, el diseño vuelve aquí. Este es el comando, para correrlo
   tú o para darme permiso de hacerlo sobre la copia que ya está en el scratchpad:
   ```
   claude -p "/nexus-sentinel" --permission-mode acceptEdits --output-format json --max-budget-usd 5 --no-session-persistence --allowedTools "Bash(git *)" "Bash(python *)" Read Edit Write Glob Grep
   ```
1. La cola, sus comprobaciones y el registro de corridas, con un banco que simula `claude`.
2. Los estados en la tarjeta, la página de actividad y Ajustes.
3. «Guardar en git» y «Abrir en Claude Code».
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
