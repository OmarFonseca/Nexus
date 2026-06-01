---
name: nexus-discover
description: NEXUS Capa 2 � descubre la IDENTIDAD de un proyecto. Consume el inventory.yaml y razona (sin re-escanear) qu� proyecto es: stack, frameworks, m�dulos, patr�n arquitect�nico verificado, y perfil universal. Resuelve los unclassified del inventario. Produce project.yaml, architecture.yaml, project_profile.yaml. Trigger con "/nexus-discover", "qu� proyecto es este", "identifica la arquitectura". NO escanea (eso fue INVENTORY), NO construye topolog�a operacional (MAP), NO traza flujos (EXTRACT). Agn�stico de stack (CORE �20): confirma perfiles, soporta polyglot, degrada a comprensi�n cognitiva ante stacks sin perfil.
---

# NEXUS-DISCOVER v1.18.0 (Capa 2 � cognitiva)

> **Comply with NEXUS-CORE v1.18.0** en `~/.claude/nexus/CORE.md`. Si no es le�ble ? halt.

DISCOVER responde **una sola pregunta**: *"�qu� proyecto tengo enfrente?"*

Es la primera skill cognitiva � la frontera entre certeza mec�nica y entendimiento
operacional. NO escanea el repo: consume `inventory.yaml` y razona sobre �l. Da al
proyecto un auto-entendimiento coherente sobre el cual MAP y EXTRACT operan.

## nexus_contract

```yaml
nexus_core_version: 1.18.0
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
  custom_pattern_name: {required: false}       # M2 � provisto por architect si pattern_unresolved
  custom_pattern_description: {required: false}
  scope_to_profile: {required: false}          # polyglot: acotar el modelado a un stack profile
  stack_profile_override: {required: false}    # fuerza un profile_id (stack sin perfil)
  verification_depth_lines: {required: false, default: 2500}   # tope de seguridad para archivos extremos � NO el tama�o de lectura rutinario (ver �3.3)
exit_gates:
  - inventory_consumed: true
  - stack_profiles_resolved: true              # CORE �20 � perfiles confirmados o degradaci�n cognitiva
  - stack_and_frameworks_identified: true
  - classification_refined: true               # unclassified raro resuelto + file?support + medium/low revisadas
  - architecture_pattern_verified: true        # verificaci�n EXHAUSTIVA
  - project_id_canonical: true
  - profile_integrity_computed: true
  - shadow_written: true
  - scope_exclusions_proposed: true                # CORE �10.8 � vac�o es v�lido (todo en scope)
  - atomic_write_succeeded: true
objective_check:
  - rule: scope_exclusions_anchored
    check: "every scope_exclusion tiene path_patterns o modules no vac�os + reason v�lida (�21.2)"
    severity_if_fail: important
  - rule: profile_hash_reproducible
    check: "recompute profile_hash with canonical_yaml_v1 == stored profile_hash"
    severity_if_fail: critical
  - rule: classification_refined
    check: "0 units kind=unclassified residuales + clasificaciones confidence low revisadas"
    severity_if_fail: critical
  - rule: dependency_graph_nodes_in_inventory
    check: "architecture.yaml#dependency_graph.nodes ? inventory.yaml#modules"
    severity_if_fail: critical
  - rule: entrypoints_traceable
    check: "every project.yaml#entrypoints exists in inventory.yaml"
    severity_if_fail: critical
  - rule: pattern_verification_consistency
    check: "if pattern_confidence EXPLICITA ? entrypoints_verified == entrypoints_total AND ning�n entrypoint con inventory.size_lines > verification_depth_lines AND Brazo B ejecutado sobre todas las aristas de dependency_graph (o declarado N/A para el patr�n) � sin lectura truncada, sin aristas sin evaluar"
    severity_if_fail: critical
failure_gates:
  - core_unreadable
  - inventory_missing
  - prerequisites_stale                        # inventory corri� contra otro repo_hash
  - concurrent_invocation_detected
  - unsupported_stack                          # ning�n perfil + la cognici�n no resuelve un punto cr�tico
  - monorepo_detected
  - multi_framework_conflict
  - pattern_unresolved                         # M2 � ning�n patr�n = INFERIDA, architect no provey� custom
  - unclassified_unresolvable
  - canonical_project_id_invalid
  - atomic_write_failed
exhaustiveness_threshold: 1.00                 # unclassified resueltos + patr�n verificado contra TODOS los entrypoints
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
```

## Procedimiento

### Pre-fase � Sanity + Lock + Handoff

**P.0 � Header de ejecucion (CORE �13-HE). Primera instruccion � antes de cualquier
tool call.** Obtener `repo_root` con `git rev-parse --show-toplevel` (si falla:
`[no-git-repo]`). Renderizar inmediatamente:

```
====================================================
  NEXUS-DISCOVER  v1.18.0  |  Capa 2 - cognitiva
  proyecto : <basename(repo_root)>  |  run: iniciando
====================================================
```

**P.1 � CORE check. P.2 � Lock (CORE �13).**

**P.3 � Handoff de INVENTORY.** `pipeline.inventory.status == done`. Si no ? halt
`inventory_missing`. `inventory.yaml#repo_hash_at_update == git HEAD`. Mismatch ? halt
`prerequisites_stale`.

**P.4 � State-aware.** Si `pipeline.discover.status == done` y `last_run_hash == git
HEAD` ? skip a Report. Si `status == re_review_required` (marcado por SENTINEL, M5) ?
modo `re_profile`.

### Fase 1 � Consumir el inventario + Perfiles de stack

**1.1 � Cargar `inventory.yaml`.** �ndices: files_by_kind, modules, entrypoints,
unclassified. Leer `stack_profiles_applied[]` � lo que seleccion� INVENTORY.

**1.2 � Perfiles de stack (CORE �20).** DISCOVER confirma cognitivamente la selecci�n
mec�nica de INVENTORY (framework exacto, no solo lenguaje):

- **Un perfil** ? stack �nico, camino normal.
- **Varios perfiles** ? proyecto polyglot. NEXUS no aborta (CORE �20.4): modela todos.
  `inputs.scope_to_profile` puede acotar el modelado a uno; el `coverage_view.scope` lo
  declara (`full` / `<profile_id>_subset` / `polyglot`). Lo no modelado se registra con
  `modeled: false` � el n�mero nunca miente sobre lo que abarca.
- **`stack_profiles_applied: []`** (modo `unknown_stack`) ? degradaci�n cognitiva (CORE
  �20.5): DISCOVER identifica los conceptos del UOM por evidencia estructural, bajo el
  HVP � lo detectado queda `INFERIDA` / `HIPOTESIS`, nunca `EXPLICITA`.
  `inputs.stack_profile_override` permite al architect apuntar un perfil. Solo si la
  cognici�n no resuelve un punto cr�tico ? halt `unsupported_stack`.

**1.3 � Cargar manifiestos.** Los `discover_hints.dependency_manifests` de los perfiles
aplicados (`requirements.txt` / `pyproject.toml` / `Pipfile` para python, `package.json`
para node, �). Parse selectivo (dependencias + metadata). En `unknown_stack`, los
manifiestos se identifican por inspecci�n.

### Fase 2 � Identidad: stack + frameworks

**2.1 � language + version** (de manifiestos). **2.2 � package manager** (uv/poetry/pip/pipenv
por existencia de lockfile).

**2.3 � Frameworks.** Confirmar/refinar el/los perfil(es) seleccionado(s) por INVENTORY:
cross-referenciar deps del manifest con imports del inventario. `primary` = m�s imports
+ m�s entrypoints; `auxiliary` = el resto. El framework esperado lo declara el perfil
(campo `framework`); una discrepancia fuerte perfil-vs-evidencia se escala al architect.
En modo `unknown_stack`, si la detecci�n cognitiva no logra confirmar ning�n framework
ni resolver los puntos de entrada ? halt `unsupported_stack`. Dos frameworks mutuamente
excluyentes del mismo lenguaje con score similar ? halt `multi_framework_conflict`;
frameworks que coexisten leg�timamente ? modelar ambos.

**2.4 � Monorepo.** =2 sub-�rboles con manifiestos + entrypoints independientes ? halt
`monorepo_detected`.

### Fase 3 � Arquitectura: hip�tesis + verificaci�n EXHAUSTIVA

**3.1 � dependency_graph.** Nodes = m�dulos; edges = imports. Detectar ciclos (DFS).

**3.2 � Proponer patr�n** (enum `architectural_pattern`, CORE �21.2). Heur�sticas de
layout. Empate ? h�brido (`primary` + `secondary`). Si **ning�n patr�n alcanza
confidence = INFERIDA** ? halt `pattern_unresolved`: escalar al architect para
`custom_pattern_name` + descripci�n (M2), o confirmar `independent` expl�cito.

**3.3 � Verificaci�n EXHAUSTIVA.** El patr�n es una propiedad de TODO el grafo de
m�dulos, no solo de los entrypoints. La verificaci�n tiene dos brazos; ambos alimentan
el conteo de `mismatches`.

**Brazo A � entrypoints.** Por **cada** entrypoint del inventario: leer el **archivo
completo** del handler invocado. Los entrypoints son un conjunto acotado; leerlos
enteros no viola `no_re_scan` � ese l�mite proh�be re-enumerar el �rbol, no leer un
archivo a fondo. `verification_depth_lines` NO es el tama�o de lectura rutinario: es un
**tope de seguridad** para archivos extremos; si un entrypoint lo excede, su lectura
queda truncada y la verificaci�n lo trata como tal.

**Brazo B � grafo de dependencias.** Una violaci�n de capa puede vivir en un m�dulo que
ning�n entrypoint toca. Para patrones con regla de direcci�n de dependencia entre
grupos de m�dulos (`layered`, `hexagonal`, `stage_pipeline`, `service_oriented`,
`chassis_variations`): verificar **cada arista** del `dependency_graph` (Fase 3.1)
contra la direcci�n que el patr�n permite entre las `layers` ya identificadas; cada
arista que la viola es un `mismatch`. Para patrones sin regla de direcci�n
(`independent`, `event_driven`, `custom_pattern`): el Brazo B no aplica � anotarlo as�
en `verification`, con la raz�n. El Brazo B es an�lisis del grafo ya construido en
3.1 � no re-lee c�digo ni re-escanea el �rbol.

Registrar match/mismatch con evidencia. `total` = entrypoints verificados (A) +
aristas evaluadas (B). Confianza:
- `mismatches == 0` ? todos los entrypoints **le�dos completos** ? Brazo B ejecutado
  (o declarado N/A con raz�n) ? `EXPLICITA`.
- Si **cualquier** entrypoint se ley� truncado (su `size_lines` del inventario excede
  el tope) ? `pattern_confidence` m�ximo `INFERIDA`, nunca `EXPLICITA`: la verificaci�n
  no vio el archivo entero, as� que el c�digo no pudo ser la regla (CORE �4).
- Umbral `architecture_mismatch_tolerance` (default 0.10, configurable en
  `_state.yaml#discover_config`). Fundamento: hasta ~1 de cada 10 entrypoints en conflicto
  es ruido tolerable de heurística; por encima, el patrón deja de ser confiable.
- `mismatches / total < tolerance` → `INFERIDA` + anotaciones.
- `mismatches / total ≥ tolerance` → continuar como `INFERIDA` +
  `WARNING_ARCHITECTURE_LOW_CONFIDENCE` ruidoso. **NO halt** (ADR-020 §2.6: ante
  incertidumbre, degradar confianza, no abortar el modelado — el architect decide sobre
  un mapa explícitamente marcado low-confidence).

**3.4 � Pol�tica de ciclos (M3).** Si `cycles_detected != []` ? `primary_pattern ?
{layered, hexagonal, stage_pipeline}` ? bajar `pattern_confidence` un nivel.

**3.5 � patterns_detected (GoF).** Solo los evidentes en imports/clases. Inferir por
nombre ? NO se afirma.

### Fase 4 � Refinamiento de clasificaci�n + Profile

**4.1 � Refinamiento de clasificaci�n.** Pasada de revisi�n sobre la clasificaci�n
mec�nica de INVENTORY (no es "resolver un bucket de 68%" � ese bug se elimin�; ver
nexus-inventory Fase 2.2). Cubre tres casos:
**(a)** `unclassified` raro (archivos que INVENTORY no pudo leer) ? asignar `kind` con
confidence = INFERIDA, o ? `_pending_completion` si insoluble.
**(b)** Re-clasificar `file`-units que son scripts / migraciones / tooling de dev ?
`kind: support`.
**(c)** Re-validar las clasificaciones `classification_confidence: medium`/`low` de
INVENTORY (ej. handlers detectados solo por directorio, no por clase) � confirmar o
corregir el `kind` con evidencia.
Sin `unclassified` residual y sin clasificaci�n `low` sin revisar ? exit gate cumplido;
alg�n `unclassified` insoluble ? halt `unclassified_unresolvable`.

**4.2 � Dynamic dispatch suspicion (M1).** Escanear se�ales: las
`discover_hints.dynamic_dispatch_signals` de los perfiles aplicados (ej. `.use(` en
Express, `getattr(` / `importlib` en Python), m�s archivos en
`plugins/`/`extensions/`/`commands/registry/`, `[project.entry-points.*]`,
`__init_subclass__`, decoradores custom de registro. Llenar
`project_profile.dynamic_dispatch_suspicion` � input para MAP.

**4.3 � project_id can�nico.** `inputs.project_id_override` o
`sanitize(basename(repo_root))` regex `^[a-z0-9_]{3,50}$`. Inv�lido ? halt.

**4.4 � project_type + behavioral_patterns.** Derivar de entrypoints + frameworks.

**4.5 � Construir project_profile + profile_hash (M4).** Serializaci�n can�nica
(`canonical_yaml_v1`: keys ordenadas, indent 2, sin trailing whitespace). Hash SHA256
excluyendo l�neas `^profile_hash:`, `^last_updated:`, `^generated_at:`.

### Fase 5 � Self-audit + Write + Profile Review Session

**5.1 � Self-audit (CORE �2.1).** Cada claim con evidencia = nivel 5; lo que solo tiene
docs/comentarios ? `HIPOTESIS` en `_pending_verification`.

**5.1b � Scope exclusion proposals (CORE �10.8).** Derivar propuestas de exclusi�n a
partir del inventario y la clasificaci�n:
- M�dulos donde el 100% de units son `kind: support` o `kind: test`
- Directorios con se�al de generaci�n: `migrations/`, `proto/`, `dist/`, `gen/`, `*.pb.go`
- M�dulos con se�al de deprecated: `legacy/`, `deprecated/`, comentarios `# deprecated` en su `__init__`
- M�dulos de infraestructura pura: `scripts/`, `tools/`, `infra/`

Por cada propuesta: construir entry con `declared_by: discover_proposal`, `confirmed_at:
null`, `applies_to: all`. Lista vac�a es v�lida � "todo el proyecto est� en scope".
Las propuestas se incluyen en `project_profile.yaml#scope_exclusions[]` como secci�n
visible para el architect en la Profile Review Session.

**5.2 � Atomic write** a `.nexus_preview/{project,architecture,project_profile}.yaml`.

**5.3 � UPDATE del ledger.** Unclassified resueltos ? kind. M�dulos con estructura
clara ? `understanding: modeled_partial`.

**5.4 � _state.yaml** � `pipeline.discover.status = review_pending`,
`promotion_requests[]` append. Backup antes de modificar.

**5.5 � Log + engram. Liberar lock.**

**5.6 � STOP � Profile Review Session (M6).** Reportar los 3 shadow artifacts m�s el
resumen de scope exclusions propuestas (si las hay). El architect revisa:
- Stack, frameworks, patr�n arquitect�nico
- Scope exclusions propuestas: puede aceptar, rechazar o agregar custom

El architect responde una de tres: `approve` (promueve) � `reject_with_feedback "<texto>"`
(DISCOVER re-corre con feedback) � `request_changes [...]` (correcciones puntuales sin
re-correr, re-pausa para approval). Al `approve`: DISCOVER estampa las exclusiones
aceptadas con `declared_by: architect_confirmed`, `confirmed_at: <timestamp>`. Las
rechazadas se eliminan de `scope_exclusions[]`. **No auto-promueve, no auto-contin�a a MAP.**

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
                  scope_exclusions: [],   # [] = todo en scope (CORE �10.8); entradas con declared_by: architect_confirmed son efectivas
                  profile_integrity: {profile_hash, serialization_spec: canonical_yaml_v1, generated_by, generated_at}}
```

## Lo que DISCOVER NO hace

- No escanea el repo (INVENTORY) � `no_re_scan` lo garantiza.
- No traza flujos (EXTRACT) ni construye el grafo operacional (MAP).
- No infiere reglas de negocio (REGISTRY).
- No modifica c�digo. No escribe directo a `.nexus/` en first-run (Shadow Mode).
- No promueve. No ramifica por `domain_signals`.

## Tarjeta de Skill (CORE �22)

Al terminar � en cualquier outcome � DISCOVER rinde:

```
+- NEXUS-DISCOVER  �  outcome: <status> -------------------------+
� 1. �QU� HICE?   Identidad del proyecto: stack, frameworks,     �
�    patr�n arquitect�nico verificado, perfil.                   �
� 2. �C�MO S� QUE EST� BIEN?  (objective_check)                  �
�    ? profile_hash_reproducible      <hash> estable             �
�    ? classification_refined         0 unclassified residual    �
�    ? dependency_graph_in_inventory  nodes ? inventory          �
�    ? entrypoints_traceable          N/N en inventory           �
�    ? pattern_verification           M/M entrypoints, 0 mismatch�
� 3. �QU� NO S�?   claims HIPOTESIS � dynamic_dispatch_suspicion �
� 4. EVIDENCIA   project/architecture/project_profile.yaml       �
� 5. �QU� SIGUE?   Profile Review Session ? nexus-map            �
+-----------------------------------------------------------------+
```

## Compliance (CORE �18)

- [x] Rinde la Tarjeta de Skill al architect en todo outcome (CORE �22).
- [x] `nexus_core_version: 1.18.0` + cumple RULES.md.
- [x] `runtime_mode: cognitive` � Shadow Mode, escribe a `.nexus_preview/`.
- [x] Lock (CORE �13). Verificaci�n de hip�tesis estructural EXHAUSTIVA (CORE �2.1).
- [x] `architectural_pattern` usa exactamente el enum de CORE �21.2.
- [x] NEXUS-INV-006 � confirma perfiles de stack; polyglot sin aborto; degradaci�n cognitiva ante stack sin perfil (CORE �20).
- [x] Unclassified 100% resueltos o halt (NEXUS-PRINCIPLE-001).
- [x] Atomic write; `_state.yaml.backup`; Project Isolation; engram `project:<id>`.
