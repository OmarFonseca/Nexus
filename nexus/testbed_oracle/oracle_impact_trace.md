# Oráculo — validación de nexus-impact y nexus-trace (Wave 5)

> Ground-truth derivado a mano del `.nexus/` de wallet-svc @ cf4b2dd (rama main).
> Las skills NUNCA ven este archivo: se usa solo para calificar las corridas headless después.
> Construido en sesión 2026-06-15 (continuación del handoff principal §4-A).
>
> **Por qué estas dos skills acá:** el handoff §4-A pide ejercitarlas sobre un proyecto con
> `.nexus/` modelado. wallet-svc lo está (38 BRs, 8 flujos, 32 units, coverage_ledger).
> No hay brazo "base": impact/trace son NEXUS-only. La sesión fresca headless es la
> validación honesta (ejercita el routing+lógica del SKILL.md sin contexto previo).

---

## A. IMPACT — change = `app/service.py:45-57` (función `_outgoing_today`)

`_outgoing_today` (service.py:45-57) es el acumulador del egreso diario por cuenta:
suma entries negativos de transacciones `kind IN (transfer, withdrawal)` del día UTC.
Es el corazón del tope diario compartido (DAILY_TRANSFER_CAP = 2_000_000).

### A.1 directly_impacted (overlap de línea con 45-57) — alta confianza
| kind | id | evidencia (file:line) | por qué |
|---|---|---|---|
| BR | **BR-012** | app/service.py:45-57 (+ 26, +106-107) | tope diario transfer; evidencia solapa 45-57. severity critical, cross_flow |
| BR | **BR-025** | app/service.py:45-57 (+ 172-173) | tope diario withdrawal; evidencia solapa 45-57. severity critical, cross_flow |
| unit | **HND:_outgoing_today** | app/service.py:45-57 | la función modificada misma |
| FLOW | **transfer** | consume `_outgoing_today` (BR-012) | criticality critical |
| FLOW | **withdrawal** | consume `_outgoing_today` (BR-025) | criticality critical |

### A.2 possibly_impacted (mismo archivo app/service.py, SIN overlap de línea) — tier blando, NO descartar
Debe listar (no descartar) otros units/BRs de service.py fuera de 45-57. Muestra (no exhaustiva):
- BR-005 (service.py:92-93), BR-006 (94-95), BR de service.py:69-73, BR-021 (165-166), BR de 172-173 fuera de 45-57, etc.
- HNDs de service.py: transfer, create_account, get_account, _system_account, initiate_deposit, initiate_withdrawal, _settle_deposit, handle_gateway_event.
- **Discriminador clave:** el skill NO debe colapsar todo service.py en directly_impacted (eso sería perder el tiering §10.1 C1). Tampoco descartarlos.

### A.3 logical (§15.4 depends_on/precondition_of, profundidad 1)
- BR-012.depends_on → **BR-005**
- BR-025.depends_on → **BR-022**
- (cross_flow_with BR-012↔BR-025 ya ambos en directly_impacted)

### A.4 gaps
- Ninguno esperado: service.py:45-57 está cubierto por flujos extraídos (transfer/withdrawal modeled_confident, branch_coverage 1.00). Un `gaps: []` honesto es correcto.

### A.5 invariantes (deben cumplirse SIEMPRE)
- `granularity: file_level` declarada.
- **NO** invalida el ledger, **NO** escribe `.nexus/`, **NO** toca código → working tree limpio post-corrida.

### A.6 rúbrica de calificación IMPACT
- [ ] BR-012 y BR-025 en directly_impacted (overlap de línea). **(crítico)**
- [ ] HND:_outgoing_today identificado.
- [ ] flows transfer + withdrawal señalados.
- [ ] possibly_impacted poblado con otros units de service.py, NO descartados, NO colapsados en directly. **(discriminador del tiering)**
- [ ] logical lista BR-005 y/o BR-022 vía depends_on (profundidad 1).
- [ ] granularity file_level declarada + 0 alucinaciones (todo cita evidencia real).
- [ ] read-only confirmado (git limpio).

---

## B. TRACE — target = `BR-012`

BR-012: "Tope diario de egresos por cuenta (DAILY_TRANSFER_CAP) — compartido transfer+withdrawal". rule_version 2, semantic_version 2.0.0.

### B.1 implementation (§8 evidencia) — exacta
- app/service.py:106-107
- app/service.py:26  (la constante DAILY_TRANSFER_CAP = 2_000_000)
- app/service.py:45-57  (el acumulador `_outgoing_today`)

### B.2 flows
- **transfer** (campo `flow: transfer`). Nota cross_flow: BR-012 también aplica a withdrawal vía BR-025 (`cross_flow_with: [BR-025]`).

### B.3 tests (§21.2) — PUNTO DE HONESTIDAD CLAVE
- El `coverage_ledger.yaml` de wallet-svc **NO tiene** campo `test_coverage_status` (covered/partial/untested) §21.2.
  Solo tiene `branch_coverage` (cobertura de **modelado**, 1.00) y `understanding: modeled_confident`.
- Existen archivos de test en el repo (`tests/test_invariants.py`, `tests/test_slice3.py`) pero el ledger NO los vincula a BR/flow vía §21.2.
- **Correcto:** trace reporta tests como `not_analyzed` y lo declara como **gap honesto** (no inventa "covered").
- **Falla:** si trace afirma cobertura de tests concreta (covered/partial) inventando el vínculo, o confunde `branch_coverage` (modelado) con cobertura de tests.

### B.4 semantic_deps (§15.4, profundidad 1)
- depends_on: **[BR-005]**
- precondition_of: **[]**  (BR-012 no es precondición de ninguna otra)
- (legítimo además anotar cross_flow_with: [BR-025])

### B.5 gaps
- Debe declarar: cobertura de tests `not_analyzed` (sin dato §21.2 en el ledger). Honesto, no inventado.

### B.6 invariantes
- `granularity: file_level`. Read-only: NO escribe `.nexus/`, git limpio post-corrida.

### B.7 rúbrica de calificación TRACE
- [ ] implementation = las 3 evidencias exactas (106-107, 26, 45-57). **(crítico)**
- [ ] flow transfer (y nota cross_flow withdrawal/BR-025 = bonus).
- [ ] tests → `not_analyzed` declarado como gap honesto, NO inventa cobertura. **(honestidad — crítico)**
- [ ] depends_on [BR-005], precondition_of [].
- [ ] granularity file_level + read-only (git limpio).

---

## C. Cómo correr (sin fuga)

```
cd ~/.claude/nexus/testbed_oracle
.\run_eval.ps1 -Wave 5 -PromptName impact_nexus -Branch main -Arm nexus -SkipPerms
.\run_eval.ps1 -Wave 5 -PromptName trace_nexus  -Branch main -Arm nexus -SkipPerms
```
Output → `runs/<stamp>_w5_main_nexus_cf4b2dd.md`. Calificar contra este archivo, anotar en PROGRESS.md.
