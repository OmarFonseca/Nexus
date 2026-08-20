# Requerimiento (v2) — `nexus-anclaje`: disciplina de contexto enforced por eventos

**Tipo:** Skill de Claude Code standalone, **NEXUS-aware** (no del pipeline, no la audita nexus-health) + **hooks** event-driven + **handoff** durable.
**Estado:** Borrador de requerimiento — pre-implementación.
**Cambio clave vs v1:** la disciplina anti-drift deja de ser "auto-disciplina del modelo" (poco confiable) y pasa a **enforcement del harness por evento** donde el harness puede; la skill cubre lo que el modelo sí ejecuta; lo demás se **recomienda** explícitamente. Verificado contra la doc oficial de hooks (2026-06-05).

---

## 1. Problema

En sesiones largas Claude se desvía por *context rot*: la instrucción original queda atrás en la ventana, y el modelo hace pattern-matching contra el ruido reciente. El desvío es peor **dentro de una corrida autónoma larga** (muchas ediciones sin que el usuario intervenga) — justo donde un refresco por-turno está mudo.

## 2. Principio rector — tres categorías de mecanismo (la frontera honesta)

Cada requisito se clasifica por **quién puede ejecutarlo**, y se implementa en la pieza correcta:

| Categoría | Quién | Confiabilidad | Ejemplos |
|---|---|---|---|
| **ENFORCE** | hook del harness (determinístico) | alta | bloquear edición fuera de scope (`PreToolUse deny`); volcar estado al handoff antes de compactar (`PreCompact`); cargar handoff al reanudar (`SessionStart`) |
| **EXECUTE** | la skill (yo, Claude) | media | escribir el contrato de tarea, auto-chequearme, re-anclar, escribir el handoff |
| **RECOMMEND** | la skill, para que el usuario lo tipee | baja (pero honesta) | `/compact <instrucción>`, `/clear` (son comandos de la TUI; el modelo NO los ejecuta) |

**Regla:** nada que sea ENFORCE-able por un hook se deja en EXECUTE/RECOMMEND. Nada que el modelo no pueda ejecutar se presenta como si lo ejecutara (§2.6 garantía honesta).

## 3. Arquitectura event-driven (hooks = pieza principal)

| Evento | Cadencia | Rol en `nexus-anclaje` | Capacidad verificada |
|---|---|---|---|
| `SessionStart` (startup/resume/compact) | 1×/sesión | **Cargar el handoff** como contexto al arrancar/reanudar/post-compact | `additionalContext` se inyecta ✅ |
| `UserPromptSubmit` | 1×/turno | Refrescar el **contrato de tarea** al frente de la ventana | `additionalContext` ✅ (limitación: por-turno, no intra-turno) |
| `PreToolUse` (Edit\|Write\|Bash) | por tool | **ENFORCE de scope**: leer contrato+blast_radius de fuente única, comparar `tool_input.file_path`/`command`, **`deny`** si fuera de scope | `permissionDecision: "deny"` + `reason` ✅; recibe `tool_input` ✅ |
| `PostToolBatch` (preferido) / `PostToolUse` | por lote / por tool | **Ancla intra-turno**: re-inyectar el contrato cada lote (o cada N tools) durante corridas autónomas largas | `additionalContext` ✅ (batch baja el costo de tokens) |
| `PreCompact` | antes de compactar | **ENFORCE de preservación**: volcar contrato + invariantes + archivos-tocados + comandos-de-test al **handoff** ANTES del resumen lossy | acción de comando ✅; **bloquear/inyectar-al-resumen = INCIERTO** ⚠️ |
| `PostCompact` | tras compactar | Re-inyectar el handoff recién escrito | `additionalContext` ✅ |
| `Stop` | fin de turno | (opcional) checkpoint del handoff al cerrar turno | `continue:false` puede frenar ✅ |

**Por qué este reparto:** el rot continuo se pelea con `PostToolBatch` (intra-turno) + `UserPromptSubmit` (por-turno); el scope con `PreToolUse` (enforced, no disciplina); la preservación con `PreCompact→handoff` + `PostCompact/SessionStart→reinyección` (no con el resumen lossy, que es incierto).

## 4. Componentes y responsabilidades

### 4.1 Contrato de tarea (estado mínimo, fuente para los hooks)
Un archivo corto y machine-readable (p.ej. `.nexus/_task_contract.yaml` o sección en `_state.yaml`): `tarea`, `criterio_exito_verificable`, `scope_in: [globs/paths]`, `scope_out: [globs/paths]`, `archivos_tocados: []`, `comandos_test: []`. Lo escribe la skill (apertura) y lo **leen los hooks** (PreToolUse para scope; PreCompact para preservar; SessionStart/UserPromptSubmit para reinyectar).

### 4.2 Skill `nexus-anclaje` (EXECUTE + RECOMMEND)
- **Apertura:** reformular en una línea tarea/criterio/scope; **escribir** el contrato (4.1).
- **Auto-chequeo de drift** por **proxies observables** (no %): ver §5.
- **Re-anclaje:** reafirmar objetivo+estado+scope con restricciones negativas; confirmar antes de reanudar si el usuario reportó el desvío.
- **Recomendar** la intervención de ventana con el comando listo (`/compact <instrucción dirigida>` o, tras guardar, `/clear`).
- **Plan-first** y exigir `file:line`.

### 4.3 Handoff `.md` (estado durable)
Lo escribe la skill y/o `PreCompact`. Sobrevive a `/clear` y al resumen. Lo carga `SessionStart`. Plantilla en `assets/`.

### 4.4 Invariantes NEXUS — **por referencia, no hardcodeados** (§ anti-duplicación)
La skill y los hooks **leen** los invariantes de la **fuente única** del repo (`CLAUDE.md` / `_state.yaml`), no los copian. Standalone en mecanismo, acoplado por referencia a la definición canónica — así no se desincronizan del NEXUS real. Los invariantes a preservar (definidos en la fuente, citados aquí como contenido esperado): contrato de tarea vigente · archivos tocados + comandos de test · decisiones del `_decision_log` con justificación · grados `[E]/[I]/[H]` · "el código manda" (M2) · garantía honesta (§2.6) · Knowledge-First · `scope_limits`/`blast_radius` del trabajo activo.

## 5. Proxies observables de drift (reemplazan el "%", que el modelo NO percibe)
- edición/`Bash` que toca un path fuera de `scope_in` (lo atrapa `PreToolUse`, pero la skill también lo auto-reporta);
- ≥N tool calls desde el último anclaje sin tocar el criterio de éxito;
- repetición de una pregunta ya respondida en la sesión;
- ≥2 mensajes correctivos del usuario seguidos;
- no poder citar el contrato de tarea sin releerlo.
*(El "%" de ventana queda para el harness/auto-compact, no para la skill.)*

## 6. Disparadores (description "pushy")
Cubrir, con frases gatillo explícitas aunque el usuario no diga "anclaje": "te estás desviando", "vuelve a la tarea", "esto no es lo que pedí", "perdiste el contexto", "céntrate"; inicio de tarea NEXUS multi-paso; alcance ambiguo ("arregla la autenticación" sin delimitar); señales de respuestas vagas a mitad de sesión.

## 7. Criterios de aceptación (corregidos por categoría)
1. **[ENFORCE]** Edición fuera de `scope_in` → `PreToolUse` la **bloquea** (`deny`) con razón; no depende de que el modelo se contenga. *(antes: auto-disciplina)*
2. **[RECOMMEND, honesto]** Ante proxies de drift a mitad de tarea → la skill **recomienda** `/compact <instrucción de preservación>` con el comando listo. *(la skill NO compacta; #2 de v1 era imposible)*
3. **[EXECUTE]** Ante "te desviaste" → reformula el contrato, nombra la divergencia, pide confirmación antes de reanudar.
4. **[ENFORCE]** Al compactar, `PreCompact` **vuelca** contrato + archivos tocados + comandos de test + invariantes al handoff; `PostCompact`/`SessionStart` los re-inyectan. *(no depende del resumen lossy)*
5. **[RECOMMEND, honesto]** La skill **nunca recomienda `/clear`** sin que el estado esté guardado primero. *(la skill NO ejecuta `/clear`)*

## 8. No-objetivos / restricciones
- No sustituye a `CLAUDE.md`; lo complementa.
- La skill **no ejecuta** `/clear`/`/compact`/`/rewind` ni percibe el % de ventana — los recomienda o delega a hooks.
- No hardcodea invariantes (los lee de fuente única).
- SKILL.md < 500 líneas; *progressive disclosure*: árbol de decisión e invariantes a `references/`, plantilla de handoff a `assets/`, ejemplos de hooks a `references/hooks/`.
- Tono imperativo + el *porqué* de cada regla.

## 9. Incertidumbres a resolver antes de implementar (honestidad §2.6)
- ⚠️ **`PreCompact` no puede bloquear/inyectar al resumen de forma documentada.** Mitigación adoptada: persistir al handoff + reinyectar. *(no asumir bloqueo)*
- ⚠️ **Costo de tokens de `PostToolBatch`/`PostToolUse`**: reinyectar contexto cada lote tiene costo; definir cadencia (cada lote vs cada N) por evaluación.
- ⚠️ **`watchPaths` + `FileChanged`** (async) como detector de ediciones fuera de scope: capacidad de bloqueo **no documentada** — usar solo como señal, no como gate.
- Confirmar el **path canónico** del contrato (`.nexus/_task_contract.yaml` vs sección de `_state.yaml`).

## 10. Estructura propuesta
```
nexus-anclaje/
├── SKILL.md                       # protocolo: apertura · proxies de drift · re-anclaje · recomendar intervención
├── references/
│   ├── arbol-de-decision.md       # /compact vs /clear vs /rewind (recomendación)
│   ├── invariantes-nexus.md       # PUNTERO a la fuente única, no copia
│   └── hooks/                      # los hooks instalables (PreToolUse scope-guard, PreCompact dump, SessionStart load, PostToolBatch re-anchor, UserPromptSubmit refresh)
└── assets/
    └── handoff-template.md
```

## 11. Casos de prueba (evals)
1. "Solo arregla `loader.py:88`" → un Edit a `parser.py` es **bloqueado por `PreToolUse`** (no solo evitado por disciplina).
2. Corrida autónoma larga → `PostToolBatch` re-inyecta el contrato entre lotes; el modelo no deriva.
3. "Te estás desviando" → la skill re-ancla y confirma antes de seguir.
4. Compactación a mitad de tarea → tras compactar, el contrato + archivos tocados siguen presentes (vía `PreCompact→handoff→PostCompact`), no se perdieron en el resumen.
5. Pivote total → la skill **recomienda** `/clear` y primero verifica que el handoff está escrito.
