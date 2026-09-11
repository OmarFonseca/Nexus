# DESIGN · Que NEXUS diga en qué estado está cada proyecto y qué comando falta para terminar

Escrito el 2026-09-10. Nace del pedido del architect tras la instalación de su líder: «algo está
mal en nexus o nexus-desktop: debería informar el status del proyecto y el estado de nexus sobre
el proyecto, indicar qué comandos hacen falta o guiar al usuario para que termine y nexus-desktop
muestre los resultados». Antecedente inmediato: `nexus/DESIGN_desktop-al-dia.md` (ejecutado) y
`nexus/EVAL_instalacion-lider.md`.

> **En una línea.** Hoy cada pieza del estado de un proyecto se ve en un lugar distinto, o en
> ninguno, y solo los huecos de conocimiento traen su comando; este diseño junta todo lo que
> impide ver o terminar un proyecto en una sola lista con su comando, la calcula el indexador una
> vez, y la leen igual la app y la sesión de Claude Code.

## Decisiones (0 tomadas · 4 esperan tu respuesta)

| # | decisión | recomendación |
|---|---|---|
| 1 | **Una sola fuente**: la tabla `huecos` del índice gana dos columnas, `comando` y `bloquea` (esquema v12), y los tipos nuevos de §3. La app y la sesión leen esa tabla; hoy el comando de cada hueco vive solo en `Atlas.tsx#Faltantes`. | sí |
| 2 | **La tarjeta y «Empieza aquí» dicen la verdad**: en vez de «100 %» a secas, «100 % · 2 cosas por resolver», y arriba de «Empieza aquí» un bloque «Para terminar» con los tres primeros pasos y su comando. | sí |
| 3 | **La sesión de Claude Code avisa al usuario y registra**: al abrir una sesión en un repo con `.nexus/`, el hook de arranque da de alta el repo si falta (`bitacora.py registrar`) y le muestra al usuario, no solo al modelo, una línea: «NEXUS Desktop: <estado> · siguiente: <comando>». Que el usuario vea el mensaje depende de que el hook pueda emitir un mensaje visible; es `[H]` y se confirma antes de construir. | sí, con la confirmación |
| 4 | **Agregar un proyecto desde la app**: en Proyectos, un campo «Agregar la carpeta de un repo» que valida que tenga `.nexus/`, lo registra con la misma herramienta y reindexa. Cubre al compañero que ya corrió el pipeline con una versión vieja y no quiere abrir una terminal. | sí |

## Hallazgos (6 · 4 severidad alta)

| severidad | hallazgo | evidencia |
|---|---|---|
| alta | En una máquina recién instalada el alta **siempre** fallaba: el motor deja `projects: []`, `registry.py alta` anexaba debajo, el YAML no validaba y no se escribía. Ningún compañero podía ver un proyecto. Corregido hoy. | f3fe354; `test_registry.py` R5 |
| alta | El alta dependía de que el modelo ejecutara P.6: 13 de 37 repos con pipeline completo nunca se registraron en la máquina del architect. Corregido hoy: `bitacora.py append` da de alta. | a38ee71; `test_bitacora.py` TestAltaEnElRegistro; 9 repos recuperados en ab76579 |
| alta | 9 de 32 proyectos indexados se ven al 83-100 % siendo ilegibles o con commits sin analizar (asesor_jurudico: 100 %, `project.yaml` roto, 82 commits adelante). La tarjeta no lo dice. | consulta al índice, 2026-09-10 |
| alta | 17 pasos de reconciliación pendientes en 4 repos, cada uno con su comando literal (sentinel lo escribe desde 2026-09-07), y el indexador no los lee: la app no los muestra. | `grep reconciliation src-tauri/src/indice/*.rs` → 0 |
| media | Un artefacto que no parsea sale como hallazgo del indexador, sin comando para arreglarlo. | hallazgos `IDX` de asesor_jurudico, salas_greenfield, wallet_svc |
| media | El arranque de sesión inyecta el avance y las reconciliaciones al **modelo** (`additionalContext`); el usuario no ve nada, y nada dice si el proyecto es visible en la app. | `hooks/nexus_map_sessionstart.py#main` |

## Reproducción

`reproducción:` consulta al índice real de la máquina del architect tras reindexar (2026-09-10)
→ 32 proyectos; 4 ilegibles, 9 con commits sin analizar, 13 en etapa < 6; 9 de ellos se muestran
al 83-100 %. Recorrido de los `_state.yaml` de `C:/Proyectos_MOFV` → 4 repos con reconciliaciones
abiertas y 17 pasos pendientes. Y en una instalación limpia simulada con el `REGISTRY_VACIO`
literal del motor, `registry.py alta` → exit 1, «lo escrito no valida» (antes de f3fe354).

## Camino actual — qué ve hoy el usuario en cada estado

| estado del proyecto | en NEXUS Desktop | en Claude Code | comando que lo resuelve | ¿alguien lo dice? |
|---|---|---|---|---|
| no está en el registro | invisible; la lista vacía ya explica el registro (0.3.0) | nada | `bitacora.py registrar` (o cualquier skill, desde a38ee71) | solo la bitácora al cerrar una skill |
| es un clon de otro registrado | invisible | nada | ninguno: se muestra el principal | la bitácora, como aviso |
| un artefacto no parsea | hallazgo con archivo y línea; la tarjeta sigue al % | nada | re-correr la skill que lo escribe | no |
| pipeline incompleto | % y etapa | una línea de avance al modelo | `/nexus-prepare` | no nombra el comando |
| commits sin analizar | la vigencia: «va N commits adelante → /nexus-sentinel» | el mapa desfasado, al modelo | `/nexus-sentinel` | sí, en la vigencia |
| reconciliación con pasos pendientes | nada | el número, al modelo | el comando literal de cada paso | no |
| huecos de conocimiento | «Lo que falta», con comando | nada | el de cada hueco | sí, en el atlas |
| diseño que espera decisión | «Diseños» (0.3.0) | nada | decidir y `/nexus-build` | no nombra el comando |
| bug corregido sin desplegar | «Bugs» | nada | desplegar y `cerrar` | no nombra el comando |

Todas las salidas del camino caben en esa tabla; ninguna junta el estado en un lugar, y la sesión,
que es donde el usuario trabaja, no le dice nada a él.

## Requerimientos

Qué se pide: que para cada proyecto la app y la sesión digan, en el mismo orden y con las mismas
palabras, qué falta para ver o terminar sus resultados y qué comando lo resuelve. Qué no: no se
corre ningún comando por el usuario (la app sigue sin modificar repositorios, salvo el alta en el
registro de la decisión 4, que es de la máquina), y no se inventan estados que el índice no mide.

## Arquitectura

1. **Indexador** (`derivacion.rs#huecos`): cinco tipos nuevos además de los siete de hoy, cada uno
   con `comando` y `bloquea` (true si impide ver resultados: ilegible, no registrado, clon):
   `artefacto_ilegible` (uno por archivo; comando: la skill que lo escribe, por la tabla de
   `bitacora.py#ARTEFACTOS_POR_SKILL`), `pipeline_incompleto` (`/nexus-prepare`),
   `conocimiento_desfasado` (`/nexus-sentinel`), `reconciliacion_pendiente` (uno por paso, su
   `comando` literal de `_state.yaml#reconciliation[].pending_steps`), `diseno_espera_decision`.
   Los siete tipos de hoy guardan el comando que hoy calcula `Atlas.tsx`, que deja de calcularlo.
2. **Contrato** (`indice.contract.md` v12, `indice_consulta.py`, fixture): las dos columnas y la
   lista de tipos con su comando, en una tabla que el indexador y la sesión citan (fila B54).
3. **App**: la tarjeta cuenta los `bloquea` y los pendientes; «Empieza aquí» abre con «Para
   terminar» (los tres primeros, bloqueantes antes); «Lo que falta» lee `comando` del índice.
   Proyectos gana el campo de la decisión 4 (comando Tauri `proyecto_agregar` → `bitacora.py
   registrar` vía el motor, y `refrescar`).
4. **Sesión** (`hooks/nexus_map_sessionstart.py`): `bitacora.py registrar` si falta; y la línea
   para el usuario con `indice_consulta.py --huecos <id>` (el mismo orden que la app).

## Alcance de archivos

Framework: `nexus/indice.contract.md` · `nexus/tools/indice_consulta.py` ·
`nexus/tools/tests/fixture_indice.py` · `nexus/tools/tests/test_indice_consulta.py` ·
`hooks/nexus_map_sessionstart.py` · `nexus/framework_coupling.md` (B54 y una fila para el hook).
App: `src-tauri/src/indice/{esquema,lectura,derivacion,escritura,mod}.rs` · `src-tauri/src/lib.rs`
· `src/cascara.ts` · `src/pantallas/{Proyectos,Atlas}.tsx` · `bench/bench_indice.py`.

## Conflictos

- **B54** (tres copias del esquema): v12 toca las tres más el fixture; `check_indice.py` lo cruza.
- **La app no escribe repositorios** (README): la decisión 4 escribe el registro de la máquina,
  no el repo; es la misma escritura que hoy hace cualquier skill al cerrar.
- **`nexus_map_sessionstart.py` es fail-safe** (nunca rompe el arranque): el alta y la consulta
  van dentro del mismo `try` y con el `TIMEOUT` del hook.

## Supuestos abiertos

- `[H]` Un hook `SessionStart` puede mostrar un mensaje al usuario además del contexto al modelo.
  Consultada la documentación (2026-09-10): el campo `systemMessage` existe en la salida común de
  los hooks, pero no dice si en `SessionStart` se le muestra al usuario, ni qué pasa con el stdout
  plano. confirmar_con: runtime — un hook de prueba que emita `systemMessage` y una sesión nueva
  abierta por el architect. Si no se ve, la línea va solo al modelo con la instrucción de decírsela.
- `[I]` Los comandos por tipo (tabla de §Arquitectura 1) son los que el pipeline ya usa; se validan
  corriendo cada uno sobre un proyecto real con ese estado.

## Alternativa descartada

Calcular el estado en la app a partir de los artefactos, sin tocar el índice: duplicaría en Rust
lo que la sesión calcularía en Python, y las dos listas se separarían con el primer tipo nuevo.
El índice ya es la fuente única de lo que la app muestra (contrato §1); ponerlo ahí es reusar.
