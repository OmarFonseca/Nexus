---
name: nexus-capture
description: >
  NEXUS Capa K — persiste conocimiento tácito del architect como artefacto estructurado.
  Responde "¿cómo guardo este conocimiento para que NEXUS lo use?" convirtiendo escenarios,
  decisiones, referencias o patrones en captures consultables por nexus-fix y nexus-debug.
  Trigger con "/nexus-capture", "guarda esto", "captura este escenario", "documenta este
  patrón". Los captures son consumidos por nexus-fix/debug como contexto antes del análisis.
  nexus-registry puede promoverlos a BRs formales. NO extrae comportamiento del código
  (EXTRACT), NO valida reglas (VALIDATE).
---

# NEXUS-CAPTURE v1.29.0 · Capa K — Persistencia de Conocimiento

## Propósito

El conocimiento más valioso de un sistema no siempre está en el código.
Está en la cabeza del architect: decisiones de diseño, escenarios edge-case,
patrones que se repiten, referencias a quirks de librerías externas.

NEXUS-CAPTURE convierte ese conocimiento tácito en artefactos estructurados que el
pipeline puede usar: nexus-fix los consulta antes de formular hipótesis,
nexus-debug los usa como contexto, nexus-registry puede promoverlos a BRs formales.

```
captura tácito → .nexus/captures/<name>.yaml → nexus-fix/debug lo consultan → nexus-registry promueve
```

## nexus_contract

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-capture
layer: K
runtime_mode: interactive
requires: []                # la precondición real es nexus_dir_exists (preconditions, CORE §7.1)
produces:
  - .nexus/captures/<name>.yaml
  - _state.yaml#knowledge_captures[]
inputs:
  kind:    {required: true}                   # scenarios | decision_tree | reference | analysis | pattern
  name:    {required: true}                   # snake_case — nombre del capture
  content: {required: true}                   # contenido estructurado del capture
  xref:    {required: false}                  # BR-XXX, FLOW-slug, o lista — vincula al modelo
  update:  {required: false, default: false}  # true → actualizar capture existente
  promote: {required: false, default: false}  # true → proponer promoción a BR en nexus-registry
preconditions:
  - nexus_dir_exists                          # .nexus/ presente en el proyecto
  - name_valid_snake_case                     # sin espacios, sin mayúsculas
scope_limits:
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

## Invocación

```
/nexus-capture --kind=scenarios --name=auth_token_expiry \
               --content="..." --xref="BR-042,FLOW-auth"
/nexus-capture --kind=decision_tree --name=retry_policy_rules --content="..."
/nexus-capture --kind=reference --name=external_api_quirks \
               --content="..." --xref="FLOW-integrations"
/nexus-capture --update --name=auth_token_expiry --content="..."  # actualizar existente
/nexus-capture --promote --name=auth_token_expiry                 # proponer como BR
```

## Tipos de capture (`kind`)

| kind | descripción | campos de `content` |
|---|---|---|
| `scenarios` | Escenarios edge-case que el código no captura explícitamente | `trigger`, `precondition`, `steps[]`, `outcome`, `notes` |
| `decision_tree` | Árbol de decisión para situaciones recurrentes | `condition`, `branches[]{condition, action, reason}` |
| `reference` | Quirk de librería, comportamiento de API externa | `subject`, `observed_behavior`, `expected_behavior`, `source` |
| `analysis` | Análisis puntual que puede reutilizarse | `question`, `context`, `findings[]`, `conclusion` |
| `pattern` | Patrón recurrente de diseño o problema | `name`, `context`, `problem`, `solution`, `known_uses[]` |

---

## P.0 — Header de ejecución (CORE §13-HE)

Primera instrucción, antes de cualquier tool call. Obtener `repo_root` con
`git rev-parse --show-toplevel` (si falla: `[sin git]`). Renderizar inmediatamente:

```
====================================================
  NEXUS-CAPTURE  v1.29.0  |  Capa K - conocimiento
  proyecto : <basename(repo_root)>  |  run: iniciando
====================================================
```

## P.1 — CORE check + Sanity

Leer `~/.claude/nexus/CORE.md`. No legible → halt.
Verificar que `.nexus/` existe en el proyecto activo (`git rev-parse --show-toplevel`).
No existe → halt: "`.nexus/` ausente — correr `/nexus-prepare` primero."

## P.2 — Validar inputs

- `kind` ∈ {scenarios, decision_tree, reference, analysis, pattern} — si no → listar opciones válidas y halt.
- `name` en snake_case (sin espacios, sin mayúsculas) — si no → sugerir corrección y halt.
- Si `--update` pero capture no existe → halt: "No existe `.nexus/captures/<name>.yaml` — omitir `--update` para crear."
- Si no `--update` pero capture ya existe → ofrecer:
  ```
  Ya existe `.nexus/captures/<name>.yaml`.
    [u] actualizar el existente
    [n] crear uno nuevo con nombre diferente
  ```

## P.3 — Construir artefacto

```yaml
artifact_type: knowledge_capture
kind: <kind>
name: <name>
nexus_core_version: 1.29.0
captured_at: <ISO timestamp>
captured_by: architect
status: active                 # active | promoted | archived
xref: []                       # BR-XXX, FLOW-slug, o vacío
content:
  # estructura según kind — ver tabla de tipos
```

Si `--update`: leer el archivo existente, preservar `captured_at` original,
actualizar `updated_at`, `content` y `xref`. El `status` no cambia por `--update`.

## P.4 — Escribir capture

Escribir con `Edit`/`Write` nativo a `.nexus/captures/<name>.yaml`.
**NO usar Bash/mkdir** — `Write` crea el path automáticamente si el directorio no existe.
Verificar que el archivo existe y tiene contenido no vacío tras escribir.

## P.5 — Registrar en `_state.yaml`

Backup de `_state.yaml` antes de modificar (CORE §17). Actualizar (o crear)
`knowledge_captures[]`:

```yaml
knowledge_captures:
  - name: <name>
    kind: <kind>
    captured_at: <timestamp>
    status: active
    xref: [<xref_list>]
    file: .nexus/captures/<name>.yaml
```

Si ya existe entrada con este `name` y es `--update` → actualizar `updated_at` en la entrada.

## P.6 — Modo `--promote`

Si `--promote`:
1. Verificar `status: active` en el capture (no ya `promoted` o `archived`).
2. Derivar una BR candidata desde el contenido del capture y presentar:

```
BR candidata para promoción:
  title:    <derivado del name del capture>
  kind:     <kind del capture>
  evidence: .nexus/captures/<name>.yaml
  xref:     <xref del capture>

¿Promover este capture como BR en nexus-registry?
  [s] sí — proponer a nexus-registry --activate
  [n] no — cerrar sin cambios
```

3. Si architect confirma → emitir instrucción exacta y actualizar `status: promoted`.
   NO invoca registry directamente — el architect corre el comando.
4. Si architect rechaza → cerrar sin modificar el capture.

## P.7 — Confirmación

```
─── Capture registrado ─────────────────────────────────
  Nombre:   <name>
  Tipo:     <kind>
  xref:     <xref o "—">
  Archivo:  .nexus/captures/<name>.yaml

  Este capture estará disponible como contexto para:
    · nexus-fix   — P.4.1 (antes de formular hipótesis)
    · nexus-debug — P.0   (contexto adicional de runtime)
─────────────────────────────────────────────────────────
```

---

## Lo que NEXUS-CAPTURE NO hace

- No extrae comportamiento del código — eso es nexus-extract.
- No valida reglas ni genera BRs directamente — eso es nexus-registry.
- No modifica código del proyecto.
- No invoca nexus-registry automáticamente — `--promote` propone, el architect ejecuta.

**Frontera con engram (memoria de sesión) — solape S10.** Ambos responden a "guarda esto",
así que la regla es por DESTINATARIO: lo que debe consumir una skill NEXUS del proyecto
(escenarios, decisiones y restricciones que fix/debug/design van a leer en `.nexus/captures/`)
va acá y viaja con el repo; lo que es memoria de trabajo del architect entre sesiones
(preferencias, contexto de la conversación, hallazgos sueltos) va a engram. Ante duda:
¿otra skill lo va a leer como insumo? → capture. ¿Lo necesito yo para retomar? → engram.
- No reemplaza la documentación formal del registry — complementa con contexto tácito.

---

## Tarjeta de Skill (CORE §22)

```
┌─ NEXUS-CAPTURE  ·  outcome: <status> ───────────────────────┐
│ 1. ¿QUÉ HICE?   Persistí conocimiento tácito del architect.  │
│ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?                                   │
│    ✓ capture escrito y verificado en .nexus/captures/       │
│    ✓ _state.yaml#knowledge_captures[] actualizado           │
│    ✓ xref validado si provisto                              │
│ 3. ¿QUÉ NO SÉ?   si el capture cubre el escenario completo  │
│ 4. EVIDENCIA   .nexus/captures/<name>.yaml                  │
│ 5. ¿QUÉ SIGUE?   nexus-fix/debug lo consultan · --promote   │
└─────────────────────────────────────────────────────────────┘
```

**Y la anexa** (CORE §22.2 regla 5): rendirla en la terminal no basta — lo que la skill
observó se pierde con el scroll. Al cerrar, en cualquier outcome:

```
python nexus/tools/bitacora.py append --skill nexus-capture --outcome <outcome> --run-id <run_id> --archivo -
```

## Compliance

- [x] Anexa esa Tarjeta a `.nexus/bitacora.md` (CORE §22.2 regla 5).
- [x] `nexus_core_version: 1.29.0` — cumple RULES.md.
- [x] `runtime_mode: interactive`, `layer: K` — contrato ligero §7.1.
- [x] Architect sign-off para `--promote` — nunca automático.
- [x] Backup de `_state.yaml` antes de modificar (CORE §17).
- [x] Project Isolation — opera sobre `.nexus/` del proyecto activo vía `git rev-parse --show-toplevel`.
- [x] `deletion: propose_only` · `git_actions: {commit: gated, push: forbidden}` — NEXUS-INV-007.
