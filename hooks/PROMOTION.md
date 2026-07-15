# Promoción de reglas de comportamiento a hooks (item 4 de la cadena §6)

Una regla de comportamiento en prosa se cumple ~70%; un hook determinista, ~100%. Este
documento es el **registro vivo + procedimiento** para decidir cuándo y cómo una regla deja
de ser "confianza" y pasa a "enforcement".

**Criterio (fuente única): `NEXUS-poe.md` §5** — una regla violada **≥2 veces** (misma o
distintas sesiones) es candidata a hook. No se re-enuncia acá.

> **Límite honesto (Regla Cero):** el conteo de violaciones es **juicio humano**, no está
> automatizado. Detectar de forma confiable "esta regla se violó 2 veces entre sesiones"
> requeriría un clasificador de intención sobre transcripts que sería flaky — y un detector
> flaky que promueve o no promueve al azar es peor que este registro manual. El architect (o
> Claude, al notar el patrón) tacha la violación acá; al llegar a 2, se ejecuta el procedimiento.

---

## Procedimiento de promoción (patrón probado — gate PROYECTO.md, sesión 2026-07-08)

1. **Script** en `~/.claude/hooks/<nombre>.py` — fail-safe (excepción → exit 0 sin salida,
   nunca entorpece la sesión) y, si bloquea, **fail-open ante la duda** (un guard con muchos
   falsos-positivos se desactiva por frustración = 0% de confianza).
2. **Batería de pruebas** en scratchpad — casos deny + allow + robustez (stdin inválido,
   artefacto ausente/ilegible). No se cablea hasta 100% verde. Las pruebas atrapan los bugs
   reales (ej.: `"" in "-=<"` da True; regex sin `\s+`).
3. **Cablear** vía el WIRING de `hooks/install/install.py` (no editar `settings.json` a mano:
   es local/gitignored; el instalador se versiona y es idempotente/no-destructivo).
4. **Re-correr el instalador** y verificar idempotencia (correr 2× no duplica) + preservación
   de hooks ajenos.
5. **Prueba viva** end-to-end con JSON real por stdin (deny/allow/no-brick).
6. **Documentar**: mover la regla de "prosa" a "hook" en el registro de abajo + nota en el
   protocolo de origen.

---

## Registro de reglas de comportamiento

### Ya promovidas a hook (enforced)

| Regla | Hook | Evento | Origen |
|---|---|---|---|
| NEXUS antes que el código en proyectos `.nexus/` | `knowledge_first.py` | UserPromptSubmit | CORE §24 |
| No editar fuera del scope de la tarea activa | `scope_guard.py` (nexus-anclaje) | PreToolUse | nexus-anclaje |
| No escribir código de producto sin `PROYECTO.md` aprobado | `proyecto_gate.py` | PreToolUse (Edit/Write + Bash) | CICLO §6.3 |
| Inyectar P6 del charter al abrir sesión | `proyecto_sessionstart.py` | SessionStart | CICLO §6.2 |

### Candidatas en prosa (aún NO hook — vigiladas)

| Regla | Protocolo | Violaciones | ¿Por qué aún no? |
|---|---|---|---|
| Plan Vivo: plan visible en archivo, estados, cierre explícito | `~/.claude/CLAUDE.md` | 0 | difícil de enforçar por hook (juicio sobre "hubo plan"); revisar si reincide |
| POE: ritual abrir/cerrar sesión (handoff, session summary, contratos off) | `NEXUS-poe.md` | 0 | el cierre podría chequearse en un hook `Stop`; candidato futuro |
| Regla Cero: registrar OQ ante incógnita, no adivinar | `NEXUS-regla-cero.md` | 0 | requiere detectar "decisión bajo incógnita" — no mecanizable hoy |
| Aprobar `PROYECTO.md` para construcción nueva (arranque) | CICLO §6.1 | 0 | el *código* ya lo frena `proyecto_gate`; la *disciplina de arranque* es prosa |
| Ambiente es configuración: no ramas env/*, no condicionales de ambiente en lógica | CORE §2.7 | 0 | mecanizable como PreToolUse (leak guard: detectar condicional/endpoint de ambiente en el diff de Edit/Write sobre rutas de negocio); promover al reincidir o cuando un proyecto activo lo adopte formalmente |

*Última revisión: 2026-07-08. Al registrar una violación, sumá 1 y datá; al llegar a 2, corré el procedimiento.*
