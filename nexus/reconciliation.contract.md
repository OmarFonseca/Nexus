# Contrato — `_state.yaml#reconciliation[]` (CORE §10.7)

```yaml
schema_version: 1
artifact_type: contract
nexus_core_version: 1.26.0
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
    closed_by: nexus-prepare | nexus-sentinel | architect   # v1.26.0: nexus-correct YA NO cierra
    resolution_summary: <texto>    # null si open
    fix_refs: []                   # IDs de FIX-xxx que contribuyeron al cierre
    pending_steps:
      - step: re_inventory | re_discover | re_map | re_extract_for | re_registry_for | re_audit | reconcile_intent_brs
        scope: []                  # flows / BRs / paths afectados
        status: pending | candidate_resolved | resolved   # v1.26.0
        candidate_by: nexus-correct  # quien PROPUSO el cierre; null si nunca fue propuesto
        candidate_evidence: <texto>  # por que el fix cubre este step — obligatorio si candidate_resolved
        resolved_at: <ISO-8601>    # null si pending o candidate_resolved
        resolved_by: nexus-prepare | nexus-sentinel        # v1.26.0: quien CONFIRMO
```

## Ciclo de un step (v1.26.0) — proponer y confirmar están separados

`pending` → **`candidate_resolved`** (CORRECT propone, con evidencia) → `resolved` (SENTINEL
o PREPARE confirma) · o vuelta a `pending` si la confirmación lo rechaza.

**Por qué el estado intermedio.** Hasta v1.26.0, CORRECT —que es Capa K y por diseño queda
fuera de los cinco mecanismos de integridad de cadena (CORE §11)— marcaba steps `resolved` y
cerraba la entrada con `closed_by: nexus-correct`. Es decir: la misma skill que escribe el
código declaraba saldada la deuda de conocimiento que ese código generó, sin que nadie
verificara la declaración. Juez y parte sobre un artefacto de gobernanza del pipeline (H19,
abierto desde AUDIT-2026-06-05).

La separación no le quita capacidad práctica a CORRECT —sigue siendo quien mejor sabe qué
cubrió su fix— le quita **la última palabra sobre su propio trabajo**. SENTINEL ya corre
después, ya tiene autoridad exclusiva sobre el ledger y ya deriva impact_set: es el
confirmador natural, sin agregar un paso nuevo al flujo.

`knowledge_debt_score` cuenta `candidate_resolved` como **deuda todavía abierta** — proponer
no es saldar.

## Consumidores

| Skill | Operación |
|---|---|
| nexus-sentinel | abre entradas (`status: open`) con el schema completo |
| nexus-prepare | resuelve steps en MODO CICLO; cierra con `closed_by: nexus-prepare` |
| nexus-correct | **propone**: marca `candidate_resolved` los steps cubiertos por el `final_scope` de un fix, con `candidate_evidence`. NO cierra la entrada (v1.26.0) |
| nexus-sentinel | **confirma**: evalúa los `candidate_resolved` contra el estado real; los pasa a `resolved` o los devuelve a `pending`. Si con eso todos los steps quedan resueltos, cierra con `closed_by: nexus-sentinel` |
| nexus-entrypoint | lee para dashboard/alertas (read-only) |
| architect | puede marcar `abandoned` (vía PREPARE/ENTRYPOINT, registrado en `_decision_log.yaml`) |

`knowledge_debt_score` (CORE §15.3) cuenta SOLO entradas `status: open`.
