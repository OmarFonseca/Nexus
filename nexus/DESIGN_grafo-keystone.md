# DESIGN — Grafo keystone (CodeGraphContext) + nexus-impact + nexus-trace

> **Documento de diseño. NO construido.** Bloque 1 del plan forward (`NEXUS_propuesta_implementacion.md`).
> Claims sobre CGC verificados por búsqueda (2026-06-15); claims sobre NEXUS = hipótesis contra CORE (HVP §2.3).
>
> Sesión 2026-06-15.
>
> **ESTADO (2026-06-15): VALIDADO EMPÍRICAMENTE -> ARCHIVADO. Ver §0.** El grafo NO se construye ahora.

---

## 0. Resultado empírico — grafo archivado (smoke-test 2026-06-15)

Se hizo el smoke-test de CGC (PréstaFácil no estaba en la máquina; se usó el Python de este repo
`nexus/tools/` como banco). Resultado:

- **OK** CGC **instala** (venv aislado, KuzuDB embebido sin server) e **indexa** Python (12 files,
  51 functions, 13 modules en ~32-68s).
- **FALLA** Atribución de call-edges **incompleta/incorrecta**: de 105 aristas `CALLS`, muchas se
  atribuyen al scope `<module>` en vez de la función contenedora. `analyze callers/calls` perdió casi
  todo (`chip->esc` resolvió; `build_html`/`overview_html` no).
- **FALLA** SCIP (resolución precisa) **no engancha**: se habilitó `SCIP_INDEXER=true` + se instaló
  `scip-python` (CGC lo detecta `Installed`), pero `index` no lo usa (no hay flag; el resultado no cambió).

**Conclusión:** CGC no es base confiable para `nexus-impact` en este entorno — un blast-radius sobre
call-edges incompletos es **falso-safe** (peligroso). Sumado a que el frente de tokens del grafo ya
estaba muerto (medición previa), el keystone **no es viable ahora**.

**Pivot (aprobado):** `nexus-impact` y `nexus-trace` se rebajan a **nivel-archivo** sobre lo que NEXUS
ya tiene (`impact_set` §10.1 + evidencia §8) — honesto sobre su granularidad, sin dependencia externa
frágil. El grafo call-level se **reintenta solo** si más adelante se valida SCIP funcionando sobre un
proyecto real (PréstaFácil), como esfuerzo deliberado aparte. §1-§8 quedan como referencia de lo evaluado.

---

## 1. Qué es CodeGraphContext (verificado, no asumido)

CGC = MCP server + CLI que **indexa el código local en una DB de grafo** y responde consultas
estructurales. Verificado:
- **Es una DB de grafo VIVA con file-watching**: observa el repo y actualiza el grafo en tiempo real.
- Backends: **FalkorDB Lite (default, embebido)**, KuzuDB, Neo4j (vía Docker), otros.
- Indexa con Tree-sitter (+ SCIP opcional); resuelve **calls, imports, herencia**. 23 lenguajes.
- Provee: callers/callees, jerarquías de clase, **call-chains**, dead code, dependencias.
- Query vía: MCP tools, Cypher, CLI, HTTP API.

**Consecuencia para la decisión #2 (proyectado vs DB viva):** CGC *es* una DB viva — no es opcional.
Pero eso **no rompe** la regla de fuente única (§2 R2), porque hay **dos grafos distintos**:

| Grafo | Qué contiene | Fuente de verdad | Persistencia |
|---|---|---|---|
| **Grafo de conocimiento NEXUS** | flows, BRs, evidencia, comportamiento | `.nexus/` (canónico) | markdown/YAML versionado |
| **Grafo de estructura de código (CGC)** | call-graph, símbolos, imports, herencia | **el código mismo** | índice derivado, vivo (re-indexado del código) |

El grafo CGC es un **índice derivado del código**, NO un store del conocimiento de NEXUS. Por eso una
DB viva acá es correcta: es un *cache del código*, no una segunda fuente de verdad. **NEXUS NO persiste
call-graph en `.nexus/`** — lo consulta a CGC en vivo. La decisión #2 ("no DB viva") aplicaba al grafo
de CONOCIMIENTO (no duplicar flows/BRs en Neo4j); para el grafo de ESTRUCTURA, derivado del código,
la DB viva de CGC es el diseño correcto. Sin conflicto — eran dos cosas.

## 2. Qué AGREGA a NEXUS (el valor real, honesto §2.6)

NEXUS hoy deriva impacto a **nivel archivo** (`impact_set` §10.1: evidencia `file:line` + rangos de
línea del diff). **No tiene call-graph.** CGC agrega **precisión a nivel de llamada**:
- `impact_set` §10.1 responde "qué flows/BRs citan este archivo" (file-level).
- CGC responde "quién llama a esta función, qué cadena de llamadas la alcanza" (call-level).

→ El grafo **profundiza** el impacto de file-level a call-level. Ese es el ADD. **No es tokens** (la
medición ya mostró que la re-derivación no es el costo dominante) — es **precisión estructural**.

## 3. `nexus-impact` (Capa K — query de blast radius on-demand)

```yaml
skill_name: nexus-impact
layer: K
runtime_mode: interactive        # read-only: consulta grafo + .nexus/, produce reporte
requires: []                      # precondición: grafo disponible (abajo)
produces: [reporte de blast radius — efímero o .nexus/impact_reports/<id>.yaml]
inputs: {change: {required: true}}   # símbolo | archivo | diff | BR-id
preconditions:
  - code_graph_available           # CGC indexó el repo; si no -> degradación (§5)
scope_limits: {no_code_modification: true, deletion: propose_only, git_actions: {commit: gated, push: forbidden}}
```
Dado un cambio (símbolo/archivo/diff/BR), consulta CGC (callers/callees/call-chains) **y** cruza con
`.nexus/` (qué flows/BRs citan los archivos alcanzados, vía §10.1) → blast radius **combinado**
(call-level de CGC + knowledge-level de NEXUS). On-demand, para "¿qué rompo si toco esto?" antes de actuar.

## 4. `nexus-trace` (Capa K — trazabilidad BR ↔ código ↔ test)

```yaml
skill_name: nexus-trace
layer: K
runtime_mode: interactive
requires: []                      # precondición: grafo + registry
produces: [mapa de trazabilidad — consultable]
inputs: {target: {required: true}}   # BR-id | símbolo | flow
preconditions: [code_graph_available, registry_present]
scope_limits: {no_code_modification: true, deletion: propose_only, git_actions: {commit: gated, push: forbidden}}
```
Para `BR-144`: lee su `evidence: file:line` (§8) → resuelve el símbolo en CGC → callers + **tests que
lo ejercitan** (CGC test-edges) → devuelve implementación + tests. Cierra el lazo BR↔código↔test que
B2 pedía. Reusa la evidencia ya existente (§8), no la re-inventa.

## 5. Degradación grácil (invariante de diseño)

Si CGC no está disponible (no instalado / repo no indexado / stack no soportado), `impact`/`trace`
**degradan a los métodos file-level existentes de NEXUS** (`impact_set` §10.1, evidencia §8) y lo
**declaran** — nunca fallan duro. Espíritu de §20.5 (degradación cognitiva). El grafo es un
*acelerador de precisión*, no un requisito duro.

## 6. Reconciliación con NEXUS existente (§2 R2)

| Esto | vs | Distinción |
|---|---|---|
| `nexus-impact` | `nexus-sentinel` (impact_set §10.1) | SENTINEL = automático, file-level, para invalidar el ledger (ciclo vivo). impact = **on-demand, call-level (CGC)**, para planear antes de actuar. SENTINEL podría consumir CGC en el futuro (no en este bloque). |
| `nexus-trace` | evidencia §8 + `flow_refs`/`test_coverage_status` (§21.2) | trace **opera** sobre esa evidencia y la **completa** con call/test-edges de CGC. No la duplica. |
| Grafo CGC | `operational_map` (MAP) | MAP = topología operacional (commands→paths→handlers, conceptual, en `.nexus/`). CGC = call-graph sintáctico (derivado del código). MAP razona en UOM (§1.1); CGC es adaptador de estructura (§1.2). Complementarios. |
| Grafo CGC | `.nexus/` | CGC NO persiste en `.nexus/`; se consulta en vivo. Cero duplicación de fuente de verdad. |

## 7. Decisiones abiertas (architect)

1. **Backend de CGC:** FalkorDB Lite embebido (default, cero infra) vs Neo4j (Docker). Recomendación:
   **FalkorDB Lite** — sin infra pesada, alineado con "una sola fuente de verdad" (efímero, derivado).
2. **`nexus-impact`: skill nueva vs enhancement de SENTINEL.** Recomendación: **skill nueva Capa K**
   (on-demand, call-level) — distinta del impact_set automático file-level de SENTINEL. Pasa el test de
   irreducibilidad (ADR-004): responde "blast radius call-level on-demand", que SENTINEL no.
2b. **¿`impact_reports`/`trace` se persisten en `.nexus/` o son efímeros?** Recomendación: efímeros por
   default (es una query); persistir solo si el architect lo pide (no inflar `.nexus/`).
3. **Setup por-proyecto:** CGC requiere indexar el repo (una vez + file-watch). ¿Lo gatilla una skill
   (`nexus-graph-init`?) o es setup manual del architect? Recomendación: setup del architect (instalar
   el MCP), y las skills verifican `code_graph_available` en precondición.
4. **¿Necesita CORE un concepto nuevo?** Probablemente sí: un grado de evidencia `source: code_graph`
   (como `source: runtime`, §8) para claims derivadas del call-graph (INFERIDA, no EXPLICITA — el grafo
   es un índice, no el código). A confirmar en build.

## 8. Por qué NO es el primer commit (corrige la propuesta)

La propuesta original lo ponía como keystone "primer commit, paga en 3 frentes". La medición ya mostró
que **el frente tokens es débil** (no es donde está el costo). El valor real es **impact + trace
estructurales**. Sigue valiendo, pero como **bloque de precisión estructural**, no como reductor de
tokens ni como "lo primero". Honestidad §2.6: no se vende por el frente que no paga.

---

## Plan de build (cuando se apruebe)

1. Instalar CGC como MCP (architect) + indexar el repo de prueba (PréstaFácil).
2. `nexus-impact` + `nexus-trace` como skills Capa K (contrato §7.1, degradación §5).
3. CORE: posible `source: code_graph` en §8 (decisión #4) + filas §16.2 + routing §24.1 + el impuesto
   de skill nueva (×2) + diagrama autoregenera.
4. Verificar contra PréstaFácil: impact de un cambio real = blast radius correcto; trace de un BR real
   = implementación + tests.

*Doc de diseño · sesión 2026-06-15 · pendiente de aprobación. Bloque 2 (explain-area, map-sync) queda para después.*
