---
name: nexus-impact
description: NEXUS Capa K — blast radius on-demand, read-only. Responde "¿qué tocaría este cambio ANTES de hacerlo?" derivando el impact_set (CORE §10.1) sobre un cambio dado (archivos, diff, BR-id o flow) SIN invalidar el ledger. Es el hermano on-demand y read-only de la derivación reactiva de nexus-sentinel: mismo motor §10.1, distinto uso (planear vs reaccionar). Granularidad file-level declarada (file:line + tiering por rango de línea), NO call-level. Trigger con "/nexus-impact", "¿qué tocaría si cambio X?", "¿cuál es el blast radius de esto?", "¿qué se rompe si toco Y?". Requiere conocimiento operacional (flows). Read-only — NO modifica nada.
---

# NEXUS-IMPACT v1.29.0 · Capa K — Blast Radius On-Demand

> **Comply with NEXUS-CORE v1.29.0** en `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

IMPACT responde: *"¿qué flows, BRs y units tocaría este cambio, ANTES de hacerlo?"*

Es el hermano **on-demand y read-only** de la derivación de impacto que `nexus-sentinel` hace
**reactivamente** (al detectar drift). **Mismo motor: CORE §10.1.** Distinto uso: SENTINEL reacciona a
lo que YA cambió e **invalida** el ledger; IMPACT responde sobre un cambio **hipotético o propuesto**,
para **planear**, y **no invalida nada**. Granularidad **file-level declarada** (no call-level — el
grafo call-level se evaluó y archivó por no confiable; ver `nexus/_historia/DESIGN_grafo-keystone.md`).

## nexus_contract (Capa K — CORE §7.1)

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-impact
layer: K
runtime_mode: interactive          # read-only: deriva + reporta, NO escribe ni invalida
requires: []
produces:
  - reporte de impacto (efímero por default; .nexus/impact_reports/<id>.yaml solo si el architect lo pide)
inputs:
  change: {required: true}          # archivos | diff | BR-id | flow-slug (cambio real o hipotetico)
  persist: {required: false, default: false}
preconditions:
  - operational_knowledge_present   # flows.yaml (EXTRACT); sin esto no hay de que derivar. registry enriquece (BR-level)
scope_limits:
  no_code_modification: true
  no_ledger_invalidation: true       # IMPACT NUNCA invalida (eso es SENTINEL); es read-only
  no_canonical_write: true
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

Capa K §7.1: NO declara `objective_check`/`exit_gates`. Integridad = precondición + verificación del architect + Tarjeta §22.

## Procedimiento

### P.0 — Header de ejecución (CORE §13-HE). Primera instrucción, antes de cualquier tool call.

```
====================================================
  NEXUS-IMPACT  v1.29.0  |  Capa K - blast radius on-demand
  proyecto : <basename(repo_root)>  |  run: iniciando
====================================================
```

### Pre-fase
**P.1** CORE check (session-cache §13 P.1). **P.2** verificar `operational_knowledge_present` (flows.yaml);
sin flows → halt `no_operational_knowledge`. Resolver el `change` a un set de `changed_files` (+ rangos
de línea si es un diff).

### Fase 1 — Derivar impact_set (CORE §10.1 — verbatim, sin reinventar)
Computar:
- `impact_set_physical` = flows/BRs/units/paths/commands cuya `evidence.file` ∈ `changed_files` (§8).
- `impact_set_logical` = BRs por `depends_on`/`precondition_of`, **profundidad 1** (§15.4).
- **Tiering por rango de línea (§10.1 C1):** con rangos disponibles, partir en `directly_impacted`
  (overlap de líneas con el cambio) vs `possibly_impacted` (mismo archivo, sin overlap — **NO se
  descarta**, tier blando). Sin rangos → todo cae en `directly_impacted` (degradación grácil §10.1).

### Fase 2 — Criticidad + gaps
Anotar `operational_criticality` (del ranking de MAP) de las units tocadas. Marcar `gaps`: archivos del
`change` sin cobertura de conocimiento (flujo no extraído — punto ciego E1 §10.5.1, se **declara**, no se oculta).

### Fase 3 — Reporte (read-only) + Tarjeta
Emitir el reporte (efímero, salvo `persist:true`). **NO invalida el ledger, NO escribe `.nexus/`.** Tarjeta §22.

## Output

```yaml
impact:
  change: <lo recibido>
  directly_impacted: [{kind, id, file:line, criticality}]     # alta confianza (overlap de linea)
  possibly_impacted: [{kind, id, file, reason: same_file_no_line_overlap}]  # tier blando, no descartado
  logical: [{br, via: depends_on|precondition_of}]            # profundidad 1 (§15.4)
  gaps: [archivos sin cobertura de conocimiento]              # puntos ciegos declarados (E1)
  granularity: file_level                                      # honesto: NO call-level
```

## Lo que IMPACT NO hace
- NO invalida el ledger (eso es `nexus-sentinel`). NO escribe `.nexus/` ni código.
- NO sigue call-chains (eso requeriría el grafo call-level, archivado). Reporta `granularity: file_level`.
- NO reemplaza a SENTINEL: SENTINEL es el motor reactivo del ciclo vivo; IMPACT es query de planeamiento.

**Convivencia con la vista `--impact=<node>` de nexus-entrypoint (solape S3).** El dashboard
ofrece una vista de blast radius con su propio procedimiento. Si el architect llega por ahí y
la respuesta importa para decidir un cambio, **esta skill es la fuente canónica**: aplica el
motor de CORE §10.1 (el mismo que usa SENTINEL), con tiering por rango de línea y propagación
lógica declarada. La vista del dashboard es una aproximación de exploración. Si ambas difieren,
gana ésta — y esa divergencia es en sí un dato que vale reportar.

## Tarjeta de Skill (CORE §22)

```
┌─ NEXUS-IMPACT  ·  outcome: <status>  ·  <run_id> ─────────────┐
│ 1. ¿QUÉ HICE?   Derivé el blast radius de <change> (read-only).│
│ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?                                    │
│    impact_set §10.1: directly <N> · possibly <N> · logical <N>│
│    criticidad anotada · NO invalidé el ledger                 │
│ 3. ¿QUÉ NO SÉ?   granularidad file-level (no call-level);     │
│    gaps: <archivos sin cobertura> · puntos ciegos E1 §10.5.1  │
│ 4. EVIDENCIA   reporte (efímero) o impact_reports/<id>.yaml   │
│ 5. ¿QUÉ SIGUE?   decidir el cambio con el blast radius a la vista│
└─────────────────────────────────────────────────────────────────┘
```

## Compliance (CORE §18)
- [x] Rinde la Tarjeta de Skill en todo outcome (§22).
- [x] `nexus_core_version: 1.29.0` · `layer: K` · `runtime_mode: interactive` (§7.1).
- [x] Reusa CORE §10.1 (mismo motor que SENTINEL); NO duplica — cita la §sección.
- [x] Read-only: NO invalida ledger, NO escribe `.nexus/`, NO toca código (§3, §18.1).
- [x] Granularidad file-level **declarada** (§2.6 — no se presenta como call-level).
- [x] `deletion: propose_only` · `git_actions: {commit: gated, push: forbidden}` (§18.1).
