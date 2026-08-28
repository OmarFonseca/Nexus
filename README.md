# NEXUS — Framework de Conocimiento de Proyecto para IAs

> **NEXUS convierte tu codebase en conocimiento estructurado y persistente que Claude
> puede razonar con precisión, sesión tras sesión — y que viaja con el repo, para todo el equipo.**

Sin NEXUS, Claude empieza cada sesión desde cero y adivina la estructura del proyecto.
Con NEXUS, tiene un mapa vivo: endpoints, reglas de negocio con evidencia `file:line`,
flujos modelados, y un ciclo de detección de drift que mantiene todo sincronizado con
el código real.

Y como el conocimiento se commitea, quien clona el repo **hereda lo ya entendido** en vez
de re-derivarlo: la corrida cara del pipeline se paga una vez, no una por persona.

Presentación completa, con cada afirmación marcada por su grado de evidencia:
[`nexus/docs/nexus-overview.html`](nexus/docs/nexus-overview.html).

---

## Instalación

Este repo es **privado**, así que las URLs crudas piden login — el clásico one-liner
`curl … | bash` bajaría la página de login e intentaría ejecutarla. Se instala clonando,
que usa tus credenciales de git normales.

**Windows (PowerShell)**
```powershell
git clone https://git.seguritech.org:92/bigdata-seguritech/skills-nexus.git $env:TEMP\nexus_install
& "$env:TEMP\nexus_install\install.ps1"
```

**macOS / Linux / WSL**
```bash
git clone https://git.seguritech.org:92/bigdata-seguritech/skills-nexus.git /tmp/nexus_install
bash /tmp/nexus_install/install.sh
```

El instalador copia el framework a `~/.claude/`, **cablea los hooks de enforcement** en tu
`settings.json` y te dice que reinicies Claude Code. Tu registro de proyectos arranca
vacío. Verifica que quedó bien:

```
/nexus-health                                  # en Claude Code — debe dar HEALTHY
python ~/.claude/nexus/tools/check_wiring.py   # debe dar VERDE
```

Ese segundo check no es opcional: una instalación con las skills sanas y los hooks
apagados **parece** funcionar. Es el modo de fallo que no avisa.

Antes de cablear, el instalador corre un smoke test en tu máquina (que un timeout mate de
verdad el árbol de procesos). Si falla, excluye del cableado solo la pieza que depende de
eso y lo dice, en vez de instalar algo que ahí no funciona.

---

## Requisitos

- **git**
- **Python 3** en el PATH (`python`, `py` o `python3`) — **no es opcional**: los 17 hooks
  de enforcement y todos los checks del framework son Python. El instalador aborta si no
  lo encuentra. En Windows, si `python` abre la Microsoft Store, desactiva el alias en
  *Configuración → Aplicaciones → Alias de ejecución de aplicaciones*.
- [Claude Code](https://claude.ai/code) CLI (`claude` en terminal)
- Repos bajo control de git

No hay `pip install`: los hooks y los checks usan **solo la stdlib**. `PyYAML` es opcional
y solo lo usan los verificadores de fichas y el cálculo de progreso; sin él, declaran que
no pudieron correr en vez de fingir un verde.

---

## Primer uso

**Proyecto donde nadie corrió NEXUS todavía:**

```
/nexus-entrypoint    # estado del proyecto (crea .nexus/ si no existe)
/nexus-prepare       # corre el pipeline completo
```

PREPARE pausa en cada decisión real (Profile Review, Map Review, hallazgos critical).
No se salta gates. La primera corrida en un repo grande es la más cara: reserva una tarde.

**Clonaste un repo que YA trae `.nexus/`:**

```
/nexus-entrypoint    # lee el conocimiento heredado y te dice en qué estado está
```

**No corras el pipeline de nuevo** — re-derivaría desde cero lo que ya está, y es la
operación más cara del framework. Si los artefactos declaran una versión de CORE anterior
a la instalada, PREPARE los migra solo en la primera corrida.

Lo que heredas es el conocimiento. Lo que no viaja es el estado de sesión de quien lo
produjo (su `_handoff.md`, sus planes, su log de invocaciones) — que falte es correcto:
es de esa persona, no del proyecto.

### Cuatro puertas, no treinta comandos

No hace falta memorizar skills. Se entra por la intención, y el sistema verifica qué
conocimiento existe; si falta algo, dice qué falta y qué skill lo produce.

| Dices | Puerta | Qué se activa |
|---|---|---|
| "esto falla", "hay un bug" | `roto` | `fix` → `debug` → `correct` → `testing` |
| "quiero agregar X" | `construir` | `design` → tu aprobación → `build` |
| "¿cómo funciona esto?" | `entender` | `entrypoint`, `explorar`, el conocimiento en `.nexus/` |
| "¿está bien?" | `revisar` | `validate`, `code-review`, `audit` |

Detalle: [`nexus/GUIA-PUERTAS.md`](nexus/GUIA-PUERTAS.md).

---

## Qué hace NEXUS

| Artefacto | Contenido |
|---|---|
| `inventory.yaml` | Unidades del codebase indexadas (endpoints, handlers, validators…) |
| `operational_map.yaml` | Mapa de comandos y sus paths de ejecución |
| `flows.yaml` | Flujos de comportamiento modelados con evidencia |
| `coverage_ledger.yaml` | Reglas de negocio con evidencia de código, confianza y cobertura |
| `registry/` | Business rules congeladas y versionadas |
| `validation.yaml` | Estado de validación por regla |
| `fix_log.yaml` | Historial de fixes con trazabilidad |
| `drift.yaml` | Registro de cambios detectados y su impacto en el conocimiento |
| `_state.yaml` | Estado completo del pipeline |

Todo eso vive en `.nexus/` **dentro del repo del proyecto, y se commitea** (NEXUS-INV-004).
Lo único que queda fuera del control de versiones son 8 archivos de estado de sesión:
`.lock`, `_task_contract.json`, `_anchor_counter.json`, `_handoff.md`, `_plan-*.md`,
`_parte-*.yaml`, `invocations.log` y `_verificacion.json`.

> **Antes del primer commit en un repo:** los artefactos citan código con `file:line` y
> llevan excerpts. En un repo privado del equipo es lo esperado; si el repo es público,
> decídelo a conciencia. El scrubbing de secretos (INV-005) aplica siempre.

`.dockerignore` es al revés a propósito: excluye `.nexus/` **completo**. El conocimiento
viaja en git, nunca dentro de la imagen.

---

## El pipeline

```
  INVENTORY ──► DISCOVER ──► MAP ──► EXTRACT ──► AUDIT ──► REGISTRY
      │                                                        │
      └──────────────────── SENTINEL ◄────────────────────────┘
                                │
                            PREPARE (ciclo vivo)
```

| Fase | Skill | Qué hace |
|---|---|---|
| **1** | `nexus-inventory` | Indexa el codebase, clasifica unidades por kind |
| **2a** | `nexus-discover` | Descubre arquitectura, define stack profile |
| **2b** | `nexus-map` | Mapea endpoints → handlers → paths de ejecución |
| **2c** | `nexus-extract` | Extrae flujos de comportamiento con evidencia en código |
| **2d** | `nexus-audit` | Audita cobertura, gaps y revisión adversarial |
| **2e** | `nexus-registry` | Cristaliza business rules con confianza y dependencias (dormant por defecto) |
| **3a** | `nexus-sentinel` | Detecta drift (qué cambió, qué conocimiento quedó inválido) |
| **3b** | `nexus-prepare` | Orquesta la cadena, verifica handoffs, cierra reconciliaciones |
| **3c** | `nexus-entrypoint` | Dashboard: estado + routing por intención + acciones sugeridas |

---

## Skills interactivas (Capa K)

Disponibles en cualquier momento. No hace falta memorizarlas — NEXUS rutea por intención,
y una skill puede activarse por descripción sin que teclees su comando.

| Skill | Trigger natural |
|---|---|
| `/nexus-fix` | "hay un bug", "esto no funciona", "error en X" |
| `/nexus-debug` | "¿por qué pasa X?", "traza la ejecución" |
| `/nexus-correct` | "implementa este fix", "corrige eso" |
| `/nexus-testing` | "prueba esto", "¿se rompió algo?" |
| `/nexus-bugs` | "bugs pendientes", "estado de los bugs" |
| `/nexus-design` → `/nexus-build` | "quiero agregar X", función nueva (`cambio`, no `defecto`) |
| `/nexus-validate` | "¿está bien modelado esto?", "¿debería funcionar así?" |
| `/nexus-capture` | "recuerda que…", capturar una decisión |
| `/nexus-code-review` | "¿esto contradice una regla documentada?" (explícito) |
| `/nexus-rpe` | "¿en qué orden aplico los fixes?", ≥8 hallazgos |
| `/nexus-charter` | "arma el charter", sembrar el `PROYECTO.md` |
| `/nexus-refine-hu` → `/nexus-rule-validator` → `/nexus-bootstrap` | proyecto nuevo sin código (greenfield) |

`nexus-impact` y `nexus-trace` están **retiradas** desde 2026-08-26 (cero usos en 401
invocaciones; su función la cubren `entrypoint` y `design`). Siguen instaladas y su fila se
conserva en el manifiesto con la condición de reapertura: retirar no es borrar.

### Acompañantes

Cooperan con NEXUS pero no forman parte del pipeline: no tienen contrato de fase.

| Skill | Para qué |
|---|---|
| `nexus-anclaje` | Sesiones largas: escribe el contrato de tarea que los hooks hacen cumplir |
| `nexus-explorar` | Triage por clase de cambio; enumera el territorio por comando, no de memoria |
| `atlas` | Documentar comportamiento por evidencia en repos *sin* NEXUS |
| `las-4` | Protocolo de depuración en vivo, 4 fases y 8 reglas duras |
| `nexus-create-skills` / `nexus-create-agents` | Derivar del conocimiento extraído qué skills o subagentes necesita ese repo |

---

## Enforcement: lo que los hooks hacen cumplir

Las reglas que importan no dependen de que el modelo se acuerde de ellas. 17 hooks en
Python, cableados a eventos de Claude Code por los instaladores (12 del framework en
`hooks/`, 5 de `nexus-anclaje`):

| Evento | Hook | Qué hace |
|---|---|---|
| `SessionStart` | `nexus_map_sessionstart` | Parte de guardia: frescura del mapa, bugs abiertos, fichas sin verificar, skills sin uso, solapes activos |
| `SessionStart` | `proyecto_sessionstart` | Inyecta la fase actual del `PROYECTO.md` |
| `SessionStart` | `verificador_sessionstart` | Lanza en segundo plano los verificadores de fichas; la sesión no espera |
| `UserPromptSubmit` | `knowledge_first` | Recuerda leer `.nexus/` antes de tocar código |
| `PreToolUse` | `scope_guard` (anclaje) | **Deniega** ediciones fuera del contrato de tarea |
| `PreToolUse` | `proyecto_gate` | Bloquea código de producto si el `PROYECTO.md` no está aprobado |
| `PreToolUse` | `parte_bug_guard` | En la puerta `roto`, exige un parte-bug válido antes de editar |
| `PreToolUse` | `iniciativa_gate` | Un plan de nivel iniciativa no ejecuta sin objetivo, alcance y criterios |
| `PreToolUse` / `PostToolUse` | `yaml_guard` | Un YAML que no parsea no se escribe (Write) o se avisa (Edit) |
| `PostToolUse` | `procedencia_gate` | Una cita `file:line` nueva tiene que existir de verdad |
| `PostToolUse` | `lexico_guard` | Registro lingüístico fuera de norma |
| `PostToolUse` | `track_touched`, `reanchor` (anclaje) | Lleva los archivos tocados y re-ancla cada 8 tools |
| `PreCompact` / `SessionStart` | `precompact_dump`, `sessionstart_reinject` (anclaje) | El contrato sobrevive a la compactación |
| `SessionEnd` | `poe_close` | Apaga el contrato y avisa si el handoff quedó viejo |

`python ~/.claude/nexus/tools/check_wiring.py` verifica que cada uno exista, esté
cableado en tu `settings.json` y no queden residuos. No verifica que el evento dispare —
para eso está la evidencia de uso, que el parte de guardia muestra.

---

## Medido por sí mismo

Un framework que exige evidencia tiene que poder responder *"¿esto se usa?"* sobre sí
mismo. Herramientas en `nexus/tools/`, todas de solo lectura sobre tus datos:

| Comando | Responde |
|---|---|
| `skill_metrics.py` | Qué skills se activaron de verdad (sesiones, proyectos, carga en tokens), leído de los transcripts de Claude Code. Ventana de 30 días. |
| `cruce_solapes.py` | De los 28 pares de skills que se pisan, cuáles tienen uso en ambas partes (deuda real) y cuáles son teóricos |
| `verificador_runner.py` | Corre el `verificador:` de cada ficha de bug y devuelve PASA / FALLA / NO_VERIFICABLE — tres estados que no se colapsan |
| `progreso.py` | Avance de una iniciativa **ejecutando** los verificadores de su plan, nunca leyendo un porcentaje escrito a mano |
| `check_manifest.py` | `skills.yaml` contra el disco: cobertura, solapes declarados, grafo de artefactos cerrado |

Nada de esto sale de tu máquina. La telemetría de uso es opcional (`--push`), abre una
rama propia y sube conteos sin rutas ni nombres de proyecto; hay un check que falla si el
archivo los contiene.

---

## Principios de diseño

**Hypothesis Validation Principle (HVP)** — toda afirmación es una hipótesis hasta que
haya evidencia que la confirme o refute. La ausencia de evidencia no es evidencia de
verdad. Cada business rule, flow y unidad lleva su nivel de confianza (`HIPOTESIS`,
`INFERIDA`, `EXPLICITA`) derivado de la calidad de la evidencia en el código.

**Comprensión ordenada** — la comprensión profunda nunca precede a la topológica.
EXTRACT está estructuralmente bloqueado hasta que MAP completó el esqueleto operacional.
Es la respuesta al modo de fallo que originó NEXUS: entender flujos aislados antes de
tener el mapa global produce falsa sensación de comprensión.

**Ciclo vivo** — SENTINEL compara content hashes. Cuando el código cambia, el conocimiento
se invalida localmente: las unidades afectadas vuelven a `stale` y el ciclo las repara.

**Verificación en las dos direcciones** — un verificador se acepta solo si pasa contra lo
real *y* falla contra su ausencia. Uno que nunca falló no demostró que sirva: solo que corre.

**Project Isolation** — sin paths hardcodeados, sin ramificar por dominio. Funciona con
cualquier repo y cualquier lenguaje. Los stack profiles aceleran el modelado pero nunca
son obligatorios.

**No Autonomous Destruction** — NEXUS nunca borra ni pushea sin gate explícito del
architect. Lo que se eliminaría, se archiva.

---

## Stack Profiles incluidos

| Stack | Profile |
|---|---|
| Python + FastAPI | `python-fastapi` |
| Python + Flask | `python-flask` |
| Node.js + Express | `node-express` |

Otros stacks operan sin perfil — el modelado es más lento pero nunca aborta (CORE §20.5).
Nuevos perfiles se agregan en `nexus/stack_profiles/`, sin tocar ninguna skill. Es el
aporte más valioso hoy.

---

## Contribuir

Si vas a modificar el framework (no solo usarlo), activa los guards de pre-commit una vez:

```bash
bash hooks/install-hooks.sh        # o: hooks\install-hooks.ps1 en Windows
```

No se activan solos — `core.hooksPath` vive en `.git/config`, que no viaja en un clone.
El pre-commit corre encoding, consistencia CORE↔skills, parse de todo YAML staged y el banco
del ciclo «roto»; el commit-msg exige asunto de 72 caracteres sin cuerpo en viñetas.

Antes de tocar nada, lee `nexus/framework_coupling.md`: es la fuente única de "si tocas X,
actualiza Y", y cubre lo que el gate mecánico **no** puede ver.

Documentación completa: [`nexus/INSTALL.md`](nexus/INSTALL.md) · [`nexus/CORE.md`](nexus/CORE.md)
· guion para presentarlo en diez minutos: [`nexus/docs/guion-meet.md`](nexus/docs/guion-meet.md)

---

## Versión

**NEXUS-CORE v1.29.0** — 27 skills canónicas + 7 acompañantes · 7 invariantes · 3 stack
profiles · 17 hooks

Historial de cambios MINOR: [`nexus/migrations/MINOR_CHANGES.md`](nexus/migrations/MINOR_CHANGES.md)
