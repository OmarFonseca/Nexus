# NEXUS — Framework de Conocimiento de Proyecto para IAs

> **NEXUS convierte tu codebase en conocimiento estructurado y persistente que Claude
> puede razonar con precisión, sesión tras sesión.**

Sin NEXUS, Claude empieza cada sesión desde cero y adivina la estructura del proyecto.
Con NEXUS, tiene un mapa vivo: endpoints, reglas de negocio con evidencia, flujos
modelados, y un ciclo de detección de drift que mantiene todo sincronizado con el código real.

---

## Instalación

**macOS / Linux / WSL**
```bash
bash <(curl -fsSL https://raw.githubusercontent.com/OmarFonseca/Nexus/main/install.sh)
```

**Windows (PowerShell)**
```powershell
irm https://raw.githubusercontent.com/OmarFonseca/Nexus/main/install.ps1 | iex
```

Verificar instalación en Claude Code:
```
/nexus-health
```

Si en cambio clonaste el repo para trabajar sobre el framework, activa los guards de
pre-commit una vez (`hooks/install-hooks.sh` o `hooks\install-hooks.ps1`); no se activan
solos. Ver `nexus/INSTALL.md` §9.

---

## Primer uso

En cualquier repo git, dentro de Claude Code:

```
/nexus-entrypoint    # muestra el estado del proyecto
/nexus-prepare       # corre el pipeline completo (primera vez)
```

NEXUS crea `.nexus/` en el directorio del proyecto y lo deja fuera del control de
versiones automáticamente.

---

## Qué hace NEXUS

NEXUS construye y mantiene una capa de conocimiento sobre tu proyecto:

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

---

## El pipeline

```
  INVENTORY ──► DISCOVER ──► MAP ──► EXTRACT ──► REGISTRY ──► AUDIT
      │                                                           │
      └──────────────────── SENTINEL ◄───────────────────────────┘
                                │
                            PREPARE (ciclo vivo)
```

| Fase | Skill | Qué hace |
|---|---|---|
| **1** | `nexus-inventory` | Indexa el codebase, clasifica unidades por kind |
| **2a** | `nexus-discover` | Descubre arquitectura, define stack profile, genera hypotheses |
| **2b** | `nexus-map` | Mapea endpoints → handlers → paths de ejecución |
| **2c** | `nexus-extract` | Extrae flujos de comportamiento con evidencia en código |
| **2d** | `nexus-registry` | Cristaliza business rules con confianza y dependencias |
| **2e** | `nexus-audit` | Audita cobertura, gaps y adversarial review |
| **3a** | `nexus-sentinel` | Detecta drift (qué cambió, qué conocimiento quedó inválido) |
| **3b** | `nexus-prepare` | Orquesta el pipeline, cierra reconciliaciones, genera CLAUDE.md |
| **3c** | `nexus-entrypoint` | Dashboard: estado + routing por intención + acciones sugeridas |

---

## Skills interactivas (Capa K)

Disponibles en cualquier momento durante el desarrollo:

| Skill | Trigger natural |
|---|---|
| `/nexus-fix` | "hay un bug", "esto no funciona" |
| `/nexus-validate` | "¿está bien modelado esto?" |
| `/nexus-correct` | "implementá este fix" |
| `/nexus-debug` | "¿por qué pasa X?" |
| `/nexus-capture` | "recordá que…", capturar una decisión |
| `/nexus-testing` | "probá esto", "¿se rompió algo?", fix aplicado |
| `/nexus-code-review` | "revisá este código", "¿está bien escrito?", pre-PR |
| `/nexus-rpe` | "¿en qué orden aplico los fixes?", planning pre-sprint, ≥8 hallazgos |

---

## Principios de diseño

**Hipótesis → Validado → Probado (HVP)** — nada se afirma sin evidencia. Cada
business rule, flow y unidad lleva un nivel de confianza (`HIPOTESIS`, `INFERIDA`,
`EXPLICITA`) derivado de la calidad de la evidencia en el código, no de cuánto
tiempo lleva en el sistema.

**Ciclo vivo** — SENTINEL compara content hashes en cada sesión. Cuando el código
cambia, el conocimiento se invalida localmente: las unidades afectadas vuelven a
`stale` y el ciclo PREPARE → re-EXTRACT → re-REGISTRY repara el gap.

**Project Isolation** — el framework no tiene paths hardcodeados. Funciona con
cualquier repo, cualquier lenguaje. Los stack profiles (FastAPI, Flask, Express)
aceleran el modelado pero nunca son obligatorios.

**No Autonomous Destruction** — NEXUS nunca borra ni commitea sin gate explícito
del architect. Todo lo que eliminaría se archiva (Regla 7). Todos los commits
requieren confirmación.

---

## Stack Profiles incluidos

| Stack | Profile |
|---|---|
| Python + FastAPI | `python-fastapi` |
| Python + Flask | `python-flask` |
| Node.js + Express | `node-express` |

Otros stacks operan sin perfil — el modelado es más lento pero nunca aborta (CORE §20.5).
Nuevos perfiles se agregan en `nexus/stack_profiles/`.

---

## Requisitos

- `git` instalado
- [Claude Code](https://claude.ai/code) CLI (`claude` en terminal)
- Repos bajo control de git

---

## Versión

**NEXUS-CORE v1.17.0** — 18 skills · 7 invariantes · 3 stack profiles

Historial de cambios MINOR: [`nexus/migrations/MINOR_CHANGES.md`](nexus/migrations/MINOR_CHANGES.md)
