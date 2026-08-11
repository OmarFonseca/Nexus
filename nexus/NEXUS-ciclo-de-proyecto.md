# NEXUS — CICLO DE PROYECTO (nivel faltante de la jerarquía)

**Versión 1.0 — Julio 2026 · Protocolo de COMPORTAMIENTO, no de referencia.**
**Estado: REFERENCIA — aún NO enforced (ver §6 y la caja de dependencias abajo).**
Cierra la jerarquía de NEXUS: **PROYECTO** (este documento) → SESIÓN (POE) → TAREA (Plan Vivo). El playbook maestro queda como referencia extendida; este protocolo es lo que se EJECUTA.

---

## ⚠ Estado de dependencias (honestidad de arranque — leer primero)

Este protocolo describe una jerarquía de 4 niveles (§7). Al momento de escribirse, **dos de esos niveles no existen todavía como artefacto/protocolo formal en el framework**. El documento se escribe igual, como REFERENCIA canónica, pero declara sus huecos en vez de fingirlos:

| Nivel referido | Estado real | Artefacto / dónde vive |
|---|---|---|
| **SESIÓN — "POE"** | ✅ REFERENCIA — formalizado en `nexus/NEXUS-poe.md` (Protocolo Operativo Estándar: abrir/trabajar/cerrar). Delega el routing en CORE §24, el anclaje en `nexus-anclaje`. | `_handoff.md` + engram session summary (durable de sesión). |
| **TRANSVERSAL — "Regla Cero / OPEN_QUESTIONS.md"** | ✅ REFERENCIA — formalizado en `nexus/NEXUS-regla-cero.md`. Generaliza R-05 (`R-05 ⊂ Regla Cero`): incógnita irreversible → detenerse; reversible → `[SUPUESTO]` visible. | `OPEN_QUESTIONS.md`, o la sección **`OQs abiertas`** de `PROYECTO.md` mientras no exista uno separado. |
| **TAREA — "Plan Vivo"** | ✅ Existe. Vive en el **CLAUDE.md global** (`~/.claude/CLAUDE.md`), siempre activo. | `.nexus/_plan-<tarea>.md` en proyectos NEXUS-activos; `PLAN-<tarea>.md` en el resto. |

**Consecuencia:** los tres niveles de apoyo ya existen como REFERENCIA. Lo único que sigue pendiente es §6 (cadena de enforcement: hooks + línea en el template de PREPARE) — se implementa como paso aparte, ahora ya sin referencias fantasma.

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

> **Automatización — `/nexus-charter`:** el arranque (puntos 2-3) no se hace a mano. La skill `nexus-charter` detecta el modo del repo (greenfield · avanzado con `.nexus/` · avanzado sin), pre-llena el `PROYECTO.md` con lo que NEXUS ya sabe (discover/map/extract) dejando el intent como `[OQ]`, y lo siembra en BORRADOR. El architect completa los `[OQ]` y pone `Estado: APROBADO`.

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
- Es la PRIMERA lectura del **paso A.3 del POE** (`NEXUS-poe.md`) en toda sesión del proyecto.

---

## 5. Comportamiento continuo (después del arranque)

- **Toda sesión** arranca leyendo `PROYECTO.md` (P6: dónde estamos) — es el paso A.3 de la apertura del POE (`NEXUS-poe.md`).
- **Toda respuesta a "¿cómo vamos?" / "¿qué sigue?"** se contesta desde P6, citándolo, no de memoria.
- **Todo desvío del proyecto** (petición que contradice P3/P4/P5) se señala: "esto contradice PROYECTO.md sección PX; ¿re-abrimos la decisión (OQ) o ajusto la petición?"
- **En cada cierre de gate:** re-preguntar P7 ("¿qué no estamos cubriendo?") y actualizar P6. Es la pregunta que más valor pierde si solo se hace al inicio.

---

## 6. Cadena de enforcement (✅ COMPLETA)

> Los cuatro items están cerrados: 1 y 2 y 3 implementados y probados; 4 operacionalizado como registro+procedimiento (`hooks/PROMOTION.md`).

1. **CLAUDE.md de todo proyecto NEXUS incluye, al inicio, la regla de arranque.** ✅ **IMPLEMENTADO.**
   **Ownership:** la sección `## NEXUS` del `CLAUDE.md` de proyecto tiene **un único productor — PREPARE §4.1** (CORE §24.3 lo blinda; HEALTH lo audita). La regla de arranque NO se agrega a mano: vive en el **template canónico de PREPARE §4.1** (subsección "Regla de arranque — construcción nueva: charter primero") y de ahí baja a cada proyecto que corra `/nexus-prepare`. Verificado: `check-consistency.py` C3 sigue verde (la regla no introduce skills `/nexus-*` nuevas).
2. **Hook SessionStart:** ✅ **IMPLEMENTADO** en `~/.claude/hooks/proyecto_sessionstart.py` (cableado por el instalador, matcher `startup|resume|clear|compact`). Si el repo tiene `PROYECTO.md`, inyecta al contexto su **Estado + P6 (fase actual + siguiente paso)** y —si está en BORRADOR— el aviso de que el gate de código está activo. Sin charter → silencio. Es el paso A.3 del POE automatizado. Verificado: 13/13 casos + prueba viva. Fail-safe: cualquier excepción → no inyecta (nunca entorpece el arranque).
3. **Hook PreToolUse (Write/Edit sobre código de producto):** ✅ **IMPLEMENTADO** en `~/.claude/hooks/proyecto_gate.py` (cableado en `settings.json`).
   - **Arming = opt-in por presencia del charter** (NO por `.nexus/`): `PROYECTO.md` **ausente** → gate inerte (no molesta a ningún repo); **presente + no-APROBADO** → bloquea código de producto; **APROBADO** (`Estado: APROBADO`) → permite. *(Corrección deliberada del "no existe → bloquear" original: machine-wide bloquearía todo repo sin charter, incluido este framework; ausente = inerte es la única semántica sana.)*
   - **Bias anti-falso-positivo:** solo bloquea fuente de código inequívoca; docs, tests, config, `.nexus/`, el propio `PROYECTO.md` y el framework siempre pasan. Ambiguo → permite.
   - **Frontera honesta (v2):** airtight en Edit/Write/MultiEdit/NotebookEdit **+ Bash con destino de escritura detectable** (redirección `>`/`>>`, heredoc, `tee`, `sed -i`, `dd of=`, cmdlets PS). Guard de Bash **quirúrgico**: deniega solo si el destino es código de producto (no por "capacidad de escritura" — eso bloquearía `mkdir`/`git add`/`npm`/`pytest`). Residual declarado (fail-open): escritura ofuscada no extraíble (`cp`/`mv`, `python -c`, intérpretes arbitrarios). Verificado: 25/25 casos Bash + 17/17 file-tool (no-regresión).
   - Verificado: 17/17 casos unitarios + no-auto-brick del framework + lifecycle real BORRADOR→APROBADO.
   - **Reproducible:** `settings.json` es local (gitignored), pero el cableado se reconstruye en cualquier máquina con `hooks/install/install.py` (idempotente, no-destructivo, backup) — hermano del instalador de `nexus-anclaje`. El instalador SÍ se versiona.
4. Instrucción violada 2 veces → se promueve a hook. ✅ **OPERACIONALIZADO** en `hooks/PROMOTION.md`: registro vivo de reglas (promovidas vs candidatas en prosa) + procedimiento probado (script fail-safe → batería de tests → WIRING del instalador → prueba viva). Criterio en `NEXUS-poe.md` §5. Límite honesto declarado: el conteo de violaciones es juicio humano, no auto-detector (sería flaky).

---

## 7. Jerarquía completa de NEXUS (referencia)

| Nivel | Protocolo | Pregunta que responde | Artefacto | Estado |
|-------|-----------|----------------------|-----------|--------|
| PROYECTO | Este documento | ¿Por qué, qué, cómo, con qué, qué falta? | `PROYECTO.md` | REFERENCIA (no enforced) |
| SESIÓN | POE (`NEXUS-poe.md`) | ¿Cómo arranco, trabajo y cierro hoy? | `_handoff.md` + engram summary | ✅ REFERENCIA |
| TAREA | Plan Vivo | ¿Qué estoy haciendo ahora mismo y qué sigue? | `.nexus/_plan-<tarea>.md` (NEXUS) · `PLAN-<tarea>.md` (resto) | ✅ activo (CLAUDE.md global) |
| TRANSVERSAL | Regla Cero (`NEXUS-regla-cero.md`) | ¿Qué no sabemos? | `OPEN_QUESTIONS.md` / sección OQs | ✅ REFERENCIA |

> **Nota de artefactos:** `_task_contract.json` es el durable del nivel **TAREA** (`nexus-anclaje`), no del nivel SESIÓN — corregido respecto de la v1.0 de este doc. El durable de SESIÓN es `_handoff.md` + el session summary de engram (ver `NEXUS-poe.md` §4).
