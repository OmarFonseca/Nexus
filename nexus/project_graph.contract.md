# project_graph — Contrato canónico (DRAFT)

```yaml
doc: project_graph
nexus_core_version: 1.24.0
status: draft            # propuesta — el tool gen_project_graph.py aún no existe; NO wired en CORE §5 hasta construirlo
schema_version: 0
artifact_type: project_graph_view
```

> **Vista derivada, no conocimiento nuevo.** Este contrato define cómo se **proyecta** un grafo
> navegable/visualizable del proyecto a partir de los artefactos que NEXUS YA produce
> (`inventory.yaml`, `operational_map.yaml`, `flows.yaml`, `registry/*`, `coverage_ledger`).
> No extrae nada: re-expresa lo extraído como nodos + edges para comprensión humana. Local-first
> (HTML + YAML, git-friendly), **derivado y nunca editado a mano**, con firma de staleness igual
> que `nexus/NEXUS_diagrama_flujo.html`. Es una VISTA, no una segunda fuente de verdad.
>
> Propósito (CORE §1 — "el mapa del bosque antes que los árboles"): que el architect **vea** el
> proyecto y lo entienda más rápido que leyendo los YAMLs sueltos.

---

## 1. Principio

El grafo NO se almacena como verdad: se **regenera** desde los artefactos canónicos. Si los
artefactos cambian, el grafo se recomputa (firma → staleness → regen). Una arista o nodo que no
resuelve contra un artefacto fuente es un **bug de proyección**, no un dato.

Tres invariantes:
1. **Derivado.** Todo nodo/edge cita su artefacto+campo de origen. Nada se inventa en la vista.
2. **Scopeado por default.** NUNCA se renderiza el grafo completo (anti-hairball, §5).
3. **Confianza preservada.** El grado `EXPLICITA | INFERIDA | HIPOTESIS` del origen se mapea a
   estilo visual (no se aplana): el architect ve qué es sólido y qué es hipótesis.

---

## 2. `nodes` — taxonomía (qué entidad es nodo y de dónde sale)

Se reusa el **esquema de IDs tipados que `operational_map` ya emite** (prefijo `TIPO:`), y se
extiende con flow/BR/file/test.

| node_kind | id_prefix | fuente (artefacto · campo) |
|---|---|---|
| `command`        | `CMD:` | operational_map `commands[].command_id` |
| `endpoint`       | `EP:`  | operational_map `paths[].sequence[].node` (kind: endpoint) |
| `validator`      | `VAL:` | operational_map `validators` / `paths[].validators_executed` |
| `plugin`         | `PLG:` | operational_map `plugins[].plugin_id` |
| `handler`        | `HND:` | operational_map `handlers[].handler_id` |
| `outcome`        | `OUT:` | operational_map `paths[].sequence[].node` (kind: terminal_outcome) |
| `path`           | `PATH:`| operational_map `paths[].path_id` (nodo-contenedor opcional, colapsable) |
| `flow`           | `FLOW:`| flows.yaml `<slug>` |
| `business_rule`  | `BR:` / `AC:` / `TC:` / `INV:` | registry/*.yaml por ID real |
| `file`           | `FILE:`| inventory.yaml (kind: file) — nodo-ancla de evidencia |

**Atributos de nodo** (comunes):
```yaml
- node_id: "HND:UserService.list"
  node_kind: handler
  label: "UserService.list"
  confidence: EXPLICITA | INFERIDA | HIPOTESIS   # de la fuente → estilo visual
  evidence: [{file, line_start, line_end}]        # CORE §8 (lista, M3)
  criticality: <rank|score>                       # del ranking de criticidad del operational_map
  status: modeled | partial | stale | untested    # coverage_ledger / sentinel
  source: {artifact: operational_map, field: "handlers[].handler_id"}
```

---

## 3. `edges` — taxonomía (relación, origen, dirección, backlink)

| edge_kind | dirección | fuente (artefacto · campo) | backlink (nav inversa) |
|---|---|---|---|
| `calls`         | A→B | operational_map `paths[].sequence` (pasos consecutivos) | "llamado por" |
| `reachable_from`| handler→command | operational_map `handlers[].reachable_from_commands` | "alcanza" |
| `invokes`       | path→plugin/validator | `plugins_invoked` / `validators_executed` | "invocado en" |
| `governs`       | BR→node | registry §8 evidence `file:line` que cae en el rango de un nodo | "gobernado por" |
| `depends_on`    | BR→BR | registry §15.4 `depends_on` | "requerido por" |
| `precondition_of`| BR→BR | registry §15.4 `precondition_of` | "tiene precondición" |
| `covers`        | test→node | coverage_ledger | "cubierto por" |
| `traces`        | flow→{path,BR} | flows.yaml ↔ registry/operational_map | "parte del flujo" |

**Los backlinks son el corazón de la propuesta** (modelo Obsidian): toda arista se indexa en
ambas direcciones para que, parado en un nodo, se vean sus vecinos entrantes Y salientes.
Granularidad **file-level** (consistente con §10.1 / trace / impact — no call-level).

---

## 4. Atributos derivados de la vista (no de la fuente)

- `weight` de nodo = función del `criticality` (tamaño/color) — drive del foco visual.
- `style` = función de `confidence` (sólido = EXPLICITA · punteado = INFERIDA · fantasma = HIPOTESIS),
  reusando las clases del diagrama de skills (`.node`, `.node.gate`, `.node.term`).
- `decay` = función de `status` (stale → atenuado + badge), alimentado por sentinel.

---

## 5. `scope` — el anti-hairball (obligatorio)

El grafo se renderiza SIEMPRE acotado. Modos (enum `graph_scope`):

| scope | qué incluye | uso |
|---|---|---|
| `flow`          | un FLOW + sus paths/nodos/BRs (1 slug) | **default del primer paso** — comprensión de un flujo |
| `command`       | un CMD + su árbol de paths alcanzables | "qué pasa cuando entra esta request" |
| `module`        | nodos de un módulo del inventory | vista de subsistema |
| `criticality`   | top-N por ranking de criticidad | "lo que más importa del sistema" |
| `system`        | todo, COLAPSADO a nivel módulo (no file) | mapa del bosque — nunca expandido a nodos-hoja |

`system` jamás se expande a nodos-hoja: se agrega a módulos. Expandir es siempre una acción del
architect sobre un nodo, no el estado inicial. **Silencio prohibido:** si un scope trunca nodos
(top-N, profundidad), se declara cuántos quedaron fuera (CORE §2.6 — no falsa completitud).

---

## 6. Derivación, firma y staleness (igual que el diagrama de skills)

- El tool `nexus/tools/gen_project_graph.py` (hermano de `gen_skill_diagram.py`) lee los
  artefactos `.nexus/` y emite `.nexus/project_graph.html` (+ `project_graph.json` intermedio).
  Usa **stdlib + PyYAML** (única dep; el operational_map es YAML anidado complejo — regex no
  alcanza como con los SKILL.md planos). Degrada con error claro si PyYAML falta.
- Embebe `<meta name="nexus-project-graph-signature">` = hash de los IDs+edges proyectados.
- `--check` (exit 0=current, 3=stale, 2=missing). **sentinel** marca staleness al detectar drift
  de los artefactos fuente; **entrypoint** ofrece regenerar. El HTML NO se edita a mano.

---

## 7. Integridad de proyección (qué valida el checker)

- **Sin aristas colgantes:** todo `edge` referencia dos `node_id` que existen en la proyección.
- **Nodos resuelven a fuente:** todo `node_id` mapea a una entrada de su artefacto origen.
- **Isla por diseño ≠ huérfana por drift:** un nodo sin edges puede ser legítimo (componente
  desconectado que el operational_map YA marca `orphan: true`/disconnected) — se distingue del
  bug de proyección (nodo que debería conectar pero el edge no se proyectó). NO flaggear el
  primero como error (lección del análisis del grafo de skills).

---

## 8. Lo que project_graph NO hace

- No extrae comportamiento (eso es EXTRACT) ni construye el operational_map (eso es MAP).
- No es una skill — es un **tool** + una vista en `nexus-entrypoint`; no agrega superficie de skill.
- No persiste como verdad ni se edita a mano — es regenerable y derivado.
- No usa DB/grafo externo (Neo4j, etc.) — local-first, archivos planos.
- No reemplaza a `trace`/`impact` (que siguen siendo el ensamblado on-demand) — los **visualiza**.

---

## 9. Consumidores

| Skill/Tool | Operación |
|---|---|
| `nexus-entrypoint` | ofrece/regenera la vista; el grafo es la cara visual del "explorador del mapa" |
| `nexus-sentinel`   | detecta staleness de la firma al invalidar artefactos fuente |
| `gen_project_graph.py` | genera HTML+JSON desde `.nexus/` (read-only sobre el proyecto) |
| architect          | navega: scope → nodo → backlinks (entrantes/salientes) |
```
