# Instalación del cableado de hooks de framework

Los hooks de nivel framework de `../` están versionados, pero **no corren** hasta que
`settings.json` los cablea a sus eventos. `settings.json` es config personal del CLI
(gitignored, con rutas absolutas propias de cada máquina), así que **no se versiona** —
este instalador reconstruye el cableado en la máquina actual.

Es el hermano del instalador de `nexus-anclaje` (`skills/nexus-anclaje/install/`): mismo
patrón, distinto scope. `install.ps1` / `install.sh` de la raíz corren **ambos**; en una
máquina nueva eso deja los 17 hooks de NEXUS cableados (12 de aquí + 5 de anclaje).

## Uso

```bash
python install.py                 # instala/actualiza (idempotente)
python install.py --uninstall     # quita SOLO los hooks de framework (deja anclaje, engram, etc.)
python install.py --dry-run       # muestra qué haría, sin escribir
python install.py --settings <p>  # otro settings.json (default: ~/.claude/settings.json)
```

Re-correr es seguro: detecta y reemplaza sus propias entries, no duplica. Tras instalar,
**reinicia la sesión** de Claude Code para que tome los hooks.

## Qué cablea (fuente única: `WIRING` en `install.py`)

| Evento | matcher | script | rol |
|---|---|---|---|
| `PreToolUse` | `Edit\|Write\|MultiEdit\|NotebookEdit\|Bash` | `proyecto_gate.py` | bloquea código de producto (Write/Edit + Bash) si `PROYECTO.md` no está aprobado (CORE ciclo §6.3) |
| `PreToolUse` | `Edit\|Write\|MultiEdit\|NotebookEdit` | `parte_bug_guard.py` | en la puerta «roto», exige un parte-bug válido antes de editar |
| `PreToolUse` | `Edit\|Write\|MultiEdit\|NotebookEdit` | `iniciativa_gate.py` | un plan con `stages:` (nivel iniciativa) no ejecuta sin L1-L3 ni con front-matter que no parsea |
| `PreToolUse` | `Write` | `yaml_guard.py` | deniega un Write cuyo YAML no parsea; tiene el contenido completo antes de tocar disco |
| `PostToolUse` | `Edit\|MultiEdit` | `yaml_guard.py` | avisa si un Edit dejó un YAML sin parsear (el resultado del Edit no viaja en el input) |
| `PostToolUse` | `Write\|Edit\|MultiEdit\|NotebookEdit` | `lexico_guard.py` | registro lingüístico fuera de norma (FAMILIA-REGISTRO-RIOPLATENSE) |
| `PostToolUse` | `Write\|Edit\|MultiEdit` | `procedencia_gate.py` | una cita `file:line` nueva tiene que existir de verdad |
| `SessionStart` | `startup\|resume\|clear\|compact` | `proyecto_sessionstart.py` | inyecta la fase actual del charter (CORE ciclo §6.2, POE §A.3) |
| `SessionStart` | `startup\|resume\|clear\|compact` | `nexus_map_sessionstart.py` | parte de guardia: mapa, bugs, fichas sin verificar, skills sin uso, solapes, progreso de iniciativas, `check_manifest` |
| `SessionStart` | `startup\|resume\|clear\|compact` | `verificador_sessionstart.py` | lanza el runner de verificadores desprendido y sale; nunca corre verificadores en línea |
| `SessionEnd` | *(todos)* | `poe_close.py` | apaga el contrato de tarea activo y avisa si el handoff quedó desactualizado (POE §5) |
| `UserPromptSubmit` | *(todos)* | `knowledge_first.py` | recordatorio Knowledge-First si el cwd (o un padre) tiene `.nexus/` |

Antes de cablear `verificador_sessionstart.py`, el instalador corre `nexus/tools/smoke_timeout.py`
la primera vez en cada máquina: si el timeout no mata el árbol de procesos ahí, **esa fila se
excluye** y se avisa. Un mecanismo de contención sin probar en la máquina donde corre no es
contención.

## Garantías

- **No destructivo:** hace *append* al array del evento; preserva cualquier hook ajeno
  (los de `nexus-anclaje`, engram, etc.).
- **Backup:** copia `settings.json` a `settings.json.bak-<timestamp>-proyecto-gate` antes de escribir.
- **Intérprete absoluto:** escribe la ruta del Python que corrió el instalador, no el literal
  `python` — en una máquina donde el PATH del proceso difiere del de la terminal, el literal
  dejaba los hooks cableados contra un comando inexistente.
- **Rutas con forward slashes** siempre (en Windows un `\t` en la ruta se interpretaría como TAB).
- **Aborta** si `settings.json` no parsea (no lo corrompe) o si falta el script a cablear.

Verificación mecánica del resultado: `python nexus/tools/check_wiring.py` (W1 existe · W2
cableado · W3 sin residuos · W4 evidencia de actividad).
