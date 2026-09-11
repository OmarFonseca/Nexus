---
name: nexus-solicitar
description: >
  NEXUS Capa K — el canal de vuelta. Convierte un hueco DEL FRAMEWORK (familia de stack sin
  perfil, skill que falta, regla que no cubre el caso, defecto de una skill) en una solicitud
  con el contexto ya medido, para que llegue a quien mantiene NEXUS. Trigger con
  "/nexus-solicitar", "esto le falta a NEXUS", "pedí que agreguen el perfil", "reporta este
  hueco del framework", o cuando el hook framework_guard bloquea una escritura al framework.
  NO modifica el framework — esa es justamente la acción que reemplaza. NO reporta defectos
  del proyecto (eso es /nexus-bugs) ni del código del cliente (eso es /nexus-fix).
---

# NEXUS-SOLICITAR v1.29.0 · Capa K — El canal de vuelta

> **Comply with NEXUS-CORE v1.29.0** en `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

## Propósito

NEXUS ya sabe qué le falta. `nexus-inventory` declara en su Tarjeta las familias que reconoce
y no sabe modelar; `nexus-health` encuentra huecos del framework; una skill puede toparse con
un caso que su contrato no cubre.

Hasta hoy ese hallazgo **moría en la pantalla**. Quien lo veía tenía dos salidas y las dos
malas: ignorarlo, o arreglar el framework en su propia máquina — que produce una instalación
distinta a la de todos, se pierde en la siguiente actualización, y nunca llega al equipo.

Esta skill es la tercera salida, y la única correcta: **reportar y solicitar**. El hallazgo
sale de la máquina con la evidencia que NEXUS ya midió, y el framework sigue siendo uno solo.

```
hueco detectado → contexto medido → .nexus/solicitudes/SOL-local-NNN.yaml → issue del equipo
```

## Frontera (leer antes de invocar)

| Lo que se solicita aquí | Dónde va lo demás |
|---|---|
| Falta un perfil de stack, una skill, una fase | aquí |
| Una skill de NEXUS falla o su contrato no cubre el caso | aquí |
| Una regla del framework no aplica a este proyecto | aquí |
| Un defecto del **código del proyecto** | `/nexus-fix` |
| Un bug del proyecto que hay que rastrear | `/nexus-bugs` |
| Una mejora del proyecto, no del framework | el backlog del proyecto |

La prueba: **¿el arreglo vive en `~/.claude` o en el repo del proyecto?** Si vive en
`~/.claude`, es una solicitud.

## nexus_contract

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-solicitar
layer: K
runtime_mode: interactive
requires: []                        # un hueco puede aparecer sin pipeline corrido
produces:
  - .nexus/solicitudes/SOL-local-<NNN>.yaml
inputs:
  tipo:   {required: false}         # perfil_stack | skill | mejora | error
  titulo: {required: false}
preconditions: []
scope_limits:
  framework_modification: false     # NUNCA. Es la acción que esta skill reemplaza
  code_modification: false
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
```

## P.0 — Header de ejecución (CORE §13-HE)

```
====================================================
  NEXUS-SOLICITAR  v1.29.0  |  Capa K - canal de vuelta
  proyecto : <basename(repo_root)>
====================================================
```

## P.1 — Clasificar el hueco

Con la tabla de Frontera. Si el hueco resulta ser del proyecto y no del framework → halt
`no_es_del_framework`, y derivar a la skill que corresponde. No se abre una solicitud por algo
que el architect del proyecto puede arreglar hoy en su repo.

Tipo, dominio cerrado:

| tipo | cuándo |
|---|---|
| `perfil_stack` | NEXUS reconoce la familia y no la sabe modelar, o ni la reconoce |
| `skill` | hace falta una capacidad que ninguna skill cubre |
| `mejora` | una skill existe y podría cubrir más, o cubrirlo mejor |
| `error` | una skill o un hook hace algo incorrecto |

## P.2 — Recoger el contexto MEDIDO, no recordado

El valor de la solicitud está en la evidencia, y la evidencia ya existe. **Leerla, no
reconstruirla de memoria** (Knowledge-First, CORE §2.2):

- `inventory.yaml#unprofiled_families_found` — familia, etiqueta, cuántos archivos coinciden,
  ejemplos y la consecuencia declarada. Es la fuente para `tipo: perfil_stack`.
- `nexus/stack_profiles/_index.yaml#unprofiled_families` — el catálogo de lo que NEXUS ya sabe
  que no sabe. Si la familia está ahí, la solicitud es *"denle prioridad"*, no *"existe esto"*.
- `.nexus/_state.yaml` — qué corrió y cuándo.
- `python hooks/install/engine.py detect --json` — versión de NEXUS, de Claude Code, rol,
  sistema. Sin manifiesto, se declara desconocida en vez de inventarla.

Lo que **no** entra: contenido de prompts, código del proyecto, credenciales, rutas absolutas
con el nombre de la persona. La solicitud viaja fuera de la máquina.

## P.3 — Escribir la solicitud

En `<proyecto>/.nexus/solicitudes/SOL-local-<NNN>.yaml`. Es **conocimiento**, no estado de
sesión: se versiona con el repo (regla del `.gitignore` de NEXUS), y así el hueco queda
registrado aunque nadie llegue a enviarlo.

```yaml
schema: 1
type: perfil_stack
title: Paquetes SSIS (.dtsx) sin perfil en data-warehouse
body: |
  El inventario reconoce 14 paquetes SSIS pero los deja como archivos sueltos. Esperaba
  verlos como unidades de flujo con sus origenes y destinos, como pasa con los DAGs.
context:
  nexus_version: 1.29.0
  role: dev-backend
  claude_code: 2.1.258
  os: windows 11 x64
  project: data-warehouse
  skill: nexus-inventory
  finding:
    kind: unprofiled_family
    family: ssis
    matches: 14
    examples: [etl/cargas.dtsx, etl/dim_cliente.dtsx]
created_at: 2026-09-02T09:20:00Z
local_id: SOL-local-0007
status: pendiente_de_enviar
```

## P.4 — Enviar, o dejar listo para enviar

El transporte no es responsabilidad de esta skill, y por eso la solicitud vale aunque no haya
red. Dos caminos, en orden:

1. **La app de escritorio**, si está instalada: detecta los archivos nuevos en
   `.nexus/solicitudes/` y los envía como issue del GitLab del equipo, con reintento.
2. **A mano**: mostrar el cuerpo listo para pegar en un issue nuevo, con el título
   `[solicitud][<tipo>] <título>` y las etiquetas `solicitud`, `tipo::<tipo>`, `rol::<rol>`.

Nunca inventar que se envió. Si no se envió, `status: pendiente_de_enviar` y decirlo.

## Lo que NEXUS-SOLICITAR NO hace

- **No modifica el framework.** Ni un perfil, ni una skill, ni una regla. Es la acción que
  reemplaza: si pudiera hacerlo, no haría falta.
- No diseña la solución. Describe el hueco y su evidencia; el diseño lo hace quien mantiene
  NEXUS, con la vista de todos los proyectos y no de uno.
- No reporta defectos del proyecto (`/nexus-bugs`, `/nexus-fix`).
- No commitea ni pushea.

## Tarjeta de Skill (CORE §22)

```
┌─ NEXUS-SOLICITAR  ·  outcome: <status> ──────────────────────────────┐
│ 1. ¿QUÉ HICE?   Registré <local_id> (<tipo>) con contexto medido.    │
│ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?                                           │
│    ✓ el hueco es del framework, no del proyecto (P.1)                │
│    ✓ evidencia leída de los artefactos, no recordada (P.2)           │
│    ✓ sin prompts, sin código del proyecto, sin credenciales          │
│ 3. ¿QUÉ NO SÉ?   si ya hay una solicitud igual de otro proyecto      │
│ 4. EVIDENCIA   .nexus/solicitudes/<local_id>.yaml                    │
│ 5. ¿QUÉ SIGUE?   enviarla (app o issue) · el framework NO se toca    │
└──────────────────────────────────────────────────────────────────────┘
```

**Y la anexa** (CORE §22.2 regla 5): rendirla en la terminal no basta — lo que la skill
observó se pierde con el scroll. Al cerrar, en cualquier outcome:

```
python nexus/tools/bitacora.py append --skill nexus-solicitar --outcome <outcome> --run-id <run_id> --archivo -
```

## Compliance

- [x] Anexa esa Tarjeta a `.nexus/bitacora.md` (CORE §22.2 regla 5).
- [x] `nexus_core_version: 1.29.0` + cumple RULES.md.
- [x] `layer: K`, `runtime_mode: interactive` — contrato §7.1.
- [x] P.0 renderiza el header de ejecución (CORE §13-HE).
- [x] `framework_modification: false` — es la acción que la skill reemplaza (CORE §3).
- [x] Contexto leído de los artefactos, nunca reconstruido de memoria (§2.2).
- [x] No declara enviado lo que no se envió (§2.6 garantía honesta).
- [x] deletion: propose_only · git_actions {commit: gated, push: forbidden} (NEXUS-INV-007).
