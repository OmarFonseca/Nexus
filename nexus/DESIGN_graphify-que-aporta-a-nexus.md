# DESIGN — ¿qué aporta Graphify a NEXUS? Evaluación seis sombreros

> **Documento de evaluación. NADA construido.** Aplica `nexus/evaluation_protocol.md`
> (secuencial, sin mezclar perspectivas) a la pregunta: qué de Graphify vale la pena
> absorber en NEXUS y en qué orden.
>
> Base empírica: instalación y corrida real sobre `~/.claude` el 2026-08-23, más un
> experimento pre-registrado de 3 casos. Todo lo marcado `[E]` se midió por comando.

---

## BLANCO — hechos verificables

- `[E]` Graphify 0.9.48, **Apache-2.0** (porciones MIT). El texto concede licencia
  "perpetual, irrevocable" para reproducir y derivar. **Cero** cláusulas copyleft,
  **cero** obligación de liberar fuente. Permite relicenciar las modificaciones propias.
- `[E]` Corrida sobre `~/.claude`: 139 archivos → 1109 nodos · 1661 aristas ·
  112 comunidades. 85% EXTRACTED / 15% INFERRED.
- `[E]` Costo medido: ~191K tokens por chunk de 22 documentos. La primera corrida
  (255 docs, 12 subagentes) rondó los 2.3M tokens; **5 de 12 subagentes murieron por
  límite de sesión**.
- `[E]` Sin `.graphifyignore` correcto, el 32% de los nodos era ruido
  (`health_reports/` + `_historia/`). La comunidad más grande del grafo eran 79 logs
  de auditoría.
- `[E]` `.ps1`: 4 nodos, **100% aislados**. `.md`/`.py`/`.yaml`: 0% aislados.
  PowerShell no se modela pese a tener el parser instalado.
- `[E]` Experimento de familias (protocolo pre-registrado, umbral >=2/3): **1 acierto
  de 3**. Acierta con destino estructural compartido (11 llamadores de `log()`,
  incluida la variante `_evlog` que un grep no encuentra). Falla sin enlace
  estructural (dos `hook_command` gemelos: 0 aristas entre ellos).
- `[E]` Causa del fallo C2: la spec de extracción solo permite `semantically_similar_to`
  *"if two concepts in this chunk"*. La similitud entre chunks es **estructuralmente
  imposible**.
- `[E]` `graph.html` de Graphify: 915 KB **y depende de un CDN** (`unpkg.com`), no abre
  sin internet. `project_graph.html` de NEXUS: 171 KB, autocontenido.
- `[E]` `_html_script()` de Graphify hace 14 llamadas a la API de vis-network. No es JS
  genérico: no se puede pegar sobre el SVG de `project_graph`.
- `[E]` NEXUS **ya tiene** `gen_project_graph.py` (46 KB, corre). Sobre `adv` produce
  467 nodos · 521 aristas, de los cuales **408 son business rules** con aristas
  `governs` — concepto que Graphify no puede tener porque las BRs no están en el código.
- `[E]` Cada nodo de `project_graph` lleva `file`, `line`, `confidence` y `criticality`.
  Graphify no tiene confianza por nodo.
- `[E]` Deuda: el contrato declara `status: draft` y *"el tool aún no existe"*; hay
  **0 menciones en CORE §5**; el `project_graph.json` commiteado en `adv` tenía 25 nodos
  contra 467 al regenerar.

## ROJO — intuición (HIPOTESIS, no afirmación)

- `[H]` Sospecha de que el atractivo de Graphify es sobre todo **estético**: se ve mejor,
  y eso se confunde con entender mejor. El experimento apunta en esa dirección (1/3),
  pero 3 casos no son muestra.
- `[H]` Incomodidad con adoptar una dependencia de un proyecto en 0.9.x con 48 releases
  en pocos meses. La superficie que hoy usamos puede cambiar sin aviso.
- `[H]` Intuición contraria y honesta: el hallazgo `atlas discover ↔ inventory_rules`
  salió del grafo, no de mí ni de ningún gate. Puede que el valor real esté en
  **encontrar solapamientos** y no en delimitar familias.

## NEGRO — riesgo (taxonomía AUDIT, dimensiones excluyentes)

- **`incoherencia_funcional`** — Dos fuentes de verdad. Un `graphify-out/` commiteado
  junto a `.nexus/` puede contradecir al `operational_map` sin que nada lo detecte:
  el grafo de Graphify es su propia autoridad, no cita artefacto fuente.
- **`riesgo_operacional`** — El costo no es marginal. 2.3M tokens agotaron el límite de
  sesión a mitad de corrida. Cablearlo a un flujo frecuente (`nexus-explorar` corre al
  inicio de CADA tarea que toca código) lo vuelve un cuello de botella económico.
- **`fragilidad`** — Dependencia de CDN en el HTML: un artefacto commiteado que no abre
  sin internet. Y el hook `post-commit` versionado trae la ruta absoluta de la máquina
  de quien lo instaló.
- **`deuda_arquitectonica`** — Absorber la arquitectura de extracción propia contradice
  el principio ya escrito en `project_graph.contract.md`: *"vista derivada, no
  conocimiento nuevo... una arista que no resuelve contra un artefacto fuente es un
  bug de proyección, no un dato"*.
- **`drift`** — La regla "lee GRAPH_REPORT.md antes de Glob/Grep" compite con el hook
  Knowledge-First que ya inyecta `.nexus/` en cada prompt. Dos reglas de precedencia
  sin desempate escrito.

## AMARILLO — beneficio (obligatorio, no queda vacío)

- **Hiperaristas.** Graphify modela relaciones de grupo (3+ nodos participando en un
  patrón). NEXUS solo tiene aristas de par. Esto es **poder expresivo del modelo**, no
  UI — y una familia de `nexus-explorar` *es* una hiperarista. Cierra el hueco exacto
  que el experimento dejó abierto.
- **Detección de comunidades.** NEXUS rankea criticidad pero no agrupa. Es un algoritmo
  sobre el grafo ya proyectado; no requiere extracción paralela.
- **Caché estampada con el prompt que la produjo.** Cambiar el prompt invalida las
  entradas viejas automáticamente. NEXUS tiene el mismo problema (el `coverage_ledger`
  se extrajo con una versión de las skills) y no tiene el mecanismo.
- **Corpus no-código.** PDFs, papers, imágenes. Territorio que NEXUS no cubre ni pretende.
- **Diff arquitectónico entre ramas.** `nexus-sentinel` compara contra el snapshot
  anterior, no entre dos ramas. Con la firma que `project_graph` ya emite, esto sale
  casi gratis.
- **La capa de interacción** (zoom, búsqueda, tooltip). Sube usabilidad de forma medible:
  `project_graph` tiene 0 `addEventListener` y 0 zoom contra 5 y 1.
- **Convergencia independiente sobre INV-004.** Su material dice *"commiteas el reporte
  al repo, el siguiente que clone trae el contexto"* — la misma conclusión a la que
  llegamos por otro camino. Señal de que el principio es correcto.

## VERDE — alternativas (sin filtrar)

1. **No adoptar nada; usar Graphify como herramienta externa ocasional.** Auditorías de
   repos ajenos, sin tocar NEXUS.
2. **Absorber solo ideas, reimplementar todo.** Cero deuda de terceros, cero trámite de
   licencia, costo en horas propias.
3. **Port completo de `exporters/html.py` + vendorizar vis-network.** Renuncia explícita
   a "autocontenido y liviano".
4. **Híbrido: paleta y CSS copiados con atribución, interacción reimplementada sobre SVG.**
5. **Invertir la relación: enseñarle a Graphify a leer `.nexus/`.** Que su extracción
   parta de los artefactos de NEXUS en vez de del código. Convierte al competidor en
   consumidor.
6. **Absorber solo lo que NO compite** (hiperaristas, comunidades, caché por prompt,
   corpus no-código) e ignorar todo lo demás.
7. **Usar Graphify como verificador independiente** del `project_graph`: si los dos
   grafos discrepan, hay un bug de proyección. Es el "verificador independiente" que ya
   tienes diseñado y sin construir.

## AZUL — síntesis

El material de Graphify vende ocho casos de uso. Medidos contra NEXUS, se reparten en tres
grupos, y el reparto es lo que decide el plan:

**No compiten** (corpus no-código, diff entre ramas): territorio libre. Adoptar sin
fricción, porque no hay nada que contradecir.

**Compiten y NEXUS gana**: todo lo que involucre reglas de negocio, confianza por nodo o
trazabilidad a artefacto. `project_graph` proyecta 408 BRs con `governs`; Graphify no
puede — no porque sea peor, sino porque las BRs no viven en el código.

**Compiten y Graphify gana**: mostrar. Cero interactividad contra búsqueda, hover y zoom.
Y ahí el hallazgo es que **NEXUS ya tiene el grafo correcto y le falta la vitrina**.

La tentación de traer la arquitectura es un error de diagnóstico: el problema de
`project_graph` no es cómo modela, es que **nadie lo cableó, nadie lo regenera y no se
puede navegar**. Traer un segundo extractor no arregla ninguna de las tres.

La alternativa 7 del verde merece atención aparte: usar Graphify como **verificador
independiente** convierte su mayor debilidad —ser su propia autoridad— en virtud, porque
una discrepancia entre dos derivaciones independientes es exactamente la señal que un
verificador debe dar. Y encaja con `DESIGN_verificador-independiente.md`, que declaró
que un verificador del mismo modelo no es independiente. Graphify SÍ lo es: extrae por
otra vía.

**Conclusión razonada (la decisión sigue siendo del architect, CORE §3):** absorber por
capas, empezando por lo que no compite y por la deuda propia; no importar arquitectura.

---

## PLAN — cuatro fases, cada una con gate propio

### F0 — Cerrar la deuda de `project_graph` (prerrequisito de todo)
Sin esto, cualquier mejora se construye sobre algo que nace desactualizado.
1. Actualizar `project_graph.contract.md`: el tool existe. Sacar de `draft`.
2. Cablear en `CORE §5` + fila en `framework_coupling`.
3. Regeneración automática, con el patrón que ya funciona: el pre-commit regenera el
   diagrama de skills (gate C6). Replicar para `project_graph`.
**Gate:** `gen_project_graph` corre en un proyecto real, el contrato lo declara, el
pre-commit lo mantiene fresco. Cero código de terceros involucrado.

### F1 — La vitrina (lo que Graphify hace mejor, reimplementado)
M1 zoom/paneo · M3 tooltip con `confidence` y `criticality` · M2 búsqueda · M4 tamaño
por grado. Sobre SVG, coordenadas deterministas intactas.
Se copia con atribución solo `COMMUNITY_COLORS` y el CSS (Apache-2.0 + NOTICE).
**Gate:** el HTML de `adv` navegable, sigue autocontenido, sigue por debajo de ~250 KB,
y el diff entre dos regeneraciones sin cambios de artefacto es vacío.

### F2 — Hiperaristas (la mejora de arquitectura, no de UI)
Modelar relaciones de grupo en `project_graph`, y conectar `familias.yaml` con ellas:
hoy una familia es una lista en prosa; como hiperarista es consultable y visualizable.
**Gate:** una familia real de `familias.yaml` se proyecta como hiperarista y se ve en el
HTML. Y el caso C2 del experimento (los gemelos) queda cubierto — que es la prueba de
que cierra el hueco medido.

### F3 — Graphify como verificador independiente (alternativa 7)
Correr ambas derivaciones sobre el mismo repo y comparar. Discrepancia = hipótesis de
bug de proyección, a confirmar por comando (HVP).
**Gate:** correrlo sobre `adv` y ver si las discrepancias son señal o ruido. **Si el
ruido domina, F3 se archiva con evidencia** — igual que se archivó CodeGraphContext.

### Lo que el plan NO hace, declarado
- No importa la arquitectura de extracción de Graphify.
- No adopta la regla "lee GRAPH_REPORT.md antes de Glob/Grep" mientras no haya desempate
  escrito con Knowledge-First.
- No vendoriza vis-network.
- No cablea Graphify a ningún flujo frecuente: su costo medido (~2.3M tokens) no lo
  soporta.
