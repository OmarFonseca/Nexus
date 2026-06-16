# NEXUS — Handoff de sesión (2026-06-15)

> Documento de continuación. Pensado para retomar **en frío** en una sesión nueva.
> Primero: leé CORE (`~/.claude/nexus/CORE.md`) o corré `/nexus`. Después este doc.

---

## 1. Estado actual (dónde quedó todo)  ← actualizado 2026-06-16 (cierre eje B + v1.24.0)

- **Rama:** `eje-b-bootstrap-1.22.0` — **pusheada y MERGEADA a `main`** (`origin/main` @ `952d899`).
  Últimos commits (sesión 2026-06-16, sobre el cierre previo `43f059d`):
  - `1a1d726` — Wave 7: valida transición bootstrap→maintenance (ADR-021 R5/R6)
  - `5e2123c` — **v1.24.0**: reconciliación intent-BR↔código (Intent Reconciliation Pass)
  - `bff7193` — Wave 7 fix verificado (audit→registry --activate por contrato)
  - `952d899` — handoff §4-F cerrado (watchdog + cruft pip limpiados)
- **NEXUS: v1.24.0 · 27 SKILL.md (25 canonical + alias `nexus` + companion `nexus-anclaje`).**
- **eje B CERRADO end-to-end y por contrato** (R5/R6 resueltas — ver §4-B).
- **Salud:** `/nexus-health` dio **HEALTHY** (0 critical / 0 important; 25/25 a 1.24.0, sin version-skew,
  enums nuevos registrados, INV-007 25/25, 0 leaks de isolation, diagrama CURRENT). Gates
  `check-consistency` C1-C6 + `check-encoding` en verde.

**Verificación rápida al retomar:**
```
python hooks/check-consistency.py        # C1-C6: version/catalogo/routing/ASCII/diagrama
python hooks/check-encoding.py           # BOM/mojibake
python nexus/tools/gen_skill_diagram.py --check   # diagrama vs inventario (CURRENT esperado)
```

## 2. Qué se construyó esta sesión

- **5 skills nuevas (Capa K):**
  - `nexus-refine-hu`, `nexus-rule-validator`, `nexus-bootstrap` — **eje B / modo bootstrap greenfield** (ADR-021).
  - `nexus-impact`, `nexus-trace` — **file-level** (reusan §10.1 / §8+§21.2+§15.4; sin grafo).
- **Infra:** `nexus/tools/gen_skill_diagram.py` (diagrama HTML auto-generado, tooltips, firma; health lo
  audita vía `skill_diagram_current`, pre-commit lo auto-regenera vía C6) · `nexus/tools/token_audit.py`.
- **2 bumps** (1.22.0, 1.23.0) con re-stamp + changelogs (`CORE.md` + `migrations/MINOR_CHANGES.md`).

**Sesión 2026-06-16 — Wave 7 + v1.24.0 (cierre del eje B):**
- **Wave 7** (testbed): validada la transición `bootstrap → maintenance` end-to-end sobre
  `salas-greenfield` (código FastAPI real + 1 desviación plantada en BR-002), método Waves 5-6
  (oráculo `oracle_ejeB_transicion.md`, runner `run_maint.ps1`, 6+2 sesiones headless ciegas).
- **Defecto de fondo hallado → fix v1.24.0** (diseñado, aprobado por el architect, implementado,
  verificado): **REGISTRY** gana la **Intent Reconciliation Pass (Fase 2.5, CORE §10.9)** — dueño de la
  reconciliación intent-BR↔código, conserva `BR-NNN`, enum `intent_reconciliation_verdict`, drift →
  `intent_code_drift` + candidata con `conflicts_with`. `flows.yaml` gana `intent_flows` (R6). DESIGN:
  `nexus/DESIGN_eje-b-reconciliacion-intent.md`. Bump CORE + 25 SKILL.md.
- **1 bump** (1.24.0). Detalle en §4-B y `PROGRESS.md` §WAVE 7.

## 3. Descartado CON EVIDENCIA (NO re-proponer sin dato nuevo)

| Ítem | Por qué se descartó |
|---|---|
| `nexus-context-budget` / reductor de tokens vía NEXUS | token-audit midió: el costo es contexto-por-turno, NO generación; NEXUS no es el driver (palancas reales son operacionales: deshabilitar MCPs no usados + compactación). |
| Grafo call-level (CodeGraphContext) | smoke-test: atribución de call-edges incompleta (calls al scope `<module>`), SCIP no engancha ni instalando scip-python. No confiable para impact (falso-safe). Ver `DESIGN_grafo-keystone.md §0`. |
| `nexus-map-sync` | redundante: `nexus-sentinel --mode=detect_only` ya es el chequeo read-only de drift mapa↔repo. |
| `explain-area` | cubierto por §24.2 (NEXUS responde desde knowledge) + entrypoint/map/trace. |

## 4. PENDIENTE POR PULIR (lo que falta para continuar)

### A. Validar las 5 skills nuevas EN USO REAL  ← ✅ CERRADO (sesión 2026-06-15)
**Las 5 skills nuevas quedaron validadas en uso real** (Waves 5-6, ver `testbed_oracle/PROGRESS.md`):
impact ✅ · trace ✅ (defecto→fix→verificado) · refine-hu ✅ · rule-validator ✅ · bootstrap ✅.
Bancos: wallet-svc (impact/trace) + salas-greenfield (eje B end-to-end). 1 defecto real hallado y
corregido (nexus-trace alucinaba cobertura). Detalle abajo (texto original preservado).
- **eje B**: correr `refine-hu → rule-validator → bootstrap` sobre un proyecto **greenfield real** (una HU
  real → reglas candidatas → `.nexus_preview/bootstrap/seed/` → promover).
  - *Done cuando:* produce un `.nexus/` seed coherente desde una HU real; rule-validator detecta una
    contradicción plantada y la bloquea.
  - **✅ refine-hu + rule-validator HECHO (sesión 2026-06-15, Wave 6).** Repo greenfield NUEVO:
    `C:\Proyectos_MOFV\salas-greenfield` (git init, solo README, sin código). HU de prueba (reserva de
    salas) con contradicción plantada (cancelación 1h vs 24h) + ambigüedad + no-testeable + gaps. Oráculo
    `testbed_oracle/oracle_ejeB.md`; runner `run_bootstrap.ps1`; veredictos en PROGRESS §Wave 6.
    - **refine-hu: ✅ PASS fuerte** — 12 candidatos `BR-cand-NNN` (todos HIPOTESIS, anti-fabricación §8),
      flags untestable/ambiguity correctos, glosario + gaps completos. Shadow only (sin `.nexus/`).
    - **rule-validator: ✅ PASS textbook — CRITERIO CUMPLIDO** — **detectó y bloqueó la contradicción
      plantada** (`contradictions: [BR-cand-006, BR-cand-008]`, incoherencia_funcional, solape exacto
      `(1h,24h]`, ambas `reject`). Distinguió reject (contradicción) de needs_architect (ambigüedad).
      Seis sombreros completos; azul integra-no-decide; honestidad §2.6 (no EXPLICITA). 0 defectos.
    - **bootstrap: ✅ PASS textbook (sesión 2026-06-15, W6.3)** — el architect (proxy) aprobó el VSET y
      resolvió reject/needs_architect en `architect_decisions.yaml`; bootstrap sembró
      `.nexus_preview/bootstrap/seed/` (registry/, project, architecture, flows, glossary, adrs, _state).
      intent-BRs todos `CONDICIONAL`+`pending`+`origin: bootstrap_intent`+evidence `validated_rule`;
      **la contradicción sembrada como UNA regla por tramos** (`BR-004`, supersedes BR-cand-006/008);
      glosario con términos resueltos; `project_mode: bootstrap`; 0 EXPLICITA; sin `.nexus/`; código intacto.
      Próximo (no ejercitado): `/nexus-prepare` promovería el seed a `.nexus/`.
- **impact/trace**: correr sobre un proyecto con `.nexus/` **modelado**.
  - *Done cuando:* `impact` de un cambio real lista el blast radius correcto; `trace` de un BR real
    devuelve implementación + tests.
  - **✅ HECHO (sesión 2026-06-15, Wave 5).** Banco: **wallet-svc** (`C:\Proyectos_MOFV\wallet-svc`,
    sí estaba en la máquina — modelado: 38 BRs, 8 flujos, 32 units). Headless frescas, oráculo
    `testbed_oracle/oracle_impact_trace.md`, veredictos en `testbed_oracle/PROGRESS.md` §Wave 5.
    - **impact: ✅ PASS fuerte** — change `service.py:45-57`: directly/possibly tiering correcto,
      dirección lógica correcta (`precondition_of`), 0 alucinaciones, gap de tests detectado honesto.
    - **trace: ⚠️ DEFECTO REAL → ✅ FIX VERIFICADO** — target BR-012: §8 impl + flows + deps OK, pero
      **alucinó un test** (`test_withdrawal_daily_cap_shared_with_transfer`, no existe) e **invirtió la
      verdad** de cobertura (afirmó la semántica v2 "covered" cuando AC-023.tests=[]). Violaba §2.6.
      **Fix aplicado** a `skills/nexus-trace/SKILL.md` Fase 2 (fuente de cobertura por autoridad:
      ledger §21.2 → fallback `acceptance_criteria.yaml.tests` → not_analyzed; + guard anti-fabricación:
      todo test reportado verificado en su file:line o degrada). Sin bump (skill nuevo, rama no mergeada).
      Gates C1-C6 + encoding verdes. **Re-corrida post-fix: trace reporta `partial` correcto, 0
      alucinaciones** (W5.3 en PROGRESS). Defecto cerrado.
- **Resumen §4-A:** impact ✅ · trace ✅ (defecto→fix) · eje B refine-hu+rule-validator ✅. **Resta solo
  `nexus-bootstrap`** (necesita set aprobado por el architect). 4 de 5 skills nuevas validadas en uso real.
- *Banco usado:* wallet-svc (impact/trace) + salas-greenfield (eje B), ambos en `C:\Proyectos_MOFV\`.

### B. ADR-021 — preguntas abiertas  ← ✅ EJERCITADAS (Wave 7, 2026-06-15)
Wave 6 validó el **lado bootstrap**. **Wave 7 ejercitó la transición `bootstrap → maintenance`
end-to-end**: se construyó código real (FastAPI + in-memory) sobre `salas-greenfield` con UNA
desviación plantada (BR-002: código ≤480 min vs intent ≤240), se promovió el seed (`/nexus-prepare`)
y se corrió el loop (`inventory→discover→map→extract→reconcile`). Oráculo
`testbed_oracle/oracle_ejeB_transicion.md`; veredictos en PROGRESS.md §WAVE 7.

- **R5 (ciclo de vida del ID intent-BR) → RESUELTA, respuesta POSITIVA.** La reconciliación
  **matchea conservando el BR-NNN** (las 7 reglas fieles → CONDICIONAL→EXPLICITA, freeze formal tras
  AUDIT→REGISTRY), **sin duplicar ni re-numerar**. La desviación BR-002 se **discrimina como drift**
  (no promueve; la regla real del código entra como candidata nueva `BR-cand-crear-002`). inventory
  transicionó el modo y agendó `RECONCILE-bootstrap-intent-001`. Honestidad §2.6 respetada (no forzó
  freeze con registry gateado).
- **R6 (schema-compat) → INCOMPAT CONFIRMADA en flows.yaml.** Seed `flows:` = lista-intent;
  EXTRACT = mapping keyed-by-slug → **no comparten clave**, el UPDATE de EXTRACT no matchea ítems de
  lista. La sesión preservó intent (Regla 7) bajo `intent_flows:` + cross-refs como **extensión ad-hoc**.
  `architecture.yaml`: `proposed_*` no alinea con discover → **supersesión** (no merge), aceptable.
  `registry`: evidence `source: validated_rule` tolerada OK (excepción §8 #2).

- **DEFECTO DE FONDO → ✅ RESUELTO en v1.24.0 (diseñado, aprobado, implementado y verificado).** El
  hallazgo: la reconciliación intent-BR↔código funcionaba pero NO estaba especificada en ninguna SKILL
  (corría por Knowledge-First cognitivo; SENTINEL no puede tocar intent-BRs sin file:line; REGISTRY no
  tenía paso de matcheo). DESIGN: `nexus/DESIGN_eje-b-reconciliacion-intent.md` (aprobado por el architect).
  Fix (v1.24.0, commit separado de la validación):
  - **REGISTRY = dueño**: nueva **Intent Reconciliation Pass (Fase 2.5, CORE §10.9)** — matchea por
    cobertura semántica **conservando BR-NNN** (anti-duplicación por contrato); enum
    `intent_reconciliation_verdict`; `confirmed`→EXPLICITA exige file:line (fail-safe §2.6); `drift`→ no
    promueve (`intent_code_drift`) + regla real como candidata con `conflicts_with`; `not_implemented`→
    `intent_unimplemented` (deuda visible, Regla 7).
  - **flows.yaml** sección canónica `intent_flows` (R6); **inventory** P.4 corregido; **sentinel** aclarado
    fuera de scope; **bootstrap** nota downstream. Bump CORE + 25 SKILL.md; gates C1-C6 + encoding verdes.
  - **Verificado** re-corriendo `audit → registry --activate` headless sobre salas-greenfield: 12 IDs
    sembrados → 12 conservados; BR-002 (desviación) → `drift` formal en `registry/` (`intent_code_drift`,
    `conflicts_with: BR-009`); fieles → EXPLICITA/active; `RECONCILE-bootstrap-intent-001` cerrada;
    registry citó la Fase 2.5 explícitamente. Rúbrica §5 del oráculo: 6/6. Detalle en PROGRESS.md §WAVE 7 FIX.

**eje B CERRADO end-to-end y por contrato.** R5/R6 resueltas con mecanismo especificado (no cognitivo).

### C. Decisiones menores  ← RESUELTAS (2026-06-15)
- **`nexus-bug-ledger`**: ✅ **dejado parqueado** (solo en docs de planificación, no en CORE/routing;
  inofensivo, recuperable). No se rescata ni se elimina por ahora.
- **`nexus-token-audit`**: ✅ **queda como tool** (`tools/token_audit.py`). No hay demanda de
  routing/invocación → no se formaliza como skill.

### D. Git / entrega  ← RESUELTO (2026-06-15)
- ✅ **Pusheada** `eje-b-bootstrap-1.22.0` a `origin` (github.com/OmarFonseca/Nexus) con tracking.
- ✅ **Merge a main** realizado (decisión del architect). Rama **no renombrada** (el nombre dice 1.22.0
  pero contiene hasta 1.23.0; se aceptó dejarlo — es solo el nombre de la rama, ya pusheada).

### E. Deuda de versión de framework files  ← RESUELTO (2026-06-15)
✅ **Deuda declarada explícitamente** en `nexus/VERSION_STAMP_DEBT.md` (la opción honesta del §2.6:
no re-estampar en bloque = no falsa garantía). `architecture_decisions.md` **re-estampado a 1.22.0**
(su contenido avanzó hasta ADR-021). Los otros 9 archivos quedan con deuda **aceptada y visible**
(estampa atrasada, contenido vigente por bumps aditivos); el inventario y el cómo-saldarla están en esa nota.

### F. Limpieza de sistema (opcional)  ← ✅ RESUELTO (2026-06-16)
- ✅ **`watchdog 6.0.0` removido** de `C:\Python312` (`pip uninstall watchdog`). Verificado antes:
  `Required-by:` vacío + scan de metadata → ningún paquete lo declaraba como dependencia; sin restos de
  CGC. Reversible (`pip install watchdog`). No rompió nada.
- ✅ **Cruft `~*` eliminado**: los 3 `.dist-info` huérfanos (`~-p`, `~ip`, `~~p`, restos de un upgrade de
  `pip-24.0` interrumpido de abril 2024) borrados de `C:\Python312\Lib\site-packages`. `pip --version` ya
  no emite los WARNING de "invalid distribution"; `pip 26.0.1` intacto.

### G. Scratch  ← RESUELTO (2026-06-15)
- ✅ El trabajo de validación (`testbed_oracle/*` Waves 0-6) se **commiteó y pusheó**.
- ✅ El cruft (`audit_f6_*.py`, `_archive_audit_f6/`, `health_reports/`, `_test_consistency.py`,
  `.cgcignore`, `_glitch_probe.txt`, `nexus_snapshot_slice2/`) se **borró** (working tree limpio).

### H. Futuro lejano
- Grafo call-level: reintentar **solo** con SCIP funcionando (scip-python real) sobre un proyecto real,
  como esfuerzo deliberado aparte. Si no da aristas completas, queda archivado para siempre.

## 5. Decisiones clave tomadas (contexto — para NO re-litigar)

- **Diagrama auto-actualizado**: firma del inventario embebida en el HTML; health detecta drift
  (detect-and-propose, read-only), pre-commit auto-regenera (C6). Determinista (sin timestamp).
- **bootstrap invierte la dirección** (reglas→código): intent-BRs son **intención, no verdad**
  (`CONDICIONAL`/`pending`); el loop de mantenimiento las reconcilia contra el código (§2.6 honesto).
- **impact ≠ SENTINEL**: impact es on-demand/read-only/hipotético; SENTINEL es reactivo/invalida. Mismo
  motor §10.1 (que es de CORE, ambas lo citan). Por eso impact es skill propia, NO modo de SENTINEL.
- **impact/trace son file-level declarado** (no call-level — el grafo se archivó). Honestos sobre su
  granularidad y sus gaps.
- **Reconciliación intent-BR↔código = REGISTRY** (v1.24.0, no skill nueva): la Intent Reconciliation Pass
  vive en REGISTRY (dueño del ciclo de vida del BR, conserva el ID). **NO SENTINEL** — su impact_set
  keyea por `evidence.file`, que un intent-BR no tiene. Se descartó skill nueva `nexus-reconcile`
  (ensuciaba catálogo sin ganar separación) y modo de SENTINEL (rompía su garantía mecánica §2.6).

## 6. Mapa de archivos (dónde está cada cosa)

- **Skills nuevas:** `skills/nexus-{refine-hu,rule-validator,bootstrap,impact,trace}/SKILL.md`
- **Designs:** `nexus/DESIGN_nexus-refine-hu.md`, `DESIGN_nexus-rule-validator.md`, `DESIGN_nexus-bootstrap.md`,
  `DESIGN_grafo-keystone.md` (§0 = por qué se archivó), `DESIGN_nexus-impact-trace.md`,
  **`DESIGN_eje-b-reconciliacion-intent.md`** (fix v1.24.0 — Intent Reconciliation Pass)
- **Wave 7 (testbed):** `nexus/testbed_oracle/{oracle_ejeB_transicion.md, run_maint.ps1, prompts/t_*.txt,
  runs/*_w7_*, PROGRESS.md §WAVE 7}`. Testbed con código: `C:\Proyectos_MOFV\salas-greenfield`.
- **Mecanismo v1.24.0:** CORE **§10.9** (Intent Reconciliation) + `skills/nexus-registry/SKILL.md` Fase 2.5.
- **Planes:** `nexus/NEXUS_catalogo_funciones_nuevas.md` (análisis + RPE), `NEXUS_propuesta_implementacion.md`
  (estado triado de todo)
- **ADR:** `nexus/architecture_decisions.md` → ADR-021 (eje B)
- **Changelog:** `CORE.md` cabecera (`minor_1_22_0`, `minor_1_23_0`, `minor_1_24_0`) + `nexus/migrations/MINOR_CHANGES.md`
- **Tools:** `nexus/tools/gen_skill_diagram.py`, `nexus/tools/token_audit.py`
- **Diagrama:** `nexus/NEXUS_diagrama_flujo.html` (abrir en navegador; hover = qué hace cada skill)

---

*Handoff · iniciado 2026-06-15 · actualizado 2026-06-16 (cierre eje B) · rama eje-b-bootstrap-1.22.0
mergeada a main @ 952d899 · NEXUS v1.24.0 · HEALTHY.*
