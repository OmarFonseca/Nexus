# Invariantes a preservar — leídos de la fuente única (NO copiados)

**Principio (Knowledge-First / anti-duplicación):** esta skill **no redefine ni copia** los
invariantes — se desincronizarían del NEXUS real. Los **referencia** desde la fuente canónica del
repo. Si necesitas el texto exacto, leelo de ahí, no de acá.

## Dónde vive cada cosa

| Tipo | Fuente única | Cómo sobrevive a la compactación |
|---|---|---|
| **Durables del framework** (grados `[E]/[I]/[H]`, *el código manda* M2 §15.2, garantía honesta §2.6, Knowledge-First §2.2, `scope_limits`/`blast_radius`) | `CLAUDE.md` del repo · `.nexus/_state.yaml` · (NEXUS) `~/.claude/nexus/CORE.md` | **re-entran solos**: el harness re-lee `CLAUDE.md` cada sesión / post-compact. No hace falta preservarlos en el handoff. |
| **Efímeros de la tarea** (contrato, `criterio`, `scope_in/out`, `archivos_tocados`, decisiones de esta sesión) | `.nexus/_task_contract.json` + `.nexus/_handoff.md` | el hook `PreCompact` los **vuelca al handoff** antes del resumen; `SessionStart` (matcher `compact`/`resume`) los re-inyecta. ⚠️ `PostCompact` NO sirve para esto: el harness rechaza su `additionalContext` (sólo `SessionStart`/`PreToolUse`/`UserPromptSubmit`/`PostToolUse`/`PostToolBatch`/`Stop` lo inyectan — hallazgo empírico 2026-06-08). |

## Por qué este reparto

El error común es meter los invariantes durables en el handoff "por las dudas" — eso los
duplica y los deja envejecer respecto a `CLAUDE.md`. Lo correcto: **durables por referencia
(se recargan solos), efímeros por persistencia (el handoff)**. El handoff es chico y vive poco;
`CLAUDE.md` es la verdad y se recarga.

## Mínimos que SIEMPRE deben estar presentes al re-anclar
(citados como recordatorio, NO como definición — la definición está en la fuente)
- el grado epistémico de cada afirmación (`[E]` evidencia · `[I]` inferencia · `[H]` hipótesis);
- *el código manda*: el conocimiento (BRs, modelo, supuestos) es hipótesis a confrontar con el
  código actual; si difieren, gana el código;
- garantía honesta: no declarar hecho lo no verificado; distinguir lo comprobado de lo supuesto;
- el contrato de tarea vigente y los archivos ya tocados.
