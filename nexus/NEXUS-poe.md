# NEXUS — POE · Protocolo Operativo Estándar (nivel SESIÓN)

**Versión 1.0 — Julio 2026 · Protocolo de COMPORTAMIENTO.**
**Estado: REFERENCIA — aún NO enforced.**
Nivel SESIÓN de la jerarquía NEXUS: PROYECTO → **SESIÓN (este documento)** → TAREA → TRANSVERSAL.
Responde: **¿cómo arranco, trabajo y cierro HOY?**

---

## 0. Qué es y qué NO es (anti-duplicación — leer primero)

El POE es el **conductor de la sesión**, no un protocolo nuevo que compita con los que ya existen. Su único valor es (a) el **ritual de apertura/cierre** que mueve estado durable dentro y fuera de la ventana de contexto, y (b) el **orden** en que se invocan los demás protocolos. Todo lo que ya tiene dueño, **lo delega**:

| Necesidad | Dueño (NO lo reimplementa el POE) |
|---|---|
| Enrutar intención → skill | CORE §24 (routing por intención) |
| Anclar tarea, scope, drift, handoff | `nexus-anclaje` (nivel TAREA) |
| Progreso visible paso a paso | Plan Vivo (`~/.claude/CLAUDE.md`) |
| Auto-verificación de cada skill | Tarjeta de Skill (CORE §22) |
| Incógnitas / lo que no sabemos | Regla Cero (`NEXUS-regla-cero.md`) |
| Estado y siguiente paso del proyecto | `PROYECTO.md` P6 (`NEXUS-ciclo-de-proyecto.md`) |

El POE **secuencia** estas piezas. Si un paso del POE se puede resolver invocando una de ellas, se invoca — no se reescribe su lógica acá.

---

## A. ABRIR — apertura de sesión (pasos numerados)

Al iniciar CUALQUIER sesión de trabajo, en este orden, antes de ejecutar la primera petición:

1. **Cargar estado durable.** Leer `<repo>/.nexus/_handoff.md` si existe (lo dejó `PreCompact` o el cierre de la sesión anterior). Es la memoria de "dónde quedamos".
2. **Knowledge-First.** Si el proyecto tiene `.nexus/`, correr `/nexus` (entrypoint): dashboard del estado + siguiente acción razonable. En proyectos NEXUS-activos esto es obligatorio antes de tocar código (regla del hook `UserPromptSubmit`).
3. **Leer el charter.** Si el proyecto tiene `PROYECTO.md`, leer su **P6 (fase actual + siguiente paso)** y sus **OQs abiertas**. *(Este es el "paso 3 del POE" que referencia `NEXUS-ciclo-de-proyecto.md`.)*
4. **Recuperar memoria.** `mem_context` / `mem_search` sobre el foco de hoy — traer decisiones y contexto de sesiones previas.
5. **Declarar el foco.** Enunciar en una línea qué se va a lograr en esta sesión. Si hay ambigüedad de alcance, confirmarlo con Omar antes de arrancar.

> Sesión fresca tras `/clear` o compactación: los pasos 1 y 4 son los que reconstruyen el contexto perdido — no los saltees.

---

## B. TRABAJAR — durante la sesión (el POE enruta, no ejecuta)

- **Cada intención** → skill vía CORE §24. En proyectos NEXUS-activos: NEXUS primero, siempre.
- **Cada tarea no trivial** → anclar con `nexus-anclaje` (escribe `_task_contract.json`, enciende el scope-guard) y ejecutar con **Plan Vivo** (plan visible, `[ ]/[>]/[x]/[~]/[+]`).
- **Cada decisión con incógnita** → **Regla Cero**: registrar la OQ, no adivinar en silencio.
- **Vigilar drift** con los proxies de `nexus-anclaje` P.B (≥8–10 tool calls sin avanzar, repetir preguntas ya respondidas, corrección ≥2 veces, no poder citar el contrato). Al disparar → re-anclar (P.C) o recomendar intervención de contexto (P.D: `/compact`, `/clear`, `/rewind`).

El POE no añade reglas de trabajo propias: garantiza que en cada momento esté corriendo el protocolo correcto.

---

## C. CERRAR — cierre de sesión (pasos numerados)

Antes de dar la sesión por terminada (o al pivotar de foco):

1. **Actualizar el charter.** `PROYECTO.md` P6 (dónde quedamos, siguiente paso concreto). Si se cerró un gate, re-interrogar P7 ("¿qué no estamos cubriendo?").
2. **Escribir el handoff.** Crear/actualizar `<repo>/.nexus/_handoff.md` con el estado durable para la próxima sesión (plantilla de `nexus-anclaje`). Es lo que sobrevive a `/clear`.
3. **Cerrar la memoria.** `mem_session_summary`: objetivo, hallazgos, logrado, próximos pasos, archivos relevantes.
4. **Apagar contratos.** Todo `_task_contract.json` activo → `"active": false` (evita bloquear trabajo futuro fuera del scope viejo).
5. **Cerrar el Plan Vivo con su status calculado.** Correr `python ~/.claude/nexus/tools/progreso.py --sesion` (y `--plan <ruta>` por cada plan tocado) y dejar el resultado en el handoff: estado explícito, completo o cerrado-con-pendientes, con cada `[ ]` con destino. El porcentaje sale del comando, no de contar a mano — el campo de estado escrito a mano sobrevivió 22 días vacío en un repo real antes de que esto se cableara.

> `/clear` JAMÁS antes del paso 2 — es irreversible. El handoff se escribe primero.

---

## 4. Estado durable — quién es dueño de qué artefacto

El POE corrige el error de categoría: cada nivel de la jerarquía tiene su propio artefacto durable y su propio dueño. El POE **no** es dueño de `_task_contract.json` (eso es TAREA/anclaje).

| Nivel | Artefacto durable | Dueño | Alcance temporal |
|---|---|---|---|
| **SESIÓN (POE)** | `_handoff.md` + engram session summary | este protocolo | entre sesiones |
| TAREA | `_task_contract.json` | `nexus-anclaje` | dentro de una tarea |
| PROYECTO | `PROYECTO.md` | `NEXUS-ciclo-de-proyecto.md` | vida del proyecto |
| TRANSVERSAL | `OPEN_QUESTIONS.md` / sección OQs | `NEXUS-regla-cero.md` | permanente |

---

## 5. Promoción a hook (cuándo la prosa deja de alcanzar)

Una regla de comportamiento que Claude **viola ≥2 veces** (en la misma o distintas sesiones) deja de ser "instrucción confiada" y se **promueve a hook** — enforcement determinista, no dependiente de que el modelo recuerde. La prosa se cumple ~70%; el hook, 100%.

*(Esta es la "regla del POE, sección 5" que referencia `NEXUS-ciclo-de-proyecto.md` §6.4. Es el criterio único para decidir cuándo una regla de cualquier nivel se convierte en hook.)*

Precedentes ya cableados: scope-guard de `nexus-anclaje` (`PreToolUse`), Knowledge-First (`UserPromptSubmit`), consistencia de framework (`pre-commit`).

---

## 6. Lo que este protocolo NO hace

- No enruta por intención (eso es CORE §24) ni lo copia.
- No vigila scope ni edita el contrato de tarea (eso es `nexus-anclaje` + sus hooks).
- No lleva el checklist de la tarea (eso es Plan Vivo).
- No auto-verifica el trabajo de las skills (eso es la Tarjeta de Skill §22).
- No ejecuta `/clear` `/compact` `/rewind` — los recomienda; los tipea Omar.
