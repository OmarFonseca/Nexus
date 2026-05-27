# NEXUS CORE — Historial de cambios MINOR

Append-only. Cada entrada documenta qué cambió en los artefactos de proyecto
al migrar a esa versión MINOR. Usado por PREPARE P.4b para el re-stamp.

---

## v1.6.0 — 2026-05-26

### Cambios en _state.yaml
- `decisions:` → reemplazar por `decision_log_ref: .nexus/_decision_log.yaml`
- Agregar sección `external_artifacts: []` (inicialmente vacía si no hay artefactos extra-pipeline)

### Artefacto nuevo
- `_decision_log.yaml`: crear con las decisions existentes de `_state.yaml`. Schema:
  ```yaml
  schema_version: 1
  artifact_type: decision_log
  nexus_core_version: 1.6.0
  project_id: <project_id de _state.yaml>
  last_updated: <timestamp de migración>
  repo_hash_at_update: <HEAD hash>
  decisions: <copiar decisions[] de _state.yaml>
  ```

### Cambios en coverage_ledger.yaml
- Re-stamp `nexus_core_version` a 1.6.0
- Agregar comentario operacional sobre el ciclo de vida de `understanding` (opcional)

### Re-stamp universal
- Actualizar `nexus_core_version: 1.6.0` en: `_state.yaml`, `coverage_ledger.yaml`,
  `flows.yaml`, todos los archivos en `registry/`

### Comportamiento nuevo en skills
- **SENTINEL**: detecta `external_artifacts` stale cuando sus `source_files` cambian
- **ENTRYPOINT**: muestra `--view=decisions` desde `_decision_log.yaml`
- **ENTRYPOINT**: muestra aviso MINOR migration si version mismatch detectado
- **VALIDATE / FIX**: aplican sparse loading del registry (blast_radius:system_wide primero)

---

## v1.5.0 — 2026-05-19

### Cambios en nexus-entrypoint
- Nuevas vistas: `view=graph` (Mermaid inline) e `--impact=<node_id>` (análisis de impacto)
- Nuevos inputs: `threshold`, `all_flows`

### Cambios en nexus-prepare
- Gate §4.1: CLAUDE.md Knowledge-First (propose_confirm al llegar a READY)

### Re-stamp universal
- Actualizar `nexus_core_version: 1.5.0` en todos los artefactos del proyecto

---

## v1.4.0 — 2026-05-19

### Cambios en _state.yaml
- Agregar `deletion_proposals: []` si no existe

### Re-stamp universal
- Actualizar `nexus_core_version: 1.4.0`

---

## v1.3.0 — 2026-05-19

### Cambios en _state.yaml
- Agregar `resolution: null` si no existe

### Re-stamp universal
- Actualizar `nexus_core_version: 1.3.0`

---

## v1.2.0 — 2026-05-19

### Cambios en _state.yaml
- Agregar `knowledge_layer: null` si no existe
- Agregar `sentinel_pending: null` si no existe

### Re-stamp universal
- Actualizar `nexus_core_version: 1.2.0`

---

## v1.1.0 — 2026-05-19

### Cambios en project_profile.yaml
- Agregar `stack_profiles: []` si no existe

### Re-stamp universal
- Actualizar `nexus_core_version: 1.1.0`
