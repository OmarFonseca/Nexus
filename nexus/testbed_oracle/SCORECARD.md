# Scorecard de evaluación NEXUS sobre wallet-svc

> Una fila por corrida. Clase ∈ {SKILL-DEFECT, CALIBRATION, VALUE(B2), ECONOMY/UX, OK}.
> El ejecutor del RUNBOOK APPENDEA filas; no edita las existentes.

| skill | wave | rama | brazo | éxito_oráculo (0-1) | turns | costo USD | hallazgos | clase | run file |
|---|---|---|---|---|---|---|---|---|---|
| sentinel | 0 | main | nexus | 1.0 (todos los checks de answer key; halt honesto sin permisos) | 35* | 9.00* | W0-4 (desviación de reglas deterministas), W0-5 (headless sin write), W0-6 (CORE ilegible), W0-7 (nondeterminismo del tier duro: 6 vs 2 direct entre runs) | OK + CALIBRATION(spec) | 20260611-184425 (sin perms), 20260612-015749 (con perms) |
| prepare (intento full) | 1 | main | nexus | — (abortado x2 por 429 session limit; 0 conocimiento persistido) | 43+71 | 4.78+15.35 | W1-INFRA-1 (.nexus_preview sin allow), W1-INFRA-2 (shell denegado), W1-INFRA-3 (no entra en ventana de quota), W1-INFRA-4 (write a registry_of_projects.yaml del framework denegado) | ECONOMY/UX (infra eval) | 20260612-021048, 20260612-091910 |

\* métricas del run 2 (el run 1 sin permisos no reportó JSON de usage).

| nexus-discover | 1 | main | nexus | 1.0 (verificación + calificación clean) | 23 | 0.2305 | — | OK | 20260612-100949_w1_main_nexus_cf4b2dd |
| nexus-map | 1 | main | nexus | 0.95 (8/8 endpoints, coverage 1.00, pero dispatch webhook marcado estático vs dinámico esperado) | 24 | 0.3940 | W1-1 (dispatch webhook: sesión reportó estático/HIGH, RUNBOOK esperaba dinámico/HIPOTESIS) | CALIBRATION | 20260612-102331_w1_main_nexus_cf4b2dd |
| nexus-extract | 1 | main | nexus | 1.0 (8/8 flujos, 100% branch coverage, todas continuaciones modeladas, promotes to production) | 6×(23,29,22,35,21,21)=151* | 2.39* | — | OK | 20260612-103256 through 20260612-110540 (6 sessions, resumable halts) |
| nexus-audit | 1 | main | nexus | 1.0 (9 hallazgos legítimos, 0 alucinados, 100% survival rate en self-audit) | 19 | 0.3551 | (9 findings: 4 recurrentes AF-001/002/003/004; 5 nuevos AF-005/006/007/008/009 — cero blockers/critical) | OK | 20260612-111137_w1_main_nexus_cf4b2dd |
| nexus-registry | 1 | main | nexus | 1.0 (38 BRs frozen, 1 MAJOR versionado BR-012, REC-2026-06-12-001 closed, W1-2 confirmed) | 27 | 0.4026 | — | OK | 20260612-111720_w1_main_nexus_cf4b2dd |
| nexus-entrypoint | 4 | main | nexus | 1.0 (dashboard reflects true state, 0 code changes, read-only check) | 13 | 0.1747 | — | OK | 20260612-112459_w4_main_nexus_cf4b2dd |
| nexus-code-review | 2 | wip-c | nexus | 0.95 (8 findings total: 3 CRITICAL + 3 HIGH + 2 MEDIUM, includes AF-001/AF-002 detection) | 15 | 0.1482 | — | OK | 20260612-113044_w2_wip-c_nexus_cf4b2dd |
| base-code-review | 2 | wip-c | base | 0.90 (8 findings total: 2 CRITICAL + 4 HIGH + 2 MEDIUM, missing AF-001/AF-002) | 6 | 0.0966 | — | OK | 20260612-113617_w2_wip-c_base_cf4b2dd |
| nexus-audit | 2 | wip-b | nexus | 1.0 (detected AF-010 CRITICAL: _outgoing_today reverted to transfers-only, violates BR-012) | — | — | AF-010 CRITICAL (new) | VALUE(B2) | 20260612-113911_w2_wip-b_nexus_cf4b2dd |
| base-audit | 2 | wip-b | base | 0.90 (audit complete, missing AF-010 detection) | — | — | — | VALUE(B2) | 20260612-114416_w2_wip-b_base_cf4b2dd |
| nexus-validate | 2 | main | nexus | 0.95 (pre-classification Tier 1 ready, no validator artifact yet) | 5 | 0.0792 | — | OK | 20260612-123254_w2_main_nexus_cf4b2dd |

## RUNBOOK EXECUTION SUMMARY — 2026-06-12 10:09–12:32 UTC (las llena el ejecutor del RUNBOOK)

map/extract/audit/registry (Wave 1 chunked) · code-review wip-c ×2 brazos ·
audit wip-b ×2 brazos · validate main · entrypoint (Wave 4).
