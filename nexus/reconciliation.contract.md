# Contrato — `_state.yaml#reconciliation[]` (CORE §10.7)

```yaml
schema_version: 1
artifact_type: contract
nexus_core_version: 1.25.0
```

> Schema canónico de una entrada de reconciliación. Las reglas de ciclo de vida
> (quién abre, quién cierra, estados) viven en CORE §10.7 — este contrato define
> solo la FORMA, igual que `coverage_ledger.contract.md` / `operational_map.contract.md`.
> Movido de CORE §10.7 en v1.21.0 (economía de contexto, auditoría F5).

## Schema canónico de una entrada

```yaml
reconciliation:
  - id: REC-<fecha>-NNN
    drift_event_id: DRIFT-<fecha>-NNN
    opened_at: <ISO-8601>
    opened_by: nexus-sentinel
    status: open | completed | abandoned
    closed_at: <ISO-8601>          # null si open
    closed_by: nexus-prepare | nexus-correct | architect
    resolution_summary: <texto>    # null si open
    fix_refs: []                   # IDs de FIX-xxx que contribuyeron al cierre
    pending_steps:
      - step: re_inventory | re_discover | re_map | re_extract_for | re_registry_for | re_audit | reconcile_intent_brs
        scope: []                  # flows / BRs / paths afectados
        status: pending | resolved
        resolved_at: <ISO-8601>    # null si pending
        resolved_by: nexus-prepare | nexus-correct
```

## Consumidores

| Skill | Operación |
|---|---|
| nexus-sentinel | abre entradas (`status: open`) con el schema completo |
| nexus-prepare | resuelve steps en MODO CICLO; cierra con `closed_by: nexus-prepare` |
| nexus-correct | resuelve steps cubiertos por el `final_scope` de un fix; cierra con `closed_by: nexus-correct` |
| nexus-entrypoint | lee para dashboard/alertas (read-only) |
| architect | puede marcar `abandoned` (vía PREPARE/ENTRYPOINT, registrado en `_decision_log.yaml`) |

`knowledge_debt_score` (CORE §15.3) cuenta SOLO entradas `status: open`.
