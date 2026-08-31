# REGLA: PLAN VIVO — disciplina de ejecución (obligatoria en toda actividad)
Toda actividad de más de un paso trabaja contra un plan visible en un ARCHIVO, no solo en la
conversación: `.nexus/_plan-<tarea>.md` si el proyecto tiene `.nexus/`, o `PLAN-<tarea>.md` si no.
El plan se muestra completo ANTES del primer paso. Cada paso se anuncia, se ejecuta y se tacha
con evidencia. Estados: `[ ]` pendiente · `[>]` en curso (solo uno) · `[x]` hecho con evidencia ·
`[~]` descartado con motivo · `[+]` agregado con motivo. Todo desvío se declara (`⚠ Desvío`) y se
resuelve con `↩ Retorno` o `✎ Edición del plan`: seguir fuera del plan sin declararlo es una
violación. El plan cierra explícito — completo, o con cada `[ ]` restante con destino.

Formatos, ejemplos, violaciones típicas y la articulación con NEXUS: `~/.claude/nexus/GUIA-PLAN-VIVO.md`.

---

# REGLA: SKILLS Y AGENTES

Al crear o modificar una skill, consulta `~/.claude/nexus/GUIA-SKILLS.md`; para un agente,
`~/.claude/nexus/GUIA-AGENTES.md`. Para decidir QUÉ necesita un proyecto (skill, agente,
script o references), `~/.claude/nexus/GUIA-DERIVACION.md`.

Este archivo guarda **reglas**, no doctrina: máximo 200 líneas. Un procedimiento que crece
se extrae a `~/.claude/nexus/GUIA-<tema>.md` y acá queda el contrato mínimo más una línea de
puntero. Lo mismo aplica a cualquier `CLAUDE.md` de proyecto: si pasa de 200, se parte —
un `CLAUDE.md` anidado por subárbol carga solo cuando se tocan sus archivos.

---

# REGLA: EL CONOCIMIENTO SE VERSIONA, EL ESTADO DE SESIÓN NO

En cualquier proyecto, `solo_temporal/` nunca se versiona ni se empaqueta. Con
`.nexus/` la regla es más fina (reformulada 2026-08-19, NEXUS-INV-004, revisada
el mismo día a v1.28.0): el CONOCIMIENTO se commitea —es el producto y debe viajar
con el repo, incluidos `.nexus_preview/` y los respaldos de edición, sin
excepciones de caso por caso— y solo el ESTADO DE SESIÓN se ignora: lista corta y
cerrada de 8 items (`.lock`, `_task_contract.json`, `_anchor_counter.json`,
`_handoff.md`, `_plan-*.md`, `_parte-*.yaml`, `invocations.log`,
`_verificacion.json` — caché que el runner reescribe en cada arranque).
Ignorar `.nexus/` en bloque dejaba el conocimiento en una sola máquina —`git clean
-fd` lo borra— y quien clonaba arrancaba de cero.

Regla mental ante un archivo nuevo: ¿responde *"qué sabemos del sistema"* o *"qué
está haciendo esta persona ahora"*? Lo primero se commitea; lo segundo no.

`.dockerignore` es al revés: si hay `Dockerfile`, ahí va `.nexus/` **completo** más
`solo_temporal/`. El conocimiento viaja en git, nunca en la imagen.

Se verifica al iniciar un proyecto, al correr `nexus-inventory` por primera vez y al
agregar un `Dockerfile`. Si falta una entrada del bloque, agrégala sin preguntar.
Lo que SÍ requiere confirmación: **quitar** un `.nexus/` a secas que ya esté en el
`.gitignore` de un repo (instalación previa) — eso cambia qué se publica en el repo
de otro y lo decide el architect.

Lista completa y el bloque exacto que se escribe: `NEXUS-INV-004` en
`~/.claude/nexus/framework_invariants.yaml` y `nexus-inventory` P.5.

---

# REGLA: EL WORKSPACE TEMPORAL — dónde van los archivos de trabajo

Todo archivo que se crea para analizar, probar o experimentar —un script suelto, un volcado,
las notas de una corrida— va a `solo_temporal/` en la raíz del repo. Nunca a la raíz del
proyecto, nunca a `.nexus/`.

El motivo es concreto y no es de orden: `.nexus/` **se versiona a propósito** (regla anterior),
así que un script de análisis escrito ahí entra al commit y llega al PR de tu equipo.
`solo_temporal/` está ignorado por git y excluido del scan de NEXUS: fuera del modelo y fuera
de la historia. Si la carpeta no existe, créala; `nexus-inventory` escribe su entrada en el
`.gitignore` dentro de su bloque firmado.

La regla nace de medirlo: en la sesión que la escribió había 17 scripts de análisis dentro de
`.nexus/`, y solo no llegaron a un commit porque ese repo tiene una lista blanca. Un repo
normal no tiene esa red.
