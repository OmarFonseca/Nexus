# Instalación del cableado de hooks — nexus-anclaje

Los 5 scripts de `../hooks/` están versionados, pero **no corren** hasta que `settings.json`
los cablea a sus eventos. `settings.json` es config personal del CLI (gitignored, con rutas
absolutas propias de cada máquina), así que **no se versiona** — este instalador reconstruye
el cableado en la máquina actual.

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
| `… --uninstall` | quita **solo** los hooks de nexus-anclaje (deja intactos los demás) |
| `… --dry-run` | muestra qué haría, sin escribir |
| `… --settings <path>` | apunta a otro `settings.json` (default: `~/.claude/settings.json`) |

Tras instalar, **reiniciá la sesión** de Claude Code para que tome los hooks.

## Qué cablea (fuente única: `WIRING` en `install.py`)

| Evento | matcher | script | rol |
|---|---|---|---|
| `PreToolUse` | `Edit\|Write\|MultiEdit\|NotebookEdit\|Bash` | `scope_guard.py` | deniega ediciones fuera de scope |
| `PostToolUse` | `Edit\|Write\|MultiEdit\|NotebookEdit` | `track_touched.py` | mantiene `archivos_tocados` |
| `PreCompact` | — | `precompact_dump.py` | vuelca el estado a `.nexus/_handoff.md` |
| `SessionStart` | `compact\|resume` | `sessionstart_reinject.py` | re-inyecta el contrato tras compactar/reanudar |
| `PostToolBatch` | — | `reanchor.py` | re-ancla intra-turno en corridas largas |

## Garantías

- **No destructivo:** preserva cualquier hook ajeno ya presente (p.ej. el `SessionStart:compact`
  de engram, el `UserPromptSubmit` de NEXUS). Hace *append* al array del evento, no *replace*.
- **Backup:** copia `settings.json` a `settings.json.bak-<timestamp>-anclaje` antes de escribir.
- **Rutas con forward slashes** siempre (en Windows un `\t` en la ruta se interpretaría como TAB
  y rompería el hook — lección aprendida).
- **Aborta** si `settings.json` no parsea (no lo corrompe) o si falta algún script a cablear.
