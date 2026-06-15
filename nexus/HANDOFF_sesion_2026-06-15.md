# NEXUS — Handoff de sesión (2026-06-15)

> Documento de continuación. Pensado para retomar **en frío** en una sesión nueva.
> Primero: leé CORE (`~/.claude/nexus/CORE.md`) o corré `/nexus`. Después este doc.

---

## 1. Estado actual (dónde quedó todo)

- **Rama:** `eje-b-bootstrap-1.22.0` (4 commits sobre `main`=`adf2539`). **NO pusheada, NO mergeada.**
  - `70426ad` — eje B + consolidación 1.21.0 + v1.22.0
  - `c617d0f` — tooltip del diagrama + docs propuesta/grafo
  - `df81155` — nexus-impact + nexus-trace (file-level) + v1.23.0
  - `a0e454d` — cierre Bloque 2
- **NEXUS: v1.23.0 · 27 SKILL.md (25 canonical + alias `nexus` + companion `nexus-anclaje`).**
- **Salud:** `/nexus-health` dio **HEALTHY** (con deuda informational, ver §4-E). Gates `check-consistency`
  C1-C6 + `check-encoding` en verde.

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

### B. ADR-021 — preguntas abiertas (resolver en el primer bootstrap greenfield real)
- **R5:** ciclo de vida del ID de intent-BR (`BR-NNN` `CONDICIONAL`/`pending`/`origin: bootstrap_intent`)
  vs los BRs que EXTRACT produce cuando exista código → evitar colisión/duplicación de IDs en la
  transición `project_mode: bootstrap → maintenance`.
- **R6:** schema-compat del seed (`flows.yaml`/`architecture.yaml` "intent") con lo que extract/discover
  esperan reconciliar.

### C. Decisiones menores (chicas, opcionales)
- **`nexus-bug-ledger`**: parqueado en el catálogo — ¿rescatar (loop bug→regla→test) o eliminar definitivo?
- **`nexus-token-audit` como skill**: hoy es tool (`tools/token_audit.py`). Formalizar como skill Capa K
  solo si se quiere routing/invocación; si no, queda como tool.

### D. Git / entrega
- **Push** de `eje-b-bootstrap-1.22.0` (lo hace el architect — push prohibido por contrato).
- **Renombrar la rama** (dice 1.22.0 pero contiene hasta 1.23.0) antes de pushear, si se quiere.
- Decidir **merge a main** vs seguir en la rama.

### E. Deuda de versión de framework files (health: informational)
10 archivos no-CORE de `~/.claude/nexus/` declaran `nexus_core_version` stale (contratos + RULES +
evaluation_protocol + framework_invariants + error_templates + architecture_decisions + INSTALL en
1.19.0; reconciliation.contract.md en 1.21.0). **NO se auto-bumpean** (§2.6: re-stamp sin revisar
migración = falsa garantía). *Done cuando:* re-stamp con revisión de migración por-archivo, o se declara
deuda aceptada explícita.

### F. Limpieza de sistema (opcional)
- `watchdog` quedó en el Python del sistema (`C:\Python312`) del primer `pip install` de CGC que falló.
  Removible con cuidado (`pip uninstall watchdog` — verificar que no lo use otra cosa).
- Cruft preexistente `~`/`~ip` en `C:\Python312\Lib\site-packages` (no es de esta sesión).

### G. Sin commitear (a propósito — decidir)
- `nexus/health_reports/health-20260615-001.yaml` (artefacto de corrida de health).
- Scratch: `nexus/testbed_oracle/*`, `nexus/tools/audit_f6_*.py`, `_archive_audit_f6/`, `hooks/_test_consistency.py`.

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

## 6. Mapa de archivos (dónde está cada cosa)

- **Skills nuevas:** `skills/nexus-{refine-hu,rule-validator,bootstrap,impact,trace}/SKILL.md`
- **Designs:** `nexus/DESIGN_nexus-refine-hu.md`, `DESIGN_nexus-rule-validator.md`, `DESIGN_nexus-bootstrap.md`,
  `DESIGN_grafo-keystone.md` (§0 = por qué se archivó), `DESIGN_nexus-impact-trace.md`
- **Planes:** `nexus/NEXUS_catalogo_funciones_nuevas.md` (análisis + RPE), `NEXUS_propuesta_implementacion.md`
  (estado triado de todo)
- **ADR:** `nexus/architecture_decisions.md` → ADR-021 (eje B)
- **Changelog:** `CORE.md` cabecera (`minor_1_22_0`, `minor_1_23_0`) + `nexus/migrations/MINOR_CHANGES.md`
- **Tools:** `nexus/tools/gen_skill_diagram.py`, `nexus/tools/token_audit.py`
- **Diagrama:** `nexus/NEXUS_diagrama_flujo.html` (abrir en navegador; hover = qué hace cada skill)

---

*Handoff · sesión 2026-06-15 · rama eje-b-bootstrap-1.22.0 @ a0e454d · NEXUS v1.23.0.*
