# EVAL: qué muestra NEXUS Desktop, para qué le sirve al usuario, y si el líder lo vería

**Fecha:** 2026-09-11 · **Pide:** architect («nexus-desktop solo es para ver la información del
proyecto, lo que va haciendo nexus por proyecto [...] creo que hay cosas que podríamos agregar por
proyecto, como mostrarle al usuario los archivos de código, tablas, funciones importantes,
críticas [...] me gustaría también echar a andar un auditor que revise si lo que se muestra por
proyecto es necesario, en qué le sirve al usuario ver eso, en qué ayuda, qué falta mostrar? y
realmente al pasar una nueva versión a mi líder por ejemplo, mostrará la información del proyecto
o no?») · **Estado:** medido. El 2026-09-11 el architect pidió los push y «después continúa»: se
toman las 6 decisiones de §6 como aprobadas, en el orden sugerido. Plan: `.nexus/_plan-desktop-entrega.md`.
Antecedentes: `nexus/EVAL_instalacion-lider.md`, `nexus/DESIGN_desktop-guia.md` (app 0.4.0),
`nexus/DESIGN_desktop-autonomo.md` (aprobado).

---

## 1. La respuesta corta

**Hoy, no.** Si el líder instala hoy la app nueva, ve 0 proyectos, por tres razones medidas:

1. **La app no busca proyectos.** Solo lee los que están en el registro de la máquina, y los repos
   que él analizó con un NEXUS anterior nunca se registraron.
2. **El framework que recibiría no es el nuevo.** Una máquina nueva clona el framework del
   repositorio del equipo, y ahí no están los siete commits de la guía 0.4.0: ni el aviso al abrir
   Claude Code, ni el esquema 12 del índice. Sin ellos, abrir Claude Code en su repo no registra
   nada, y las herramientas del framework rechazan el índice que escribe la app 0.4.0.
3. **Las actualizaciones no le llegarían.** Una instalación hecha por la app se actualiza leyendo
   un archivo de publicación en GitLab, y ese archivo redirige a iniciar sesión. El motor lo lee
   sin credenciales, así que la actualización falla.

Con los commits subidos, basta con que abra Claude Code una vez en cada repo, o que pegue la
carpeta en «Agregar proyecto». Pero la app sola, sin eso, sigue en 0. Y lo que vería después tiene
señales que pueden llevarlo a una conclusión falsa (§4).

## 2. El escenario del líder, reproducido

Máquina simulada en una carpeta temporal: el motor de la app instala el framework, el registro
queda como lo deja una instalación nueva, y el repo es una copia de jaffle analizada con el NEXUS
del 2026-09-05. La app es la 0.4.0 compilada. El script quedó en el scratchpad de
la sesión, sin versionar; la decisión 6 lo pasa al banco de la app.

| paso | con el framework del equipo (2633dfa) | con el framework local (HEAD) |
|---|---|---|
| instala | ok, registro con 0 proyectos | ok, registro con 0 proyectos |
| abre la app | 0 proyectos | 0 proyectos |
| abre Claude Code en su repo | no registra; ningún mensaje visible | registra y le dice «Registrado ahora en NEXUS Desktop» |
| la app vuelve a leer | 0 proyectos | 1 proyecto |
| pega la carpeta en «Agregar proyecto» | registra y muestra 1 | ya estaba registrado |
| las herramientas del framework leen el índice | rechazan: «el índice declara 12 y este tool espera 11» | leen bien |

Y las actualizaciones: el archivo de publicación del equipo responde con una redirección a
`/users/sign_in`, y `engine.py#actualizar_desde_feed` lo lee con `urllib`, sin credenciales. No
hay tags de versión en el repositorio.

## 3. Qué muestra la app y para qué sirve

Lo evaluó un auditor independiente, que no vio cómo se construyó la app, con la rúbrica de §8,
sobre el texto y las capturas de la pantalla Proyectos, la tarjeta y las 12 páginas del atlas de
tres proyectos reales: asistente-voz (Python, conversacional), Asesor_jurudico (web en
TypeScript) y Nexus_DWH (almacén de datos en SQL). Su reporte completo está en el anexo. Estas son
sus conclusiones por página, con las afirmaciones clave comprobadas contra el índice.

| página | a quién sirve | veredicto |
|---|---|---|
| Proyectos | líder, cualquiera que elige proyecto | conservar; falta que encuentre los proyectos sola y una vista de portafolio sin los proyectos de prueba |
| Tarjeta | líder | recortar: el porcentaje engaña (§4) |
| Empieza aquí | quien llega nuevo | conservar y reordenar: primero qué es el sistema y lo que más pesa; los pendientes de NEXUS al final |
| Grafo | quien toca código; analista | conservar el modo Datos; ocultar Código y Símbolos hasta limpiar el índice (§5) |
| Mapa | quien toca código | fusionar con Grafo; agrupar comandos por plugin |
| Datos | analista | conservar en proyectos de datos; ocultar donde no hay datos |
| Flujos | quien toca código | fusionar con Reglas; una frase de negocio por flujo |
| Reglas | quien toca código, QA | una sola lista: hoy cuenta cada regla dos veces |
| Bugs | quien toca código, líder | la mejor página; conservar |
| Diseños | líder | conservar con los estados normalizados |
| Corridas, Decisiones, Informes | el dueño de NEXUS | juntar en un «Historial» cerrado por defecto |
| Lo que falta | el dueño; quien llega nuevo | repartir: resumen a Empieza aquí, defectos a Bugs, huecos agrupados |

Si solo pudiera dejar la mitad, el auditor dejaría seis: Empieza aquí, Cómo está armado, Datos,
Reglas y flujos, Trabajo en curso e Historial. En Nexus_DWH, 6 de las 12 páginas están vacías.

## 4. Lo que puede llevar a una conclusión falsa

Comprobado contra el índice el 2026-09-11, salvo donde se indica.

| lo que ve | por qué engaña | comprobación |
|---|---|---|
| «100 %» en la tarjeta | no es la etapa ni la frescura: asistente-voz marca 100 % con deuda crítica; `_falsacion_ola2` marca 83 % en la etapa 6 de 6 | `proyectos`: adv 6/6 100, _falsacion_ola2 6/6 83, nexus_dwh 5/6 67 |
| «Reglas: 581» | son 308 de los flujos más 273 del registro; la misma regla aparece dos veces con citas distintas | `reglas`: flows 308, registry 273 |
| «el mapa traza 73 caminos de sus 146 comandos» | el índice tiene 143 comandos y 5 caminos; en Asesor, «6 caminos de sus 24… los otros 24» no suma | `huecos.detalle` frente a `comandos` y `caminos` |
| «Los nodos por los que todo pasa: push, slice, consume» | son funciones del código compilado de Next.js, no del proyecto | §5 |
| «Por dónde entrar: CMD:catalog:089_1» | es un plugin inactivo; la entrada real, `POST /adv/llm/ask`, no aparece; los 143 comandos no tienen criticidad | `comandos`: criticidad nula en los 143 |
| «Aprobados · 1» en Diseños de Asesor | hay 3: dos traen un comentario pegado al estado y el indexador no los reconoce | `designs`: «approved <!-- … -->» con avance 0 |
| «sin fallas · 0 de 0 casos» | tres corridas de pruebas vacías se pintan como éxito | `informes` testing de adv |
| «sistema completamente documentado» | una decisión de hace meses, sin marca de vigencia | reporte del auditor, sin comprobar aparte |
| alertas «→ /nexus-…» | órdenes que un analista o el líder no van a ejecutar | se resuelve con el diseño aprobado de ejecución en segundo plano |

Dos del auditor que se matizan: en Bugs, los 6 que «no aparecen» son descartados y sí están en la
pestaña «Todos»; y las reglas con YAML crudo de asistente-voz vienen del artefacto del proyecto,
no de la app.

## 5. Lo importante del proyecto: el índice lo sabe, la app no lo junta

| lo que pesa | asistente-voz | Asesor_jurudico | Nexus_DWH | dónde lo muestra hoy |
|---|---|---|---|---|
| archivos con más reglas | `Pipeline.py` 87, `main.py` 75 | `app/api/ask/route.ts` 25 | sin reglas | en ningún lado |
| archivos con más bugs | `Pipeline.py` 7, `DataRouter/Agent.py` 5 | sin bugs | sin bugs | solo bug por bug |
| archivos por los que pasan más caminos | 5 caminos, uno por archivo | sin caminos | `mssql_job_repository.py` 31, `arq_worker.py` 26, `etl_runner.py` 26 | en ningún lado |
| tablas más conectadas | sin datos | sin datos | `dim_tipo_operativo` 498, `dim_clasificacion_nacional` 444 | sí, en Datos y en el Grafo |
| funciones propias más llamadas | contaminado | contaminado | `create_job` 37, `run_job` 32 | el Grafo, con basura en Asesor |

**Defecto que bloquea la parte de funciones.** El indexador de símbolos recorre el disco con una
lista fija de carpetas a saltar y no consulta a git (`src-tauri/src/indice/mod.rs#parsear_simbolos`,
y su gemelo en `lib.rs` para `--simbolos`). Medido con `git ls-files --exclude-standard`:

| proyecto | símbolos | de archivos que git ignora | de dónde |
|---|---|---|---|
| Asesor_jurudico | 14 087 | 13 448, el 95 % | `.next/`, salida compilada |
| asistente-voz | 14 875 | 6 778, el 45 % | `.claude/worktrees/`, `solo_temporal/` |
| Nexus_DWH | 732 | 16, el 2 % | `solo_temporal/` |
| calitp, spring_petclinic | 1 810 y 261 | 0 | — |

Es la misma familia que ya se corrigió en `nexus/tools/ancla.py#archivos_en_scope`, que ahora usa
la lista de archivos de git.

## 6. Decisiones que esperan al architect

| # | decisión | sugerencia | por qué |
|---|---|---|---|
| 1 | **La app encuentra los proyectos sola.** Al abrir, busca carpetas `.nexus/` en las carpetas de trabajo del usuario y registra lo que encuentre con la herramienta de alta que ya existe. La primera vez pregunta en qué carpetas buscar, con las comunes ya marcadas. | sí | sin esto, la entrega es una app vacía; es la recomendación número uno del auditor y el paso 3 de §2 |
| 2 | **La entrega es framework y app juntos.** Antes de pasar un MSI, se sube el framework al repositorio del equipo, y la app se niega a indexar con un framework que no entienda su esquema, diciendo cuál falta. Las actualizaciones del framework van por git con las credenciales del usuario, igual que la instalación, en vez del archivo de publicación anónimo. | sí | §2: con el framework del equipo, las herramientas rechazan el índice nuevo y la actualización redirige a iniciar sesión |
| 3 | **Una vista «Lo que más pesa»** en Empieza aquí: archivos con más reglas, bugs y caminos, tablas más conectadas y funciones propias más llamadas. Y al abrir un archivo, qué reglas, flujos, bugs y diseños lo tocan. Antes, el índice de símbolos respeta `.gitignore`. | sí | es lo que pediste; el índice ya tiene los datos (§5), y sin la limpieza la lista saldría falsa |
| 4 | **Señales honestas antes que páginas nuevas:** el porcentaje se cambia por una línea de estado que diga qué tan fresco está el análisis y qué no sabe; cada página dice contra qué commit se analizó; las cifras de §4 se corrigen. | sí | cada contradicción le resta credibilidad al resto; el líder decide con la tarjeta |
| 5 | **De 12 páginas a 6**, como en §3. Las vacías se ocultan. | sí, después de 1 a 4 | reduce dónde buscar sin perder información, pero no corrige nada que hoy engañe |
| 6 | **El auditor queda como paso de entrega.** La rúbrica de §8 vive en el repo de la app y se corre, con un auditor que no construyó la versión, antes de cada MSI que salga del equipo del architect. | sí | lo pediste como mecanismo, no como una revisión suelta; y hoy encontró 17 cosas que los bancos no ven |

**Orden sugerido.** Primero lo que decide si el líder ve algo: 1 y 2. Después lo que engaña: 4 y
la limpieza de símbolos. Luego la ejecución en segundo plano ya aprobada, que quita los comandos
de la pantalla. Al final 3 y 5, que agregan y reorganizan.

## 7. Defectos que no necesitan decisión

Se corrigen como parte del trabajo de §6, cada uno con su prueba:

- El índice de símbolos ignora `.gitignore` (§5).
- El texto de «comandos sin camino» cuenta con los números del mapa y no con los del índice.
- Los estados de diseño con un comentario pegado no se reconocen.
- «0 de 0 casos» se pinta como «sin fallas», y los informes pierden la fecha que trae su nombre.
- El Mapa dice ordenar «por criticidad» cuando los comandos no la tienen.
- Las reglas BR-047 y BR-078 de asistente-voz traen YAML crudo: es del artefacto, y se corrige
  con `/nexus-registry` en ese repo.

## 8. La rúbrica del auditor

Para volver a correrla, el auditor recibe los volcados de texto y las capturas de cada página en
tres proyectos de tipo distinto, las mediciones de importancia del índice y esta rúbrica. Los
volcados los hace hoy un script sin versionar de la app, con el servidor de desarrollo arriba;
la decisión 6 lo pasa a `bench/`.

**Qué es la app.** «nexus-desktop solo es para ver la información del proyecto, lo que va haciendo
nexus por proyecto». No es un control de cambios. La usan quien llega a un proyecto que no conoce,
quien va a tocar código, quien analiza datos, y un líder que ve el estado del equipo.

**Por página:**
1. Para quién es y en qué momento la abre.
2. Qué pregunta del usuario responde, en una frase.
3. Si la responde con lo que muestra, citando el texto.
4. Si lleva a algo: qué hacer, qué mirar o qué decidir.
5. Ruido: jerga interna, texto crudo, listas sin orden de importancia, repeticiones.
6. Veredicto: conservar, recortar, fusionar, quitar, o falta una página.

**De conjunto:** qué necesita quien llega nuevo y dónde lo encuentra; si se muestra lo importante
del proyecto; qué confunde o lleva a una conclusión falsa; qué quitaría si solo pudiera dejar la
mitad.

**Reglas:** solo lectura; cada afirmación con su cita [E] o marcada como inferencia [I]; nada que
no esté en los volcados; español neutro.

## 9. Seguimiento: lo construido y la segunda auditoría, 2026-09-11

**Construido.** Decisión 1: la app busca los repositorios con NEXUS en las carpetas de trabajo,
al abrirse y cada 5 minutos, y los da de alta; en una máquina nueva simulada, los proyectos aparecen
a los 14 segundos sin tocar nada (`bench/probar_maquina_nueva.py` de la app). Decisión 2: el motor
actualiza desde el repositorio del equipo con el git de quien lo usa, instala solo lo versionado, y
las dos copias del motor quedan iguales con un chequeo (B85). Decisión 4: la tarjeta dice un estado
en vez del porcentaje; «dormido» y «omitido» cuentan como etapa hecha en la bitácora y en la app
(B86); los símbolos salen de lo que git considera del proyecto; y se corrigieron las cifras de §4.
Planes: `.nexus/_plan-desktop-entrega.md` y `.nexus/_plan-desktop-senales.md`.

**Segunda auditoría**, con la misma rúbrica, sobre volcados nuevos de las mismas páginas:

| fila de §4 | resultado |
|---|---|
| «100 %» en la tarjeta | cambió: hay un estado en palabras; «6 de 6 etapas» todavía se lee como completo con deuda crítica |
| «Reglas: 581» | sigue: la misma regla cuenta dos veces (decisión 5 y recomendación 6 del anexo) |
| «73 caminos de 146 comandos» | cambió: el texto ya no sugiere una resta; siguen conviviendo 146 entradas y 143 comandos en dos páginas |
| «push, slice, consume» | resuelta |
| «CMD:catalog:089_1» | cambió: dice que va por nombre y sin criticidad; el contenido sigue sin la entrada real |
| «Aprobados · 1» | resuelta |
| «0 de 0 casos» | resuelta |
| «sistema completamente documentado» | sigue: las decisiones no llevan marca de vigencia |
| alertas «→ /nexus-…» | sigue: se resuelve con la ejecución en segundo plano aprobada |

De lo nuevo que marcó, se corrigió en esta misma tanda: «Verificado contra» pasó a «Analizado
contra»; un paso pendiente del centinela cuenta como cambio en la tarjeta; el aviso del remoto ya no
esconde los archivos cambiados; «por resolver» pasó a «para terminar», igual en la app y en la
sesión; las tarjetas de Corridas dicen qué cuentan. Queda para las decisiones 3 y 5: la tarjeta con
fecha, cobertura y bugs abiertos; que la marca «verificada» de una regla baje cuando su archivo
cambia; una sola lista de reglas; las entradas reales en «Por dónde entrar»; y los pendientes
agrupados como consecuencias.

---

## Anexo: reporte del auditor, 2026-09-11

Condensado de lo que entregó, sin cambiar sus conclusiones. Las citas `AV:n`, `AJ:n` y `DW:n` son líneas de los volcados de
asistente-voz, Asesor_jurudico y Nexus_DWH, que quedaron en el scratchpad de la sesión.

**Veredicto en una frase.** La app muestra con fidelidad lo que NEXUS escribió, pero poco de lo que un compañero necesita. Las tres señales más visibles —el porcentaje de la tarjeta, la marca «verificado» de cada regla y «Los nodos por los que todo pasa»— pueden llevar a una conclusión falsa. Además, la mitad de las páginas se pueden fusionar u ocultar sin perder información.

### A.1 Tablas por pantalla y página

**Pantalla Proyectos.** Para quién: el líder que revisa el estado del equipo; cualquiera que elige un proyecto. Pregunta: ¿qué proyectos hay y cuál necesita atención? ¿La responde? A medias. [E] Da el total: «32 proyectos con NEXUS en esta máquina · 4 con artefactos ilegibles · índice hace 1 h» (AV:17), y filtros por tipo y orden (AV:20-31). Pero «Con algo que mirar (32)» es igual a «Todos (32)» (AV:40-41), así que el filtro no filtra. «Movidos desde el análisis (29)» (AV:42) marca 29 de 32. [I] Si casi todo está en alerta, la alerta deja de servir. Los proyectos de prueba «_falsacion_ola2» y «_falsacion_agentes» (AV:64, AV:79) aparecen mezclados con los reales. ¿Lleva a algo? Solo a comandos: «→ /nexus-sentinel», «→ /nexus-prepare» (AV:58-62, AV:73-77). Ruido: «Etapa 6 de 6 · python, notebooks, python-ml +7» (AV:72); lenguajes con 0 % (AV:55); texto cortado (AV:88). Veredicto: conservar y recortar; faltan descubrir los proyectos sin intervención del usuario y una vista de portafolio para el líder.

**Tarjeta del proyecto.** Para quién: el líder; quien decide si entra al proyecto. Pregunta: ¿en qué estado está y cuánto puedo confiar en lo que dice? ¿La responde? No: la cifra principal engaña. [E] asistente-voz marca «100 % · 6 por resolver» (AV:94), pero su página de inicio dice «Deuda de conocimiento: critical_debt» (AV:134) y «116 comandos sin su flujo extraído» (AV:148). Asesor marca «100 % · 8 por resolver» (AJ:94) con «1 archivo de NEXUS que no se puede leer» y «70 cambios sin analizar» (AJ:103-105). DWH marca «67 %» con «Etapa 5 de 6» (DW:94, DW:100), y _falsacion_ola2 marca «83 %» con «Etapa 6 de 6» (AV:66, AV:72): el porcentaje no es la etapa, y en ningún lado se ve qué mide. Asesor sale como «API» siendo una «Aplicación web» (AJ:93, AJ:95). A favor: la descripción de negocio es buena en DWH (DW:96) y en Asesor (AJ:96). ¿Lleva a algo? A comandos: «113 commits en el remoto sin traer → /nexus-sentinel» (DW:101); [I] traer commits del remoto es un `git pull`, no algo que haga el centinela. Veredicto: recortar; el porcentaje se cambia por una línea de estado honesta.

**00 · Empieza aquí.** Para quién: quien llega a un proyecto que no conoce. Pregunta: ¿qué es este sistema, por dónde entro, qué no sabe NEXUS y a quién le pregunto? ¿La responde? A medias. Funciona [E]: «A quién preguntar» (AV:154-156; DW:151-154); la arquitectura de DWH en una línea (DW:123); «Las unidades de datos que más se leen» (DW:139-145). Falla [E]: el primer bloque, «Para terminar», son tareas de mantenimiento de NEXUS, no del sistema (AV:112-119). En asistente-voz, «Por dónde entrar» muestra «CMD:catalog:089_1 · sin criticidad» (AV:137-143), y el plugin 089 está inactivo según DEC-036 (AV:857); la entrada real, «POST /adv/llm/ask», con «criticality_from_map: critical», solo aparece enterrada en el texto crudo de BR-047 (AV:507). En Asesor la lista va en orden alfabético (AJ:134-137), y `app/api/ask/route.ts`, el archivo con 25 reglas, no aparece. En DWH muestra tres colas arq casi iguales (DW:133-138). Ruido: «conversational_service · turn_based_dialog» (AV:124); «layered · dependency_injection · feature_flagged» (AV:131); «critical_debt» (AV:134); «REC-20260910-001 · re_map» (AV:116); el error crudo del parser YAML (AJ:114); «Auditoría: — · hace 4 meses» (AV:132). Veredicto: conservar y rehacer el orden.

**01 · Grafo.** Para quién: quien va a tocar código; el analista, en DWH. Pregunta: ¿qué partes concentran dependencias? ¿La responde? Solo en DWH [E]: «dim_tipo_operativo 498 conexiones» (DW:166-175). En asistente-voz, el modo Código tiene «11 nodos visibles · 11 aristas» (AV:178) para un proyecto de 849 unidades (AV:754). En Asesor, los nodos por los que «todo pasa» son «push 188 conexiones», «slice», «consume», «O», «join» (AJ:159-168): el 95 % de los símbolos viene de `.next`. Veredicto: conservar el modo Datos; ocultar los modos Código y Símbolos hasta limpiar el índice; fusionar con Mapa.

**02 · Mapa.** Para quién: quien va a tocar código; quien llega nuevo. Pregunta: ¿por dónde entra una petición y qué recorre por dentro? ¿La responde? En DWH en parte [E]: ordena 18 comandos por criticidad (DW:187-222) y lista caminos (DW:227-253), pero «La cadena de pasos de cada camino se dibuja en la siguiente versión del índice» (DW:254). En asistente-voz, los 143 comandos dicen «sin criticidad · 0 caminos» (AV:189-268) en orden lexicográfico, aunque el encabezado dice «por criticidad» (AV:188). En Asesor, las 24 entradas dicen «sin criticidad · 0 caminos» (AJ:181-228), incluidas páginas estáticas. Veredicto: recortar y fusionar con Grafo; agrupar comandos por plugin.

**03 · Datos.** Para quién: quien analiza datos. ¿La responde? En DWH sí, y es la página con más valor para esa persona (DW:258-417). Problemas [E]: la primera fila es una función, no una tabla (DW:265-269); la columna Estado mezcla «versiona historia» y «sin reglas» (DW:274, DW:294); unidades poco claras: «435 lectores» frente a «la leen 435 veces» (DW:141, DW:148); el detalle «Abre una para ver su linaje» (DW:259) no se ve en el volcado. En asistente-voz y Asesor la página dice «Solo aparecen con un perfil de stack de datos» (AV:281; AJ:240), aunque asistente-voz usa Weaviate y Mongo (AV:597). Veredicto: conservar en proyectos de datos, con Estado en dos columnas; ocultar cuando no hay datos.

**04 · Flujos.** ¿La responde? A medias [E]: nombres técnicos sin una frase de qué hacen («request_pipeline_ask», AV:287); los 30 dicen «complete» (AV:288-346) aunque la página de inicio pide re-extraer 7 (AV:117). Veredicto: fusionar con Reglas.

**05 · Reglas.** ¿La responde? A medias, y cuenta cada regla dos veces [E]: «Reglas: 581» = 308 candidatas + 273 congeladas (AV:455); la misma regla con citas distintas (AV:405-408 frente a AV:472-475; AV:437-440 frente a AV:477-480); reglas con YAML crudo (BR-047, AV:507; BR-078, AV:522); un defecto presentado como regla «crítica · confirmed», BR-185, en inglés (AV:592-595). A favor: el filtro «Críticas · 34» (AV:452) y las reglas de Asesor (AJ:467). Veredicto: fusionar con Flujos; una regla, un estado, una cita.

**06 · Bugs.** Sí, es la mejor página [E]: títulos llanos, severidad, estado, avance, archivo y fecha (AV:619-660). Las pestañas no suman: «Abiertos · 6», «Cerrados · 19», «Todos · 31» (AV:615-618). «desplegado, sin cerrar» no dice qué falta. Veredicto: conservar.

**07 · Diseños.** En asistente-voz sí responde (AV:665). En Asesor [E]: estados crudos con el comentario HTML dentro (AJ:503, AJ:506) y conteos mal: «Aprobados · 1» con 3 aprobados (AJ:497-509). Veredicto: conservar con estados normalizados.

**08 · Corridas.** Para el dueño de NEXUS. El encabezado contradice otras páginas [E]: «Hizo 3 pasos completados» con «14 corridas registradas» (AV:752-758); «Decidiste 0» cuando la barra dice «Decisiones: 39» (AV:759-761); «143 comandos · 5 caminos» (AV:755) frente a «73 caminos de sus 146 comandos» (AV:151); textos en primera persona de la IA (AV:773, AV:809). Veredicto: fusionar con Decisiones e Informes en un Historial.

**09 · Decisiones.** 39 entradas casi todas «sin autor», en inglés y con jerga (AV:852-996, AV:869); una «gate bypass» sin su justificación (AV:846-849); «Sin detalle registrado.» (DW:539); afirmaciones viejas sin vigencia: DEC-035, «sistema completamente documentado y congelado» (AV:861). Hay decisiones valiosas enterradas (DW:512). Veredicto: quitar como página propia; en el Historial, solo las que tienen autor y porqué.

**10 · Informes.** La revisión de código se lee y sirve (AV:1008, AJ:572). Las pruebas no: «sin fallas · 0 de 0 casos pasaron» (AV:1024-1025) y «sin fecha» con la fecha en el nombre del archivo (AV:1023). La deuda son 21 filas repetidas (AV:1053-1054); una auditoría de un mes sale «hace 4 meses» (AV:1157-1160); rutas absolutas con barras mezcladas (AV:1009). Veredicto: recortar y mover al Historial.

**11 · Lo que falta.** Buena idea de partida (AV:1189), pero [E]: repite 5 veces «Un paso que dejó pendiente el centinela» (AV:1170-1181); la barra dice 9 y debajo hay 33 hallazgos y 16 archivos en duda (AV:1163, AV:1194, AV:1275); la aritmética no cuadra (AJ:633); dos instrucciones distintas para el mismo archivo ilegible (AJ:609-610, AJ:641); «5 pendientes» sin decir cuáles (DW:563); mezcla defectos del producto con defectos de NEXUS (AJ:647, AV:1195). Veredicto: recortar y repartir.

### A.2 Qué necesita quien llega nuevo

Encuentra: qué hace el sistema en DWH y Asesor; cómo está armado en DWH; qué está roto (Bugs); a quién preguntar. No encuentra: lo que más pesa y lo más frágil; qué no creer, porque la vigencia está dispersa y con cifras que se contradicen; cómo levantar y probar el proyecto en local; un glosario de flujo, camino, regla congelada o candidata.

### A.3 Lo que falta mostrar

1. Lo que más pesa por archivo y por tabla, y una vista por archivo: qué reglas, flujos, bugs y diseños lo tocan.
2. Las entradas reales con su criticidad.
3. Una frase de negocio por flujo.
4. La secuencia de cada camino.
5. Cuáles son los pendientes que el pipeline dejó anotados.
6. La vigencia de cada dato, por página o por regla.
7. Una vista de portafolio para el líder, sin proyectos de prueba.
8. Un glosario mínimo.
9. Cómo levantar y probar el proyecto.
10. El detalle de una tabla, con linaje y reglas.

### A.4 Las diez recomendaciones del auditor, en orden

1. Que la app encuentre los proyectos sola.
2. Señales de confianza honestas: quitar o definir el porcentaje; que «verificado» baje a «en duda» cuando su archivo cambió; contra qué commit se analizó cada página.
3. Sacar del índice los archivos que git ignora antes de mostrar símbolos.
4. Agregar «Lo que más pesa» en la página de inicio, y una vista por archivo.
5. Arreglar «Por dónde entrar» y el Mapa: criticidad de los artefactos, sin plugins inactivos, orden natural, comandos agrupados.
6. Una sola lista de reglas, sin duplicados ni YAML crudo.
7. Pendientes como consecuencias, no como comandos, y agrupados.
8. Pasar de 12 páginas a 6.
9. Corregir las contradicciones numéricas y de estado antes de entregar.
10. Traducir la jerga, dar nombres humanos y un glosario.

### A.5 Límites que declaró el auditor

Los volcados están truncados en las páginas largas; no se ve qué pasa al abrir una tabla, una corrida o un nodo; de la pantalla Proyectos solo se ven tres tarjetas; no se ve la explicación del ícono de ayuda junto a los títulos.
