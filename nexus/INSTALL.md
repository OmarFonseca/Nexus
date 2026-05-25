# NEXUS — Instalación

```yaml
doc: INSTALL
nexus_core_version: 1.3.0
```

> Instalación del framework NEXUS v1.3.0. NEXUS **reemplaza** AEGIS — no es una
> continuación, es un reset conceptual. AEGIS se archiva, no se borra (Regla 7).

---

## 1. Estructura de instalación

NEXUS vive en dos ubicaciones globales:

```
~/.claude/nexus/            # framework knowledge — viaja entre proyectos
  CORE.md
  coverage_ledger.contract.md
  operational_map.contract.md
  framework_invariants.yaml
  evaluation_protocol.md
  error_templates.yaml
  architecture_decisions.md
  INSTALL.md
  migrations/               # scripts de migración entre MAJOR — vacío (sin MAJOR aún)
  health_reports/           # vacío — lo puebla nexus-health
  probe_history/            # vacío — lo puebla nexus-health cross_project
  registry_of_projects.yaml # se crea en la primera corrida de nexus-inventory

~/.claude/skills/nexus-*/   # las 10 SKILL.md
  nexus-inventory/SKILL.md
  nexus-discover/SKILL.md
  nexus-map/SKILL.md
  nexus-extract/SKILL.md
  nexus-registry/SKILL.md
  nexus-audit/SKILL.md
  nexus-sentinel/SKILL.md
  nexus-prepare/SKILL.md
  nexus-entrypoint/SKILL.md
  nexus-health/SKILL.md
```

Por proyecto, NEXUS crea `<repo>/.nexus/` en la primera corrida de `nexus-inventory`
(absorbe el bootstrap). Ese directorio queda gitignored/dockerignored automáticamente
(NEXUS-INV-004).

---

## 2. Pasos de instalación

### 2.1 — Archivar AEGIS (si está instalado)

NEXUS reemplaza AEGIS. AEGIS se archiva — no se borra.

```powershell
# PowerShell
$ts = Get-Date -Format "yyyyMMdd"
if (Test-Path "$env:USERPROFILE\.claude\aegis") {
  Move-Item "$env:USERPROFILE\.claude\aegis" "$env:USERPROFILE\.claude\aegis_archive_v3_1_0_$ts"
}
Get-ChildItem "$env:USERPROFILE\.claude\skills" -Directory -Filter 'aegis*' | ForEach-Object {
  Move-Item $_.FullName "$env:USERPROFILE\.claude\skills\_archived_$($_.Name)_$ts"
}
```

Los `.aegis/` dentro de repos clientes se conservan. NEXUS-INVENTORY ofrece un sub-modo
`--import-from-aegis` que lee el estado previo, pero marca todas las units como
`understanding: unknown` (NEXUS-INV-002 — pasar por MAP es obligatorio).

### 2.2 — Instalar el framework

Copiar `nexus/` → `~/.claude/nexus/` y `skills/nexus-*/` → `~/.claude/skills/`.

```powershell
$dst = "$env:USERPROFILE\.claude"
Copy-Item ".\_build\nexus" "$dst\nexus" -Recurse -Force
Copy-Item ".\_build\skills\nexus-*" "$dst\skills\" -Recurse -Force
New-Item -ItemType Directory -Force -Path "$dst\nexus\migrations","$dst\nexus\health_reports","$dst\nexus\probe_history" | Out-Null
```

### 2.3 — Verificación post-install

Antes de usar NEXUS en cualquier proyecto, verificar el framework:

```
/nexus-health --mode=local
```

Debe reportar `verdict: HEALTHY` — los 6 grupos de checks pasan, los 5 invariantes
cumplen, las 10 skills presentes con version match. Si reporta `DEGRADED` o `UNHEALTHY`
→ resolver antes de continuar (el report incluye `fix_suggestions`).

---

## 3. Primer uso

En cualquier repo git:

```
/nexus-entrypoint        # muestra el welcome (proyecto sin .nexus/)
/nexus-prepare           # corre el pipeline: inventory → discover → map → extract → audit
```

PREPARE pausa en cada gate real del architect (Profile Review, Map Review, confirmación
de flow_kind, hallazgos critical). REGISTRY queda `dormant` — se activa con
`/nexus-registry --activate` cuando el architect lo decida.

---

## 4. Requisitos

- Repo bajo control de `git` (NEXUS usa `git rev-parse --show-toplevel`).
- Agnóstico de lenguaje y framework (CORE §20, NEXUS-INV-006). v1.3.0 trae perfiles de
  stack para `python-fastapi`, `python-flask` y `node-express`; otros stacks degradan a
  comprensión cognitiva. Proyectos polyglot se modelan sin aborto.

---

## 5. Desinstalación

NEXUS no se borra — se archiva (Regla 7):

```powershell
$ts = Get-Date -Format "yyyyMMdd"
Move-Item "$env:USERPROFILE\.claude\nexus" "$env:USERPROFILE\.claude\nexus_archive_$ts"
Get-ChildItem "$env:USERPROFILE\.claude\skills" -Directory -Filter 'nexus-*' | ForEach-Object {
  Move-Item $_.FullName "$env:USERPROFILE\.claude\skills\_archived_$($_.Name)_$ts"
}
```

Los `<repo>/.nexus/` de cada proyecto se conservan — son project knowledge. El architect
decide si archivarlos por repo.

---

## 6. Migración entre versiones de NEXUS

- **MAJOR** (ej. 1.x → 2.0): requiere `~/.claude/nexus/migrations/v<from>_to_<to>.py`.
  El architect lo ejecuta explícitamente. PREPARE halt `migration_required` si detecta
  un `.nexus/` de version menor.
- **MINOR / PATCH**: backward compatible — el ledger migra solo con defaults.

`nexus-health` valida que no haya `migration_pending`.
