# OPEN QUESTIONS — framework NEXUS (Regla Cero)

Incógnitas registradas en vez de decididas en silencio. Formato: qué no sabemos, por qué
importa, qué desbloquearía la respuesta. Se cierran con decisión datada, nunca se borran.

---

## OQ-001 · `registry/` es mixto: esqueleto derivable, anotaciones no

**Abierta:** 2026-08-15 · **Origen:** enumeración de la familia "conocimiento en `.nexus/`"

El esqueleto del registry se re-deriva (EXTRACT→REGISTRY), pero las marcas
`[v] architect_verified` (nexus-validate) y los intent-BRs `origin: bootstrap_intent` no son
derivables de código. Hoy todo vive junto en `.nexus/registry/`, borrable con `git clean`.

**Por qué no se decidió de pasada:** partir el artefacto (esqueleto en `.nexus/`, anotaciones
versionadas) toca los contratos de registry, validate y sentinel a la vez.
**Qué la cierra:** el REQ de migración de la familia (junto con captures/, designs/, fix_log,
validation.yaml). Mitigación interina: el seed del bootstrap ya se versiona vía
`.nexus_preview/` (commit `8a0a8d7`), que cubre el caso greenfield — el peor.

## OQ-002 · ¿Qué otras reglas miden sin gatear?

**Abierta:** 2026-08-15 · **Origen:** violación 2 del tope de 72 — el largo se midió, se
imprimió (73) y el commit se ejecutó igual.

"Medir sin gatear no protege nada" generaliza: toda regla cuyo cumplimiento hoy se verifica
imprimiendo un valor que ningún mecanismo bloquea tiene el mismo defecto latente. Candidatas a
revisar (sin decidir aún): el objetivo de 200 líneas de `SKILL.md` (GUIA-SKILLS pide `wc -l`,
nadie lo gatea) · el tope de 200 de cualquier `CLAUDE.md` (REGLA: SKILLS Y AGENTES) · la
densidad de comentarios del diff (declarada no mecanizable — ¿sigue siéndolo?) · los criterios
de entrada de la máquina de estados de nexus-bugs (por diseño los gatea el resolver — verificar
que de verdad bloquee, no solo liste).

**Qué la cierra:** enumeración sistemática (grep de "objetivo/máximo/tope" en reglas y guías) +
decisión por regla: gate mecánico, o degradar explícitamente a "aspiracional". NO en la tanda
de nexus-bugs.

## OQ-003 · Cobertura de hooks de git entre repos

**Abierta:** 2026-08-15 · **Origen:** promoción del hook `commit-msg` — protege este repo y los
clones con `install-hooks` activado; los demás repos de Omar siguen en prosa.

Cobertura parcial de enforcement: el mismo patrón que originó todo este trabajo (mecanismo
construido, fuera del alcance de quien lo necesita — B14), ahora en la capa de hooks de git.
Repos afectados (de `registry_of_projects.yaml`): `asistente_voz` · `agente_proc_datos` ·
`asistente_fiscalia` · `asistente_fiscalia_transcription` · `pronostico_incidentes` ·
`manejo_llamadas_ai` — más cualquier repo futuro. La regla de commits es GLOBAL (`CLAUDE.md`);
su hook hoy es local a un repo.

**Qué la cierra:** decidir el mecanismo de distribución (instalador que copie `hooks/commit-msg`
+ active `core.hooksPath` por repo · o template de proyecto · o aceptar prosa fuera del
framework, declarándolo). NO en la tanda de nexus-bugs.
