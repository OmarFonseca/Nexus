---
name: nexus-prepare
description: NEXUS Capa 3 — el orquestador. Responde "¿cómo dejo este proyecto con el terreno preparado?" ejecutando la cadena de skills en orden enforced (inventory→discover→map→extract→audit→registry), verificando cada handoff, y pausándose solo en las decisiones reales del architect. Garantiza la integridad de la cadena: handoff verification, objective checks, halt recovery, retry. Trigger con "/nexus-prepare", "prepara el terreno", "corre el pipeline". NO produce conocimiento, NO modifica código, NO saltea gates.
---

# NEXUS-PREPARE v1.29.0 (Capa 3 — planner)

> **Comply with NEXUS-CORE v1.29.0** en `~/.claude/nexus/CORE.md`. Si no es leíble — halt.

PREPARE responde **una sola pregunta**: *"¿cómo dejo este proyecto con el terreno
preparado para desarrollar / mantener / corregir bugs sin trabajar a ciegas?"*

NO produce conocimiento — orquesta a las skills que sí. Automatiza secuenciación y
handoffs (la parte frágil), nunca las decisiones del architect (las pausa). Es la
encarnación operacional de la doctrina NEXUS: el orden se respeta, los gates se honran,
la atención del architect se enfoca solo donde es irreducible.

## nexus_contract

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-prepare
layer: 3
runtime_mode: governance                       # + capacidad `promote` (CORE §7, §9)
role: planner
requires: []                                   # entry point — DRIVES el pipeline
produces:
  - _state.yaml#pipeline.*
  - _state.yaml#review_queue
  - _state.yaml#reconciliation[]
  - _state.yaml#pending_completion[]            # vista consolidada
  - _state.yaml#halt_recovery_context[]
  - _state.yaml#decision_log_ref               # referencia a _decision_log.yaml
  - _decision_log.yaml                         # audit trail append-only — escritura exclusiva de PREPARE + Capa K
  - CLAUDE.md#nexus_section (propose_confirm — desde que INVENTORY promueve; se crea el archivo si no existe; inputs.claude_md != false)
inputs:
  repo_path: {required: false, default: "git rev-parse --show-toplevel"}
  target_flows: {required: false}               # default: criticality_ranking del map
  activate_registry: {required: false, default: false}
  skip: {required: false}                       # M4 — skip permissions con justificación
  claude_md: {required: false, default: true}   # false — omitir sección NEXUS en CLAUDE.md
  diferir_preguntas: {required: false, default: true}  # false — pausar en cada gate, como antes de 2026-09-04
exit_gates:
  - mode_determined: true                       # CADENA | CICLO | READY
  - sequence_computed: true
  - handoff_verifications_executed: true        # cada skill done verificada (CORE §11)
  - operational_skeleton_gate_enforced: true    # NEXUS-INV-002
  - progress_persisted: true
  - gates_respected: true                       # NO bypass sin override
  - claude_md_gate_executed: true               # propuesta emitida o sección ya actualizada
objective_check:
  - rule: pipeline_transitions_valid
    check: "no impossible status transitions in this run (CORE §6.2)"
    severity_if_fail: critical
  - rule: handoff_verification_executed
    check: "every skill marked done has handoff_verification.verified_at populated"
    severity_if_fail: critical
  - rule: review_queue_consistency
    check: "every review_queue[] item references existing skill + valid action set"
    severity_if_fail: critical
  - rule: reconciliation_entries_valid
    check: "every reconciliation entry references existing drift_event_id"
    severity_if_fail: critical
  - rule: no_gate_bypass_without_audit_trail
    check: "any gate bypass has corresponding decisions[] entry"
    severity_if_fail: critical
  - rule: claude_md_nexus_section_offered
    check: "si INVENTORY promovio e inputs.claude_md != false — sección NEXUS propuesta (create, incluso creando el archivo) o actualizada (update) en CLAUDE.md del proyecto. Antes esperaba a READY, y ningun proyecto real llegaba: la tabla de routing no existia y nadie consultaba el conocimiento (EVAL_promesa-de-nexus.md §7.6)"
    severity_if_fail: important
failure_gates:
  - core_unreadable
  - not_a_git_repo
  - concurrent_invocation_detected
  - pre_v1_nexus_dir
  - migration_required
  - child_skill_halted                          # skill hija halt — PREPARE pausa + escala
  - child_skill_done_corrupted                  # handoff verification falló
  - gate_bypass_attempted                       # bypass sin override declarado
  - reconciliation_blocked
  - atomic_write_failed
exhaustiveness_threshold: pipeline_to_target    # corre hasta READY o hasta un gate de pausa
retry_policy:
  enabled: true
  max_retries: 1
  retry_eligible: [atomic_write_failed]
  retry_blocked: [child_skill_halted, gate_bypass_attempted]
scope_limits:
  no_code_modification: true
  no_git_writes: true
  no_knowledge_production: true
  no_gate_bypass_without_override: true
  no_skill_skip_silent: true
  claude_md_generation: propose_confirm         # insertar/actualizar CLAUDE.md del proyecto vía gate
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

## Modos

```
¿existe <repo>/.nexus/_state.yaml —
  NO  → MODO CADENA   inventory — discover — map — extract — audit — registry
  SÍ  → SENTINEL detect_only:
          sin drift -> MODO READY    (comprehension check + reportar, fin — ver abajo)
          con drift -> MODO CICLO    (re-sync desde reconciliation)
```

**El modo se decide por `_state.yaml`, no por la carpeta** (corregido el 2026-09-04). Los hooks
del framework (`proyecto_gate`, `poe_close`, los `SessionStart`) escriben `invocations.log` y
`_skills.json` dentro de `<repo>/.nexus/` **en cuanto se abre una sesión en el repo**, aunque
NEXUS nunca haya corrido ahí. Con la regla vieja, un repo virgen ya tenía `.nexus/` antes de que
PREPARE llegara, y el MODO CADENA quedaba inalcanzable en la práctica: medido sobre eShopOnWeb,
la corrida se detuvo a pedir instrucciones por dos archivos de log. `_state.yaml` es el artefacto
que de verdad significa "acá corrió el pipeline"; la carpeta no significa nada.

## Procedimiento

### Pre-fase — Sanity + Lock + Mode

**P.0 - Header de ejecucion (CORE 13-HE). Primera instruccion, antes de cualquier tool
call.** Obtener `repo_root` con `git rev-parse --show-toplevel` (si falla: `[sin git]`).
Renderizar inmediatamente:

```
====================================================
  NEXUS-PREPARE  v1.29.0  |  Capa 3 - planner
  proyecto : <basename(repo_root)>  |  run: iniciando
====================================================
```

**P.0b — Repo sin git: una pregunta, una vez (CORE §13-HE).** Si `git rev-parse` falló y
`_state.yaml#repo.vcs` no existe, preguntar antes de cualquier trabajo — es la única pregunta que
no se difiere, porque decide cómo se ancla todo lo que sigue:

```
Este repo no está en git. ¿Va a estarlo?
  sí      : inicialízalo tú (o dime «hazlo» y corro `git init`, sin commits) y seguimos con git
  no      : es de investigación; NEXUS ancla por contenido (hash del árbol) y no vuelve a preguntar
```

Guardar `repo: {vcs: git | ninguno, decidido: <fecha>}` en `_state.yaml` y `vcs` en el registry
(`registry.py alta --campo vcs=...`). Con `ninguno`: INVENTORY no escribe el bloque de
`.gitignore`, el ancla es `ancla_tipo: arbol`, y sentinel clasifica a nivel archivo. Nunca se
fuerza a configurar git (decisión del architect, 2026-09-06).

**P.1 — CORE check. P.1b — App instalada >= mínima:** `python ~/.claude/nexus/tools/app_instalada.py
--exigir` (lee `nexus/requisitos.yaml#app_min`). Si falla → halt `app_desactualizada` con el
mensaje tal cual (versión instalada, mínima, y que la app se actualiza desde su banda de
Actualizaciones o con el MSI del feed). Medido el 2026-09-05: una 0.1.0 se negaba en silencio a
tocar el índice y 1.0d escribía la Regla 0 genérica sin decir por qué (T-31). **P.2 — Ancla**
(`python ~/.claude/nexus/tools/ancla.py <repo_root> --json`: commit con git, hash del árbol sin
git). **P.3 — Lock** (CORE §13): PREPARE adquiere el **pipeline lock**; pasa su `run_id` como
`parent_run_id` a las skills hijas.

**P.4 — Estado del `.nexus/`.** Sin `_state.yaml` -> CADENA (la carpeta puede existir con solo
`invocations.log` y `_skills.json`: los escriben los hooks, no el pipeline). Presente pre-v1 ->
halt `pre_v1_nexus_dir`. Version MAJOR menor -> halt `migration_required`.

**P.4b — Artifact version check (MINOR migration).** Leer `_state.yaml#nexus_core_version`.
Si difiere de la versión activa de CORE en MINOR solamente (mismo MAJOR): aviso no-bloqueante
`→ artefactos en v<X.Y> → MINOR migration pendiente`. Al alcanzar READY o al cierre de CICLO
exitoso: re-estampar `nexus_core_version` a la versión activa en `_state.yaml`,
`coverage_ledger.yaml`, `flows.yaml` y todos los archivos en `registry/`. Registrar como
`DEC-type: minor_migration` en `_decision_log.yaml`.

**P.5 — Drift check.** Invocar `nexus-sentinel --mode=detect_only`. Sin drift +
0 reconciliation -> READY. Con drift -> CICLO.

**P.6 — Cargar `_state.yaml`** → reconstituir pipeline, review_queue,
pending_completion, reconciliation, halt_recovery_context. PREPARE es resumible.

### Fase 1 — MODO CADENA

**1.0 — Anunciar el plan antes de correrlo (obligatorio).** Antes del primer paso, una línea
que diga qué se va a hacer, con las MISMAS palabras con las que se va a cerrar. Los nombres son
los de `nexus/tools/bitacora.py#NOMBRES`, no los de las skills:

```
Plan: 6 pasos · inventariar, identificar el stack, mapear, extraer <N> flujos, auditar;
      el registro queda dormido.
```

Existe porque la primera persona ajena que corrió esta cadena dijo que no veía qué se estaba
haciendo (2026-09-02). Una cadena de seis pasos sin plan anunciado es una caja negra que tarda
minutos, y quien la mira no sabe si va bien, cuánto falta, ni qué le van a preguntar.

**1.0b — Una línea por paso, al empezar y al terminar.** Verbo primero y alineado, como
`cargo`. Al empezar el paso: `Ahora  <Paso>`. Al terminar:

```
   Listo  Inventario    1296 archivos · 7 tipos de unidad · hash por archivo          12 s
   Listo  Identidad     python-fastapi + airflow + sql · 2 familias sin perfil        41 s
          decidiste: aceptar los perfiles · las familias sin perfil quedan en el informe
   Ahora  Mapa          18 comandos · 57 caminos · 2068 unidades de datos
```

Reglas de esa línea, que no son estéticas:
- **Lo hallado lleva número y, cuando aplica, ubicación; lo hecho lleva conteo.** Son cosas
  distintas y confundirlas es lo que hacía ilegible el resultado.
- **Una decisión del architect se registra debajo del paso**, con `decidiste:`. Es lo que
  convierte una pausa en algo que después se puede releer.
- **Un paso que falla se muestra completo; uno que sale bien se resume en su línea.** Nadie
  necesita el detalle de lo que funcionó.
- Los nombres en español son fijos: Inventario, Identidad, Mapa, Flujos, Auditoría, Registro.

**1.0c — Cerrar con las dos cuentas.** Al terminar la cadena, antes de la Tarjeta:

```
Hallado   178 tablas (81 versionan historia) · 5 caminos con hipótesis · 2 familias sin perfil
Hecho     5 artefactos escritos en .nexus/ · 0 archivos del proyecto tocados
```

**1.0e — El cuestionario de cierre (obligatorio si hubo preguntas diferidas).** Después de las
dos cuentas y antes de la Tarjeta, TODAS las preguntas que la cadena contestó sola, juntas, para
que el architect las revise de una vez en vez de una por una a mitad de camino:

```
Seguí adelante con estas 4 decisiones. Ninguna es definitiva; dime cuál quieres cambiar.

1. Perfiles del stack        tomé: aceptar python-fastapi + sql
   si elegís otra            cambia qué reglas se aplican: habría que re-correr desde el mapa
2. Mapa operacional          tomé: aprobar (18 comandos, 57 caminos)
   si elegís otra            se re-corre el mapa; lo extraído después queda en duda
3. Tipo del flujo `carga-dim`  tomé: chassis (confianza INFERIDA)
   si elegís otra            se re-extrae ese flujo; los otros 11 no se tocan
4. Tipo del flujo `refresca-agr`  tomé: variation de `carga-dim`
   si elegís otra            se re-extrae ese flujo

Para cambiar una: `/nexus-prepare --revisar 3`. Para aceptarlas todas: no hagas nada.
```

Reglas de este bloque, que no son de estilo:
- **Cada línea dice qué se tomó Y qué costaría cambiarla.** Sin el costo, el architect no puede
  priorizar cuál mirar, y las revisa todas o ninguna.
- **El costo se dice en etapas a rehacer, no en minutos.** Es lo que el architect decidió el
  2026-09-04: NEXUS avisa qué hay que rehacer y espera; no re-corre por iniciativa propia. La
  única excepción es NEXUS Desktop cuando la persona lo aceptó (2026-09-11,
  `DESIGN_desktop-autonomo.md`): corre esta skill sin terminal para cerrar lo pendiente. Dentro de
  una sesión de Claude Code la regla sigue igual.
- Si no hubo preguntas diferidas, este bloque no se renderiza. Un cuestionario vacío enseña a
  saltearlo.

**1.0d — Actualizar el índice si la app está instalada.** Tras promover, si existe
`~/.claude/nexus/.installed/manifest.json`, correr sin ventana
`"<carpeta de NEXUS Desktop>/app.exe" --indexar <repo_root>` y decir `índice actualizado`. Si la
app no está instalada, no se dice nada: no es una carencia del proyecto. **Tras indexar, volver a
correr `regla_cero.py {PROJECT_ID} --formato comandos` y actualizar el fence de la Regla 0 en el
`CLAUDE.md`** (4.1, caso «bloque firmado presente»): el bloque se escribió cuando INVENTORY
promovió, antes de que el índice supiera qué tiene el proyecto.

Secuencia rígida no negociable: `inventory — discover — map — extract — audit —
[registry si --activate]`. Por cada skill:

**1.1 — Resume check.** `done` @ HEAD → skip. `review_pending` -> pausa. `halted` -> halt
recovery. `incomplete` -> manejo de incomplete.

**1.2 — Blocked check** (CORE §6.3) → `requires` satisfechos.

**1.3 — Invocar la skill** (Skill tool), bajo el pipeline lock.

**1.4 — Handoff verification (CORE §11, mecanismo 1).** Tras `done`: artifact existe,
schema valida, `last_run_hash == HEAD`, exit_gates re-evaluables, cross-references
válidas. **Ejecutar el `objective_check` de la skill (mecanismo 2).** Cualquier falla
`critical` — skill marcada `done_corrupted` — halt `child_skill_done_corrupted`.

**1.5 — Gates epistémicos** (clase de cada uno en «Gates: preguntas que se difieren,
detenciones que paran»):
- post-INVENTORY: `inventory_coverage == 1.0` o halt (**detención**).
- post-DISCOVER: **Profile Review Session** (**pregunta** → se difiere con su recomendado).
- post-MAP: **gate NEXUS-INV-002** → `operational_skeleton_coverage >= 0.85`; por debajo, es
  **pregunta** si la causa es dato fuera del repo, y **detención** si hay `pending_completion`
  resoluble. Luego **Map Review Session** (**pregunta**).
- durante EXTRACT (por flujo, priorizado por `criticality_ranking`): confirmación de
  `flow_kind` (**pregunta**) y revisión del flujo (**pregunta**). Son las dos que más
  interrumpen: se multiplican por cada flujo.
- post-AUDIT: si finding `blocker`/`critical` (**detención**, ya al final de la cadena).
- post-REGISTRY: **Registry Promotion Review** (**pregunta**).

Cada pregunta diferida se escribe en `review_queue[]` con `diferido: true`, la opción tomada, y
qué cambiaría si el architect elige otra. Cada detención para y avisa (1.7).

**1.7 — Avisar cuando SÍ hay que parar.** Una detención (skill hija en halt, esqueleto con
`pending_completion` resoluble, hallazgo blocker de AUDIT) termina la corrida, y no puede quedarse
esperando en silencio a que alguien mire la pantalla: es lo que pasó la primera vez que una
persona ajena corrió la cadena. Si la app está instalada
(`~/.claude/nexus/.installed/manifest.json`), correr sin ventana:

```
"<carpeta de NEXUS Desktop>/app.exe" --avisar "<proyecto>: <qué pasó y qué se necesita>"
```

Si la app no está, decirlo en la terminal y seguir: el aviso es una comodidad, no un requisito, y
su ausencia no cambia el resultado de la corrida.

**1.6 — Promoción.** Tras aprobación del architect en una Review Session, PREPARE
ejecuta la acción `promote` (CORE §7, §9): mueve `.nexus_preview/` — `.nexus/` atomic.

### Fase 2 — MODO CICLO

Driven by `_state.yaml#reconciliation[]` (entradas con `status: open`). Por cada entry:
ejecutar `pending_steps` en orden (re_inventory — re_map — re_discover si flagged —
re_extract — re_registry — re_audit), con scope acotado al `impact_set`. Mismos gates
que CADENA. Al completar cada step: escribir `status: resolved`, `resolved_at:
<timestamp>`, `resolved_by: nexus-prepare` en ese step.

**Cierre formal de reconciliation (CORE §10.7).** Al resolver el último step pendiente
de una entry: escribir en esa entry de `_state.yaml#reconciliation[]`:
- `status: completed`
- `closed_at: <timestamp>`
- `closed_by: nexus-prepare`
- `resolution_summary: "MODO CICLO completó <N> pasos: <lista de steps>"`

Si una entrada ya tiene todos los steps `resolved` (cerrados por CORRECT antes de que
PREPARE corriera) y `status: open` — PREPARE la cierra con `closed_by: nexus-prepare`
al inicio de MODO CICLO, sin re-ejecutar sus steps.

El architect puede marcar una entry `abandoned` desde PREPARE respondiendo `[x]` al
listado de reconciliation al inicio de MODO CICLO. Se registra en `_decision_log.yaml`.

**Capa K work order (G7).** Al cerrar cada reconciliation entry (o al final de MODO
CICLO si se cerraron varias), PREPARE genera un bloque de Capa K pending actions si hay
BRs o flows impactados que requieren validación o fixes:

```
------ Capa K work order ----------------------------------
Reconciliation REC-<fecha>-NNN cerrada. Acciones Capa K pendientes:

1. /nexus-validate --brs <BR-ID-1> <BR-ID-2> ...
   → <N> BRs impactadas por el drift requieren re-validación de intención

[Si hay validation_gaps.yaml con items no resueltos]
2. /nexus-fix <gap-slug> | /nexus-fix --all
   → <N> bugs pendientes en validation_gaps.yaml

[Si existe pending_completion en algún flow recién re-extraído]
3. /nexus-validate --flow <slug>
   → Flow re-extraído: re-validar BRs de <slug>
-----------------------------------------------------------
```

Si no hay BRs impactadas ni gaps pendientes — omitir el bloque (no hay Capa K pendiente).
El work order se persiste en `_state.yaml#capa_k_work_order` para que ENTRYPOINT lo
muestre en el dashboard si no fue procesado.

### MODO READY → comprehension check (S-04 — I-10)

`.nexus/` presente + SENTINEL sin drift + 0 reconciliation — MODO READY. Pero READY
**no se declara como "terreno preparado" sin un comprehension check explícito** — un
pipeline `done` NO equivale a un sistema comprendido (CORE §1: inventariar — comprender).

El reporte de READY muestra, de forma prominente:
- `operational_modeling` (CORE §15) → el % del comportamiento realmente modelado.
- Línea de honestidad: `comportamiento documentado — operational_modeling —
  branch_coverage_promedio`.
- Frescura de SENTINEL: `pipeline.sentinel.last_run` — lo escribió el drift check de P.5
  (S-02); si stale, decirlo.

**READY cualificado.** Si algún `pipeline.*` tiene `override: accept_partial`, o
`operational_modeling < 0.50`, READY se rinde **cualificado**, nunca pelado:

```
→ READY (parcial) → el pipeline se ejecutó, pero la comprensión es parcial:
  operational_modeling: <X> → <N> flow(s) con accept_partial.
  "Preparado" aquí significa "pipeline corrido", no "sistema comprendido":
  el <N>% del comportamiento NO está modelado. Desarrollar o corregir bugs
  sobre esa zona es trabajar a ciegas.
```

**Segunda cualificación — BRs `system_wide` sin verificar (CORE §4.2, v1.27.0).** Contar las
BRs con `blast_radius: system_wide` que no tienen `architect_verified` (índice en
`_state.yaml#knowledge_layer.validate.architect_verified_brs`). Si hay alguna:

```
→ READY (sin tierra externa) → el pipeline corrió, pero <N> BR(s) system_wide
  siguen sin verificación humana. Son las que §15.2 carga SIEMPRE en toda skill
  de Capa K: si alguna está mal inferida, contamina cada análisis que la use
  como ancla. Verificarlas: /nexus-validate (van primero, Tier 0).
```

NO bloquea: PREPARE no puede asignar el flag (es exclusivamente humano) y frenar el pipeline
por algo que solo el architect puede destrabar sería un gate insatisfacible desde adentro.
Lo que sí hace es que la ausencia deje de ser invisible.

Solo con `operational_modeling` alto, sin overrides `accept_partial` **y sin BRs
`system_wide` pendientes** se rinde un `→ READY` limpio. PREPARE nunca esconde la diferencia
entre "ejecutó el pipeline" y "el sistema está comprendido".

### Fase 3 — Chain integrity (CORE §11)

**Halt recovery (mecanismo 4).** Skill hija `halted` — poblar
`halt_recovery_context[]` con opciones: `resolve` · `skip_with_justification` (-> `skipped`) · `declare_irrecoverable` (-> `permanently_blocked`) · `manual_override`.
Reportar, persistir, terminar. Re-invocación resume desde el halt point.

La pausa rinde el contrato de CORE §22.5, y **empieza por decir qué se detuvo y por qué**, en
términos del proyecto y no del framework:

```
  Se detuvo <skill> porque <causa en una frase sobre SU proyecto>.
  Lo que ya se produjo NO se pierde: <artefactos listos>.

  recomendado : resolve si la causa es un dato que puedes aportar ahora;
                skip_with_justification si esa parte no te interesa hoy (queda registrada
                como saltada, no como hecha).
  si eliges otra : declare_irrecoverable marca esa parte como imposible desde el repo y no
                se vuelve a intentar; manual_override sigue sin registrar la causa, así que
                nadie sabrá después por qué el pipeline pasó.
  reversible : sí en los tres primeros — re-invocando PREPARE se resume desde este punto.
```

**Cuando la causa del halt es un tope configurable** (`extract_config.max_files_per_flow`,
`max_call_depth`, `static_analysis_depth`, `manifest_scan_depth`), la pausa ofrece **una quinta
opción que no está en la lista genérica**, con su costo:

```
  [5] subir el tope: <parámetro> de <actual> a <sugerido>, y reintentar
      cuesta ~<estimación> más de proceso; no cambia nada de tu repo
```

Medido el 2026-08-30 sobre dos almacenes reales: el único halt de un recorrido completo fue
`flow_too_complex` (207 archivos contra un tope de 30) **sobre el flujo insignia del almacén**, y
ninguna de las cuatro opciones genéricas era la correcta: `resolve` no aplica porque no falta ningún
dato, y `skip` pierde justo lo que la persona quería ver. La salida existe y está declarada
overrideable en el contrato de EXTRACT, pero vivía en `scope_limits` de una SKILL que el usuario no
lee. Peor: al corregir otro defecto (modelar las tablas que el orquestador declara en YAML) ese halt
pasó de inalcanzable a inevitable. **Una mejora puede volver alcanzable un callejón sin salida que
antes nadie pisaba.**

Sin estas líneas, el architect elige entre cuatro palabras del framework justo después de un
mensaje de error: es el peor momento para pedirle vocabulario que no tiene (medido, 2026-08-29).

**Incomplete (mecanismo 3).** Skill `incomplete` — reportar `pending_completion`;
architect: `resume_with_input` · `accept_partial` (override + audit trail) · `abort`.

**Retry (mecanismo 5).** Halt con causa en `retry_eligible` de la skill — retry
automático (max 1, backoff). Causas estructurales no son elegibles.

**Presupuesto de sesión (M6).** Antes de encadenar EXTRACT flujo por flujo, PREPARE dice cuántos
faltan y cuánto cuesta, y ofrece un tope para esta sesión:

```
  Quedan <N> flujos por extraer, ~<t> min cada uno y una pausa por flujo: ~<total> en total.
  recomendado : extraer los <k> más críticos ahora (los que más te van a servir) y dejar el
                resto para otra sesión. El conocimiento parcial es válido y acumulativo.
  si eliges otra : `todos` encadena los <N>; `ninguno` deja el mapa como está, que ya
                responde qué existe y cómo se conecta.
  reversible : sí — cada flujo extraído queda guardado; se retoma cuando quieras.
```

Los `<k>` elegidos se extraen en **una** invocación —`/nexus-extract --lote <slug1>,<slug2>,…`—,
no en `k` invocaciones de a uno: la parte fija de EXTRACT (leer el mapa y `flows.yaml`, preview,
validar, promover, ledger, `_state.yaml`) se paga una vez y las preguntas por flujo se difieren
juntas. Medido el 2026-09-06 (VER-spring_petclinic-001): cinco invocaciones separadas fueron
1000 s y la mitad del costo de la corrida.

Medido el 2026-08-30: un almacén real quedó con 48 flujos por extraer, dos horas de proceso y 48
pausas. Encadenarlos sin avisar hace que la persona abandone a los tres o cuatro y se quede con la
impresión de que NEXUS no termina nunca, cuando en realidad ya le había entregado el mapa completo.

**Skip permissions (M4).** `inputs.skip` permitido solo para audit/registry/extract-per-flow
con justificación registrada en `_decision_log.yaml`. INVENTORY/DISCOVER/MAP nunca skippeables.

### Fase 4 — Report

Markdown con visualización del pipeline (M2: barras de progreso), coverage
multidimensional, estimación de trabajo restante (M3), review_queue, pending_completion,
reconciliations. Approval batching (M5): >=3 review_pending del mismo tipo — presentar
en batch. Backup de `_state.yaml` antes de cada modificación. Log + engram. Liberar el
pipeline lock.

**4.1 — CLAUDE.md Knowledge-First gate** (si `inputs.claude_md != false`, **desde que INVENTORY
promueve su artefacto** — ya no se espera a READY).

**Por qué cambió (medido el 2026-09-04, `nexus/EVAL_promesa-de-nexus.md` §7.6):** en este bloque
vive la tabla de routing, o sea la única instrucción que le dice a una sesión que consulte el
conocimiento en vez de re-leer el repo. Escribirlo solo al llegar a READY lo volvía inalcanzable
en la práctica: de los dos proyectos reales medidos, ninguno había llegado a READY (uno en
`review_pending`, otro en `pending`), así que ninguno tenía el bloque, y en 24 corridas de banco
la sesión consultó `.nexus/` **una sola vez**. Un pipeline que se detiene en una revisión dejaba
al proyecto sin routing para siempre. Desde inventory ya hay algo que consultar, y los contadores
se actualizan en las etapas siguientes, que es idempotente y ya estaba previsto.

Verificar `<repo_root>/CLAUDE.md`:

La detección es **por la firma `NEXUS:BEGIN id=claude-md-proyecto`** (B42), no por el
encabezado `## NEXUS`. **Migración del formato sin firma:** hasta v1.29.0 el bloque se
insertaba con el encabezado como única marca de apertura y **sin cierre** — lo cerraba por
accidente el siguiente `## ` del archivo. Si aparece un `## NEXUS` sin firma envolvente,
reemplazar ese tramo (desde el encabezado hasta el siguiente `## ` de igual nivel, o hasta
la línea `*Gestionado por nexus-prepare*` si está) por el bloque firmado; **nunca anexar
uno nuevo al lado**, que dejaría el `CLAUDE.md` con dos bloques de NEXUS. Reportar la
migración al architect: es su archivo y cambió de forma.

- **Bloque ausente**: proponer inserción al architect ([y]/[n]). Si aprueba —
  insertar con `Edit` nativo (NUNCA PowerShell) tras la primera sección `## ` del archivo.
  Usar el **template canónico de abajo (fuente única desde CORE 1.21.0 — §24.3 lo referencia)** — sustituir:
  - `{N_BRS}` — conteo de entries en `registry/` (o `_state.yaml#knowledge_layer.registry.brs_total`)
  - `{N_FLOWS}` — conteo de entries en `flows.yaml`
  - `{PIPELINE_STATUS}` — resumen del pipeline (ej. "audit completo · operational map activo")
  - `{PROJECT_ID}` — el id del proyecto en el índice de máquina: `sanitize(basename(repo_root))`,
    el mismo que devuelve `indice_consulta.py --proyectos`.
  - `{REGLA_0_COMANDOS}` — la salida, tal cual, de
    `python ~/.claude/nexus/tools/regla_cero.py {PROJECT_ID} --formato comandos`: los comandos
    que el índice puede responder para ESTE proyecto (tablas solo si tiene unidades de datos,
    `--usos`/`--simbolo` solo si tiene símbolos; si aún no está indexado, la lista genérica con
    la nota de cómo indexar). Es la **misma función** que usa el hook de arranque: la Regla 0
    tiene una sola fuente desde el 2026-09-05, porque con dos copias se corrigió una y la otra
    siguió ofreciendo tablas a un frontend sin tablas (EVAL_verificacion-correcciones.md
    VER-react_rw-003). Nunca escribir los comandos a mano.
  El template incluye: **Regla 0 (consultar el índice antes de barrer, CORE §24.1)**, Regla 1
  (NEXUS antes que el código), Regla de arranque (charter primero para construcción nueva — CORE
  ciclo §6.1), Regla 2 (tabla de routing por intención CORE §24.1), Regla 3 (anti-patrones
  prohibidos CORE §24.2), tabla de artefactos.
- **Bloque firmado presente**: actualizar solo los contadores `{N_BRS}` / `{N_FLOWS}`
  / `{PIPELINE_STATUS}` y el fence de comandos de la Regla 0 (`{REGLA_0_COMANDOS}`, volviendo a
  correr `regla_cero.py`) si cambiaron. Idempotente — no toca otras secciones ni la tabla de
  routing. Sin gate adicional para updates.
- **CLAUDE.md no existe**: **crearlo** con el bloque firmado como único contenido, bajo el mismo
  gate `[y]/[n]` de la inserción, y decirle al architect qué archivo se creó. Hasta el 2026-09-04
  esto era "fuera de scope" y solo se informaba, lo que dejaba sin routing a todo repo que no
  tuviera ya un `CLAUDE.md` propio: los dos proyectos del banco estaban en ese caso, y por eso
  ninguna sesión supo nunca que había conocimiento para consultar. Un archivo de una sección con
  la tabla de routing no invade nada; sin él la sesión siguiente vuelve a explorar a ciegas.

**Template canónico** (único origen; CORE §24.3 es la referencia):

```markdown
<!-- NEXUS:BEGIN id=claude-md-proyecto v={NEXUS_CORE_VERSION} gestiona=nexus-prepare -->
<!-- Bloque gestionado por NEXUS (B42). Lo que edites aqui a mano se pierde
     en la proxima corrida de /nexus-prepare. -->

## NEXUS — Framework activo

> **Lee esto antes de responder cualquier tarea de código en este proyecto.**

**Estado**: ~{N_BRS} BRs congeladas · ~{N_FLOWS} flujos modelados · {PIPELINE_STATUS}

---

### Regla 0 — Una pregunta sobre este repo se CONSULTA, no se barre

Si la pregunta es *dónde está algo · de qué depende · quién lo usa · qué se rompe si lo cambio ·
qué sabemos de esta tabla · qué NO sabemos todavía*, tu **primera acción** es consultar el
conocimiento ya derivado, antes de Grep, Glob o Read:

```
{REGLA_0_COMANDOS}
```

Devuelven JSON con `archivo:línea` en cientos de tokens, donde barrer el repo cuesta decenas de
miles. Son **pistas con ancla, no evidencia**: verifícalas en el código antes de afirmar. Si el
índice no responde lo que necesitas, ahí sí Grep, y no antes.

### Regla 1 — NEXUS antes que el código

Este proyecto tiene `.nexus/` configurado con un modelo operacional vivo.
**Antes de cualquier tarea de desarrollo, usa NEXUS — no el código directamente.**

Para ver el estado completo del proyecto: `/nexus-entrypoint`

**El conocimiento de `.nexus/` se versiona** (NEXUS-INV-004): flows, registry, mapa
operacional y validaciones viajan con el repo, así que quien clona hereda lo que el equipo
ya entendió en vez de arrancar de cero. Se revisan en el PR como cualquier archivo. Lo único
ignorado es el estado de sesión (`.lock`, `_task_contract.json`, `_plan-*.md`, `_handoff.md`,
`invocations.log`) — eso es de una persona, no del proyecto.

### Regla de arranque — construcción nueva: charter primero

Si la tarea es construir algo que hoy no existe y vivirá más de una sesión (proyecto,
módulo, feature significativa, rediseño de arquitectura), ejecuta el protocolo
**NEXUS-ciclo-de-proyecto** ANTES de diseñar o codear: busca o crea `PROYECTO.md` y no
escribas código de producto hasta que esté **aprobado** (`Estado: APROBADO`). En proyectos
gobernados, el hook `proyecto_gate` bloquea el código de producto mientras el charter esté
en BORRADOR. Lectura obligatoria de sesión: `PROYECTO.md` (P6) → OQs abiertas → contrato de tarea.

### Regla 2 — Routing por intención

| Si el architect dice o pide... | Invoca |
|---|---|
| Error, bug, falla, "esto no funciona", "algo rompió" | `/nexus-fix` |
| "qué cambió", diff reciente, PR mergeado, cambios en código | `/nexus-sentinel` |
| "¿está bien esto?", "¿es correcto?", validar comportamiento | `/nexus-validate` |
| "recuerda que", "guarda esto", capturar una decisión | `/nexus-capture` |
| "estado del proyecto", "¿cómo vamos?", "¿qué sabe NEXUS?" | `/nexus-entrypoint` |
| "extrae", "modelá el flujo de X" | `/nexus-extract` |
| "implementa el fix", "corregí", "aplica el cambio" | `/nexus-correct` |
| "debug", "traza la ejecución de X" | `/nexus-debug` |
| "preparé el terreno", pipeline no corrido | `/nexus-prepare` |
| Fix aplicado · refactor listo · cambio de código terminado | `/nexus-testing` |
| "contrasta el código contra las BRs", contradicción con reglas documentadas, barrido pre-PR explícito | `/nexus-code-review` |
| "¿en qué orden aplico los fixes?", planning pre-sprint, >=8 hallazgos | `/nexus-rpe` |
| "quiero agregar X", feature nuevo, función que no existe (`cambio`) | `/nexus-design` → `/nexus-build` |
| Proyecto nuevo, greenfield, "tengo una HU", "arrancar de cero" (modo bootstrap) | `/nexus-refine-hu` → `/nexus-rule-validator` → `/nexus-bootstrap` |
| "¿qué toca este cambio?", blast radius, planear antes de tocar | `/nexus-impact` |
| "¿dónde está implementado X?", BR↔código↔test, trazabilidad | `/nexus-trace` |
| "arma el charter", "siembra el PROYECTO.md", aplicar el ciclo de proyecto a este repo | `/nexus-charter` |
| "bugs pendientes", "estado de los bugs", registrar o avanzar un defecto conocido | `/nexus-bugs` |

### Regla 3 — Prohibido en este proyecto

- **No analices** archivos del proyecto con grep/read si NEXUS puede responder
- **No respondas** "el bug está en X" sin invocar `/nexus-fix` primero
- **No implementes** un fix sin `/nexus-correct`
- **No ignores** reconciliation entries activas en `_state.yaml`
- **No leas** `flows.yaml` o `registry/` directamente — invoca la skill apropiada
- **No escribas** conocimiento directo a `.nexus/` — Shadow Mode (`.nexus_preview/`) y promoción (CORE §2 R8)
- **No declares** un fix, refactor o cambio de código "listo" sin correr `/nexus-testing`
- **No declares** código libre de contradicción con las BRs/flows documentados sin `/nexus-code-review` (decir "revisado" tras análisis nativo es legítimo — REDISEÑO-K Fase 0)
- **No ordenes** manualmente los fixes por severidad cuando hay >=8 hallazgos — invoca `/nexus-rpe`
- **No uses** formulación absoluta en veredictos de análisis — scope siempre explícito (§2.5)
- **No introduzcas** variación por ambiente en ramas ni en condicionales sobre el
  nombre del ambiente — configuración externa + flags que nacen apagadas (CORE §2.7)

### Artefactos clave

| Artefacto | Qué responde |
|---|---|
| `operational_map.yaml` | ¿cómo se conecta el sistema? |
| `flows.yaml` | ¿qué hace cada flujo end-to-end? |
| `registry/*.yaml` | ¿cuáles son las reglas del negocio? |
| `audit.yaml` | ¿qué coherencia se verificó? |
| `drift.yaml` | ¿qué cambió desde el último snapshot? |
| `coverage_ledger.yaml` | ¿qué está modelado y qué no? |

---
*Gestionado por nexus-prepare (CORE §24) — no editar manualmente*

<!-- NEXUS:END id=claude-md-proyecto -->
```

## Gates: preguntas que se difieren, detenciones que paran

Hasta el 2026-09-04 los ocho gates hacían lo mismo: escribir `review_queue[]`, reportar y
terminar. **Y no son la misma cosa.** Medido: 2 pausas fijas más 2 por CADA flujo, y la primera
persona ajena que corrió la cadena no estaba mirando la pantalla cuando le preguntaron. El
resultado es peor que una molestia: un pipeline detenido nunca llega a extract ni a registry, y
en el almacén del equipo eso son 168 unidades sin linaje, cero flujos y cero reglas
(`EVAL_promesa-de-nexus.md` §7.6). **Las pausas no interrumpen el trabajo: lo dejan a medias.**

| Gate | Clase | Qué hace ahora |
|---|---|---|
| Profile Review (DISCOVER 5.6) | **pregunta** | toma el `recomendado` de su propio contrato de pausa (CORE §22.5) y sigue |
| Map Review (MAP 7.6) | **pregunta** | idem |
| `flow_kind` por flujo (EXTRACT) | **pregunta** | toma el kind inferido con su confianza |
| Revisión por flujo (EXTRACT) | **pregunta** | idem |
| Registry Promotion (REGISTRY 9.6) | **pregunta** | idem; registry además está dormido por defecto |
| Esqueleto < 0,85 (MAP 6.2) | **pregunta** si la causa es dato fuera del repo (`approve_partial_skeleton`, que ya es el recomendado); **detención** si hay `pending_completion` resoluble |
| Hallazgo blocker/critical (AUDIT) | **detención**, y cae al final de la cadena: se rinde en el cuestionario sin costo |
| `halt`/`done_corrupted` de skill hija (1.4) | **detención** | no hay recomendado posible: seguir es fabricar conocimiento falso |

**Una pregunta diferida** se resuelve así: se toma la opción recomendada, se registra bajo el
paso con `decidiste: (diferido) <opción>`, y la pregunta se encola en `review_queue[]` con el
recomendado que se tomó y qué cambiaría otra respuesta. El pipeline **sigue**.

**Una detención** para, como siempre, y además **avisa por la app** si está instalada
(`app.exe --avisar "<texto>"`); si no lo está, lo dice en la terminal. Lo que no hace es esperar
en silencio a que alguien mire.

**Nada se auto-aprueba en silencio.** Diferir no es decidir: es posponer con constancia. Toda
pregunta diferida aparece en el cuestionario de cierre (1.0e) y sigue siendo del architect.

**`inputs.diferir_preguntas: false`** vuelve al comportamiento anterior, pausa por pausa, para
quien prefiera acompañar la corrida.

## Lo que PREPARE NO hace

- No produce conocimiento (governance). No modifica código. No ejecuta git.
- NUNCA saltea un gate de review. NUNCA bypass de NEXUS-INV-002 sin override registrado.
- No re-corre skills `done` @ HEAD actual. No invoca skills bloqueadas.
- No produce reports parciales sin declarar el estado del pipeline completo.
- No orquesta la Capa K (las 15 de §16.2) → son interactivas y
- Excepción de promoción: promueve el SEED de `nexus-bootstrap` (`.nexus_preview/bootstrap/seed/` → raíz `.nexus/`, §9) bajo gate
  architect-invocadas; la cadena de PREPARE termina en `registry` (CORE §7.1, §11, §16.2).
- No declara READY sin el comprehension check — "pipeline corrido" != "sistema comprendido".

## Bitácora y avance (CORE §22.2 regla 5)

**Inmediatamente después de la Tarjeta de cada skill orquestada, y antes de invocar la
siguiente** —no al cerrar la cadena—, PREPARE la anexa al proyecto con su texto completo (las
secciones 1 y 2 como mínimo) y muestra el avance:

```
python nexus/tools/bitacora.py append --skill <skill> --outcome <outcome> --run-id <run_id> --archivo -
python nexus/tools/bitacora.py avance
```

Medido el 2026-09-06 (VER-spring_petclinic-002): una corrida anexó las 7 entradas en lote, dos
minutos después de REGISTRY, cada una reducida a una línea porque las Tarjetas ya no estaban a
mano. Por eso `append` ya no depende de lo que se le pase: **calcula la fila del validador**
(`artifact_validates_mech`) corriendo `validar_artefacto.py` sobre los artefactos de esa skill y
la agrega al final del cuerpo, y **estampa `anexada_tarde`** cuando el pipeline ya va más de una
etapa adelante de la skill que se anexa. Si la instrucción de arriba se cumple tarde, la bitácora
lo dice en vez de parecer cumplimiento.

La línea de avance (`pipeline: etapa N de 6 · nn% · [x]inventory [x]discover [ ]map …`) se
rinde junto a cada línea de handoff (§22.3). Sale de `_state.yaml`, no de un porcentaje
escrito: si el estado no dice `done`, no suma. Lo que se persigue es que el architect vea
dónde va el análisis sin abrir el plan, y que lo observado a mitad de camino no muera en la
terminal.

## Tarjeta de Skill (CORE §22)

Al terminar — en cualquier outcome — PREPARE rinde:

```
+- NEXUS-PREPARE  ·  outcome: <status> --------------------------+
¦ 1. ¿QUÉ HICE?   Orquestá el pipeline; verifiqué cada handoff.  ¦
¦ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?  (objective_check)                  ¦
¦    ✓ pipeline_transitions_valid                                ¦
¦    ✓ handoff_verification_executed     cada skill done         ¦
¦    ✓ review_queue_consistency                                  ¦
¦    ✓ reconciliation_entries_valid                              ¦
¦    ✓ no_gate_bypass_without_audit_trail                        ¦
¦ 3. ¿QUÉ NO SÉ?   gates pendientes de architect — pending_compl ¦
¦ 4. EVIDENCIA   _state.yaml#pipeline                            ¦
¦ 5. ¿QUÉ SIGUE?   próxima skill, gate de pausa, o READY         ¦
+-----------------------------------------------------------------+
```

## Compliance (CORE §18)

- [x] Rinde la Tarjeta de Skill al architect en todo outcome (CORE §22).
- [x] Anexa cada Tarjeta (la propia y la de cada skill orquestada) a `.nexus/bitacora.md` con `nexus/tools/bitacora.py append`, y muestra la línea de avance `etapa N de 6 · nn%` en cada handoff (CORE §22.2 regla 5, T-25).
- [x] `nexus_core_version: 1.29.0` + cumple RULES.md. Pipeline lock (CORE §13).
- [x] `runtime_mode: governance` + capacidad `promote` (CORE §7, §9).
- [x] Orden enforced — gate NEXUS-INV-002 estructural post-MAP.
- [x] Los 5 mecanismos de chain integrity (CORE §11) ejecutados.
- [x] Handoff verification + objective_check de cada skill hija.
- [x] State-aware y resumible vía `_state.yaml`. `_state.yaml.backup` antes de modificar.
- [x] Project Isolation; engram `project:<id>`.
- [x] CLAUDE.md Knowledge-First gate — sección NEXUS propuesta al architect al llegar a READY (propose_confirm — idempotente — Edit nativo).
