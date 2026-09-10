---
name: nexus-build
description: >
  NEXUS Capa K — constructor de funciones nuevas. Toma un DESIGN aprobado de nexus-design
  y construye el `cambio` (comportamiento que NO existia; reparar `defecto` es nexus-fix).
  Re-verifica el plan contra el codigo real antes de construir (B2); escribe SOLO en
  working-tree — commit/push son del architect. Trigger: "/nexus-build DESIGN-<id>",
  "construye este plan", "implementa el diseno". Requiere un DESIGN aprobado en
  .nexus/designs/.
---

# NEXUS-BUILD v1.29.0 · Capa K — Construcción de Función Nueva

> **Comply with NEXUS-CORE v1.29.0** en `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

## Propósito

`nexus-fix` se detiene ante una función nueva: su línea de alcance dice `cambio` (el
comportamiento deseado no existe) → halt `out_of_scope_cambio`. Ese hueco — construir lo
nuevo, no reparar lo roto — es lo que cubre NEXUS-BUILD (el ADR-014 que NEXUS tenía pendiente).

Construye SOLO desde un plan de `nexus-design` ya aprobado por el architect. No improvisa
features desde una petición cruda — eso saltaría la verificación contra lo existente que hace
design, y reintroduciría el riesgo de duplicar o chocar.

Lección incorporada de B2: al construir, **verifica contra el código real** (reproduce,
comprueba que lo que asume el plan es cierto en el código actual) — no construye sobre los
supuestos del plan sin confirmarlos. Las BRs y supuestos del DESIGN son hipótesis [I]/[H]
hasta que el código las confirma (§15.2 M2). El plan informa; el código manda.

## nexus_contract

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-build
layer: K
runtime_mode: interactive
requires: [nexus-design]              # solo construye desde un plan verificado
produces:
  - working-tree-changes            # unico artefacto: builds/ retirado 2026-08-26
inputs:
  design_id: {required: true}         # el DESIGN-<id> aprobado a construir
  confirm:   {required: false}        # pre-autoriza el gate de preview de P.3 (el architect ya revisó el DESIGN)
preconditions:                        # gates AUTO-ENFORCED — no por PREPARE
  - design_approved_present: true     # DESIGN-<id> existe en .nexus/designs/ — gate P.1
scope_limits:
  code_modification: {permitted: true, constraints: [from_approved_design_only, working_tree_only, no_commit, no_push, within_blast_radius]}
  no_defect_repair: true              # build hace `cambio`; reparar `defecto` es nexus-fix
  no_registry_modification: true      # no congela las BRs nuevas (eso es registry, después)
  no_validation: true                 # no valida lo construido (eso es validate / testing / code-review)
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

## Invocación

```
/nexus-build DESIGN-20260607-1                 # construye este plan aprobado
/nexus-build DESIGN-20260607-1 --confirm       # pre-autoriza el preview (architect ya revisó el DESIGN)
```

---

## P.0 — Header de ejecución (CORE §13-HE)

**Primera instrucción, antes de cualquier tool call.** Obtener `repo_root` con
`git rev-parse --show-toplevel` (si falla: `[sin git]`). Renderizar inmediatamente:

```
====================================================
  NEXUS-BUILD  v1.29.0  |  Capa K - construccion de funcion nueva
  proyecto : <basename(repo_root)>  |  design: <design_id>
====================================================
```

Luego leer `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

## P.1 — Gate de plan aprobado (precondición auto-enforced)

- Sin `design_id`, o el DESIGN no existe en `.nexus/designs/DESIGN-<id>.md` → halt `no_design`
  ("nexus-build solo construye desde un plan de nexus-design aprobado; corre /nexus-design primero").
- **Lectura del documento.** El DESIGN es un `.md` con **front-matter YAML** (`id`, `titulo`,
  `tipo`, `estado`, `severidad`, `alcance`, `actualizado`) y encabezados H2 fijos (§ Plantilla del
  DESIGN de nexus-design), en este orden: `## Decisiones`, `## Hallazgos`, `## Reproducción`, `## Requerimientos`,
  `## Andamiaje`, `## Camino actual`, `## Reuso`, `## Arquitectura y
  ubicación`, `## Alcance de archivos` (1.21.0), `## Conflictos`, `## Supuestos abiertos`. Localizar esas secciones; si faltan las
  estructurales (front-matter con `estado`, Arquitectura, Conflictos) → halt `design_malformed`
  con diagnóstico. Un DESIGN anterior a 1.29.1 trae `status:`/`blast_radius:` como líneas sueltas
  y `## Preguntas para el architect` al final: se leen igual, pero se avisa que está en el formato viejo.
- Leer `estado:` del front-matter (o la línea `status:` en el formato viejo). `estado != aprobado` → halt `design_not_approved` (build solo
  construye un plan que el architect selló). Si Requerimientos dice que la función ya existe
  (`ya_existe`) → halt `nothing_to_build`.
- Si `## Supuestos abiertos` tiene entradas `[H]` sin resolver → avisar al architect y pedir
  confirmación antes de construir sobre supuestos no confirmados.

## P.2 — Re-verificación del plan contra el código actual (B2/M3 — crítico)

El plan se hizo en un momento; el código pudo cambiar desde entonces. ANTES de construir, extraer
del documento sus **anclas** (los `file:line`, BR/AC/TC-IDs y flow-slugs citados inline en
`## Reuso` y `## Conflictos`) y recorrerlas contra el código real:
- **Reuso** → confirmar que cada componente/flow citado todavía existe y se comporta como el plan
  asume (re-citar `file:line`; line-drift esperado, los símbolos mandan).
- **Conflictos** → confirmar que cada conflicto sigue como se describió; toda entrada `[I]/[H]` o
  con `verification_status: pending_verification`, y todo `[code-finding]`, se **re-confronta
  contra el código** (no se hereda como verdad — §15.2 M2). Si el código la refuta, gana el código.
- **Supuestos** con `confirmar_con: codigo` → comprobarlos ahora (son baratos por diseño).
  `confirmar_con: runtime` → reproducir si es factible; si no, degradar a [I] y avisar.
- Si un supuesto o conflicto del plan resulta **falso** en el código actual → halt
  `plan_contradicted_by_code` y devolver al architect ("el plan asumía X, el código dice Y;
  reconsiderar el diseño en nexus-design"). No construir alrededor de un plan refutado.

Esto es la lección de B2: no construir sobre el modelo/plan sin confirmar que el código real
lo respalda. El plan informa; el código manda.

## P.2.5 — Pre-check del working-tree (Knowledge-First — no sobreescribir)

ANTES de escribir nada, `git status` de los archivos del scope del DESIGN (el `## Alcance de archivos` + los citados en `## Reuso` / `## Arquitectura y ubicación`). Knowledge-First (CORE §2.2):
build no re-hace ni pisa lo ya hecho.
- Si esos archivos **ya tienen el comportamiento del DESIGN** (el feature parece construido) →
  **halt `already_built`**: NO sobreescribir; ofrecer al architect **verificar lo existente**
  contra los anchors del DESIGN (correr P.4 sobre lo que ya hay) en vez de reconstruir.
- Si hay **cambios sin commitear** del architect en esos archivos → **gate explícito**: confirma
  "construí sobre mis cambios — el revert no será limpio", o se construye en un `git worktree`
  aparte (CORE §3.2: nunca `stash` sobre trabajo ajeno). No se procede con un aviso pasivo.
- Working-tree limpio en el scope → seguir.

## Phase C — Anti-confirmation bias (condicional, B2/M1) — antes de construir

Corre **antes de P.3**, NO por default. SOLO si se disparan los Cognitive Risk Indicators del
gate §2.5 (el cambio es `system_wide` · alta incertidumbre en la construcción). Si corre:
- **C.1** Buscar activamente evidencia de que el plan no se sostiene en el código real antes de
  construir (un supuesto [H] del DESIGN que el código refuta).
- **C.2** Documentar al menos una forma alternativa de construir la pieza (aunque sea para
  descartarla con evidencia del código).
- **C.3** Si aparece evidencia que invalida el plan, parar y volver al architect / a design.

Si el gate NO dispara, Phase C no corre. Si corre y no cambia nada, declararlo ("Phase C
corrida, 0 cambios") en vez de presentarla como rigor (§2.6 anti-simulación).

## P.3 — Construcción incremental (con preview antes de escribir)

**Preview — gate de contenido (CORE §11).** ANTES de tocar el working-tree, presentar al
architect el **plan de construcción concreto**: qué archivos se crean/modifican, qué se agrega
en cada uno, y cómo encaja en el patrón/ubicación del DESIGN (P.6). Esperar consentimiento:

```
¿Construyo?   [s] sí    [a] ajustar el plan    [n] no
```

`[a]` → el architect describe el ajuste; re-previsualizar (loop acotado, máx 3). Si el input
trae `confirm`/`--confirm`, el gate se resuelve sin preguntar (el architect ya autorizó el DESIGN).

**Construcción.** Con el consentimiento, escribir el código en working-tree, pieza por pieza:
- escribir SOLO en working-tree (nunca `git add`/commit/push — §3 invariante absoluto)
- respetar el patrón arquitectónico del sistema (no introducir un estilo ajeno)
- mantener el alcance del DESIGN; si se descubre que hace falta tocar algo fuera del
  blast-radius planeado → **PARAR** y avisar al architect (`scope_creep` no autorizado), no
  expandir en silencio.

## P.4 — Auto-verificación + check post-apply (diff ⊆ scope)

- ¿La función hace lo que el DESIGN pedía? Comprobar contra el código que se escribió.
- **Check post-apply (CORE §11 — duro, no soft).** Re-derivar el diff aplicado (`git diff` de
  los archivos tocados) y verificar que el **conjunto de archivos este contenido en `## Alcance de archivos` del DESIGN** (más los citados en `## Reuso`/`## Arquitectura`; DESIGN previo a 1.21.0 sin esa sección → derivar el set de esas dos secciones y avisar).
  Diff fuera de scope → **halt `built_diff_outside_scope` + revertir** (`git checkout` de los
  archivos tocados; limpio y total porque nada se commiteó) y volver al architect / a design. Es
  el único chequeo externo automático sobre el extremo más riesgoso (build modifica código fuera
  de los 5 mecanismos de §11).
- NO declarar "funciona" sin evidencia — si no se ejecutó/comprobó, decirlo: "construido, no
  verificado en runtime" (§2.6 garantía honesta: distinguir lo comprobado de lo supuesto).

## P.5 — Registro y handoff

`.nexus/builds/BUILD-<id>.yaml` quedó **retirado el 2026-08-26**: 8 archivos en disco y 0
lectores, ni por ruta ni por nombre. **No se escribe.**

**Consecuencia declarada, porque es real:** con esto BUILD queda sin artefacto durable —
su única salida es el working-tree. Nada operativo se rompe (el halt `already_built` de P.2
se decide **leyendo el código**, nunca este archivo), pero **el enlace auditable
DESIGN → construido desaparece y nada lo reemplaza**. Si el architect lo quiere de vuelta, lo
barato no es reabrir el archivo sino un campo `built_at`/`build_outcome` en el propio DESIGN,
que ya tiene lector.

El handoff de esta fase se rinde en la Tarjeta de Skill, con el mismo contenido que antes
iba al archivo:

```yaml
build_id: BUILD-<YYYYMMDD>-NNN
from_design: DESIGN-<id>             # su status debió ser `approved` (P.1)
outcome: built | already_built_verified | halted_outside_scope | plan_contradicted
files_touched: [...]                # working-tree, sin commit
within_blast_radius: true           # del check post-apply (P.4); false → hubo halt+revert
runtime_verified: false             # honesto (§2.6): si no se ejecutó, false
brs_nuevas_estimadas: <N>           # registry deberá congelarlas
anchors_reverificados: [...]        # del P.2 — file:line confirmados vs el código actual
generated_at: <timestamp>
```

NO valida (validate / testing / code-review) ni congela reglas nuevas (registry, después).
Marcar explícitamente: la función nueva probablemente introduce BRs nuevas que registry deberá
congelar, y drift que sentinel detectará. Entregar al architect con la Tarjeta + el handoff:
"construido; siguiente paso recomendado: /nexus-validate y /nexus-testing sobre el cambio; luego
/nexus-registry para congelar las reglas nuevas".

---

## Lo que NEXUS-BUILD NO hace

- No repara `defecto` (comportamiento existente y roto) — eso es nexus-fix.
- No construye sin un DESIGN aprobado — no improvisa features desde una petición cruda.
- No congela las BRs nuevas que introduce — eso es nexus-registry, después.
- No valida lo construido — eso es nexus-validate / nexus-testing / nexus-code-review.
- No commitea ni pushea — escribe en working-tree; firmar en git es acto del architect (§3, §18.1).

---

## Tarjeta de Skill (CORE §22)

```
┌─ NEXUS-BUILD  ·  outcome: <status> ──────────────────────────────────┐
│ 1. ¿QUÉ HICE?   Construí <design_id> en working-tree (tras preview). │
│ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?                                           │
│    ✓ no sobreescribí lo existente (pre-check working-tree, KF)       │
│    ✓ plan re-verificado vs código (B2/M3) · preview consentido       │
│    ✓ diff ⊆ scope (check post-apply) · revert si fuera de scope      │
│    ✓ runtime declarado honesto · es `cambio`, no `defecto`           │
│ 3. ¿QUÉ NO SÉ?   comportamiento no ejecutado · BRs sin congelar      │
│ 4. EVIDENCIA   .nexus/builds/BUILD-<id>.yaml · git diff              │
│ 5. ¿QUÉ SIGUE?   /nexus-validate + /nexus-testing → /nexus-registry  │
└──────────────────────────────────────────────────────────────────────┘
```

**Y la anexa** (CORE §22.2 regla 5): rendirla en la terminal no basta — lo que la skill
observó se pierde con el scroll. Al cerrar, en cualquier outcome:

```
python nexus/tools/bitacora.py append --skill nexus-build --outcome <outcome> --run-id <run_id> --archivo -
```

## Compliance

- [x] Anexa esa Tarjeta a `.nexus/bitacora.md` (CORE §22.2 regla 5).
- [x] `nexus_core_version: 1.29.0` + cumple RULES.md.
- [x] `layer: K`, `runtime_mode: interactive` — contrato §7.1 (requires/produces/inputs/preconditions).
- [x] P.0 renderiza el header de ejecución antes de P.1 (CORE §13-HE).
- [x] Construye SOLO desde un DESIGN aprobado — sin plan → halt `no_design`.
- [x] Construye `cambio`, NO repara `defecto` — frontera explícita con nexus-fix.
- [x] Re-verifica el plan contra el código real antes de construir (B2/M3); el código manda.
- [x] Pre-check del working-tree: no sobreescribe lo ya hecho (Knowledge-First §2.2; halt `already_built`).
- [x] Preview/gate antes de escribir + check post-apply (diff ⊆ scope) + revert en fallo (CORE §11).
- [x] Afirmaciones con [E]/[I]/[H] (INV-003); runtime no ejecutado se declara, no se simula (§2.6).
- [x] Escribe solo working-tree — no commit, no push (§3, §18.1).
- [x] No toca registry/validate — fronteras declaradas en scope_limits.
- [x] Rinde la Tarjeta de Skill al architect (CORE §22).
- [x] deletion: propose_only · git_actions {commit: gated, push: forbidden} (NEXUS-INV-007).
