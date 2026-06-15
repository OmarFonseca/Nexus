# DESIGN — nexus-impact + nexus-trace (file-level)

> **Documento de diseño. CONSTRUIDO (2026-06-15) — decisión (a).** El pivot honesto tras archivar el
> grafo call-level (`DESIGN_grafo-keystone.md` §0). Claims sobre NEXUS = hipótesis contra CORE (HVP §2.3).
>
> **Decisión #1 (analizada y resuelta):** se eligió **(a) `nexus-impact` como skill Capa K propia**,
> NO (b) modo de SENTINEL. El análisis mostró que (b) ensuciaba el contrato de SENTINEL (runtime_mode
> governance≠read_only, role executor≠reviewer, layer 3≠K, intención reactiva≠proactiva) y que su
> "ahorro de duplicación" era ilusorio (el motor §10.1 es de CORE, ambas skills lo citan — no es
> código privado de SENTINEL). Ambas construidas como skills Capa K interactivas read-only.
>
> Sesión 2026-06-15.

---

## 0. Premisa honesta (§2.6)

Estos dos NO agregan conocimiento nuevo: son **queries/vistas on-demand sobre datos que NEXUS YA
tiene** (§8 evidencia, §10.1 impact derivation, §15.4 BR-deps, §21.2 test_coverage). Su valor es
**hacer consultable** lo que hoy está disperso en `flows.yaml`/`registry/`/`coverage_ledger.yaml`.

**Granularidad: file-level, declarada.** El grafo habría dado call-level (función→función) pero su
atribución resultó no confiable (archivado). File-level (`file:line` de §8 + tiering por rango de
línea de §10.1) es **menos preciso pero honesto** — y sin dependencia externa frágil. No se vende
como call-level.

---

## 1. `nexus-impact` — blast radius on-demand (read-only)

Responde *"¿qué tocaría este cambio, ANTES de hacerlo?"* — el hermano **on-demand y read-only** de la
derivación de impacto que SENTINEL ya hace reactivamente (§10.1).

```yaml
skill_name: nexus-impact
layer: K
runtime_mode: interactive        # read-only: deriva + reporta, NO invalida el ledger
requires: []                      # Capa K; precondición real abajo
produces: [reporte de impacto — efímero por default; .nexus/impact_reports/<id>.yaml si el architect lo pide]
inputs: {change: {required: true}}   # archivos | diff | BR-id | flow-slug
preconditions:
  - operational_knowledge_present  # flows.yaml (EXTRACT) — sin esto no hay de qué derivar; registry enriquece (BR-level)
scope_limits: {no_code_modification: true, no_ledger_invalidation: true, deletion: propose_only, git_actions: {commit: gated, push: forbidden}}
```

**Cómo (reusa §10.1 verbatim — no reinventa):** dado el `change`, computa `impact_set_physical`
(flows/BRs/units/paths/commands cuya `evidence.file` ∈ changed_files) + `impact_set_logical`
(BR `depends_on`/`precondition_of`, profundidad 1, §15.4). Aplica el **tiering por rango de línea**
(§10.1 C1): `directly_impacted` (evidencia con overlap de líneas del diff) vs `possibly_impacted`
(mismo archivo, sin overlap — NO se descarta, tier blando). Es **el mismo algoritmo que SENTINEL**,
en modo query (sin invalidar).

**Output:** `{directly_impacted: [flows/BRs/units], possibly_impacted: [...], logical: [BRs por dep],
criticality: <del ranking de MAP>, gaps: [archivos del change sin cobertura de conocimiento]}`.

## 2. `nexus-trace` — trazabilidad BR ↔ código ↔ test (read-only)

Responde *"¿dónde está implementado BR-144 y qué tests lo cubren?"* — ensambla una vista de la
evidencia §8 + cobertura §21.2 + deps §15.4 que hoy está dispersa.

```yaml
skill_name: nexus-trace
layer: K
runtime_mode: interactive
requires: []
produces: [vista de trazabilidad — efímera por default]
inputs: {target: {required: true}}   # BR-id | flow-slug | archivo
preconditions:
  - registry_present                 # para trazar un BR; para flow/archivo basta flows.yaml
scope_limits: {no_code_modification: true, deletion: propose_only, git_actions: {commit: gated, push: forbidden}}
```

**Cómo:** para `BR-144` → su `evidence: [{file,line_start,line_end}]` (§8) = la implementación; su
`flow_refs` → el/los flows; el `test_coverage_status` del flow (§21.2: covered/partial/untested/
not_analyzed) + los test files vinculados = los tests; `depends_on`/`precondition_of` (§15.4) = el
contexto semántico. **Reusa todo; no crea datos.**

**Output:** `{target, implementation: [file:line], tests: [files + status], semantic_deps: {depends_on, precondition_of}, gaps: [si evidencia incompleta / coverage not_analyzed]}`.

## 3. Reconciliación con NEXUS existente (§2 R2)

| Esto | vs | Distinción |
|---|---|---|
| `nexus-impact` | `nexus-sentinel` (§10.1) | SENTINEL: **automático, reactivo** (diff de content_hash), **invalida** el ledger (governance). impact: **on-demand, hipotético, read-only**, NO invalida. **Mismo motor §10.1**, distinto uso (planear vs reaccionar). |
| `nexus-impact` | grafo archivado | impact = **file-level** (honesto); el grafo habría sido call-level (no confiable, archivado). |
| `nexus-trace` | evidencia §8 / `nexus-validate` | trace **ensambla** evidencia+tests+deps existentes (vista). validate **anota intención** sobre BRs. Distinto. |
| `nexus-trace` | `nexus-entrypoint` | entrypoint = dashboard global de estado; trace = vista profunda de UN BR/flow. |

## 4. Limitaciones honestas (§2.6 — declaradas, no escondidas)

- **impact es file-level, no call-level.** Puede **sobre-reportar** (un archivo cambió pero las líneas
  del BR no) — mitigado por el tiering `directly`/`possibly` de §10.1. NO sigue call-chains (eso era
  el grafo, archivado). Lo declara: "impacto file-level; para precisión call-level se requiere el grafo
  (no disponible)".
- **impact depende de la completitud de la evidencia §8.** Un flujo no extraído (EXTRACT incompleto) =
  un punto ciego — impact lo reporta como `gap`, nunca lo oculta (el límite E1 de §10.5.1 aplica).
- **trace es tan bueno como la evidencia.** BR con evidencia incompleta o flow con
  `test_coverage_status: not_analyzed` → trace lo marca como gap honesto, no inventa.

## 5. Decisiones abiertas (architect)

1. **¿`nexus-impact` skill nueva, o MODO de SENTINEL?** El motor (§10.1) es de SENTINEL. Opciones:
   (a) skill Capa K read-only nueva (on-demand ≠ reactivo); (b) `nexus-sentinel --impact <change>`
   (modo read-only que NO invalida, reusa el motor sin duplicar instrucciones). **Recomendación: (b)**
   — menos proliferación de skills (ADR-004 irreducibilidad), reusa el motor directamente. El "impuesto
   de skill nueva" se evita. trace sí amerita skill nueva (ensambla una vista que ninguna produce).
2. **¿Reportes efímeros o persistidos?** Recomendación: **efímeros** por default (es una query); persistir
   solo a pedido (no inflar `.nexus/`).
3. **`nexus-trace`: skill nueva vs capacidad de query.** Recomendación: skill Capa K ligera (vista
   irreducible: BR↔código↔test ensamblado).

## 6. Plan de build (cuando se apruebe)

Depende de la decisión #1:
- Si impact = **modo de SENTINEL** (rec.): editar `nexus-sentinel/SKILL.md` (+ CORE §16.1 nota de modo,
  §24.1 routing "qué tocaría X") — sin skill nueva. + `nexus-trace` como 1 skill Capa K nueva (impuesto ×1).
- Si impact = **skill nueva**: 2 skills Capa K nuevas (impuesto ×2).
Verificación: contra un cambio/BR reales del propio repo NEXUS (o un proyecto con `.nexus/` modelado),
no requiere herramienta externa (cero dependencia frágil — esa es la ventaja del file-level).

*Doc de diseño · sesión 2026-06-15 · pendiente de aprobación (decisión #1 es la que define el build).*
