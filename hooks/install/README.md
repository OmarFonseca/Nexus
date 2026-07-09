# Instalación del cableado de hooks de framework

Los hooks de nivel framework de `../` (hoy: `proyecto_gate.py`) están versionados, pero
**no corren** hasta que `settings.json` los cablea a sus eventos. `settings.json` es config
personal del CLI (gitignored, con rutas absolutas propias de cada máquina), así que **no se
versiona** — este instalador reconstruye el cableado en la máquina actual.

Es el hermano del instalador de `nexus-anclaje` (`skills/nexus-anclaje/install/`): mismo
patrón probado, distinto scope. Correr **ambos** en una máquina nueva deja todos los hooks
de NEXUS cableados.

## Uso

```bash
# Windows
.\install.ps1

# Unix / macOS
./install.sh
```

Re-correr es seguro: es **idempotente** (detecta y reemplaza sus propias entries, no duplica).

| Comando | Efecto |
|---|---|
| `install.(ps1\|sh)` | instala/actualiza el cableado, resolviendo las rutas a este clon |
| `… --uninstall` | quita **solo** el gate de framework (deja intactos anclaje, engram, etc.) |
| `… --dry-run` | muestra qué haría, sin escribir |
| `… --settings <path>` | apunta a otro `settings.json` (default: `~/.claude/settings.json`) |

Tras instalar, **reiniciá la sesión** de Claude Code para que tome los hooks.

## Qué cablea (fuente única: `WIRING` en `install.py`)

| Evento | matcher | script | rol |
|---|---|---|---|
| `PreToolUse` | `Edit\|Write\|MultiEdit\|NotebookEdit\|Bash` | `proyecto_gate.py` | bloquea código de producto (Write/Edit + Bash) si `PROYECTO.md` no está aprobado (CORE ciclo §6.3) |
| `SessionStart` | `startup\|resume\|clear\|compact` | `proyecto_sessionstart.py` | inyecta el P6 del charter (fase actual + siguiente paso) al abrir sesión (CORE ciclo §6.2, POE §A.3) |

## Garantías

- **No destructivo:** hace *append* al array del evento; preserva cualquier hook ajeno
  (el `PreToolUse` de `scope_guard` de anclaje, el `SessionStart` de engram, etc.).
- **Backup:** copia `settings.json` a `settings.json.bak-<timestamp>-proyecto-gate` antes de escribir.
- **Rutas con forward slashes** siempre (en Windows un `\t` en la ruta se interpretaría como TAB).
- **Aborta** si `settings.json` no parsea (no lo corrompe) o si falta el script a cablear.
