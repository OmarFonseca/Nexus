---
name: nexus-charter
description: NEXUS Capa K — detecta el contexto del proyecto y siembra el PROYECTO.md (el charter del nivel PROYECTO, protocolo NEXUS-ciclo-de-proyecto). Responde "¿cómo aplico el ciclo de proyecto a ESTE repo?" detectando el modo (greenfield · avanzado con .nexus/ · avanzado sin .nexus/) y generando un PROYECTO.md en BORRADOR pre-llenado con lo que NEXUS YA sabe (tecnologías de discover, arquitectura de map, flujos de extract), dejando lo que solo el architect sabe (necesidad, éxito, opciones, riesgos, actores) como [OQ]/[PROPUESTA]. Arma el gate proyecto_gate (aparece con el archivo) y verifica que los hooks estén cableados. NO duplica discover/map/extract/bootstrap: los LEE o DELEGA. Trigger con "/nexus-charter", "siembra el PROYECTO.md", "aplica el ciclo de proyecto acá", "arma el charter", "detecta y aplica el protocolo de proyecto". Escribe SOLO PROYECTO.md en la raíz (no código, no .nexus/). NO aprueba el charter — eso es el architect (Estado: APROBADO).
---

# NEXUS-CHARTER v1.29.0 · Capa K — Siembra del charter PROYECTO.md

> **Comply with NEXUS-CORE v1.29.0** en `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

CHARTER responde: *"¿cómo aplico el nivel PROYECTO (protocolo `NEXUS-ciclo-de-proyecto`) a
ESTE repo, sea nuevo o ya avanzado?"* — detectando el contexto y sembrando un `PROYECTO.md`
en BORRADOR, pre-llenado con lo que NEXUS ya sabe y con el resto marcado como incógnita
para el architect. Es la puerta de entrada al charter; el `proyecto_gate` (hook) se arma
solo con la presencia del archivo.

**Anti-duplicación (CORE R-02):** CHARTER **no re-deriva** conocimiento. En un repo avanzado
LEE los artefactos de `discover`/`map`/`extract`; en greenfield DELEGA el SEED de `.nexus/`
en el eje bootstrap (`refine-hu`→`rule-validator`→`bootstrap`). El charter es la capa de
**gobernanza** (por qué/qué/éxito/riesgos + P6 vivo), complementaria a esos, no un reemplazo.

## nexus_contract (Capa K — CORE §7.1)

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-charter
layer: K
runtime_mode: interactive          # detecta + siembra el charter; architect aprueba
requires: []                       # funciona en cualquier repo; LEE .nexus/ si existe
produces:
  - PROYECTO.md                     # en la raiz del repo, Estado: BORRADOR (shadow del nivel PROYECTO)
inputs:
  hu: {required: false}             # historia de usuario para pre-llenar P1/P2/P3 en greenfield
  overwrite: {required: false, default: false}   # si ya existe PROYECTO.md, no pisar sin esto
preconditions: []                  # sin precondicion dura: sirve para greenfield y avanzado
scope_limits:
  no_code_modification: true        # NUNCA escribe codigo de producto
  writes: [PROYECTO.md]             # unico artefacto que produce, en la raiz (no .nexus/)
  no_canonical_write: true          # no escribe .nexus/ (eso es del pipeline/bootstrap)
  no_charter_approval: true         # NO pone Estado: APROBADO — eso es autoridad del architect
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

Capa K §7.1: NO declara `objective_check`/`exit_gates`. Integridad = detección correcta del
modo + verificación del architect + Tarjeta §22.

## Procedimiento

### P.0 — Header de ejecución (CORE §13-HE). Primera instrucción, antes de cualquier tool call.

```
====================================================
  NEXUS-CHARTER  v1.29.0  |  Capa K - siembra del charter
  proyecto : <basename(repo_root)>  |  run: iniciando
====================================================
```

### Pre-fase
**P.1** CORE check (session-cache §13 P.1). **P.2** resolver `repo_root` (git top-level o cwd).

### Fase 1 — Detección de modo
Determinar UNO, en este orden:
1. **`PROYECTO.md` ya existe** en la raíz → NO pisar. Mostrar su Estado + P6 y ofrecer:
   actualizar P6/contadores, o re-sembrar con `overwrite:true`. Fin.
2. **Greenfield** (sin código de producto, o solo scaffolding) → modo **BOOTSTRAP-DELEGADO**.
   *"Solo scaffolding" es JUICIO, no umbral —* a diferencia del modo DERIVADO, que se decide
   por existencia de archivos. Enumerar por comando qué hay (no de memoria), declarar la
   lectura y **confirmarla con el architect antes de seguir**: elegir mal acá manda el
   proyecto por el eje greenfield completo (refine-hu→rule-validator→bootstrap) cuando
   quizá solo hacía falta el modo MÍNIMO.
3. **Avanzado CON conocimiento** (`.nexus/` con `discover`+`map` hechos: existen
   `project.yaml`/`architecture.yaml`/`operational_map.yaml`) → modo **DERIVADO**.
4. **Avanzado SIN conocimiento** (hay código pero no `.nexus/` o pipeline incompleto) → modo
   **MÍNIMO** + recomendación de correr `/nexus-prepare` para enriquecer luego.

### Fase 2 — Pre-llenado según modo (leer, no re-derivar)
Las 8 secciones del charter (CORE ciclo §3). **Regla:** lo que NEXUS sabe → `[PROPUESTA]`
con su fuente (`file:line` o artefacto); lo que es **intent** del architect → `[OQ]`.

- **DERIVADO:** de `project.yaml`/`project_profile.yaml` → **P4 Tecnologías** (stack, frameworks).
  De `architecture.yaml`/`operational_map.yaml` → resumen de arquitectura y componentes
  (insumo de **P5 Construcción**). De `flows.yaml` → flujos existentes (contexto de P5).
  **P1 Necesidad · P2 Éxito · P3 Opciones · P7 Riesgos · P8 Actores → `[OQ]`** (intent que
  NEXUS no tiene — no inventar).
- **BOOTSTRAP-DELEGADO:** si hay `hu`, pre-llenar P1/P2/P3 desde ella marcadas `[PROPUESTA]`.
  **Recomendar explícitamente** el eje bootstrap (`/nexus-refine-hu` → `/nexus-rule-validator`
  → `/nexus-bootstrap`) para el SEED de `.nexus/` — el charter NO lo reemplaza.
- **MÍNIMO:** todas las secciones como `[OQ]`; recomendar `/nexus-prepare` para que un futuro
  `/nexus-charter` pueda derivar P4/P5.

Toda sección queda respondida, `[PROPUESTA]` con fuente, o `[OQ]` — **prohibido vacío**
(CORE ciclo §3). P6 se inicializa con la fase 1 y el primer siguiente-paso.

### Fase 3 — Escribir el charter + verificar el gate
1. Escribir `PROYECTO.md` en la **raíz** del repo con `Estado: [BORRADOR|APROBADO]` (BORRADOR
   sin aprobar es el **shadow** del nivel PROYECTO; `APROBADO` es la promoción — analogía R-08).
   Plantilla: CORE ciclo §4. **NO** poner `APROBADO` (autoridad del architect).
2. Verificar hooks cableados (`settings.json`): `proyecto_gate.py` (PreToolUse) y
   `proyecto_sessionstart.py` (SessionStart). Si faltan → indicar:
   `python ~/.claude/hooks/install/install.py` (+ reiniciar sesión).
3. Tarjeta §22 con el modo detectado, qué se pre-llenó, qué quedó `[OQ]`, y el próximo paso
   (el architect completa los `[OQ]` y pone `Estado: APROBADO`).

## Lo que CHARTER NO hace
- NO escribe código ni `.nexus/`. Solo `PROYECTO.md` en la raíz.
- NO aprueba el charter (`Estado: APROBADO` es del architect) ni saltea el gate.
- NO re-deriva arquitectura/flujos: los LEE de discover/map/extract. En greenfield DELEGA el
  seed en bootstrap — no compite con el eje.
- NO inventa intent: P1/P2/P3/P7/P8 sin evidencia quedan `[OQ]`, no rellenados de fantasía.

## Tarjeta de Skill (CORE §22)

```
┌─ NEXUS-CHARTER  ·  outcome: <status>  ·  <run_id> ────────────┐
│ 1. ¿QUÉ HICE?   Sembré PROYECTO.md (BORRADOR) en modo <modo>. │
│ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?                                    │
│    modo detectado: <greenfield|derivado|minimo|ya-existe>     │
│    pre-llenado de: <artefactos leidos> · gate armado (archivo)│
│    hooks cableados: proyecto_gate <si/no> · sessionstart <s/n>│
│ 3. ¿QUÉ NO SÉ / QUÉ ES [OQ]?                                  │
│    secciones intent sin evidencia: <lista P1/P2/P3/P7/P8...>  │
│ 4. EVIDENCIA   <repo_root>/PROYECTO.md                        │
│ 5. ¿QUÉ SIGUE?   architect: completar [OQ] + Estado: APROBADO │
│    (greenfield: correr el eje bootstrap para el .nexus/)      │
└───────────────────────────────────────────────────────────────┘
```

**Y la anexa** (CORE §22.2 regla 5): rendirla en la terminal no basta — lo que la skill
observó se pierde con el scroll. Al cerrar, en cualquier outcome:

```
python nexus/tools/bitacora.py append --skill nexus-charter --outcome <outcome> --run-id <run_id> --archivo -
```

## Compliance (CORE §18)
- [x] Anexa esa Tarjeta a `.nexus/bitacora.md` (CORE §22.2 regla 5).
- [x] Rinde la Tarjeta de Skill en todo outcome (§22).
- [x] `nexus_core_version: 1.29.0` · `layer: K` · `runtime_mode: interactive` (§7.1).
- [x] NO duplica discover/map/extract/bootstrap — los LEE o DELEGA (§2.6, R-02).
- [x] Escribe SOLO `PROYECTO.md` en la raíz; NO código, NO `.nexus/` (§3, §18.1).
- [x] NO aprueba el charter — `Estado: APROBADO` es autoridad del architect (§3 authority).
- [x] Intent sin evidencia → `[OQ]`, no inventado (§2.6, Regla Cero).
- [x] `deletion: propose_only` · `git_actions: {commit: gated, push: forbidden}` (§18.1).
