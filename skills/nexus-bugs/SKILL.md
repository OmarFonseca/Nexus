---
name: nexus-bugs
description: >
  Control de estado e historial de defectos — el registro operativo local del trabajo de
  corrección. Trigger con "/nexus-bugs", "/bugs", "bugs pendientes", "qué falta del bug X",
  "registra este bug", "estado de los bugs", "qué está corregido pero no desplegado", o al
  iniciar trabajo sobre un defecto conocido. Lleva la máquina de estados (reportado →
  replicado → diagnosticado → corregido → desplegado → cerrado) sobre docs/bugs/ del repo,
  versionada. NO diagnostica ni corrige (eso es fix/debug/correct); NO reemplaza a Jira.
---

# REGLA R3 — NUNCA confíes en el estado de un bug que traes en contexto.
# SIEMPRE relee `docs/bugs/<ID>.md` (vía el resolver) antes de reportar o editar.
# El contexto se compacta; el archivo no. El artefacto es el disco.

# REGLA R1 — Ningún bug pasa a `corregido` sin verificador ejecutable que PASE
# y reproducción que YA NO falle — ejecutados por el resolver, no supuestos.
# O, para un defecto registrado ya corregido, `corregido-historico`: fix_sha en el trunk,
# verificador que PASA y la reproducción medida citada con [D] — también ejecutados.
# El resolver GATEA (exit 2, archivo intacto); no adviertas por encima de él.

# NEXUS-BUGS v1.29.0 · Capa K — Control de estado de defectos

> **Comply with NEXUS-CORE v1.29.0** en `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

## nexus_contract (Capa K — CORE §7.1)

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-bugs
layer: K
runtime_mode: interactive
requires: []                              # opera con docs/bugs/; no exige pipeline
produces:
  - docs/bugs/BUG-<SLUG>.md               # versionado — sobrevive a compactación y git clean
inputs:
  comando: {required: true}               # listar | abrir | registrar | avanzar | retroceder | cerrar | terminar
  id: {required: false}
preconditions:                            # auto-enforced
  - repo git (git rev-parse --show-toplevel)
scope_limits:
  no_code_modification: true              # solo docs/bugs/*.md
  no_nexus_write: true                    # el estado de bugs NO vive en .nexus/ (borrable con git clean);
                                           # solo la Tarjeta de la corrida va a bitacora.md (CORE §22.2 regla 5)
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
  no_state_write_without_resolver: true    # toda transicion pasa por bugs_resolver.py; editar
                                           # el frontmatter a mano saltea el gate (exit 2)
```

*(Hasta 2026-08-18 acá figuraba `no_architect_verified_self_assignment`, un limite sobre un
concepto que no pertenece a esta skill —`architect_verified` es de validate/registry— y que
ningun codigo del resolver referenciaba: una clausula copiada de otra plantilla. El checklist
de Compliance §18 la citaba como evidencia de cumplimiento sin mecanismo detras. Se reemplazo
por el limite real del dominio, que si esta enforced.)*

## P.0 — Header de ejecución (CORE §13-HE). Primera instrucción, antes de cualquier tool call.

```
====================================================
  NEXUS-BUGS  v1.29.0  |  Capa K - control de estado de defectos
  proyecto : <basename(repo_root)>  |  run: iniciando
====================================================
```

## Procedimiento

Toda operación pasa por el resolver — la skill es solo la interfaz:

```
python ~/.claude/skills/nexus-bugs/scripts/bugs_resolver.py <comando> [args]
```

Exit codes del resolver (contrato): `0` ok · `2` violación de regla (el archivo NO se modificó)
· `3` error de uso · `4` error interno (nunca se presenta como regla). Ante `2`, reportar la
regla citada al architect — no reintentar variando el mensaje.

- **Consultar**: `listar` (`--estado E` · `--sin-desplegar ENV` · `--sin-verificador` ·
  `--familia F` · `--sin-descartado` · `--json`) y `abrir <ID>`. El despliegue se reporta como
  **"en rama"** (`fix_sha` ancestro de `origin/<entorno>` vía merge-base) — merged NO es
  idéntico a desplegado en runtime, y así se dice.
- **Registrar**: `crear <ID> "titulo"` + completar `## Reporte` y `## Actual vs esperado` con
  grados `[D]/[I]/[H]`. Rellenar `componente` (queda `sin-determinar`).
- **Registrar lo ya corregido**: si el defecto se registra después del fix, no hay comando que
  falle hoy y `avanzar` no puede pasar de `reportado`. `corregido-historico <ID> --evidencia
  "<dónde quedó medida la reproducción>"` ejecuta lo que sí existe: cada `fix_sha` ancestro del
  trunk, el verificador pasando, `[D]` en Reporte o Actual vs esperado y en Causa raíz. Escribe
  `reproduccion: historica` y la nota en `## Descartado`; desde `corregido` sigue el camino normal.
- **Transicionar**: `avanzar <ID>` (el resolver ejecuta el criterio de la tabla 3.4 del REQ:
  reproducción que falla, causa raíz `[D]`, verificador que pasa). **Asimetría que hay que
  conocer para no confundir un rechazo con un bug del resolver:** pasar a `desplegado` exige
  que `fix_sha` sea ancestro de **UN** entorno declarado; `cerrado` exige que lo sea de
  **TODOS** (`bugs_resolver.py:178-188`). Por eso un `avanzar` puede pasar y un `cerrar`
  fallar sobre exactamente los mismos datos — es la regla, no un defecto · `retroceder <ID> --motivo`
  (R4: queda en Pendiente) · `cerrar <ID>` (R2: exige `familia` declarada — `aislado` o una
  familia; obliga a preguntarse UNA vez por bug si tiene hermanos) · `terminar <ID> --como
  descartado|diferido --motivo`.
- **Conocimiento negativo**: cada hipótesis refutada va a `## Descartado` EN EL MOMENTO, con su
  medición — es el dato más caro de regenerar. `listar --sin-descartado` visibiliza el hueco
  (diagnosticado+ con Descartado vacío); no bloquea.

## Enganche con la corrección (REQ 3.8)

Cuando fix/debug/correct trabajan sobre un defecto registrado en `docs/bugs/`:
- `nexus-fix` al recibir el reporte → `crear`; su kill-check alimenta `## Descartado`.
- `nexus-debug` al reproducir → `avanzar` a `replicado` (la repro se ejecuta, no se supone).
- `nexus-fix --confirm` → `avanzar` a `diagnosticado` (causa raíz `[D]`).
- `nexus-correct` post-validación → definir `verificador` + `avanzar` a `corregido`; anotar
  `ref_fix` (lista) y `fix_sha` (lista).
- Si `familia: sin-evaluar`, plantear la pregunta al architect antes de cerrar.

## Cuándo NO aplica

- Fuera de un repo git, o para defectos de OTRO repo (cada repo lleva su `docs/bugs/`).
- Para diagnosticar o corregir — eso es `/nexus-fix` → `/nexus-debug` → `/nexus-correct`.
- Como espejo de Jira: `ref_externa` enlaza, no sincroniza.

## Tarjeta de Skill (CORE §22)

```
┌─ NEXUS-BUGS  ·  outcome: <status> ─────────────────────────────┐
│ 1. ¿QUÉ HICE?   <comando(s) ejecutados y sobre qué bugs>       │
│ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?  exit codes del resolver; toda      │
│    transición pasó su criterio EJECUTADO (no supuesto)         │
│ 3. ¿QUÉ NO SÉ?   "en rama" != desplegado en runtime;           │
│    bugs con Descartado vacío (deuda de conocimiento negativo)  │
│ 4. EVIDENCIA   docs/bugs/<ID>.md (git log = audit trail)       │
│ 5. ¿QUÉ SIGUE?   <pendiente del bug o siguiente transición>    │
└────────────────────────────────────────────────────────────────┘
```

**Y la anexa** (CORE §22.2 regla 5): rendirla en la terminal no basta — lo que la skill
observó se pierde con el scroll. Al cerrar, en cualquier outcome:

```
python nexus/tools/bitacora.py append --skill nexus-bugs --outcome <outcome> --run-id <run_id> --archivo -
```

## Compliance (CORE §18)

- [x] Anexa esa Tarjeta a `.nexus/bitacora.md` (CORE §22.2 regla 5).
- [x] `nexus_core_version: 1.29.0` · `layer: K` · `runtime_mode: interactive` (§7.1).
- [x] Rinde la Tarjeta de Skill en todo outcome (§22). Grados `[D]/[I]/[H]` en los cuerpos.
- [x] `deletion: propose_only` · `git_actions: {commit: gated, push: forbidden}` (INV-007).
- [x] Project Isolation: resuelve el repo vía `git rev-parse` — sin paths hardcodeados.
