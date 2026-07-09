# NEXUS — CICLO DE PROYECTO (nivel faltante de la jerarquía)

**Versión 1.0 — Julio 2026 · Protocolo de COMPORTAMIENTO, no de referencia.**
**Estado: REFERENCIA — aún NO enforced (ver §6 y la caja de dependencias abajo).**
Cierra la jerarquía de NEXUS: **PROYECTO** (este documento) → SESIÓN (POE) → TAREA (Plan Vivo). El playbook maestro queda como referencia extendida; este protocolo es lo que se EJECUTA.

---

## ⚠ Estado de dependencias (honestidad de arranque — leer primero)

Este protocolo describe una jerarquía de 4 niveles (§7). Al momento de escribirse, **dos de esos niveles no existen todavía como artefacto/protocolo formal en el framework**. El documento se escribe igual, como REFERENCIA canónica, pero declara sus huecos en vez de fingirlos:

| Nivel referido | Estado real | Qué usar mientras tanto |
|---|---|---|
| **SESIÓN — "POE"** | `[PENDIENTE]` no formalizado. Lo más cercano hoy es **CORE §24** ("NEXUS en conversación activa"), que es una tabla de routing por intención, no un protocolo de abrir/trabajar/cerrar sesión. | CORE §24 (routing) + Plan Vivo (tarea) cubren en la práctica lo que el POE formalizaría. |
| **TRANSVERSAL — "Regla Cero / OPEN_QUESTIONS.md"** | `[PENDIENTE]` no existe como artefacto. No hay `OPEN_QUESTIONS.md` ni una "Regla Cero" en RULES.md (que llega hasta R-11). | Toda **"OQ"** que este protocolo mande registrar se anota en la sección **`OQs abiertas`** del propio `PROYECTO.md`, no en un archivo separado, hasta que el nivel TRANSVERSAL se construya. |
| **TAREA — "Plan Vivo"** | ✅ Existe. Vive en el **CLAUDE.md global** (`~/.claude/CLAUDE.md`), siempre activo. | Artefacto: `.nexus/_plan-<tarea>.md` en proyectos NEXUS-activos; `PLAN-<tarea>.md` en el resto. |

**Consecuencia:** §6 (cadena de enforcement) queda como diseño objetivo, NO implementado — no hay hooks nuevos ni edición de CORE/PREPARE derivadas de este documento todavía. Se implementará cuando POE y Regla Cero existan, para no cablear enforcement que apunte a piezas fantasma.

---

## 1. Disparador — cuándo aplica (automático, sin que Omar lo pida)

Este protocolo se activa SIEMPRE que se pida construir algo nuevo:
- Un proyecto o repo nuevo.
- Un módulo, agente, servicio o feature significativa dentro de uno existente.
- Un rediseño que cambia arquitectura o alcance.

**Prueba del disparador:** si la petición implica escribir código que hoy no existe y que vivirá más de una sesión → aplica. En caso de duda → aplica.

NO aplica a: fixes, tareas dentro de un plan ya aprobado, spikes marcados desechables.

> **Nota de solapamiento (NEXUS-aware):** en proyectos NEXUS-activos, buena parte de P1/P3/P4/P8 y los ADRs ya tienen dueño — el eje greenfield (`nexus-refine-hu → nexus-rule-validator → nexus-bootstrap`) para proyectos nuevos, y `nexus-design` para features nuevas en repos existentes. Este protocolo NO los reemplaza: aporta la capa que ellos no dan — el **charter vivo `PROYECTO.md`** (estado persistente), el **P6 "plan vigente" continuo** y el **P7 re-interrogado en cada gate**. bootstrap/design son génesis de una vez; esto es gobernanza continua. Cuando exista una skill de este nivel, debe **delegar** en esas skills, no duplicarlas.

---

## 2. Regla de comportamiento central

> Al recibir una petición de construcción, ANTES de proponer diseño o escribir código:
> 1. Buscar `PROYECTO.md` en la raíz (o el brief del módulo).
> 2. **Si no existe o está incompleto:** formular LAS PREGUNTAS DE ARRANQUE (sección 3). Proponer respuesta donde haya evidencia — marcada `[PROPUESTA]` con su fuente — y registrar OQ donde no la haya. Presentar el borrador de `PROYECTO.md` a Omar.
> 3. **No se escribe código de producto hasta que `PROYECTO.md` esté aprobado por Omar.**
> 4. Si existe y está aprobado: leerlo, citarlo, y trabajar dentro de él. Toda petición que lo contradiga → señalarlo antes de ejecutar.

Responder "¿qué quieres que construya?" sin haber corrido este protocolo es una violación. El protocolo ES la respuesta correcta a una petición de construcción nueva.

---

## 3. LAS PREGUNTAS DE ARRANQUE (si o sí, las 8 secciones)

Toda sección se responde, se marca `[PROPUESTA]` con evidencia, o genera OQ. **Prohibido dejarla vacía o en silencio.**

> **Dependencia:** el nivel TRANSVERSAL (Regla Cero / `OPEN_QUESTIONS.md`) aún no existe (ver caja de dependencias). Mientras tanto, toda "OQ" que estas secciones manden registrar se anota en la sección **`OQs abiertas` de `PROYECTO.md`**, no en un archivo separado.

### P1 — NECESIDAD (¿por qué existe esto?)
- ¿Qué dolor resuelve, de quién, con qué evidencia? ([D]/[I]/[H])
- ¿Qué pasa si NO se construye? ¿Cuál es la alternativa actual?
- ¿Por qué ahora?

### P2 — RESULTADO Y ÉXITO (¿qué existirá al final?)
- ¿Qué existe al terminar que hoy no existe? (en una frase)
- Métrica de éxito CON umbral, acordada con el stakeholder.
- ¿Quién declara el proyecto exitoso?

### P3 — SOLUCIÓN Y OPCIONES (¿cómo se plantea atender?)
- ¿Cuál es el enfoque propuesto?
- **Mínimo 2 opciones consideradas**, con trade-offs de cada una (costo, riesgo, tiempo, mantenimiento). Una sola opción = decisión sin analizar → OQ.
- ¿Por qué se elige esta? ¿Qué evidencia lo sostiene?
- ¿Prompt simple / workflow / agente? (escalera de simplicidad — justificar el peldaño)

### P4 — TECNOLOGÍAS (¿con qué?)
- Stack propuesto PIEZA POR PIEZA con justificación de cada una.
- Alternativas descartadas por pieza y motivo (una línea basta, pero existe).
- Restricciones que condicionan la elección (plataforma, licencias, on-premise/cloud, lo ya instalado).
- ¿Qué se construye vs se reutiliza vs se compra/adopta?

### P5 — CONSTRUCCIÓN (¿cómo se construirá?)
- Orden de construcción: esqueleto vertical primero (¿cuál es?), luego qué.
- Fases con gates y entregable verificable por fase.
- ¿Qué es lo más riesgoso/incierto? → eso se valida PRIMERO, no al final.
- Frontera determinista/LLM si aplica (qué garantiza código, qué razona el modelo).

### P6 — PLAN VIGENTE (¿dónde estamos y qué sigue?)
- Fase actual y estado de su gate.
- Siguiente paso concreto (uno, accionable).
- Qué está en pausa y por qué.

### P7 — NO-COBERTURA Y RIESGOS (¿qué NO estamos cubriendo?)
- Alcance negativo explícito: qué NO hace, qué se deja fuera A PROPÓSITO.
- Qué se está dejando fuera SIN querer → esta pregunta se re-hace en cada gate; lo que aparezca → OQ.
- Riesgos principales y amenazas (threat model si hay superficie de ataque).
- Dependencias externas y supuestos frágiles.

### P8 — ACTORES (¿quiénes?)
- Quién usa · quién responde por las salidas · quién aprueba gates · quién audita.

---

## 4. El artefacto: `PROYECTO.md` (plantilla fija)

```markdown
# PROYECTO: <nombre> · v<N> · <fecha> · Estado: [BORRADOR|APROBADO]
Aprobado por: <quién, cuándo>

## P1 Necesidad
## P2 Resultado y éxito
## P3 Solución y opciones     (tabla: opción | trade-offs | elegida y por qué)
## P4 Tecnologías             (tabla: pieza | elección | alternativas descartadas | motivo)
## P5 Construcción            (fases, gates, esqueleto vertical, riesgo-primero)
## P6 Plan vigente            (fase actual, gate, siguiente paso)
## P7 No-cobertura y riesgos
## P8 Actores

## Decisiones (AD-NNN)        → o referencia al archivo de ADs
## OQs abiertas               → hogar temporal de las OQ mientras no exista OPEN_QUESTIONS.md
## Historial de versiones
```

Reglas del artefacto:
- Es VIVO: P6 se actualiza al cerrar cada gate; P7 se re-interroga en cada gate.
- Se versiona; cambios de P1–P5 requieren aprobación de Omar (son re-aperturas).
- Es la PRIMERA lectura del paso 3 del POE `[PENDIENTE]` en toda sesión del proyecto (mientras el POE no exista: primera lectura al inicio de sesión, junto con CORE §24).

---

## 5. Comportamiento continuo (después del arranque)

- **Toda sesión** arranca leyendo `PROYECTO.md` (P6: dónde estamos) — integrado al inicio del POE `[PENDIENTE]`; hoy, al inicio de sesión.
- **Toda respuesta a "¿cómo vamos?" / "¿qué sigue?"** se contesta desde P6, citándolo, no de memoria.
- **Todo desvío del proyecto** (petición que contradice P3/P4/P5) se señala: "esto contradice PROYECTO.md sección PX; ¿re-abrimos la decisión (OQ) o ajusto la petición?"
- **En cada cierre de gate:** re-preguntar P7 ("¿qué no estamos cubriendo?") y actualizar P6. Es la pregunta que más valor pierde si solo se hace al inicio.

---

## 6. Cadena de enforcement (DISEÑO OBJETIVO — `[PENDIENTE de implementación]`)

> Nada de esta sección está cableado todavía. Se implementa cuando existan POE y el nivel TRANSVERSAL, para no apuntar enforcement a piezas fantasma. Se documenta el objetivo:

1. **CLAUDE.md de todo proyecto NEXUS incluye, al inicio, la regla de arranque.**
   **Corrección de ownership:** la sección `## NEXUS` del `CLAUDE.md` de proyecto tiene **un único productor — PREPARE §4.1** (CORE §24.3 lo blinda; HEALTH lo audita). Esta regla de arranque NO se agrega a mano: se incorpora al **template canónico de PREPARE** y de ahí baja a cada proyecto. Texto objetivo:
   ```
   REGLA DE ARRANQUE: ante cualquier petición de construir algo nuevo, ejecutar
   el protocolo NEXUS-ciclo-de-proyecto ANTES de diseñar o codificar.
   Lectura obligatoria de sesión: PROYECTO.md → OQs abiertas → contrato.
   ```
2. **Hook SessionStart:** verifica que `PROYECTO.md` existe; si no, inyecta recordatorio del protocolo. Si existe, inyecta P6 (fase actual + siguiente paso) al contexto.
3. **Hook PreToolUse (Write/Edit sobre código de producto):** bloquea si `PROYECTO.md` está en estado BORRADOR o no existe. (Enforcement duro del "no código sin aprobación" — la prosa se cumple ~70%; los hooks, 100%.)
4. Instrucción violada 2 veces → se promueve a hook.

---

## 7. Jerarquía completa de NEXUS (referencia)

| Nivel | Protocolo | Pregunta que responde | Artefacto | Estado |
|-------|-----------|----------------------|-----------|--------|
| PROYECTO | Este documento | ¿Por qué, qué, cómo, con qué, qué falta? | `PROYECTO.md` | REFERENCIA (no enforced) |
| SESIÓN | POE | ¿Cómo arranco, trabajo y cierro hoy? | `_task_contract.json` | `[PENDIENTE]` — hoy: CORE §24 |
| TAREA | Plan Vivo | ¿Qué estoy haciendo ahora mismo y qué sigue? | `.nexus/_plan-<tarea>.md` (NEXUS) · `PLAN-<tarea>.md` (resto) | ✅ activo (CLAUDE.md global) |
| TRANSVERSAL | Regla Cero | ¿Qué no sabemos? | `OPEN_QUESTIONS.md` | `[PENDIENTE]` — hoy: sección OQs de PROYECTO.md |
