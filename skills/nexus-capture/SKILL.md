---
name: nexus-capture
description: >
  NEXUS Capa K â€” persiste conocimiento tÃ¡cito del architect como artefacto estructurado.
  Responde "Â¿cÃ³mo guardo este conocimiento para que NEXUS lo use?" convirtiendo escenarios,
  decisiones, referencias o patrones en captures consultables por nexus-fix y nexus-debug.
  Trigger con "/nexus-capture", "guarda esto", "captura este escenario", "documenta este
  patrÃ³n". Los captures son consumidos por nexus-fix/debug como contexto antes del anÃ¡lisis.
  nexus-registry puede promoverlos a BRs formales. NO extrae comportamiento del cÃ³digo
  (EXTRACT), NO valida reglas (VALIDATE).
---

# NEXUS-CAPTURE v1.11.0 Â· Capa K â€” Persistencia de Conocimiento

## PropÃ³sito

El conocimiento mÃ¡s valioso de un sistema no siempre estÃ¡ en el cÃ³digo.
EstÃ¡ en la cabeza del architect: decisiones de diseÃ±o, escenarios edge-case,
patrones que se repiten, referencias a quirks de librerÃ­as externas.

NEXUS-CAPTURE convierte ese conocimiento tÃ¡cito en artefactos estructurados que el
pipeline puede usar: nexus-fix los consulta antes de formular hipÃ³tesis,
nexus-debug los usa como contexto, nexus-registry puede promoverlos a BRs formales.

```
captura tÃ¡cito â†’ .nexus/captures/<name>.yaml â†’ nexus-fix/debug lo consultan â†’ nexus-registry promueve
```

## nexus_contract

```yaml
nexus_core_version: 1.11.0
skill_name: nexus-capture
layer: K
runtime_mode: interactive
requires:
  - .nexus/_state.yaml
produces:
  - .nexus/captures/<name>.yaml
  - _state.yaml#knowledge_captures[]
inputs:
  kind:    {required: true}                   # scenarios | decision_tree | reference | analysis | pattern
  name:    {required: true}                   # snake_case â€” nombre del capture
  content: {required: true}                   # contenido estructurado del capture
  xref:    {required: false}                  # BR-XXX, FLOW-slug, o lista â€” vincula al modelo
  update:  {required: false, default: false}  # true â†’ actualizar capture existente
  promote: {required: false, default: false}  # true â†’ proponer promociÃ³n a BR en nexus-registry
preconditions:
  - nexus_dir_exists                          # .nexus/ presente en el proyecto
  - name_valid_snake_case                     # sin espacios, sin mayÃºsculas
scope_limits:
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

## InvocaciÃ³n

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

| kind | descripciÃ³n | campos de `content` |
|---|---|---|
| `scenarios` | Escenarios edge-case que el cÃ³digo no captura explÃ­citamente | `trigger`, `precondition`, `steps[]`, `outcome`, `notes` |
| `decision_tree` | Ãrbol de decisiÃ³n para situaciones recurrentes | `condition`, `branches[]{condition, action, reason}` |
| `reference` | Quirk de librerÃ­a, comportamiento de API externa | `subject`, `observed_behavior`, `expected_behavior`, `source` |
| `analysis` | AnÃ¡lisis puntual que puede reutilizarse | `question`, `context`, `findings[]`, `conclusion` |
| `pattern` | PatrÃ³n recurrente de diseÃ±o o problema | `name`, `context`, `problem`, `solution`, `known_uses[]` |

---

## P.1 â€” CORE check + Sanity

Leer `~/.claude/nexus/CORE.md`. No legible â†’ halt.
Verificar que `.nexus/` existe en el proyecto activo (`git rev-parse --show-toplevel`).
No existe â†’ halt: "`.nexus/` ausente â€” correr `/nexus-prepare` primero."

## P.2 â€” Validar inputs

- `kind` âˆˆ {scenarios, decision_tree, reference, analysis, pattern} â€” si no â†’ listar opciones vÃ¡lidas y halt.
- `name` en snake_case (sin espacios, sin mayÃºsculas) â€” si no â†’ sugerir correcciÃ³n y halt.
- Si `--update` pero capture no existe â†’ halt: "No existe `.nexus/captures/<name>.yaml` â€” omitir `--update` para crear."
- Si no `--update` pero capture ya existe â†’ ofrecer:
  ```
  Ya existe `.nexus/captures/<name>.yaml`.
    [u] actualizar el existente
    [n] crear uno nuevo con nombre diferente
  ```

## P.3 â€” Construir artefacto

```yaml
artifact_type: knowledge_capture
kind: <kind>
name: <name>
nexus_core_version: 1.11.0
captured_at: <ISO timestamp>
captured_by: architect
status: active                 # active | promoted | archived
xref: []                       # BR-XXX, FLOW-slug, o vacÃ­o
content:
  # estructura segÃºn kind â€” ver tabla de tipos
```

Si `--update`: leer el archivo existente, preservar `captured_at` original,
actualizar `updated_at`, `content` y `xref`. El `status` no cambia por `--update`.

## P.4 â€” Escribir capture

Escribir con `Edit`/`Write` nativo a `.nexus/captures/<name>.yaml`.
**NO usar Bash/mkdir** â€” `Write` crea el path automÃ¡ticamente si el directorio no existe.
Verificar que el archivo existe y tiene contenido no vacÃ­o tras escribir.

## P.5 â€” Registrar en `_state.yaml`

Backup de `_state.yaml` antes de modificar (CORE Â§17). Actualizar (o crear)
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

Si ya existe entrada con este `name` y es `--update` â†’ actualizar `updated_at` en la entrada.

## P.6 â€” Modo `--promote`

Si `--promote`:
1. Verificar `status: active` en el capture (no ya `promoted` o `archived`).
2. Derivar una BR candidata desde el contenido del capture y presentar:

```
BR candidata para promociÃ³n:
  title:    <derivado del name del capture>
  kind:     <kind del capture>
  evidence: .nexus/captures/<name>.yaml
  xref:     <xref del capture>

Â¿Promover este capture como BR en nexus-registry?
  [s] sÃ­ â€” proponer a nexus-registry --activate
  [n] no â€” cerrar sin cambios
```

3. Si architect confirma â†’ emitir instrucciÃ³n exacta y actualizar `status: promoted`.
   NO invoca registry directamente â€” el architect corre el comando.
4. Si architect rechaza â†’ cerrar sin modificar el capture.

## P.7 â€” ConfirmaciÃ³n

```
â”€â”€â”€ Capture registrado â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
  Nombre:   <name>
  Tipo:     <kind>
  xref:     <xref o "â€”">
  Archivo:  .nexus/captures/<name>.yaml

  Este capture estarÃ¡ disponible como contexto para:
    Â· nexus-fix   â€” P.4.1 (antes de formular hipÃ³tesis)
    Â· nexus-debug â€” P.0   (contexto adicional de runtime)
â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
```

---

## Lo que NEXUS-CAPTURE NO hace

- No extrae comportamiento del cÃ³digo â€” eso es nexus-extract.
- No valida reglas ni genera BRs directamente â€” eso es nexus-registry.
- No modifica cÃ³digo del proyecto.
- No invoca nexus-registry automÃ¡ticamente â€” `--promote` propone, el architect ejecuta.
- No reemplaza la documentaciÃ³n formal del registry â€” complementa con contexto tÃ¡cito.

---

## Tarjeta de Skill (CORE Â§22)

```
â”Œâ”€ NEXUS-CAPTURE  Â·  outcome: <status> â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
â”‚ 1. Â¿QUÃ‰ HICE?   PersistÃ­ conocimiento tÃ¡cito del architect.  â”‚
â”‚ 2. Â¿CÃ“MO SÃ‰ QUE ESTÃ BIEN?                                   â”‚
â”‚    âœ“ capture escrito y verificado en .nexus/captures/       â”‚
â”‚    âœ“ _state.yaml#knowledge_captures[] actualizado           â”‚
â”‚    âœ“ xref validado si provisto                              â”‚
â”‚ 3. Â¿QUÃ‰ NO SÃ‰?   si el capture cubre el escenario completo  â”‚
â”‚ 4. EVIDENCIA   .nexus/captures/<name>.yaml                  â”‚
â”‚ 5. Â¿QUÃ‰ SIGUE?   nexus-fix/debug lo consultan Â· --promote   â”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
```

## Compliance

- [x] `nexus_core_version: 1.11.0` â€” cumple RULES.md.
- [x] `runtime_mode: interactive`, `layer: K` â€” contrato ligero Â§7.1.
- [x] Architect sign-off para `--promote` â€” nunca automÃ¡tico.
- [x] Backup de `_state.yaml` antes de modificar (CORE Â§17).
- [x] Project Isolation â€” opera sobre `.nexus/` del proyecto activo vÃ­a `git rev-parse --show-toplevel`.
- [x] `deletion: propose_only` Â· `git_actions: {commit: gated, push: forbidden}` â€” NEXUS-INV-007.
