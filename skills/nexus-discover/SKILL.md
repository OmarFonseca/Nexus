---
name: nexus-discover
description: NEXUS Capa 2 — descubre la IDENTIDAD de un proyecto. Consume el inventory.yaml y razona (sin re-escanear) qué proyecto es: stack, frameworks, módulos, patrón arquitectónico verificado, y perfil universal. Resuelve los unclassified del inventario. Produce project.yaml, architecture.yaml, project_profile.yaml. Trigger con "/nexus-discover", "qué proyecto es este", "identifica la arquitectura". NO escanea (eso fue INVENTORY), NO construye topología operacional (MAP), NO traza flujos (EXTRACT). Agnóstico de stack (CORE §20): confirma perfiles, soporta polyglot, degrada a comprensión cognitiva ante stacks sin perfil.
---

# NEXUS-DISCOVER v1.29.0 (Capa 2 — cognitiva)

> **Comply with NEXUS-CORE v1.29.0** en `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

DISCOVER responde **una sola pregunta**: *"¿qué proyecto tengo enfrente?"*

Es la primera skill cognitiva — la frontera entre certeza mecánica y entendimiento
operacional. NO escanea el repo: consume `inventory.yaml` y razona sobre él. Da al
proyecto un auto-entendimiento coherente sobre el cual MAP y EXTRACT operan.

## nexus_contract

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-discover
layer: 2
runtime_mode: cognitive
role: executor
requires: [nexus-inventory]
produces:
  - .nexus_preview/project.yaml                # Shadow Mode en first-run
  - .nexus_preview/architecture.yaml
  - .nexus_preview/project_profile.yaml
  - coverage_ledger (UPDATE)
inputs:
  project_id_override: {required: false}
  custom_pattern_name: {required: false}       # M2 — provisto por architect si pattern_unresolved
  custom_pattern_description: {required: false}
  scope_to_profile: {required: false}          # polyglot: acotar el modelado a un stack profile
  stack_profile_override: {required: false}    # fuerza un profile_id (stack sin perfil)
  verification_depth_lines: {required: false, default: 2500}   # tope de seguridad para archivos extremos — NO el tamaño de lectura rutinario (ver §3.3)
exit_gates:
  - inventory_consumed: true
  - stack_profiles_resolved: true              # CORE §20 — perfiles confirmados o degradación cognitiva
  - stack_and_frameworks_identified: true
  - classification_refined: true               # unclassified raro resuelto + file→support + medium/low revisadas
  - architecture_pattern_verified: true        # verificación EXHAUSTIVA
  - project_id_canonical: true
  - profile_integrity_computed: true
  - shadow_written: true
  - scope_exclusions_proposed: true                # CORE §10.8 — vacío es válido (todo en scope)
  - atomic_write_succeeded: true
objective_check:
  - rule: artifact_validates_mechanically
    check: "`python ~/.claude/nexus/tools/validar_artefacto.py <ruta>.tmp --tipo project_profile` devuelve 0 antes del rename; el comando y su primera linea de salida se transcriben en la Tarjeta. Es una regla y no prosa porque, como prosa, spring_rw la omitio 5/5 y react_rw la cumplio 5/5 en la misma version (EVAL_verificacion-correcciones.md VER-spring_rw-002)"
    severity_if_fail: critical
  - rule: scope_exclusions_anchored
    check: "every scope_exclusion tiene path_patterns o modules no vacíos + reason válida (§21.2)"
    severity_if_fail: important
  - rule: profile_hash_reproducible
    check: "recompute profile_hash with canonical_yaml_v1 == stored profile_hash"
    severity_if_fail: critical
  - rule: classification_refined
    check: "0 units kind=unclassified residuales + clasificaciones confidence low revisadas"
    severity_if_fail: critical
  - rule: dependency_graph_nodes_in_inventory
    check: "architecture.yaml#dependency_graph.nodes incluidos en inventory.yaml#modules"
    severity_if_fail: critical
  - rule: entrypoints_traceable
    check: "every project.yaml#entrypoints exists in inventory.yaml"
    severity_if_fail: critical
  - rule: pattern_verification_consistency
    check: "if pattern_confidence EXPLICITA -> entrypoints_verified == entrypoints_total AND ningún entrypoint con inventory.size_lines > verification_depth_lines AND Brazo B ejecutado sobre todas las aristas de dependency_graph (o declarado N/A para el patrón) — sin lectura truncada, sin aristas sin evaluar"
    severity_if_fail: critical
failure_gates:
  - core_unreadable
  - inventory_missing
  - prerequisites_stale                        # inventory corrió contra otro repo_hash
  - concurrent_invocation_detected
  - unsupported_stack                          # ningún perfil + la cognición no resuelve un punto crítico
  - monorepo_detected
  - multi_framework_conflict
  - pattern_unresolved                         # M2 — ningún patrón = INFERIDA, architect no proveyó custom
  - unclassified_unresolvable
  - canonical_project_id_invalid
  - atomic_write_failed
exhaustiveness_threshold: 1.00                 # unclassified resueltos + patrón verificado contra TODOS los entrypoints
retry_policy:
  enabled: true
  max_retries: 1
  retry_eligible: [atomic_write_failed]
  retry_blocked: [monorepo_detected, unsupported_stack]
scope_limits:
  no_code_modification: true
  no_re_scan: true                             # consume inventory, no re-enumera
  no_behavior_tracing: true                    # eso es EXTRACT
  no_operational_graph: true                   # eso es MAP
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
gate_class:
  profile_review: pregunta        # 5.6 — su `recomendado` (CORE §22.5) es `approve`; PREPARE lo difiere
  unsupported_stack: detencion    # sin stack resuelto no hay nada que modelar
  multi_framework_conflict: detencion
```

## Procedimiento

### Pre-fase — Sanity + Lock + Handoff

**P.0 — Header de ejecucion (CORE §13-HE). Primera instruccion — antes de cualquier
tool call.** Obtener `repo_root` con `git rev-parse --show-toplevel` (si falla:
`[sin git]`). Renderizar inmediatamente:

```
====================================================
  NEXUS-DISCOVER  v1.29.0  |  Capa 2 - cognitiva
  proyecto : <basename(repo_root)>  |  run: iniciando
====================================================
```

**P.1 — CORE check. P.2 — Lock (CORE §13).**

**P.3 — Handoff de INVENTORY.** `pipeline.inventory.status == done`. Si no -> halt
`inventory_missing`. `inventory.yaml#repo_hash_at_update == ancla actual` (`python ~/.claude/nexus/tools/ancla.py <repo_root>`: commit con git, hash del árbol sin git). Mismatch -> halt
`prerequisites_stale`.

**P.4 — State-aware.** Si `pipeline.discover.status == done` y `last_run_hash == git
HEAD` -> skip a Report. Si `status == re_review_required` (marcado por SENTINEL, M5) ?
modo `re_profile`.

### Fase 1 — Consumir el inventario + Perfiles de stack

**1.1 — Cargar `inventory.yaml`.** Índices: files_by_kind, modules, entrypoints,
unclassified. Leer `stack_profiles_applied[]` — lo que seleccionó INVENTORY.

**1.2 — Perfiles de stack (CORE §20).** DISCOVER confirma cognitivamente la selección
mecánica de INVENTORY (framework exacto, no solo lenguaje):

- **Un perfil** -> stack único, camino normal.
- **Varios perfiles** -> proyecto polyglot. NEXUS no aborta (CORE §20.4): modela todos.
  `inputs.scope_to_profile` puede acotar el modelado a uno; el `coverage_view.scope` lo
  declara (`full` / `<profile_id>_subset` / `polyglot`). Lo no modelado se registra con
  `modeled: false` — el número nunca miente sobre lo que abarca.
- **`stack_profiles_applied: []`** (modo `unknown_stack`) -> degradación cognitiva (CORE
  §20.5): DISCOVER identifica los conceptos del UOM por evidencia estructural, bajo el
  HVP — lo detectado queda `INFERIDA` / `HIPOTESIS`, nunca `EXPLICITA`.
  `inputs.stack_profile_override` permite al architect apuntar un perfil. Solo si la
  cognición no resuelve un punto crítico -> halt `unsupported_stack`.

**1.3 — Cargar manifiestos.** Los `discover_hints.dependency_manifests` de los perfiles
aplicados (`requirements.txt` / `pyproject.toml` / `Pipfile` para python, `package.json`
para node, …). Parse selectivo (dependencias + metadata). En `unknown_stack`, los
manifiestos se identifican por inspección.

### Fase 2 — Identidad: stack + frameworks

**2.1 — language + version** (de manifiestos). **2.2 — package manager** (uv/poetry/pip/pipenv
por existencia de lockfile).

**2.3 — Frameworks.** Confirmar/refinar el/los perfil(es) seleccionado(s) por INVENTORY:
cross-referenciar deps del manifest con imports del inventario. `primary` = más imports
+ más entrypoints; `auxiliary` = el resto. El framework esperado lo declara el perfil
(campo `framework`); una discrepancia fuerte perfil-vs-evidencia se escala al architect.
En modo `unknown_stack`, si la detección cognitiva no logra confirmar ningún framework
ni resolver los puntos de entrada -> halt `unsupported_stack`. Dos frameworks mutuamente
excluyentes del mismo lenguaje con score similar -> halt `multi_framework_conflict`;
frameworks que coexisten legítimamente -> modelar ambos.

**2.4 — Monorepo (>=2 sub-árboles con manifiestos + entrypoints independientes).** NO halt
ciego (G2.3) — detectar los `N` sub-roots y **presentar al architect** para degradar con
gracia en vez de abortar:

```
Monorepo detectado: <N> sub-roots independientes
  <lista: path · stack/manifiesto · entrypoint>

¿Cómo modelo?
  [1] Un sub-root — elige cuál; los demás quedan fuera del modelo y de la cobertura
  [2] Todo como un proyecto único — modela los <N> juntos; tarda más y mezcla lenguajes
  [3] Abortar — no modela nada; vuelves a empezar sub-root por sub-root

  recomendado : [2] si quieres ver el sistema completo, que es lo normal en un almacén de
                datos donde el SQL y el orquestador son el mismo sistema. [1] solo si un
                sub-root es de otro equipo o no te interesa.
  si eliges otra : [1] deja fuera del mapa lo que excluyas, y no aparece en el linaje ni
                en el impacto. [3] no produce ningún artefacto.
  reversible : sí — se cambia editando scope_exclusions en project_profile.yaml y
                re-corriendo DISCOVER; nada del código se toca.
```

- `[1]` → registrar `monorepo_focus: <sub-root>` en `project_profile.yaml`; los otros
  sub-roots van a `scope_exclusions[]` con `declared_by: architect_confirmed`,
  `reason: monorepo_sibling_root`. El modelado y el denominador de cobertura se calculan
  sobre el sub-root elegido (CORE §10.8 — sin inflar con lo excluido).
- `[2]` → modelar el monorepo entero como un proyecto polyglot (DISCOVER §20 ya soporta
  multi-stack); sin exclusiones.
- `[3]` → halt `monorepo_detected` (única vía de halt que queda — decisión explícita del architect).

### Fase 3 — Arquitectura: hipótesis + verificación EXHAUSTIVA

**3.1 — dependency_graph.** Nodes = módulos; edges = imports. Detectar ciclos (DFS).

**3.2 — Proponer patrón** (enum `architectural_pattern`, CORE §21.2). Heurísticas de
layout. Empate -> híbrido (`primary` + `secondary`). Si **ningún patrón alcanza
confidence >= INFERIDA** -> halt `pattern_unresolved`: escalar al architect para
`custom_pattern_name` + descripción (M2), o confirmar `independent` explícito.

**3.3 — Verificación EXHAUSTIVA.** El patrón es una propiedad de TODO el grafo de
módulos, no solo de los entrypoints. La verificación tiene dos brazos; ambos alimentan
el conteo de `mismatches`.

**Brazo A — entrypoints.** Por **cada** entrypoint del inventario: leer el **archivo
completo** del handler invocado. Los entrypoints son un conjunto acotado; leerlos
enteros no viola `no_re_scan` — ese límite prohíbe re-enumerar el árbol, no leer un
archivo a fondo. `verification_depth_lines` NO es el tamaño de lectura rutinario: es un
**tope de seguridad** para archivos extremos; si un entrypoint lo excede, su lectura
queda truncada y la verificación lo trata como tal.

**Brazo B — grafo de dependencias.** Una violación de capa puede vivir en un módulo que
ningún entrypoint toca. Para patrones con regla de dirección de dependencia entre
grupos de módulos (`layered`, `hexagonal`, `stage_pipeline`, `service_oriented`,
`chassis_variations`): verificar **cada arista** del `dependency_graph` (Fase 3.1)
contra la dirección que el patrón permite entre las `layers` ya identificadas; cada
arista que la viola es un `mismatch`. Para patrones sin regla de dirección
(`independent`, `event_driven`, `custom_pattern`): el Brazo B no aplica — anotarlo así
en `verification`, con la razón. El Brazo B es análisis del grafo ya construido en
3.1 — no re-lee código ni re-escanea el árbol.

**Límite del claim (§2.6).** "Exhaustivo" acá significa *toda arista del grafo trazado*, no
*toda dependencia real del sistema*: el `dependency_graph` de 3.1 se construye leyendo imports,
así que lo resuelto en runtime (imports dinámicos, factories por string, inyección por
configuración) no está en el grafo y por lo tanto tampoco en la verificación. Un `match` del
Brazo B dice "ninguna arista **conocida** viola el patrón", no "el patrón se cumple".
Declararlo así en `verification`, con el método de construcción del grafo.

Registrar match/mismatch con evidencia. `total` = entrypoints verificados (A) +
aristas evaluadas (B). Confianza:
- `mismatches == 0` -> todos los entrypoints **leídos completos** -> Brazo B ejecutado
  (o declarado N/A con razón) -> `EXPLICITA`.
- Si **cualquier** entrypoint se leyó truncado (su `size_lines` del inventario excede
  el tope) -> `pattern_confidence` máximo `INFERIDA`, nunca `EXPLICITA`: la verificación
  no vio el archivo entero, así que el código no pudo ser la regla (CORE §4).
- Umbral `architecture_mismatch_tolerance` (default 0.10, configurable en
  `_state.yaml#discover_config`). Fundamento: hasta ~1 de cada 10 entrypoints en conflicto
  es ruido tolerable de heurística; por encima, el patrón deja de ser confiable.
- `mismatches / total < tolerance` → `INFERIDA` + anotaciones.
- `mismatches / total >= tolerance` → continuar como `INFERIDA` +
  `WARNING_ARCHITECTURE_LOW_CONFIDENCE` ruidoso. **NO halt** (ADR-020 §2.6: ante
  incertidumbre, degradar confianza, no abortar el modelado — el architect decide sobre
  un mapa explícitamente marcado low-confidence).

**3.4 — Política de ciclos (M3).** Si `cycles_detected != []` -> `primary_pattern ?
{layered, hexagonal, stage_pipeline}` -> bajar `pattern_confidence` un nivel.

**3.5 — patterns_detected (GoF).** Solo los evidentes en imports/clases. Inferir por
nombre -> NO se afirma.

### Fase 4 — Refinamiento de clasificación + Profile

**4.1 — Refinamiento de clasificación.** Pasada de revisión sobre la clasificación
mecánica de INVENTORY (no es "resolver un bucket de 68%" — ese bug se eliminó; ver
nexus-inventory Fase 2.2). Cubre tres casos:
**(a)** `unclassified` raro (archivos que INVENTORY no pudo leer) -> asignar `kind` con
confidence = INFERIDA, o -> `_pending_completion` si insoluble.
**(b)** Re-clasificar `file`-units que son scripts / migraciones / tooling de dev ?
`kind: support`.
**(c)** Re-validar las clasificaciones `classification_confidence: medium`/`low` de
INVENTORY (ej. handlers detectados solo por directorio, no por clase) — confirmar o
corregir el `kind` con evidencia.
Sin `unclassified` residual y sin clasificación `low` sin revisar -> exit gate cumplido;
algún `unclassified` insoluble -> halt `unclassified_unresolvable`.

**4.2 — Dynamic dispatch suspicion (M1).** Escanear señales: las
`discover_hints.dynamic_dispatch_signals` de los perfiles aplicados (ej. `.use(` en
Express, `getattr(` / `importlib` en Python), más archivos en
`plugins/`/`extensions/`/`commands/registry/`, `[project.entry-points.*]`,
`__init_subclass__`, decoradores custom de registro. Llenar
`project_profile.dynamic_dispatch_suspicion` — input para MAP.

**4.3 — project_id canónico.** `inputs.project_id_override` o
`sanitize(basename(repo_root))` regex `^[a-z0-9_]{3,50}$`. Inválido -> halt.

**4.4 — project_type + behavioral_patterns.** Derivar de entrypoints + frameworks.

**4.5 — Construir project_profile + profile_hash (M4).** Serialización canónica
(`canonical_yaml_v1`: keys ordenadas, indent 2, sin trailing whitespace). Hash SHA256
excluyendo líneas `^profile_hash:`, `^last_updated:`, `^generated_at:`.

### Fase 5 — Self-audit + Write + Profile Review Session

**5.1 — Self-audit (CORE §2.1).** Cada claim con evidencia = nivel 5; lo que solo tiene
docs/comentarios -> `HIPOTESIS` en `_pending_verification`.

**5.1b — Scope exclusion proposals (CORE §10.8).** Derivar propuestas de exclusión a
partir del inventario y la clasificación:
- Módulos donde el 100% de units son `kind: support` o `kind: test`
- Directorios con señal de generación: `migrations/`, `proto/`, `dist/`, `gen/`, `*.pb.go`
- Módulos con señal de deprecated: `legacy/`, `deprecated/`, comentarios `# deprecated` en su `__init__`
- Módulos de infraestructura pura: `scripts/`, `tools/`, `infra/`

Por cada propuesta: construir entry con `declared_by: discover_proposal`, `confirmed_at:
null`, `applies_to: all`. Lista vacía es válida — "todo el proyecto está en scope".
Las propuestas se incluyen en `project_profile.yaml#scope_exclusions[]` como sección
visible para el architect en la Profile Review Session.

**5.2 — Atomic write** a `.nexus_preview/{project,architecture,project_profile}.yaml`.

**Validación mecánica del artefacto (obligatoria, antes del `rename`; es la regla
`artifact_validates_mechanically` del `objective_check`, con su fila en la Tarjeta).**
El paso «validar» de arriba **se ejecuta**, no se lee:

```
python ~/.claude/nexus/tools/validar_artefacto.py <ruta>.tmp --tipo project_profile
```

Código distinto de 0 → **halt**, con la línea del error en la Tarjeta. El comando y su salida
van en el `objective_check`. Nació el 2026-09-05: el `inventory.yaml` de crewAI-examples salió
con una lista separada de su clave, YAML inválido, y dejó el proyecto entero ilegible para el
índice sin que ninguna verificación declarada lo notara (EVAL_cobertura-universal.md C6).


**5.3 — UPDATE del ledger.** Unclassified resueltos -> kind. Módulos con estructura
clara -> `understanding: modeled_partial`. Con la herramienta, no con un script:
`python ~/.claude/nexus/tools/ledger.py update --repo <repo_root> --skill nexus-discover
--understanding modeled_partial --confidence <grado> --unit <ID> [--unit ...]` (contrato §6).

**5.4 — _state.yaml** — `pipeline.discover.status = review_pending`,
`promotion_requests[]` append. Backup antes de modificar.

**5.5 — Log + engram. Liberar lock.**

**5.6 — STOP — Profile Review Session (M6).** Reportar los 3 shadow artifacts más el
resumen de scope exclusions propuestas (si las hay). El architect revisa:
- Stack, frameworks, patrón arquitectónico
- Scope exclusions propuestas: puede aceptar, rechazar o agregar custom

La pausa rinde el contrato de CORE §22.5, y traduce lo que se le pide juzgar:

```
  recomendado : approve, si reconocés tu stack y las exclusiones propuestas son
                material que no te interesa modelar (tests, docs, ejemplos).
  si eliges otra : reject_with_feedback re-corre DISCOVER entero con tu texto;
                request_changes corrige puntos sin re-correr y vuelve a preguntar.
  reversible : sí — las exclusiones se editan después en project_profile.yaml.

  qué NO necesitas juzgar: el patrón arquitectónico y su confianza. `INFERIDA` significa
  que las skills siguientes lo tratan como hipótesis y lo dicen; no bloquea nada ni
  corrompe nada. Si el stack y las exclusiones están bien, `approve` es correcto aunque
  el patrón te resulte desconocido.
```

El architect responde una de tres: `approve` (promueve) · `reject_with_feedback "<texto>"`
(DISCOVER re-corre con feedback) · `request_changes [...]` (correcciones puntuales sin
re-correr, re-pausa para approval). Al `approve`: DISCOVER estampa las exclusiones
aceptadas con `declared_by: architect_confirmed`, `confirmed_at: <timestamp>`. Las
rechazadas se eliminan de `scope_exclusions[]`. **No auto-promueve, no auto-continúa a MAP.**

## Schema (condensado)

```yaml
# project.yaml
project: {project_id, language, language_version, package_manager,
          frameworks: {primary, auxiliary}, modules: [...], entrypoints: [...],
          polyglot_components: [...]}
# architecture.yaml
architecture: {primary_pattern, secondary_pattern, custom_pattern_description,
               pattern_confidence, cycle_impact_on_confidence, verification: {method: exhaustive, ...},
               layers: [...], dependency_graph: {nodes, edges, cycles_detected}, patterns_detected: [...]}
# project_profile.yaml
project_profile: {project_id, project_type, behavioral_patterns, architecture_traits,
                  domain_signals: [], dynamic_dispatch_suspicion: {...},
                  scope_exclusions: [],   # [] = todo en scope (CORE §10.8); entradas con declared_by: architect_confirmed son efectivas
                  profile_integrity: {profile_hash, serialization_spec: canonical_yaml_v1, generated_by, generated_at}}
```

## Lo que DISCOVER NO hace

- No escanea el repo (INVENTORY) — `no_re_scan` lo garantiza.
- No traza flujos (EXTRACT) ni construye el grafo operacional (MAP).
- No infiere reglas de negocio (REGISTRY).
- No modifica código. No escribe directo a `.nexus/` en first-run (Shadow Mode).
- No promueve. No ramifica por `domain_signals`.

## Tarjeta de Skill (CORE §22)

Al terminar — en cualquier outcome — DISCOVER rinde:

```
+- NEXUS-DISCOVER  ·  outcome: <status> -------------------------+
¦ 1. ¿QUÉ HICE?   Identidad del proyecto: stack, frameworks,     ¦
¦    patrón arquitectónico verificado, perfil.                   ¦
¦ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?  (objective_check)                  ¦
¦    OK profile_hash_reproducible      <hash> estable             ¦
¦    OK classification_refined         0 unclassified residual    ¦
¦    OK dependency_graph_in_inventory  nodes -> inventory          ¦
¦    OK entrypoints_traceable          N/N en inventory           ¦
¦    OK pattern_verification           M/M entrypoints, 0 mismatch¦
¦    OK artifact_validates_mech  validar_artefacto.py -> 0       ¦
¦ 3. ¿QUÉ NO SÉ?   claims HIPOTESIS · dynamic_dispatch_suspicion ¦
¦ 4. EVIDENCIA   project/architecture/project_profile.yaml       ¦
¦ 5. ¿QUÉ SIGUE?   Profile Review Session -> nexus-map            ¦
+-----------------------------------------------------------------+
```

**Y la anexa** (CORE §22.2 regla 5): rendirla en la terminal no basta — lo que la skill
observó se pierde con el scroll. Al cerrar, en cualquier outcome:

```
python nexus/tools/bitacora.py append --skill nexus-discover --outcome <outcome> --run-id <run_id> --archivo -
```

## Compliance (CORE §18)

- [x] Anexa esa Tarjeta a `.nexus/bitacora.md` (CORE §22.2 regla 5).
- [x] Rinde la Tarjeta de Skill al architect en todo outcome (CORE §22).
- [x] `nexus_core_version: 1.29.0` + cumple RULES.md.
- [x] `runtime_mode: cognitive` — Shadow Mode, escribe a `.nexus_preview/`.
- [x] Lock (CORE §13). Verificación de hipótesis estructural EXHAUSTIVA (CORE §2.1).
- [x] `architectural_pattern` usa exactamente el enum de CORE §21.2.
- [x] NEXUS-INV-006 — confirma perfiles de stack; polyglot sin aborto; degradación cognitiva ante stack sin perfil (CORE §20).
- [x] Unclassified 100% resueltos o halt (NEXUS-PRINCIPLE-001).
- [x] Atomic write; `_state.yaml.backup`; Project Isolation; engram `project:<id>`.
