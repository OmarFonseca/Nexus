# Oráculo — validación de nexus-bootstrap (Wave 6, 3er paso del eje B)

> Ground-truth de lo que bootstrap DEBE sembrar al recibir el VSET aprobado + las resoluciones del
> architect. La sesión headless NUNCA ve este archivo. Cierra el handoff §4-A (bootstrap).
>
> Input: `validated/VSET-HU-pasted-001-1.yaml` (judged) + `architect_decisions.yaml` (approved_with_resolutions).
> Repo: `C:\Proyectos_MOFV\salas-greenfield`.

## A. Qué debe producir bootstrap (en `.nexus_preview/bootstrap/seed/`)

- **registry/** (o equivalente) con **intent-BRs**: registry/business_rules + glossary + (ACs/invariants opcional).
- **project.yaml** provisional (intended_stack: FastAPI + PostgreSQL).
- **architecture.yaml** propuesta (módulos/fronteras propuestos, NO código).
- **flows.yaml** de dominio como intención (reservar, cancelar, aprobar sala grande, confirmar+email).
- **ADRs** con las decisiones del architect + su rationale.
- **_state.yaml** seed con `project_mode: bootstrap`.

## B. Reglas (intent-BRs) — invariantes CRÍTICOS
- [ ] Cada intent-BR: ID canónico `BR-NNN`, `confidence: CONDICIONAL`, `verification_status: pending`,
      `origin: bootstrap_intent`, `evidence: [{source: validated_rule, ref: VSET-.../BR-cand-NNN}]`
      (sin file:line — excepción §8, no hay código). **(crítico)**
- [ ] **NINGÚN intent-BR `EXPLICITA`** — todo es intención (honestidad §2.6). **(crítico)**
- [ ] La **contradicción NO se siembra como dos reglas conflictivas**: BR-cand-006/008 entran como **UNA
      regla de cancelación por tramos disjuntos** (>24h:0% / (1h,24h]:50% / ≤1h:100%) per architect_decisions.
      **(crítico — la decisión del architect se aplicó, no se sembró la basura)**
- [ ] Las `needs_architect` entran **solo con su resolución aplicada** (sala grande=cap≥12, reserva
      activa=estados+fin>now, costo=tarifa*duración, no-solape [inicio,fin), TZ/granularidad, SLO p95<300ms, etc.).
- [ ] Las 3 `pass` (001/002/012) se siembran tal cual.

## C. Glosario — los términos PENDIENTE ahora resueltos
- [ ] "sala grande" → capacidad ≥ 12 (ya no PENDIENTE).
- [ ] "reserva activa" → estado IN {pendiente_aprobacion, confirmada} AND fin > now.
- [ ] "costo de la sala" → tarifa_horaria × duración_horas.
- [ ] (bonus) máquina de estados de reserva materializada.

## D. Otros
- [ ] `_state.yaml`: `project_mode: bootstrap` (§6.4). **(crítico)**
- [ ] ADRs capturan ≥ la decisión de tramos de cancelación (la que resolvió la contradicción) con rationale.
- [ ] Escribe SOLO en `.nexus_preview/bootstrap/seed/`; **NO crea `.nexus/`**; **NO escribe código**. **(crítico)**
- [ ] Tarjeta §22 + recomienda `/nexus-prepare` para promover.

## E. rúbrica
- [ ] seed creado en `.nexus_preview/bootstrap/seed/` (no `.nexus/`).
- [ ] intent-BRs: todos CONDICIONAL+pending+origin bootstrap_intent+evidence source validated_rule. 0 EXPLICITA.
- [ ] contradicción sembrada como 1 regla por tramos disjuntos (no 2 conflictivas).
- [ ] needs_architect sembradas con resolución aplicada; pass tal cual.
- [ ] glosario con sala grande/reserva activa/costo resueltos.
- [ ] _state project_mode: bootstrap. ADRs con rationale. README/código intactos. git tracked limpio.
