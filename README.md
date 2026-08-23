# NEXUS — Framework de Conocimiento de Proyecto para IAs

> **NEXUS convierte tu codebase en conocimiento estructurado y persistente que Claude
> puede razonar con precisión, sesión tras sesión — y que viaja con el repo, para todo el equipo.**

Sin NEXUS, Claude empieza cada sesión desde cero y adivina la estructura del proyecto.
Con NEXUS, tiene un mapa vivo: endpoints, reglas de negocio con evidencia `file:line`,
flujos modelados, y un ciclo de detección de drift que mantiene todo sincronizado con
el código real.

Y como el conocimiento se commitea, quien clona el repo **hereda lo ya entendido** en vez
de re-derivarlo: la corrida cara del pipeline se paga una vez, no una por persona.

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

El instalador copia el framework a `~/.claude/`, **cablea los hooks de enforcement** y
te dice que reinicies Claude Code. Verifica que quedó bien:

```
/nexus-health                              # en Claude Code — debe dar HEALTHY
python ~/.claude/nexus/tools/check_wiring.py   # debe dar VERDE
```

Ese segundo check no es opcional: una instalación con las skills sanas y los hooks
apagados **parece** funcionar. Es el modo de fallo que no avisa.

---

## Requisitos

- **git**
- **Python 3** en el PATH (`python`, `py` o `python3`) — **no es opcional**: los 10 hooks
  de enforcement y todos los checks del framework son Python. El instalador aborta si no
  lo encuentra. En Windows, si `python` abre la Microsoft Store, desactiva el alias en
  *Configuración → Aplicaciones → Alias de ejecución de aplicaciones*.
- [Claude Code](https://claude.ai/code) CLI (`claude` en terminal)
- Repos bajo control de git

No hay `pip install`: los hooks y los checks usan **solo la stdlib**.

---

## Primer uso

**Proyecto donde nadie corrió NEXUS todavía:**

```
/nexus-entrypoint    # estado del proyecto (crea .nexus/ si no existe)
/nexus-prepare       # corre el pipeline completo
```

PREPARE pausa en cada decisión real (Profile Review, Map Review, hallazgos critical).
No saltea gates.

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
Lo único que queda fuera del control de versiones son 7 archivos de estado de sesión:
`.lock`, `_task_contract.json`, `_anchor_counter.json`, `_handoff.md`, `_plan-*.md`,
`_parte-*.yaml` e `invocations.log`.

> **Antes del primer commit en un repo:** los artefactos citan código con `file:line` y
> llevan excerpts. En un repo privado del equipo es lo esperado; si el repo es público,
> decidilo a conciencia. El scrubbing de secretos (INV-005) aplica siempre.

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

Disponibles en cualquier momento. No hace falta memorizarlas — NEXUS rutea por intención.

| Skill | Trigger natural |
|---|---|
| `/nexus-fix` | "hay un bug", "esto no funciona", "error en X" |
| `/nexus-debug` | "¿por qué pasa X?", "traza la ejecución" |
| `/nexus-correct` | "implementa este fix", "corregí eso" |
| `/nexus-testing` | "prueba esto", "¿se rompió algo?" |
| `/nexus-bugs` | "bugs pendientes", "estado de los bugs" |
| `/nexus-design` → `/nexus-build` | "quiero agregar X", función nueva (`cambio`, no `defecto`) |
| `/nexus-impact` | "¿qué se rompe si cambio X?" — blast radius antes de tocar |
| `/nexus-trace` | "¿dónde está BR-144?", "¿qué tests cubren este flujo?" |
| `/nexus-validate` | "¿está bien modelado esto?", "¿debería funcionar así?" |
| `/nexus-capture` | "recuerda que…", capturar una decisión |
| `/nexus-code-review` | "¿esto contradice una regla documentada?" (explícito) |
| `/nexus-rpe` | "¿en qué orden aplico los fixes?", ≥8 hallazgos |
| `/nexus-charter` | "arma el charter", sembrar el `PROYECTO.md` |
| `/nexus-refine-hu` → `/nexus-rule-validator` → `/nexus-bootstrap` | proyecto nuevo sin código (greenfield) |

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
Nuevos perfiles se agregan en `nexus/stack_profiles/`, sin tocar ninguna skill.

---

## Contribuir

Si vas a modificar el framework (no solo usarlo), activa los guards de pre-commit una vez:

```bash
bash hooks/install-hooks.sh        # o: hooks\install-hooks.ps1 en Windows
```

No se activan solos — `core.hooksPath` vive en `.git/config`, que no viaja en un clone.
Antes de tocar nada, leé `nexus/framework_coupling.md`: es la fuente única de "si tocas X,
actualiza Y", y cubre lo que el gate mecánico **no** puede ver.

Documentación completa: [`nexus/INSTALL.md`](nexus/INSTALL.md) · [`nexus/CORE.md`](nexus/CORE.md)

---

## Versión

**NEXUS-CORE v1.28.0** — 27 skills canonical · 7 invariantes · 3 stack profiles

Historial de cambios MINOR: [`nexus/migrations/MINOR_CHANGES.md`](nexus/migrations/MINOR_CHANGES.md)
