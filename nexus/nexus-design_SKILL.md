---
name: nexus-design
description: >
  NEXUS Capa K — diseñador de funciones nuevas. Responde "¿qué se necesita para construir
  esto, ya existe algo parecido, choca con lo que tengo, y qué patrón debe seguir?". Verifica
  la idea contra el conocimiento del sistema (operational_map, flows, BRs) como hipótesis a
  confirmar contra el código ANTES de proponer un plan. NO escribe código — produce un plan
  verificado que el architect aprueba y nexus-build construye. Es prospectiva (planea lo que
  NO existe), a diferencia del resto de NEXUS que es retrospectivo. Trigger con "/nexus-design",
  "quiero agregar X", "planea esta función nueva", "¿cómo encajaría Y en el sistema?",
  "diseña el feature Z". Requiere registry + operational_map.
---

# NEXUS-DESIGN v1.19.0 · Capa K — Diseño de Función Nueva

> **Comply with NEXUS-CORE v1.19.0** en `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

## Propósito

Una función nueva mal planeada duplica lo que ya existe, choca con una regla congelada, o
rompe un flujo sin que nadie lo vea hasta que está construida.

NEXUS-DESIGN es la pata prospectiva del framework: el resto analiza lo que YA existe
(retrospectivo); esta skill planea lo que NO existe todavía, pero anclada en el conocimiento
de lo existente para no diseñar en el vacío.

No construye. Produce un **plan verificado**: qué reusar, qué choca, qué patrón seguir, qué
impacto cross-flow. El architect decide; nexus-build construye.

Lección incorporada de la validación empírica (B2): el conocimiento del sistema (BRs, flows)
se usa como **hipótesis a confirmar contra el código**, no como verdad — una BR puede estar
desactualizada y anclar el diseño en un supuesto falso (§15.2, tratamiento M2).

## nexus_contract

```yaml
nexus_core_version: 1.19.0
skill_name: nexus-design
layer: K
runtime_mode: interactive
requires: [nexus-registry]            # Capa K: precondición real (registry + map) verificada en P.1
produces:
  - .nexus/designs/DESIGN-<YYYYMMDD>-NNN.yaml
inputs:
  request:    {required: true}        # descripción de la función nueva a diseñar
  scope_hint: {required: false}       # módulo/flujo donde el architect cree que cae
preconditions:                        # gates AUTO-ENFORCED — no por PREPARE
  - knowledge_base_present: true      # .nexus/registry + operational_map existen — gate P.1
registry_load_strategy:
  scoped_by_flow: true                # carga BRs/flows del área donde caería la función
scope_limits:
  no_code_modification: true          # design NUNCA escribe código (eso es build / fix)
  no_remediation_planning: true       # no ordena fixes existentes (eso es nexus-rpe)
  no_registry_modification: true      # no congela reglas (eso es nexus-registry)
  no_validation: true                 # no valida comportamiento (eso es validate / testing)
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

## Invocación

```
/nexus-design "agregar exportación de cartera a CSV"        # diseña esta función
/nexus-design "notificaciones por email" --scope cobranza   # con pista de dónde cae
```

---

## P.0 — Header de ejecución (CORE §13-HE)

**Primera instrucción, antes de cualquier tool call.** Obtener `repo_root` con
`git rev-parse --show-toplevel` (si falla: `[no-git-repo]`). Renderizar inmediatamente:

```
====================================================
  NEXUS-DESIGN  v1.19.0  |  Capa K - diseno de funcion nueva
  proyecto : <basename(repo_root)>  |  request: "<request>"
====================================================
```

Luego leer `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

## P.1 — Gate de conocimiento (precondición auto-enforced)

NEXUS no puede verificar una función nueva contra un sistema que no conoce.
- Si no existe `.nexus/registry` y `.nexus/operational_map` → halt `no_knowledge_base`
  ("corré /nexus-prepare primero; sin el modelo, diseñar sería a ciegas").
- Cargar el conocimiento del área indicada por `scope_hint` (o del sistema si no se da),
  bajo `registry_load_strategy: scoped_by_flow`.

## P.2 — Comprensión de la petición

Reformular la función pedida en términos del UOM (§1.1): ¿qué componentes, comportamientos y
flujos implicaría? Declarar qué se entendió y qué queda ambiguo. Si la petición es ambigua en
algo que cambia el diseño, preguntar al architect ANTES de seguir (no asumir).

## FASE 1 — Verificación contra lo existente (read-only)

### P.3 — ¿Ya existe algo parecido?

Buscar en inventory / operational_map / registry funciones, flujos o BRs que cubran total o
parcialmente lo pedido. Reportar:
- **Ya existe:** si algo equivalente ya está → decirlo y parar; quizá no hay nada que construir.
- **Existe parcial:** qué se puede reusar (función, patrón, módulo) en vez de duplicar.
- **No existe:** confirmado como función genuinamente nueva.

### P.4 — ¿Choca con algo?

Verificar conflictos contra el conocimiento congelado:
- ¿Contradice una BR congelada del registry? (citar BR + `file:line`).
- ¿Rompe o altera un flujo existente del operational_map?
- ¿Viola un invariante (§2 guardrails, NEXUS-INV-*)?
- **Cada conflicto se etiqueta [E]/[I]/[H]** (B2/M2): una BR es hipótesis hasta confirmarla
  contra el código actual. Si una BR parece chocar, verificar el código real antes de afirmar
  el conflicto — la BR puede estar stale (gana el código, → SENTINEL).

### P.5 — ¿Choca con una skill o capacidad ya existente?

(petición explícita del architect) Verificar que la función pedida no duplique algo que el
sistema ya hace por otra vía. Reportar solapamientos.

## FASE 2 — Diseño del plan

### P.6 — Patrón arquitectónico a seguir

Del discover / map, identificar el patrón del sistema (layered, chassis+variations, etc.) y
cómo la función nueva debe encajar en él para no introducir un estilo ajeno. Proponer dónde
vive (capa, módulo).

### P.7 — Blast-radius estimado

Qué flujos, módulos y BRs tocaría la función nueva. Estimación honesta etiquetada [I]/[H] (no
se puede medir con certeza algo que no existe aún). Marcar el alcance con el enum §21.1:
`flow_only | module | cross_module | system_wide`.

### P.8 — Plan verificado (el entregable)

Producir un plan que incluye: qué se reusa (P.3) y qué se construye nuevo · conflictos
detectados (P.4/P.5) y cómo el diseño los resuelve o evita · patrón y ubicación (P.6) ·
blast-radius y BRs/flows afectados (P.7) · supuestos abiertos, cada uno [E]/[I]/[H], con qué
los confirmaría · preguntas pendientes para el architect.

**Schema del DESIGN (contrato de handoff a nexus-build).** El plan se serializa con este
esquema fijo — nexus-build (P.2) re-verifica cada campo contra el código antes de construir, así
que la estructura es contrato, no prosa libre:

```yaml
design_id: DESIGN-<YYYYMMDD>-NNN
request: "<la función pedida, tal cual>"
status: draft | approved             # el architect lo pasa a approved; build exige approved
ya_existe: no | parcial | si         # si == si → no construir
reusar: [<componente / patrón / módulo a reusar en vez de duplicar>]
patron: "<patrón arquitectónico del sistema a seguir (layered, etc.)>"
ubicacion: "<capa / módulo / archivo donde vive la función nueva>"
conflictos:
  - id: "<BR-/INV-/I- id, o etiqueta>"
    regla: "<qué regla/flujo choca>"
    confianza: E | I | H             # BR = hipótesis hasta confrontarla contra el código (M2)
    severidad: flow_only | module | cross_module | system_wide
    verification_status: active | pending_verification   # de la BR; pending → ⚠ no validada
    resolucion: "<cómo el diseño lo evita o resuelve>"
blast_radius: flow_only | module | cross_module | system_wide   # §21.1
brs_flows_afectados: ["<BR-id / flow_slug>"]
supuestos_abiertos:
  - txt: "<supuesto que el plan asume>"
    confianza: E | I | H
    confirmar_con: architect | codigo | runtime
preguntas_architect: ["<pregunta pendiente que bloquea o ajusta el diseño>"]
generated_at: <timestamp>
```

### P.9 — Registro y entrega

Crear `.nexus/designs/` si no existe (igual que inventory crea `.nexus/` — no asumir el dir).
Guardar el plan en `.nexus/designs/DESIGN-<YYYYMMDD>-NNN.yaml` con el schema de P.8, atomic
write (CORE §17). **NO construye.** Entregar al architect con la Tarjeta. El plan es el input
de `nexus-build` si el architect lo pasa a `status: approved`.

## Phase C — Anti-confirmation bias (condicional, B2/M1)

NO por default. Corre SOLO si se disparan los Cognitive Risk Indicators del gate §2.5 (el
diseño toca algo `system_wide` · hay un conflicto de severidad alta · ó confianza baja en un
supuesto clave). Si corre:
- **C.1** Buscar activamente evidencia que debilite el plan — el reuso propuesto podría no
  aplicar, el conflicto detectado podría ser una BR stale (no un choque real).
- **C.2** Documentar al menos una alternativa de diseño (aunque sea para descartarla).
- **C.3** Si aparece evidencia que cambia el plan, revisarlo antes de entregar.

Si el gate NO dispara, Phase C no corre. Si corre y no cambia nada, declararlo ("Phase C
corrida, 0 cambios") en vez de presentarla como rigor (§2.6 anti-simulación).

---

## Lo que NEXUS-DESIGN NO hace

- No escribe ni modifica código — produce un plan; nexus-build (o nexus-fix) construye.
- No planea remediación de bugs existentes ni ordena fixes — eso es nexus-rpe.
- No congela reglas — eso es nexus-registry.
- No valida comportamiento — eso es nexus-validate / nexus-testing.
- No decide si se construye — entrega el plan; el architect decide.

---

## Tarjeta de Skill (CORE §22)

```
┌─ NEXUS-DESIGN  ·  outcome: <status> ──────────────────────────────┐
│ 1. ¿QUÉ HICE?   Verifiqué "<request>" contra el sistema y produje  │
│    un plan de construcción.                                        │
│ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?                                         │
│    ✓ verificado contra el código real, no solo contra BRs (M2)     │
│    ✓ conflictos etiquetados [E]/[I]/[H] — BR = hipótesis           │
│    ✓ reuso vs nuevo identificado — no duplica lo existente         │
│    ✓ blast-radius y patrón a seguir declarados                     │
│ 3. ¿QUÉ NO SÉ?   supuestos abiertos [H] a confirmar al construir   │
│ 4. EVIDENCIA   .nexus/designs/DESIGN-<id>.yaml                     │
│ 5. ¿QUÉ SIGUE?   architect decide → /nexus-build DESIGN-<id>       │
└───────────────────────────────────────────────────────────────────┘
```

## Compliance

- [x] `nexus_core_version: 1.19.0` + cumple RULES.md.
- [x] `layer: K`, `runtime_mode: interactive` — contrato §7.1 (requires/produces/inputs/preconditions).
- [x] P.0 renderiza el header de ejecución antes de P.1 (CORE §13-HE).
- [x] NO escribe código — invariante de frontera con nexus-build / nexus-fix.
- [x] BRs del registry consumidas como input bajo HVP, no verdad; el código gana si las contradice (M2, §15.2).
- [x] Afirmaciones con [E]/[I]/[H] (INV-003) — supuestos sin certeza nunca se presentan como hechos.
- [x] Rinde la Tarjeta de Skill al architect (CORE §22).
- [x] Project Isolation — opera sobre .nexus/ del proyecto activo (git rev-parse).
- [x] No toca registry/validate/rpe — fronteras declaradas en scope_limits.
- [x] deletion: propose_only · git_actions {commit: gated, push: forbidden} (NEXUS-INV-007).
