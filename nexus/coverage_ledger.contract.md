# coverage_ledger — Contrato canónico

```yaml
contract: coverage_ledger
nexus_core_version: 1.29.0
status: active
referenced_by: CORE.md §15
```

> Contrato del artefacto `<repo>/.nexus/coverage_ledger.yaml`. Es la **columna
> vertebral epistemológica** de NEXUS: responde *qué del sistema tiene modelo
> operacional confiable* — sin falsa certeza. Toda skill habla con este contrato,
> nunca con el formato físico.

---

## 1. Principio — contrato lógico ≠ storage físico

El ledger se define como **modelo lógico**, independiente del almacenamiento. La
implementación actual lo persiste en YAML. Una evolución futura (sqlite, graph) puede
cambiar el storage **sin** rediseñar el modelo ni tocar a los consumidores.

El ledger nunca reporta un número optimista almacenado: el `coverage_view` es
**computado** al leer. La honestidad es estructural.

---

## 2. Unidad — `unit`

La unidad atómica del ledger. Granularidad pragmática: **12 kinds** (CORE §21.1) — 10
operativos + `unclassified` (transitorio) + `support`. NO se baja a helpers, lambdas
ni micro-utilidades.

| kind | Quién la crea | Prefijo `unit_id` | Ejemplo |
|---|---|---|---|
| `file` | INVENTORY | `FILE:` | `FILE:src/api/users.py` |
| `module` | INVENTORY | `MOD:` | `MOD:src.api` |
| `endpoint` | INVENTORY | `EP:` | `EP:GET /api/users` |
| `handler` | INVENTORY | `HND:` | `HND:UserService.list` |
| `validator` | INVENTORY | `VAL:` | `VAL:UserListRequest` |
| `plugin` | INVENTORY | `PLG:` | `PLG:requires_auth` |
| `feature_flag` | INVENTORY | `FF:` | `FF:NEW_BILLING` |
| `unclassified` | INVENTORY | `FILE:` | raro/edge — archivo enumerado que INVENTORY no pudo leer/decodificar para clasificar. NO es el bucket de "sin match específico" (eso es `file`). DISCOVER resuelve los pocos que haya |
| `support` | DISCOVER | según kind real | scripts, migraciones, tooling de dev — no cae en los 7 estructurales |
| `command` | MAP | `CMD:` | `CMD:http:GET /api/users` |
| `command_path` | MAP | `PATH:` | `PATH:http:GET /api/users:...` |
| `flow` | EXTRACT | `FLOW:` | `FLOW:user-list` |

INVENTORY crea los **7 kinds estructurales** (mecánico). MAP crea `command` y
`command_path` (topología). EXTRACT crea `flow` (comportamiento profundo).

`unit_id` es **estable y único**. Si el código se renombra, la unit vieja se archiva
(§5) y se crea una nueva — los `unit_id` no se reescriben.

---

## 3. Campos de una `unit`

### Almacenados (verdad no-derivable)

```yaml
unit_id: "HND:UserService.list"
kind: handler
inventoried: true                      # true tras INVENTORY (siempre para los 7 estructurales)
understanding: modeled_confident       # §4
confidence: EXPLICITA                  # CORE §4 — null si understanding == unknown
understood_at_repo_hash: "4067ea70…"   # contra qué HEAD se entendió; null si unknown
source_files: ["FILE:src/api/users.py"]# archivo(s) donde vive — base de invalidación (§6)
operational_criticality: high          # minimal|low|standard|high|critical — lo asigna MAP
topology_resolved: true                # true cuando MAP cubrió la unit (§ CORE 11)
behavior_modeled: true                 # true cuando EXTRACT modeló su comportamiento
lifecycle: active                      # active | archived (Regla 7 — file eliminado)
```

`operational_criticality`, `topology_resolved` → los fija MAP. `behavior_modeled` → lo
fija EXTRACT. Si aún no se asignaron → ausentes o `null`.

### Computados (NO se almacenan — se recalculan al leer)

- `covering_flows` — flows cuyo `evidence` cita esta unit. Derivado de `flows.yaml`.
- `covering_paths` — paths del operational_map que atraviesan esta unit.
- `coverage_view` — §7.

---

## 4. `understanding` — enum y transiciones

```
unknown ──→ modeled_partial ──→ modeled_confident
   ▲              ▲                     │
   │              │          source_file cambió (SENTINEL)
   │              └──── re-EXTRACT ─────┤
   │                                    ▼
   └────────── (unit eliminada) ──── stale
```

| Valor | Significado |
|---|---|
| `unknown` | inventariada (INVENTORY) pero sin modelo operacional |
| `modeled_partial` | identidad o topología resuelta (DISCOVER/MAP) — sin comportamiento profundo |
| `modeled_confident` | modelo operacional confiable a `understood_at_repo_hash` (EXTRACT) |
| `stale` | se entendió, pero el código cambió → inválida hasta re-sync |

`modeled_confident` deliberadamente **no** se llama `complete`: significa "modelo
confiable", no "comprensión absoluta". `stale` **conserva** el contenido previo (base
del re-procesamiento) — no se borra.

---

## 5. Ciclo de vida de una unit

```
INVENTORY corre   → unit creada, understanding: unknown
DISCOVER          → unclassified resuelto a kind; understanding → modeled_partial
MAP               → topology_resolved: true; operational_criticality asignada;
                    units command/command_path creadas; understanding → modeled_partial
EXTRACT           → behavior_modeled: true; understanding → modeled_confident
SENTINEL (drift)  → understanding → stale (si su source_file cambió)
re-EXTRACT        → understanding vuelve a modeled_confident @ nuevo hash
file eliminado    → unit → lifecycle: archived (Regla 7 — no se borra)
```

---

## 6. Las 3 — y solo 3 — operaciones de escritura

El ledger es auditable porque solo 3 operaciones lo escriben:

| Operación | Skill(s) | Modo | Efecto |
|---|---|---|---|
| **INIT** | INVENTORY | mechanical | crea todas las units estructurales en `understanding: unknown` |
| **UPDATE** | DISCOVER · MAP · EXTRACT | cognitive/hybrid | sube `understanding`, fija `confidence`, `understood_at_repo_hash`, `topology_resolved`, `behavior_modeled`, `operational_criticality`; MAP crea units `command`/`command_path`; EXTRACT crea units `flow` |
| **INVALIDATE** | SENTINEL | governance | baja a `stale` toda unit cuyo `source_file ∈ changed_files` |

Ninguna otra skill escribe el ledger. AUDIT, REGISTRY, PREPARE, ENTRYPOINT lo **leen**.

**UPDATE tiene una herramienta** (2026-09-06): `nexus/tools/ledger.py update --repo <r> --skill
<discover|map|extract> --unit <ID> [...]`. Escribe a `.tmp`, valida con `validar_artefacto.py`
y recién reemplaza; es idempotente; rechaza bajar `understanding` (eso es INVALIDATE) y rechaza
cualquier skill fuera de las tres. Existe porque una corrida real escribió siete scripts ad hoc
para esta operación (`EVAL_pipeline-repo-nuevo.md` VER-spring_petclinic-001): una operación que
tres skills repiten igual no se describe, se provee.

> Nota vs AEGIS: en NEXUS la operación UPDATE la ejecutan **tres** skills (discover,
> map, extract), no dos. MAP es nueva.

### INVALIDATE — regla exacta

```
para cada FILE-unit con content_hash cambiado (SENTINEL diff):
    toda unit U con FILE ∈ U.source_files          → U.understanding = stale
    todo flow cuyo evidence cita FILE               → FLOW-unit → stale
    todo command_path cuya sequence toca FILE       → PATH-unit → stale
```

El impacto se **deriva** de las citas `evidence(file:line)` (CORE §10.1) — sin índice
inverso almacenado.

---

## 7. `coverage_view` — 5 dimensiones

Coverage **no** es un único número. Es multidimensional, computado, y honesto:

```yaml
coverage_view:
  semantics: "% del sistema con MODELO OPERACIONAL CONFIABLE — no '% entendido del todo'"
  scope: python_subset | full                       # CORE §20 polyglot
  inventory:            <FILE-units inventoried / FILE-units totales>
  operational_skeleton: <units con topology_resolved / units totales>
  operational_modeling: <units modeled_confident / units totales>
  registry_frozen:      <units cubiertas por ≥1 BR activa / units totales>
  audit_validated:      <units en audit.yaml validadas / units totales>
  by_kind:                                          # desglose por kind
    endpoint: {total: N, modeled_confident: N, modeled_partial: N, unknown: N, stale: N}
    handler:  {...}
    ...
```

**Denominadores canónicos (G1 — CORE §15).** Para que el coverage sea reproducible y
no se vea distorsionado por el crecimiento del ledger durante el pipeline:

| Dimensión | Denominador canónico |
|---|---|
| `inventory` | `inventory.yaml#totals.by_kind.file` |
| `operational_skeleton` | `inventory.yaml#totals.structural_units` |
| `operational_modeling` | `totals.structural_units` − `scope_excluded_count` (CORE §10.8) |
| `registry_frozen` | igual que `operational_modeling` |
| `audit_validated` | igual que `operational_modeling` |

`command`, `command_path` (creados por MAP) y `flow` (creados por EXTRACT) **no entran
en el denominador** — son unidades derivadas del modelado. Incluirlos haría que modelar
más *bajara* el coverage percentage — efecto perverso que este contrato prohíbe.

`structural_units` = `endpoint + handler + validator + plugin + feature_flag` del
`inventory.yaml#totals.by_kind`. Es un campo derivado computado por INVENTORY al final
de cada corrida (INVENTORY SKILL §4.1).

Las 5 dimensiones son independientes y de orden creciente de profundidad. Un proyecto
puede tener `inventory: 1.00` y `operational_modeling: 0.20` — eso es exactamente lo
honesto.

**Orden enforced (CORE §15):** `operational_modeling > 0` requiere
`operational_skeleton ≥ 0.85` (NEXUS-INV-002). `registry_frozen` requiere
`operational_modeling ≥ 0.50`. `audit_validated` requiere `operational_modeling ≥ 0.50`.

`registry_frozen` y `audit_validated` se computan de `registry/*.yaml` y `audit.yaml`
respectivamente — NO se almacenan como campos de unit. Por eso REGISTRY y AUDIT no
escriben el ledger: su contribución al coverage es derivada.

`stale > 0` en cualquier dimensión = drift sin reconciliar.

---

## 8. Schema header

```yaml
schema_version: 1
artifact_type: coverage_ledger
nexus_core_version: 1.28.0
last_updated: <ISO-8601>
repo_hash_at_update: <git HEAD>
```

---

## 9. Garantías

- **Honestidad:** el ledger nunca reporta `modeled_confident` sin `understood_at_repo_hash`.
- **No falsa certeza:** `coverage_view` es computado, nunca un valor optimista almacenado.
- **Auditable:** solo INIT/UPDATE/INVALIDATE escriben; cada cambio es atribuible a una skill.
- **Orden:** las 5 dimensiones reflejan el orden de comprensión — existencia → topología
  → comportamiento → reglas → validación. El orden está enforced por PREPARE.
- **Vivo:** `stale` hace visible el drift; la cobertura baja sola cuando el código cambia.
