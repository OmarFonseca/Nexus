# EVAL: los datos que la app muestra dentro de un proyecto, comparados con herramientas de la misma intención

**Fecha:** 2026-09-14 · **Pide:** architect («arma una auditoría solamente para los datos que se
muestran dentro de los proyectos, realmente lo que se muestra le ayuda o aporta al usuario? en esa
pregunta analiza si hay algo que no se muestra que sí debería mostrarse, compara esa información
con repos de git de proyectos con intenciones similares») · **Estado:** medido; 8 decisiones
esperan al architect (§5). Antecedente: `nexus/EVAL_desktop-utilidad.md`.

**Cómo se hizo.** Un auditor independiente, que no construyó la app, recibió el texto exacto y las
capturas de la tarjeta y de las 12 páginas del atlas de tres proyectos reales: asistente-voz
(Python, conversacional), Asesor_jurudico (web en TypeScript) y Nexus_DWH (almacén SQL con API).
Además buscó en la web qué muestran las herramientas con la misma intención y qué han aprendido de
lo que la gente usa. Las afirmaciones que más pesan se comprobaron después contra el índice.

---

## 1. Lo que aporta y se queda

| qué | a quién sirve | por qué no lo tiene la competencia |
|---|---|---|
| Los flujos con sus reglas y la cita `archivo:línea` | quien va a tocar código: sabe qué contrato no puede romper | Backstage documenta dueño y dependencias, no comportamiento; dbt docs describe columnas, no ramas |
| «Lo que falta», con el comando que lo cierra | todos: es el único catálogo que declara su propia ignorancia | el fallo conocido de los catálogos es el contrario, que se pudren sin avisar |
| Los bugs con el síntoma reproducible | quien va a tocar código; el líder | ninguna de las comparadas lo muestra |
| Las tablas con sus lectores y escritores | quien analiza datos: mide el alcance de tocar una tabla | es el linaje de dbt docs, más el conteo de lectores que dbt no da |
| La arquitectura en una línea | quien llega nuevo | equivale al diagrama de contexto de C4, ya escrito |
| A quién preguntar, derivado de git | quien llega nuevo | Backstage lo hace, pero escrito a mano y por eso se desactualiza |
| Las decisiones del proyecto, con su porqué | quien llega nuevo; el líder | es un registro de decisiones de arquitectura, que casi nadie mantiene |

## 2. Lo que no aporta y hay que recortar

| qué | evidencia |
|---|---|
| El grafo de símbolos: dibuja 11 nodos donde el índice tiene 8 097 símbolos y 37 992 llamadas en asistente-voz, y en el almacén deja 2 008 nodos fuera | consulta al índice, 2026-09-14 |
| El mapa listando 143 comandos con «0 caminos», y 24 de 24 en Asesor | volcados de las páginas |
| Flujos y Reglas repiten la misma regla con líneas distintas y estados distintos | la propia auditoría del proyecto lo llama crítico: las anclas derivan y nada las re-ancla |
| La deuda de conocimiento como 21 filas, con valores de 0, 272, 443 y 22.1 mezclados | `informes` de asistente-voz: la escala cambió y la serie no es comparable |
| Tres informes de pruebas que no corrieron ningún caso | `informes` testing de asistente-voz |
| Seis filas iguales de «un paso que dejó pendiente el centinela», que son una sola recomendación | volcado de Asesor |
| Fugas de implementación: rutas con barras mezcladas, estados en inglés, «formato viejo» en 14 de 23 diseños, un encabezado encimado en Datos | volcados y capturas |
| Métricas del framework donde se espera el sistema: «Pausas en las corridas: 0» | volcado de asistente-voz |

## 3. Lo que falta, con lo que dice la evidencia de afuera

1. **Puntos calientes: complejidad por frecuencia de cambio.** Es lo que CodeScene calcula con el
   tamaño del archivo como aproximación a la complejidad y la frecuencia de cambio de git, y su
   estudio revisado por pares mide que el código de baja calidad concentra 15 veces más defectos.
   Responde la pregunta del recién llegado: por dónde empiezo a leer. NEXUS ya tiene git, el
   inventario, las reglas por archivo y los bugs por componente.
2. **Acoplamiento por cambio:** qué archivos cambian juntos. Sale solo de git. Hoy la app responde
   «si toco esto, qué más se rompe» para tablas, no para código.
3. **Dibujar el recorrido de cada camino**, que la propia página promete para la versión siguiente.
   Es el nivel de detalle que C4 sí recomienda, al revés del grafo de símbolos, que desaconseja.
4. **Buscar texto en el conocimiento del proyecto:** 581 reglas y 2 068 unidades sin un campo de
   búsqueda.

**Lo que conviene no copiar:** el catálogo declarativo escrito a mano, que es justo el que se
desactualiza, y las vistas de panorama agregado que GitHub retiró de Insights por falta de uso.

## 4. Fuentes

- CodeScene, puntos calientes: `docs.enterprise.codescene.io/…/guides/technical/hotspots.html`
- CodeScene, acoplamiento por cambio: `codescene.com/product/behavioral-code-analysis`
- Calidad del código y defectos, estudio revisado por pares: `arxiv.org/abs/2203.04374`
- C4, nivel código: `c4model.com/diagrams/code`
- Registro de decisiones de arquitectura: `cognitect.com/blog/2011/11/15/documenting-architecture-decisions`
- Backstage, lo que resuelve y lo que se pudre: `roadie.io/blog/backstage-microservices-strategies/` y `riftmap.dev/blog/the-catalog-maintenance-trap/`
- Sourcegraph, depender de otros para entender el código: `sourcegraph.com/blog/big-code-in-ai-era`
- GitHub retira vistas de Insights por poco uso: `github.blog/changelog/2023-11-29-upcoming-changes-to-repository-insights/`
- Sourcetrail, explorador de grafo de símbolos, archivado en 2021: `github.com/CoatiSoftware/Sourcetrail/issues/1214`

## 5. Decisiones que esperan al architect

| # | decisión | sugerencia | por qué |
|---|---|---|---|
| 1 | **«Por dónde empezar a leer»** en la página de inicio del proyecto: los archivos que concentran cambios, bugs y reglas, con su número. | sí, primero | es lo que más evidencia externa tiene y lo que pediste como «lo que más pesa» |
| 2 | **Qué cambia junto a qué**, calculado de git, para responder «si toco esto, qué más». | sí | completa lo que hoy solo existe para tablas |
| 3 | **Recortar el grafo**: conservar el de datos; el de símbolos solo como vecindario de lo que se busque. | sí | hoy dibuja el 0.1 % del grafo real y sugiere que eso es el sistema |
| 4 | **El mapa muestra solo comandos con camino**; el resto queda contado en «Lo que falta». | sí | una lista de 143 entradas sin camino no es un mapa |
| 5 | **Una sola lista de reglas y flujos**, con el conflicto marcado cuando dos citas no coinciden. | sí | hoy la misma regla aparece dos veces con líneas y estados distintos |
| 6 | **Informes: la deuda como tendencia** y sin las corridas vacías. | sí | la serie mezcla escalas y no se puede leer |
| 7 | **Buscar texto en el conocimiento del proyecto.** | sí, después de 1 a 5 | 581 reglas sin búsqueda son un archivo muerto |
| 8 | **Limpiar las fugas de implementación**: rutas, estados en inglés, «formato viejo», encabezado encimado, y el síntoma del bug cortado. | sí | son baratas y cada una resta credibilidad |

**Orden sugerido:** 1 y 2, que agregan lo que falta; luego 3, 4 y 5, que quitan ruido; al final 6,
7 y 8. Son independientes de las decisiones 3 y 5 de `EVAL_desktop-utilidad.md`, que siguen
vigentes: la tarjeta con fecha y cobertura, y pasar de 12 páginas a 6.
