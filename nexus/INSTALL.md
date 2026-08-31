# NEXUS — Instalación

```yaml
doc: INSTALL
nexus_core_version: 1.29.0
```

NEXUS es un framework de conocimiento de proyecto para IAs. Vive en el directorio
global de Claude Code (`~/.claude/`) y se activa en cualquier repo git mediante
`/nexus-entrypoint`.

---

## 1. Instalación rápida

El repo es **privado**: las URLs crudas redirigen al login, asi que el one-liner
`curl ... | bash` bajaria la pagina de login e intentaria ejecutarla. Se instala
clonando, que usa tus credenciales de git normales.

### macOS / Linux / WSL

```bash
git clone https://git.seguritech.org:92/bigdata-seguritech/skills-nexus.git /tmp/nexus_install
bash /tmp/nexus_install/install.sh
```

### Windows (PowerShell)

```powershell
git clone https://git.seguritech.org:92/bigdata-seguritech/skills-nexus.git $env:TEMP\nexus_install
& "$env:TEMP\nexus_install\install.ps1"
```

---

## 2. Qué instala

Medido sobre una instalación limpia (2026-08-31). El instalador toca **cuatro cosas** en
`~/.claude` y ninguna más:

| Ruta | Qué llega | Política |
|---|---|---|
| `nexus/` | 215 archivos: CORE, los 5 contratos, los **8 perfiles de stack**, `tools/`, guías, plantillas, ledger, manifiesto de acoplamiento y la guía del equipo en `docs/` | copia recursiva, sobrescribe |
| `skills/nexus*` | **32 skills** (27 canónicas + 5 acompañantes), directorio completo con sus hooks e instaladores | copia, sobrescribe |
| `hooks/` | 23 archivos: los 15 hooks de enforcement, el `pre-commit` y los instaladores del cableado | copia, agrega |
| `settings.json` | **17 entradas de hook**, cableadas por los dos `install.py` | **merge, nunca reemplazo**: purga solo lo propio por marcador, y hace backup con timestamp |

**No se toca nada más.** Ni `projects/`, ni `commands/`, ni `mcp/`, ni `history.jsonl`, ni
credenciales, ni las skills propias de quien instala: el filtro es `nexus*`.

### Lo que se protege

- `health_reports/` y `probe_history/`: son corridas de esa máquina, no se pisan.
- `registry_of_projects.yaml`: si ya tiene entradas, **se conserva**. Si no existe, se escribe
  uno **vacío**. El del repo lleva los proyectos y rutas de quien lo publicó y nunca se copia.

### Lo que está en el repo y NO se instala

`CLAUDE.md`, `README.md`, `docs/` de la raíz, `install.ps1`, `install.sh`, `.github/`,
`.gitignore`, `.gitattributes`. Y dos skills que existen pero el filtro `nexus*` deja fuera:
`skills/atlas/` y `skills/las-4/`.

### Archivos compartidos: qué es de NEXUS dentro de ellos

Un archivo mixto lleva contenido del usuario y de NEXUS a la vez. NEXUS no lo copia: escribe
un **bloque firmado** (B42) y no toca nada afuera. `nexus/tools/check_firmas.py` los lista.

| Archivo | Firma | Quién lo escribe |
|---|---|---|
| `~/.claude/CLAUDE.md` | `<!-- NEXUS:BEGIN id=doctrina -->` | `nexus/install/claude_md.py` |
| `<repo>/CLAUDE.md` | `<!-- NEXUS:BEGIN id=claude-md-proyecto -->` | `nexus-prepare` |
| `<repo>/.gitignore` | `# NEXUS:BEGIN id=gitignore` | `nexus-inventory` |
| `<repo>/.dockerignore` | `# NEXUS:BEGIN id=dockerignore` | `nexus-inventory` |
| `settings.json` | **excepción declarada**: JSON no admite comentarios, la propiedad se deduce de la ruta del script | los dos `install.py` |

**Pendiente conocido:** `install.ps1` / `install.sh` todavía **no invocan**
`nexus/install/claude_md.py`, así que el bloque de doctrina hay que instalarlo a mano:
`python ~/.claude/nexus/install/claude_md.py`. Sin él, las reglas que NEXUS necesita (dónde
van los archivos de trabajo, qué se versiona) no llegan a la máquina.

**Pendiente conocido:** el parámetro `-ClaudeDir` no llega al cableado de hooks. Con un
destino distinto del default, los archivos se copian a un lado y los hooks se cablean al
`settings.json` del home. Usar el destino por defecto.

---

## 3. Verificación post-install

En Claude Code, verificar que el framework quedó sano:

```
/nexus-health
```

Debe retornar `verdict: HEALTHY` — 27/27 skills canonical, 7/7 invariantes, 0 findings.
Si retorna `DEGRADED` o `UNHEALTHY` → el reporte incluye `fix_suggestions`.

Y verificar que el enforcement quedó ACTIVO — el instalador ya cablea los hooks, pero
el cableado sólo toma efecto tras reiniciar Claude Code:

```
python ~/.claude/nexus/tools/check_wiring.py
```

Debe retornar `VERDE`. Si marca hooks declarados pero no cableados, re-corre el
instalador. Una instalación con skills sanas y hooks apagados **parece** funcionar:
es el modo de fallo que no avisa.

---

## 4. Primer uso en un proyecto

En cualquier repo git:

```
/nexus-entrypoint        # dashboard del proyecto (crea .nexus/ si no existe)
/nexus-prepare           # corre el pipeline completo
```

PREPARE pausa en cada gate real del architect (Profile Review, Map Review,
confirmaciones de flow_kind, hallazgos critical). REGISTRY queda `dormant` —
se activa con `/nexus-registry --activate` cuando el architect lo decida.

### 4b. Clonaste un repo que YA trae `.nexus/`

Desde v1.27.0 el conocimiento del proyecto se versiona, así que un repo donde el equipo
ya corrió NEXUS llega con su `.nexus/` puesto. **No corras el pipeline de nuevo**: eso
re-derivaría desde cero lo que ya está, y a un costo alto.

```
/nexus-entrypoint        # lee el conocimiento heredado y te dice en qué estado está
```

Lo que hereda y lo que no: viaja el conocimiento (mapa, flujos, registry, auditoría,
validaciones). No viaja el estado de sesión de quien lo produjo — su `_handoff.md`, sus
planes, su `invocations.log`. Que falten es correcto: son de esa persona, no del proyecto.

Si los artefactos declaran una versión de CORE anterior a la instalada, `nexus-prepare`
P.4b migra y re-estampa en la primera corrida. Es MINOR: backward compatible, sin pérdida.

Si el `.gitignore` del repo todavía tiene `.nexus/` a secas (instalación anterior a
v1.27.0), el conocimiento **no** está viajando: `nexus-inventory` lo reporta como decisión
pendiente. Migrarlo cambia qué se publica en el repo de todo el equipo, así que lo decide
el architect del proyecto — ninguna skill lo toca en silencio.

---

## 5. Actualizar NEXUS

Re-ejecutar el mismo install script — detecta y sobreescribe los archivos del
framework, conserva los datos de runtime del usuario.

```bash
# macOS/Linux
git clone https://git.seguritech.org:92/bigdata-seguritech/skills-nexus.git /tmp/nexus_update
bash /tmp/nexus_update/install.sh
```

```powershell
# Windows
git clone https://git.seguritech.org:92/bigdata-seguritech/skills-nexus.git $env:TEMP\nexus_update
& "$env:TEMP\nexus_update\install.ps1"
```

Para proyectos existentes: después de actualizar el framework, correr
`/nexus-prepare` — PREPARE P.4b migra los artefactos del `.nexus/` al nuevo
schema si hay cambios MINOR pendientes.

---

## 6. Desinstalación

NEXUS no se borra — se archiva (Regla 7):

```powershell
# Windows
$ts = Get-Date -Format "yyyyMMdd"
Move-Item "$env:USERPROFILE\.claude\nexus" "$env:USERPROFILE\.claude\nexus_archive_$ts"
Get-ChildItem "$env:USERPROFILE\.claude\skills" -Directory -Filter 'nexus-*' | ForEach-Object {
  Move-Item $_.FullName "$env:USERPROFILE\.claude\skills\_archived_$($_.Name)_$ts"
}
```

```bash
# macOS/Linux
ts=$(date +%Y%m%d)
mv ~/.claude/nexus ~/.claude/nexus_archive_$ts
for d in ~/.claude/skills/nexus-*/; do
  mv "$d" "$(dirname $d)/_archived_$(basename $d)_$ts"
done
```

Los `.nexus/` dentro de proyectos se conservan — son knowledge del proyecto.
El architect decide si archivarlos por repo.

---

## 7. Requisitos

- `git` instalado (NEXUS usa `git rev-parse --show-toplevel` internamente)
- **Python 3** en el PATH (`python`, `py` o `python3`) — **no es opcional**: los 17 hooks
  de enforcement y todos los checks del framework son Python. Sin intérprete, las skills
  responden pero no se aplica ningún gate, y nada avisa. Los instaladores abortan si no
  lo encuentran. En Windows, si `python` abre la Microsoft Store, desactiva el alias en
  *Configuración > Aplicaciones > Alias de ejecución de aplicaciones*.
- Claude Code CLI instalado (`claude` disponible en terminal)
- Repos bajo control git (NEXUS no opera en directorios sin git)

**Opcional — `engram`.** Ocho skills del pipeline (map, discover, extract, audit, prepare,
registry, sentinel, capture) cierran con un paso "Log + engram" que persiste memoria entre
sesiones vía MCP. Es un plugin aparte, no viaja con NEXUS y CORE no lo gobierna: sin él las
skills funcionan igual y ese paso simplemente no hace nada. Se documenta acá porque leer
"engram" en una SKILL.md sin tenerlo instalado confunde — si quieres esa persistencia, se
instala por separado; si no, no falta nada.

Ninguna otra dependencia: los hooks y los checks usan **solo la stdlib** de Python. No hay
`pip install` en la instalación de NEXUS.

NEXUS es agnóstico de lenguaje y framework (CORE §20, NEXUS-INV-006). v1.13.0
incluye perfiles de stack para `python-fastapi`, `python-flask` y `node-express`.
Otros stacks operan con comprensión cognitiva degradada (CORE §20.5) — nunca abortan.

---

## 8. Migración entre versiones

- **MAJOR** (ej. 1.x → 2.0): requiere script de migración en `nexus/migrations/`.
  PREPARE halt `migration_required` si detecta un `.nexus/` de versión anterior.
- **MINOR / PATCH**: backward compatible — PREPARE P.4b migra artefactos
  automáticamente en la primera ejecución post-actualización.

---

## 9. Clon de desarrollo (solo para trabajar sobre el framework)

Esta sección **no aplica si instalaste con `install.sh`/`install.ps1`**: esos scripts clonan a
un temporal, copian y borran, así que tu `~/.claude` no es un repo git. Aplica solo si clonaste
`bigdata-seguritech/skills-nexus` para modificar NEXUS.

Los guards mecánicos del contrato del framework (`hooks/pre-commit` →
`check-encoding.py` + `check-consistency.py` + diagrama de flujo al día) **están versionados,
pero no se activan solos**: `core.hooksPath` es configuración del clon y no viaja con el repo.
Actívalos una vez, justo después de clonar:

```bash
hooks/install-hooks.sh          # macOS / Linux / WSL
```
```powershell
hooks\install-hooks.ps1         # Windows
```

Equivale a `git config core.hooksPath hooks`. Sin esto commiteas sin ningún guard y sin aviso:
editar CORE o una skill sin sincronizar lo acoplado pasaría silencioso.

Red de seguridad del lado del servidor: `.github/workflows/consistencia.yml` corre los mismos
tres checks en cada pull request y en cada push a `main`. El hook local te avisa antes de
commitear; el workflow impide que un clon sin hooks activados rompa el contrato.
