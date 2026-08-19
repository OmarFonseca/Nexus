#!/usr/bin/env python3
"""
nexus-anclaje · instalador del cableado de hooks (settings.json)

PROBLEMA QUE RESUELVE: los 5 scripts de hooks viven versionados en
skills/nexus-anclaje/hooks/, pero NO corren hasta que settings.json los cablea a sus
eventos. settings.json es config personal del CLI (gitignored, rutas absolutas
machine-specific) → no se versiona. Este instalador reconstruye el cableado en la máquina
actual, resolviendo las rutas a este clon, SIN pisar otros hooks ya presentes.

USO:
    python install.py                 # instala/actualiza (idempotente)
    python install.py --uninstall     # quita SOLO los hooks de nexus-anclaje
    python install.py --settings <path>   # apunta a otro settings.json (default: ~/.claude/settings.json)
    python install.py --dry-run       # muestra qué haría, sin escribir

GARANTÍAS:
  - idempotente: re-correr no duplica (detecta y reemplaza las entries propias por marcador).
  - no destructivo: preserva todo hook ajeno (engram SessionStart, NEXUS UserPromptSubmit, etc.).
  - backup: copia settings.json a settings.json.bak-<timestamp> antes de escribir.
  - rutas con FORWARD SLASHES siempre (en Windows un `\\t` en la ruta se interpretaría como TAB).
"""
import sys, os, json, shutil, tempfile, datetime
from pathlib import Path

# El dir de la skill = parent del dir install/ ; los hooks viven en <skill>/hooks/
SKILL_DIR = Path(__file__).resolve().parent.parent
HOOKS_DIR = SKILL_DIR / "hooks"
MARKER = "nexus-anclaje/hooks/"   # identifica una entry como nuestra (ruta en posix)

# Definición canónica del cableado. Mantener en sync con el REQ y settings.json.
# (evento, matcher, script, timeout)
WIRING = [
    ("PreToolUse",    "Edit|Write|MultiEdit|NotebookEdit|Bash", "scope_guard.py",          10),
    ("PostToolUse",   "Edit|Write|MultiEdit|NotebookEdit",      "track_touched.py",        10),
    ("PreCompact",    "",                                        "precompact_dump.py",      15),
    ("SessionStart",  "compact|resume",                         "sessionstart_reinject.py",15),
    ("PostToolUse",   "",                                        "reanchor.py",             10),
    # H-02 (SPEC-NEXUS-MANIFIESTO): PostToolBatch no es un evento estandar del harness;
    # reanchor.py llevaba ~10 semanas sin disparar (ENFORCEMENT-FANTASMA). Recableado a
    # PostToolUse (evento real, 1x/tool); el propio script throttlea con THRESHOLD=8.
]

def python_command():
    """Intérprete a escribir en settings.json.

    El literal `python` era una apuesta sobre el PATH que tendrá Claude Code al disparar
    la hook — en una máquina donde el intérprete es `py` o `python3`, o donde el PATH del
    proceso difiere del de la terminal, las hooks quedaban cableadas contra un comando
    inexistente y fallaban en runtime sin que el instalador lo notara. Se escribe la ruta
    absoluta ya verificada. Los hooks solo usan stdlib, así que cualquier Python 3 sirve.
    Gemelo de hooks/install/install.py — si cambia acá, cambia allá.
    """
    exe = Path(sys.executable).as_posix()
    return f'"{exe}"' if " " in exe else exe


PYTHON = python_command()

def hook_command(script):
    p = (HOOKS_DIR / script).as_posix()   # forward slashes — crítico en Windows
    return f'{PYTHON} "{p}"'

def entry_for(matcher, script, timeout):
    return {
        "matcher": matcher,
        "hooks": [{"type": "command", "command": hook_command(script), "timeout": timeout}],
    }

def is_ours(entry):
    for h in entry.get("hooks", []):
        if MARKER in h.get("command", ""):
            return True
    return False

def load_settings(path):
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"  ! settings.json existe pero no parsea ({e}). Abortando para no corromperlo.")
        sys.exit(1)

def atomic_write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(obj, f, indent=2, ensure_ascii=False)
            f.write("\n")
        os.replace(tmp, str(path))
    except Exception:
        try: os.unlink(tmp)
        except Exception: pass
        raise

def main():
    argv = sys.argv[1:]
    uninstall = "--uninstall" in argv
    dry = "--dry-run" in argv
    settings_path = Path.home() / ".claude" / "settings.json"
    if "--settings" in argv:
        settings_path = Path(argv[argv.index("--settings") + 1]).expanduser().resolve()

    print(f"[nexus-anclaje] {'desinstalando' if uninstall else 'instalando'} cableado de hooks")
    print(f"  skill   : {SKILL_DIR}")
    print(f"  settings: {settings_path}")

    # Verificar que los scripts existan antes de cablearlos (no cablear a la nada).
    if not uninstall:
        faltan = [s for _, _, s, _ in WIRING if not (HOOKS_DIR / s).is_file()]
        if faltan:
            print(f"  ! faltan scripts en {HOOKS_DIR}: {faltan}. Abortando.")
            sys.exit(1)

    settings = load_settings(settings_path)
    hooks = settings.setdefault("hooks", {})

    changed, added, removed = [], 0, 0
    # La purga es POR EVENTO y ocurre UNA sola vez, antes de anexar (mismo fix que
    # hooks/install/install.py): con >1 script en un mismo evento (aca: PostToolUse
    # tiene track_touched.py Y reanchor.py desde H-02), purgar dentro del bucle de
    # WIRING borraba las filas ya anexadas del mismo evento — la ultima se comia a
    # las anteriores.
    #
    # La purga recorre TODOS los eventos ya presentes en settings.json, no solo los
    # de WIRING: si un script migra de evento (H-02: reanchor.py salio de
    # PostToolBatch), su entry vieja queda huerfana en el evento viejo -- que ya no
    # se itera si solo se recorre WIRING. is_ours() es seguro contra cualquier
    # evento porque solo mira el MARKER (ruta de esta skill), nunca toca hooks ajenos.
    for event in set(hooks) | {e for e, _, _, _ in WIRING}:
        arr = hooks.setdefault(event, [])
        before = len(arr)
        arr[:] = [e for e in arr if not is_ours(e)]   # quitar nuestras entries previas (idempotencia)
        removed += before - len(arr)

    for event, matcher, script, timeout in WIRING:
        if not uninstall:
            hooks.setdefault(event, []).append(entry_for(matcher, script, timeout))
            added += 1
            changed.append(f"+ {event:13} ({matcher or 'todos'}) -> {script}")

    for event in [e for e in list(hooks) if not hooks[e]]:
        del hooks[event]                                # no dejar eventos vacíos tras desinstalar
    if not hooks:
        del settings["hooks"]

    if uninstall:
        print(f"  quitadas {removed} entries de nexus-anclaje")
    else:
        for line in changed:
            print(f"  {line}")
        if removed:
            print(f"  (reemplazadas {removed} entries previas - idempotente)")

    if dry:
        print("  --dry-run: no se escribio nada.")
        return

    # Backup antes de escribir (si el archivo existía).
    if settings_path.is_file():
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        bak = settings_path.with_name(settings_path.name + f".bak-{stamp}-anclaje")
        shutil.copy2(str(settings_path), str(bak))
        print(f"  backup  : {bak.name}")

    atomic_write(settings_path, settings)
    print(f"  OK - settings.json {'actualizado' if not uninstall else 'limpiado'}.")
    if not uninstall:
        print("  Reinicia la sesion de Claude Code para que tome los hooks nuevos.")

if __name__ == "__main__":
    main()
