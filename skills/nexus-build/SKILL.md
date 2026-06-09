---
name: nexus-build
description: >
  NEXUS Capa K — constructor de funciones nuevas. Toma un plan verificado de nexus-design y
  construye la función (un `cambio`: comportamiento que NO existía). Es la contraparte de
  nexus-fix, que solo repara `defecto` (comportamiento que existe y está mal) y hace halt
  out_of_scope_cambio ante una función nueva. Verifica contra el código real al construir, no
  solo contra el modelo (B2). Escribe en working-tree; el commit/push lo decide el architect.
  Trigger con "/nexus-build DESIGN-<id>", "construye este plan", "implementa el diseño",
  "build DESIGN-X". Requiere un DESIGN aprobado en .nexus/designs/.
---

# NEXUS-BUILD v1.20.0 · Capa K — Construcción de Función Nueva

> **Comply with NEXUS-CORE v1.20.0** en `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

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
nexus_core_version: 1.20.0
skill_name: nexus-build
layer: K
runtime_mode: interactive
requires: [nexus-design]              # solo construye desde un plan verificado
produces:
  - .nexus/builds/BUILD-<YYYYMMDD>-NNN.yaml
  - working-tree-changes
inputs:
  design_id: {required: true}         # el DESIGN-<id> aprobado a construir
  confirm:   {required: false}        # sella la construcción tras revisión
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
/nexus-build DESIGN-20260607-1 --confirm       # tras revisión, sella la construcción
```

---

## P.0 — Header de ejecución (CORE §13-HE)

**Primera instrucción, antes de cualquier tool call.** Obtener `repo_root` con
`git rev-parse --show-toplevel` (si falla: `[no-git-repo]`). Renderizar inmediatamente:

```
====================================================
  NEXUS-BUILD  v1.20.0  |  Capa K - construccion de funcion nueva
  proyecto : <basename(repo_root)>  |  design: <design_id>
====================================================
```

Luego leer `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

## P.1 — Gate de plan aprobado (precondición auto-enforced)

- Sin `design_id`, o el DESIGN no existe en `.nexus/designs/DESIGN-<id>.md` → halt `no_design`
  ("nexus-build solo construye desde un plan de nexus-design aprobado; corré /nexus-design primero").
- **Lectura del documento.** El DESIGN es un `.md` con encabezados H2 fijos (§ Plantilla del
  DESIGN de nexus-design): `## Requerimientos`, `## Andamiaje`, `## Reuso`, `## Arquitectura y
  ubicación`, `## Conflictos`, `## Supuestos abiertos`, `## Preguntas para el architect`, más una
  línea `status:` y `blast_radius:` en la cabecera. Localizar esas secciones; si faltan las
  estructurales (status, Arquitectura, Conflictos) → halt `design_malformed` con diagnóstico.
- Leer la línea `status:`. `status != approved` → halt `design_not_approved` (build solo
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

## P.3 — Construcción incremental

Construir la función siguiendo el patrón y la ubicación del DESIGN (P.6 de design). Por cada
pieza:
- escribir el código en working-tree (no commit — §3 invariante absoluto)
- respetar el patrón arquitectónico del sistema (no introducir un estilo ajeno)
- mantener el alcance del DESIGN; si se descubre que hace falta tocar algo fuera del
  blast-radius planeado → **PARAR** y avisar al architect (`scope_creep` no autorizado).

## P.4 — Auto-verificación de lo construido

- ¿La función hace lo que el DESIGN pedía? Comprobar contra el código que se escribió.
- ¿Se tocó solo lo que el blast-radius del DESIGN preveía? Reportar cualquier desvío.
- NO declarar "funciona" sin evidencia — si no se ejecutó/comprobó, decirlo: "construido, no
  verificado en runtime" (§2.6 garantía honesta: distinguir lo comprobado de lo supuesto).

## P.5 — Registro y handoff

- Guardar lo construido en `.nexus/builds/BUILD-<YYYYMMDD>-NNN.yaml`, vinculado al DESIGN.
- NO valida (eso es validate / testing / code-review) ni congela reglas nuevas (eso es
  registry, después). Marcar explícitamente: la función nueva probablemente introduce BRs
  nuevas que registry deberá congelar, y drift que sentinel detectará.
- Entregar al architect con la Tarjeta + el handoff: "construido; siguiente paso recomendado:
  /nexus-validate y /nexus-testing sobre el cambio; luego /nexus-registry para congelar las
  reglas nuevas".

## Phase C — Anti-confirmation bias (condicional, B2/M1)

NO por default. Corre SOLO si se disparan los Cognitive Risk Indicators del gate §2.5 (el
cambio es `system_wide` · alta incertidumbre en la construcción). Si corre:
- **C.1** Buscar activamente evidencia de que el plan no se sostiene en el código real antes
  de seguir construyendo (un supuesto [H] del DESIGN que el código refuta).
- **C.2** Documentar al menos una forma alternativa de construir la pieza (aunque sea para
  descartarla con evidencia del código).
- **C.3** Si aparece evidencia que invalida el plan, parar y volver al architect / a design.

Si el gate NO dispara, Phase C no corre. Si corre y no cambia nada, declararlo ("Phase C
corrida, 0 cambios") en vez de presentarla como rigor (§2.6 anti-simulación).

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
┌─ NEXUS-BUILD  ·  outcome: <status> ───────────────────────────────┐
│ 1. ¿QUÉ HICE?   Construí la función de <design_id> en working-tree.│
│ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?                                         │
│    ✓ plan re-verificado contra el código actual (B2/M3)            │
│    ✓ construido dentro del blast-radius del DESIGN                 │
│    ✓ runtime declarado honestamente (sí / NO ejecutado)           │
│    ✓ es `cambio`, no `defecto` — frontera con nexus-fix            │
│ 3. ¿QUÉ NO SÉ?   comportamiento no ejecutado · BRs nuevas sin congelar│
│ 4. EVIDENCIA   .nexus/builds/BUILD-<id>.yaml · git diff (working-tree)│
│ 5. ¿QUÉ SIGUE?   /nexus-validate + /nexus-testing → /nexus-registry │
└───────────────────────────────────────────────────────────────────┘
```

## Compliance

- [x] `nexus_core_version: 1.20.0` + cumple RULES.md.
- [x] `layer: K`, `runtime_mode: interactive` — contrato §7.1 (requires/produces/inputs/preconditions).
- [x] P.0 renderiza el header de ejecución antes de P.1 (CORE §13-HE).
- [x] Construye SOLO desde un DESIGN aprobado — sin plan → halt `no_design`.
- [x] Construye `cambio`, NO repara `defecto` — frontera explícita con nexus-fix.
- [x] Re-verifica el plan contra el código real antes de construir (B2/M3); el código manda.
- [x] Afirmaciones con [E]/[I]/[H] (INV-003); runtime no ejecutado se declara, no se simula (§2.6).
- [x] Escribe solo working-tree — no commit, no push (§3, §18.1).
- [x] No toca registry/validate — fronteras declaradas en scope_limits.
- [x] Rinde la Tarjeta de Skill al architect (CORE §22).
- [x] deletion: propose_only · git_actions {commit: gated, push: forbidden} (NEXUS-INV-007).
