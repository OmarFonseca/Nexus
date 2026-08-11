---
name: nexus-create-skills
description: >
  Deriva del conocimiento NEXUS ya extraído qué SKILLS de proyecto necesita este repo, y
  construye la aprobada. Responde "ya corrí NEXUS acá, ¿qué skills me faltan?". Trigger con
  "/nexus-create-skills", "qué skills necesita este proyecto", "qué skills me faltan acá",
  "crea las skills del proyecto", "deriva las skills desde el inventario". NO aplica sin
  `.nexus/inventory.yaml`, ni para modificar una skill existente, ni para skills del framework
  NEXUS (esas son canonical, CORE §16.1/§16.2). Si la candidata resulta ser un trabajador
  aislado con contexto propio, NO es una skill: deriva a /nexus-create-agents.
---

# nexus-create-skills

## Cuándo aplica

El proyecto tiene `.nexus/` con el inventario corrido y quieres saber qué **skills** propias
necesita. Las skills derivadas son del proyecto: viven en `.claude/skills/` del repo y se
versionan con él. No llevan prefijo `nexus-`.

**Cuándo NO aplica:**
- Sin `.nexus/inventory.yaml` — no hay de dónde derivar. Detente y dilo.
- La candidata es un **agente** (trabajo aislado que devuelve un resultado) → `/nexus-create-agents`.
- La candidata es **enteramente determinista** → es un script suelto, no una skill.
- Modificar una skill existente → edición directa guiada por `nexus/GUIA-SKILLS.md`.
- Skills del framework NEXUS → canonical, `CORE §16.1/§16.2` + contrato §7.1.

## Procedimiento

**Fases 0, 1, 3, 4 y 5: `nexus/GUIA-DERIVACION.md`** — precondición medida, filtro de candidatas
(a/b/c), descarte, gate del architect y construcción. Es fuente única y **no se re-enuncia acá**:
`/nexus-create-agents` aplica exactamente las mismas.

Lo propio de esta skill es la FASE 2 cuando la candidata **ya se decidió que es una skill**:

### FASE 2 — Ruteo interno de la skill

Antes de escribir nada, reparte el contenido:

| Se carga | Va en |
|---|---|
| Siempre, al activar la skill | `SKILL.md` — procedimiento, criterios de decisión, cuándo detenerse |
| Bajo demanda | `references/` — especificaciones largas, tablas, casos borde |
| Se ejecuta, no se lee | `scripts/` — validadores, generadores, transformaciones |
| Se copia o rellena | `assets/` — plantillas, boilerplate |

**Regla dura:** si un paso puede escribirse como comando o script, NO va en prosa. Si al terminar
el reparto el `SKILL.md` se quedó sin nada que exija juicio, la candidata no era una skill:
descártala y propón el script suelto.

Ejemplos por stack y las tres trampas del corte: `references/particion.md`.

### FASE 5 — Construcción

Se rige por `nexus/GUIA-SKILLS.md` (fuente única, `CORE §16`): `description` y "cuándo NO aplica"
primero, cuerpo bajo 200 líneas, prueba de activación y prueba de ejecución.

## Referencias

- `nexus/GUIA-DERIVACION.md` — fases 0, 1, 3, 4 y 5. Abrir siempre, al empezar.
- `references/particion.md` — ejemplos determinista/juicio por stack. Abrir en la FASE 2.
- `nexus/GUIA-SKILLS.md` — cómo se construye una skill. Abrir en la FASE 5.

## Scripts

Compartidos con `/nexus-create-agents`, en `~/.claude/nexus/tools/derivacion/`:

- `check_precondicion.py <repo>` — qué artefactos de `.nexus/` existen y qué fase queda
  degradada. Exit 1 si falta el inventario. JSON por stdout.
- `frecuencia.py <repo> [--commits N]` — verbos de commit recurrentes, targets de
  `Makefile`/`package.json`/`pyproject.toml`, extensiones. Ordena la FASE 1. JSON por stdout.
- `cobertura_global.py [--claude-dir RUTA]` — reglas de `CLAUDE.md` y skills globales, para la
  condición (c). JSON por stdout.
