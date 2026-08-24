# EVAL — Graphify contra el banco. Reporte formal

> Cierra una evaluación cuyos resultados se venían citando de paso («falló en C1 y C2»,
> «0/2», «settings.json no existía en el grafo») sin reporte firmado. Toda cifra `[D]`
> se midió por comando sobre `~/.claude` y `adv` entre el 2026-08-23 y el 2026-08-24.

---

## 1. Veredicto por clase

El banco original (`_plan-experimento-grafo-familias.md`) declaró 3 casos bajo un solo
rótulo —«familias»— y los promedió a un veredicto único de 1/3. **Ese promedio es
inválido**: los 3 casos pertenecen a dos clases distintas de pregunta, y mezclarlas
produce un número que no describe a ninguna. Reportado por clase:

| Clase de pregunta | Caso | Verdad `[D]` | Halló | Recall | Veredicto |
|---|---|---|---|---|---|
| **Destino estructural compartido** (todos llaman al mismo símbolo) | C3 — wrappers de evlog | 11 hooks | 10 de 10 no-semilla | **100%** | ACIERTO |
| **Repetición de patrón** (misma forma, sin enlace) | C1 — bug 8.3 short-name | 6 instancias | 0 de 5 no-semilla | **0%** | FALLO |
| **Repetición de patrón** | C2 — instaladores gemelos | 2 instancias | 0 de 1 no-semilla | **0%** | FALLO |
| **Recurso compartido** (quién escribe a X) | R1 — escritores de `settings.json` | 2 escritores | — | **n/a** | IMPOSIBLE |
| **Recurso compartido** | R2 — productores de `coverage_ledger` | 6 skills | 0 de 6 | **0%** | FALLO |

**Recall por clase:** destino estructural **100%** (1 caso) · repetición de patrón **0%**
(2 casos) · recurso compartido **0%** (2 casos, uno de ellos estructuralmente imposible).

**Causa raíz por clase, medida:**
- *Repetición de patrón*: la spec de extracción solo emite `semantically_similar_to`
  «if two concepts **in this chunk**». Dos gemelos en chunks distintos **no pueden**
  enlazarse. Es una limitación estructural del troceado, no un fallo del extractor.
- *Recurso compartido*: **el recurso no es nodo**. `settings.json` no existe en el grafo;
  `coverage_ledger` existe solo como concepto de su propio contrato, no como artefacto
  que 6 skills producen. El extractor modela `calls`/`imports`/`contains` — no modela
  «escribe a».

---

## 2. Trayecto — la predicción contra el resultado (append-only, patrón H-02)

**Estado 1 — predicción registrada (antes de correr).** En conversación, con confianza
alta declarada: *«tu intuición sobre `nexus-explorar` es la aplicación más fuerte que le
he visto»*, sostenida en el caso `_ev`/`_evlog` — una pregunta de **llamadores**. La
apuesta era ganar en llamadores/blast radius.

**Estado 2 — lectura inicial del resultado (errónea).** Con el banco arrojando 1/3 se
concluyó *«el grafo cubre bien el caso que un grep ya cubriría a medias, y falla justo en
el caso que motiva `nexus-explorar`»*, y se citó «falló en C1 y C2» como refutación de la
apuesta. **Esa lectura estaba mal.**

**Estado 3 — diagnóstico corregido.** La apuesta era sobre **llamadores**. El único caso
de llamadores del banco fue C3, que dio **100%**. C1 y C2 no eran casos de llamadores:
eran repetición de patrón. **La predicción no falló — el banco midió otra cosa bajo el
rótulo «familias»** y promedió dos clases incompatibles.

De las dos posibilidades que el architect anticipó, la que ocurrió es la primera: el
banco midió otra cosa bajo esos nombres.

**Hallazgo de método, no de herramienta.** El defecto es del banco: un veredicto único
sobre clases heterogéneas. La corrección permanente es la **tabla por clase** de §1;
un promedio entre clases queda prohibido en bancos futuros.

**Segundo defecto del mismo banco, declarado en su momento y no subsanado:** no hubo juez
ciego. El operador conocía las respuestas de dos de los tres casos porque los había
cerrado él mismo horas antes. Se mitigó pre-registrando el procedimiento; no se eliminó.
Vale como coherencia interna, no como eficacia probada.

---

## 3. Aristas fantasma e integridad

| Métrica `[D]` | Valor | Lectura |
|---|---|---|
| aristas con extremo colgante | **131** de 1993 (6.6%) | **NO son fantasma.** 18 nodos ausentes distintos: 15 de la stdlib (`os`, `sys`, `json`, `re`…), `yaml`, y 2 refs internas. Son aristas de import a módulos externos al corpus. Ruido de borde, no invención. |
| aristas colapsadas (no dirigido) | 19 | mismo par de extremos con relación distinta; el build las funde |
| self-loops | 0 | — |
| extremos ausentes reales | 0 | — |
| nodos aislados `.ps1` | **4 de 4 (100%)** | PowerShell no se modela pese a `tree-sitter-powershell` instalado. Contraste: `.md` 0%, `.py` 0%, `.yaml` 0%. |

**Corrección registrada:** en su momento se atribuyeron las 131 colgantes a los 5
subagentes caídos y se las comparó con el *falso-safe* de CodeGraphContext. Falso: son
imports externos. La comparación se retira.

---

## 4. Costo contra línea base

| | Graphify | `gen_project_graph.py` (línea base) |
|---|---|---|
| tokens, corrida completa | **1,206,241** `[D]` (7 de 12 chunks; **5 murieron por límite de sesión**, su gasto no se reportó → el real es mayor) | **0** |
| tokens, corrida incremental | **445,556** `[D]` (2 chunks) | **0** |
| **total medido** | **1,651,797** | **0** |
| naturaleza | LLM por documento | Python determinista |
| salida | 1109 nodos · 1661 aristas | 467 nodos · 521 aristas sobre `adv` |
| ruido en la 1ª corrida | **32%** de nodos (`health_reports/` + `_historia/`) | n/a |

La línea base no cuesta tokens porque **proyecta** artefactos ya existentes en vez de
extraerlos. La comparación de costo no es «caro vs barato»: es **con costo vs sin costo**.

---

## 5. Lo que Graphify tiene y la línea base no

Se declara para que la conclusión no se lea como descalificación:

- **Hiperaristas** — relaciones de grupo (3+ nodos). `project_graph` solo tiene pares.
- **Detección de comunidades** (Leiden). La línea base rankea criticidad, no agrupa.
- **Corpus no-código** — PDFs, papers, imágenes. Territorio que NEXUS no cubre.
- **Capa de interacción** — `[D]`: 5 `addEventListener` / 1 zoom / 24 `search` / 14 `hover`
  contra **0 / 0 / 1 / 1** de la línea base.
- **Caché estampada con el prompt** que la produjo: cambiar el prompt invalida lo viejo.
- **Un hallazgo que ningún gate de NEXUS produjo**: marcó `atlas discover` ↔
  `inventory_rules` como solapamiento entre dos skills propias.

---

## 6. Conclusión firmada — RETIRO

**Veredicto: RETIRO, con resultado negativo declarado.** Graphify no se adopta en ninguna
forma. No queda como capa residual, ni como herramienta opcional, ni como "capa computada
del atlas".

### Por qué el veredicto anterior no se sostenía

Una versión previa de este reporte concluyó *«queda como capa computada del atlas, con
auto-update»*. **La tabla de §1 no sostiene esa conclusión**, y mantenerla habría sido
adoptar por inercia lo que la medición no respalda:

- **Recall 100% en una sola clase** — destino estructural compartido. Es exactamente la
  clase donde un análisis de llamadores, o la propia proyección de `project_graph` sobre
  `operational_map`, probablemente también llega. Ganar donde ya se gana no es aporte.
- **Recall 0% en las dos clases justificantes** — repetición de patrón y recurso
  compartido. Son las clases que motivaron buscar la herramienta. Ahí no llegó.
- **1,651,797 tokens de piso** (con 5 subagentes caídos sin reportar gasto) contra una
  línea base de **costo cero**. Una capa residual con ese costo no es residual.

Tres condiciones que, juntas, no dejan margen: no aporta donde importa, cuesta donde la
alternativa no cuesta, y donde acierta ya había con qué.

### Mecanismo de cierre (Regla 7 — se retira, no se borra)

El resultado negativo se **registra**, siguiendo el precedente de CodeGraphContext y del
experimento B2: un negativo documentado es conocimiento, y evita que la misma pregunta se
vuelva a abrir sin datos nuevos.

Acciones de cierre:
1. Desinstalar `graphifyy` de la máquina.
2. Retirar los artefactos generados: `graphify-out/`, la skill instalada en
   `skills/graphify/`, los hooks `post-commit`/`post-checkout` que instaló, la entrada de
   `.gitattributes` y la sección en `CLAUDE.md`.
3. Conservar `.graphifyignore` **no** — se retira con lo demás.
4. Este reporte queda como el registro permanente del negativo.

### Evaluación futura, con gatillo propio (no adopción residual)

Dos cosas quedaron sin medir. **No justifican conservar nada instalado**; se registran como
evaluación futura, con gatillo explícito, para que la pregunta pueda reabrirse con método
en vez de por nostalgia:

| Sin medir | Por qué importa | Gatillo para reabrir |
|---|---|---|
| Comportamiento en repo **código-dominante** | `~/.claude` es 96 documentos contra 43 archivos de código: el peor caso posible para su economía, porque la parte cara (LLM) corre sobre docs y la barata (AST) casi no tiene con qué. Un repo 90% código podría invertir la relación de costo. | **MANUAL.** El architect reabre si un proyecto código-dominante necesita grafo y `project_graph` no alcanza. Sin sensor automático — ver `GATILLO-FANTASMA`. |
| Calidad semántica de las 255 aristas `INFERRED` | Se auditó la **forma** (colgantes, colapsadas, aisladas), nunca el **acierto**. Una arista INFERRED con confianza 0.85 podría ser correcta o inventada; no se sabe. | **MANUAL**, y solo tiene sentido si se reabre lo anterior. Exigiría muestreo con verdad-base — un banco propio bajo F-G0. |

Ambos gatillos son **manuales y explícitos** por la misma razón registrada en
`GATILLO-FANTASMA`: no existe sensor que los dispare, y un gatillo automático sin sensor
simula una vigilancia que nadie ejerce.

### Lo que sobrevive al retiro

**Nada de código.** Sobreviven tres cosas, todas propias:

1. **El backlog de visualización** (`DESIGN_project-graph-visualizacion.md`): las mejoras
   M1-M6 se reimplementan sobre `project_graph`. No dependen de Graphify — la comparación
   ya está medida y escrita.
2. **Las lecciones de método**: L1 (no promediar entre clases) y L2 (control positivo),
   ahora residentes en `evaluation_protocol.md` §F-G0.
3. **El hallazgo que produjo**: marcó `atlas discover` ↔ `inventory_rules` como
   solapamiento entre dos skills propias. Se conserva como hallazgo a verificar, no como
   razón para conservar la herramienta que lo produjo.
