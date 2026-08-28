# DESIGN — mejoras de visualización para `project_graph` (aprendidas de Graphify)

> **Documento de diseño. NO construido.** Backlog derivado de comparar dos HTML reales:
> `nexus/tools/gen_project_graph.py` sobre `adv` (467 nodos · 521 aristas) contra
> `graphify export html` sobre `~/.claude` (1109 nodos · 1661 aristas), el 2026-08-23.
>
> **Alcance: solo la capa de PRESENTACIÓN.** La arquitectura de `project_graph` —vista
> derivada, regenerable, con firma de staleness, cada nodo citando su artefacto fuente—
> NO se toca y no está en discusión: es superior a la de Graphify para el caso de NEXUS
> y ya demostró funcionar (detectó que el grafo commiteado en `adv` tenía 25 nodos contra
> los 467 reales). Lo que Graphify hace mejor es **mostrar**, no modelar.

---

## La restricción que gobierna todo: determinismo

`gen_project_graph.py` usa layout determinista a propósito. Su propio docstring:

> *"Layout determinista, consciente de componentes... Mismo dato -> mismas posiciones
> (reproducible)."*

Eso NO es una limitación a superar: es lo que hace al artefacto **commiteable**. Un layout
de fuerzas (el de vis-network que usa Graphify) produce coordenadas distintas en cada
corrida, así que cada regeneración sería un diff gigante de ruido y el HTML dejaría de
poder versionarse con sentido.

**Regla para todo lo de abajo:** las posiciones se siguen calculando deterministas y se
emiten fijas. Lo que se agrega es una capa de INTERACCIÓN sobre coordenadas ya resueltas.
Si una mejora exige física en runtime, se descarta o se adapta.

---

## Medición del contraste (comandos, no impresiones)

| capacidad | `project_graph` | Graphify |
|---|---|---|
| motor | SVG estático | vis-network (canvas + física) |
| `addEventListener` | **0** | 5 |
| zoom | **0** | 1 |
| menciones de `search` | 1 | **24** |
| menciones de `hover` | 1 | **14** |
| `tooltip` | **0** | 1 |
| agrupación visual | por bandas de profundidad | `community` en los 1109 nodos |
| tamaño de nodo | fijo | por `degree` |

---

## Mejoras, en orden de (valor / costo)

### M1 — Zoom y paneo  [la más importante]
Con 467 nodos en un SVG de ancho fijo no hay forma de acercarse. Es la causa directa de
que se lea como maraña, y no depende de física: `viewBox` + transform sobre el `<g>` raíz,
rueda para zoom y arrastre para paneo. **No altera una sola coordenada emitida.**

### M2 — Búsqueda incremental de nodos
Graphify tiene una caja `Search nodes...` real; `project_graph` tiene una mención suelta.
Con 408 business rules, encontrar `BR-144` a ojo es inviable. Filtrar por substring sobre
label/id, resaltar coincidencias y atenuar el resto. Puro DOM sobre nodos ya emitidos.

### M3 — Tooltip al pasar el cursor
`project_graph` ya tiene el dato más valioso en cada nodo y **no lo muestra**: `file`,
`line`, `confidence` (EXPLICITA/INFERIDA/HIPOTESIS) y `criticality`. Graphify no puede
ofrecer esto porque no tiene confianza por nodo. Es la mejora con mejor relación valor/costo:
el dato ya está en el JSON, solo falta mostrarlo al hover.

### M4 — Tamaño de nodo por grado
Graphify escala por `degree` y por eso los god nodes se ven de inmediato. `project_graph`
ya calcula adyacencia en `layout()` — el número existe, no se usa para el radio.
Determinista por construcción.

### M5 — Vista por alcance (`--scope`) desde la UI
El tool YA soporta `--scope`, pero hay que re-correrlo desde la terminal. Que el HTML
permita elegir el subgrafo (por flujo, por criticidad, por vecindad de un nodo) convierte
"ver las conexiones de una función" en un clic. **Esta es la que el architect pidió
originalmente**, y es la que más se acerca a lo que Graphify NO hace bien: Graphify
muestra todo siempre.

### M6 — Agrupación visual por comunidad
Graphify colorea por comunidad (Leiden) y eso da estructura de un vistazo. `project_graph`
agrupa por profundidad. Requiere detección de comunidades sobre el grafo proyectado
— es lo ÚNICO de esta lista que necesita un algoritmo nuevo, no solo UI.
**Costo real: medio. Dejarla para el final.**

---

## Lo que NO se trae de Graphify

- **Física / layout de fuerzas.** Rompe el determinismo y con él la versionabilidad.
- **Dependencia de CDN.** El HTML de Graphify carga `vis-network` desde `unpkg.com`:
  no funciona sin internet. `project_graph` es autocontenido y debe seguir siéndolo,
  porque es un artefacto que viaja en el repo del equipo.
- **La extracción.** Es el punto entero: `project_graph` proyecta lo que NEXUS ya
  entendió. Un segundo extractor sería una segunda fuente de verdad.

---

## Deuda previa que hay que cerrar antes (no es parte de esta lista)

1. `project_graph.contract.md` declara `status: draft` y dice *"el tool
   `gen_project_graph.py` aún no existe"* — **existe, pesa 46 KB y corre**.
2. **Cero menciones en `CORE §5`**: el tool no está cableado.
3. En `adv` el `project_graph.json` commiteado tenía 25 nodos contra 467 al regenerar:
   nadie lo regenera automáticamente. El diagrama de skills ya resolvió esto (pre-commit
   lo regenera, gate C6); acá falta el equivalente.


---

## ANEXO — ¿traer el código de Graphify en vez de reimplementar? (2026-08-23)

Pregunta del architect: no construir desde cero, portar lo de Graphify.

### Licencia: SÍ se puede

`graphifyy` 0.9.48 es **Apache-2.0** (porciones previas en MIT). Copiar está permitido.
Obligaciones si se copia: preservar el copyright ("Copyright 2026 Safi Shamsi and the
Graphify contributors"), incluir `LICENSE` + `LICENSE-MIT` + `NOTICE`, y **declarar los
cambios hechos**. Nada de esto es un obstáculo, pero hay que hacerlo.

### Lo que se midió del código

`graphify/exporters/html.py` — 637 líneas. Depende de 4 módulos internos de graphify
(`exporters.base.COMMUNITY_COLORS`, `analyze._node_community_map`, `paths.write_text_atomic`,
`security.sanitize_label`) más `networkx`.

**El bloqueo está en `_html_script()`**: hace 14 llamadas a la API de vis-network
(`vis.DataSet`, `vis.Network`, `network.focus`, `network.getConnectedNodes`,
`network.on`, `network.selectNodes`, `network.setOptions`). No es JS genérico sobre el
DOM — está escrito PARA vis-network. `project_graph` emite SVG plano: el script no se
puede pegar encima, no hay `network` al que hablarle.

### Consecuencia

Portar `html.py` **arrastra vis-network**, y con él vuelven los dos problemas ya
descartados en la sección "Lo que NO se trae": dependencia de CDN (o vendorizar ~700 KB
por artefacto commiteado) y física de fuerzas.

Mitigable [I, no verificado]: vis-network acepta `x`/`y` fijos con `physics: false`,
así que el determinismo SE PODRÍA preservar alimentándole las posiciones que
`layout()` ya calcula. Eso resolvería el determinismo pero NO el peso ni la dependencia.

### Lo que SÍ es transplantable directo

- `COMMUNITY_COLORS` de `exporters/base.py` — una paleta, decenas de líneas, cero acople.
- El CSS de `_html_styles()` — estilos, mayormente reutilizables sobre cualquier DOM.
- Los **patrones de interacción** como referencia de diseño (qué hace el buscador al
  encontrar, cómo resalta vecinos al hover). El comportamiento se copia; el código no.

### Recomendación

**Híbrido, no port completo.** Traer paleta + CSS + los patrones, y reimplementar la
interacción sobre SVG: zoom/paneo por `viewBox`, búsqueda por filtro de DOM, tooltip por
hover. Son ~100 líneas propias contra 637 de terceros que además cambian de dueño en cada
release de graphify.

Números que sostienen la recomendación: `project_graph.html` pesa hoy 171 KB y es
autocontenido; `graph.html` de Graphify pesa 915 KB **sin** la librería (la trae de CDN).
Vendorizada serían ~1.6 MB por grafo, regenerado en cada cambio, commiteado al repo del
equipo. Para un artefacto versionado eso pesa demasiado.

**Si el architect prefiere el port completo igual**, es defendible — pero entonces la
decisión que hay que tomar explícitamente es abandonar "autocontenido y liviano" como
propiedad de `project_graph`, no dejarla caer de costado.
