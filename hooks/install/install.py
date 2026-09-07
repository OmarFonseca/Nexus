#!/usr/bin/env python3
"""
NEXUS framework · instalador del cableado de hooks de framework (settings.json)

PROBLEMA QUE RESUELVE: los hooks de framework viven versionados en ~/.claude/hooks/,
pero NO corren hasta que settings.json los cablea a sus eventos. settings.json es config
personal del CLI (gitignored, rutas absolutas machine-specific) -> no se versiona. Este
instalador reconstruye el cableado en la maquina actual, resolviendo las rutas a este clon,
SIN pisar otros hooks ya presentes (los de nexus-anclaje, engram, etc.).

Hermano del instalador de nexus-anclaje (skills/nexus-anclaje/install/install.py): mismo
patron, distinto scope. Este cablea SOLO los hooks de nivel framework de ~/.claude/hooks/.

USO:
    python install.py                 # instala/actualiza (idempotente)
    python install.py --uninstall     # quita SOLO los hooks de framework de este instalador
    python install.py --settings <path>   # apunta a otro settings.json (default: ~/.claude/settings.json)
    python install.py --dry-run       # muestra que haria, sin escribir

GARANTIAS:
  - idempotente: re-correr no duplica (detecta y reemplaza las entries propias por marcador).
  - no destructivo: preserva todo hook ajeno (scope_guard de anclaje, engram, etc.).
  - backup: copia settings.json a settings.json.bak-<timestamp>-proyecto-gate antes de escribir.
  - rutas con FORWARD SLASHES siempre (en Windows un `\\t` en la ruta se interpretaria como TAB).
"""
import sys, os, json, shutil, tempfile, datetime, subprocess, time
from pathlib import Path

# hooks/install/install.py  ->  HOOKS_DIR = hooks/
HOOKS_DIR = Path(__file__).resolve().parent.parent
# Definicion canonica del cableado de framework. Fuente unica. (evento, matcher, script, timeout)
WIRING = [
    ("PreToolUse",       "Edit|Write|MultiEdit|NotebookEdit|Bash", "proyecto_gate.py",        10),
    # PreToolUse aunque hoy solo avise: promoverlo a bloqueo desde PostToolUse exigiria
    # migrar de evento, y esa migracion es la que deja residuos huerfanos (B16).
    ("PreToolUse",       "Edit|Write|MultiEdit|NotebookEdit",      "parte_bug_guard.py",      10),
    # framework_authority (CORE 3) estaba declarada y no la enforzaba nada: scope_guard solo
    # actua dentro de un contrato de tarea, y ninguna ruta del framework entra en un scope de
    # proyecto. Inerte cuando el cwd ya esta dentro del framework, o bloquearia su desarrollo.
    ("PreToolUse",       "Edit|Write|MultiEdit|NotebookEdit|Bash", "framework_guard.py",      10),
    ("SessionStart",     "startup|resume|clear|compact",           "proyecto_sessionstart.py", 10),
    ("SessionStart",     "startup|resume|clear|compact",           "nexus_map_sessionstart.py", 10),
    # Solo LANZA el runner desprendido y sale; no ejecuta verificadores en linea. La corrida
    # completa mide 26.8 min y el camino feliz 137 s: en linea multiplicaria el arranque por 20.
    ("SessionStart",     "startup|resume|clear|compact",           "verificador_sessionstart.py", 10),
    # Cuanto se movio el repo desde que NEXUS lo analizo (commits propios, push de otros, o
    # archivos sin git), que flujos y tablas quedan en duda, y el aviso de correr sentinel.
    # Mecanico y gratis; sentinel sigue siendo la skill (DESIGN_entrega-equipo.md §3).
    ("SessionStart",     "startup|resume|clear|compact",           "vigencia_sessionstart.py", 15),
    # Primero el indice, despues el codigo (DESIGN_entrega-equipo.md §2): el primer Grep/Glob del
    # turno en un repo indexado se niega si no hubo consulta; el PostToolUse de Bash anota la
    # consulta. Un solo script, dos eventos, para que el estado del turno tenga un solo dueno.
    ("PreToolUse",       "Grep|Glob",                              "consulta_gate.py",         10),
    ("PostToolUse",      "Bash",                                   "consulta_gate.py",         10),
    ("SessionEnd",       "",                                       "poe_close.py",             10),
    ("UserPromptSubmit", "",                                       "knowledge_first.py",       10),
    ("PostToolUse",      "Write|Edit|MultiEdit|NotebookEdit",      "lexico_guard.py",          15),
    ("PostToolUse",      "Write|Edit|MultiEdit",                   "procedencia_gate.py",      15),
    # Pre bloquea el Write completo (tiene el contenido antes de tocar disco); Post caza el Edit,
    # cuyo resultado no viaja en el input del tool. Dos eventos porque son dos alcances distintos.
    ("PreToolUse",       "Write",                                  "yaml_guard.py",            10),
    # Se arma por lo que el PLAN declara ser (`stages:`), no por lo que el repo tiene: armar por
    # ".nexus presente" bloquearia todo repo con NEXUS, incluido el framework.
    ("PreToolUse",       "Edit|Write|MultiEdit|NotebookEdit",      "iniciativa_gate.py",       10),
    ("PostToolUse",      "Edit|MultiEdit",                         "yaml_guard.py",            10),
    # Avisa, nunca bloquea (P4 de DESIGN_ciclo-vivo-y-equipo, decision del architect): estas
    # reglas no siguen el flujo del dato, y un guard que bloquea con esa precision se desactiva
    # en una semana — y entonces no queda ni el aviso.
    ("PostToolUse",      "Write|Edit|MultiEdit",                   "security_guard.py",        10),
]

# Una entry es "nuestra" si su comando referencia CUALQUIER script del WIRING (idempotencia
# robusta con >1 script — un MARKER unico duplicaria las entries de los demas al re-correr).
OUR_SCRIPTS = {script for _, _, script, _ in WIRING}

# Migracion puntual (H-01): el bash inline original de UserPromptSubmit no referencia
# ningun script (es un comando literal), asi que is_ours() no lo detecta. Se purga por
# firma de texto — SOLO esta, para no arrastrarse otros hooks ajenos del mismo evento.
LEGACY_SIGNATURES = {
    "UserPromptSubmit": ["Regla Knowledge-First activa"],
}

def is_legacy(event, entry):
    sigs = LEGACY_SIGNATURES.get(event, [])
    for h in entry.get("hooks", []):
        cmd = h.get("command", "")
        if any(sig in cmd for sig in sigs):
            return True
    return False

def python_command():
    """Interprete a escribir en settings.json.

    El literal `python` era una apuesta sobre el PATH que tendra Claude Code al disparar
    la hook — en una maquina donde el interprete es `py` o `python3`, o donde el PATH del
    proceso difiere del de la terminal, las hooks quedaban cableadas contra un comando
    inexistente y fallaban en runtime sin que el instalador lo notara. Se escribe la ruta
    absoluta ya verificada. Los hooks solo usan stdlib, asi que cualquier Python 3 sirve.
    """
    exe = Path(sys.executable).as_posix()
    return f'"{exe}"' if " " in exe else exe


PYTHON = python_command()


def hook_command(script):
    p = (HOOKS_DIR / script).as_posix()   # forward slashes — critico en Windows
    return f'{PYTHON} "{p}"'

def entry_for(matcher, script, timeout):
    return {
        "matcher": matcher,
        "hooks": [{"type": "command", "command": hook_command(script), "timeout": timeout}],
    }

def is_ours(entry):
    for h in entry.get("hooks", []):
        cmd = h.get("command", "")
        if any(s in cmd for s in OUR_SCRIPTS):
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

SMOKE_SCRIPT = HOOKS_DIR.parent / "nexus" / "tools" / "smoke_timeout.py"
SMOKE_MARCA = Path.home() / ".claude" / ".smoke-timeout-ok"
DEPENDE_DEL_SMOKE = {"verificador_sessionstart.py"}


def _smoke_o_excluir(wiring):
    """Corre el smoke test la PRIMERA vez en cada maquina (marca en disco con su plataforma).
    Si no contiene el arbol, quita del cableado los hooks que disparan el runner."""
    if not SMOKE_SCRIPT.is_file():
        return wiring
    plataforma = f"{os.name}-{sys.platform}"
    try:
        if SMOKE_MARCA.is_file() and plataforma in SMOKE_MARCA.read_text(encoding="utf-8"):
            return wiring                     # ya validado en esta maquina y plataforma
    except Exception:
        pass
    print("  smoke   : probando que el timeout mate el arbol de procesos (~6 s)...")
    try:
        r = subprocess.run([sys.executable, str(SMOKE_SCRIPT)],
                           capture_output=True, text=True, timeout=180)
        salida = (r.stdout or r.stderr).strip().splitlines()
        ok = r.returncode == 0
    except Exception as e:
        salida, ok = [f"no se pudo correr: {e}"], False
    for linea in salida[-2:]:
        print(f"            {linea}")
    if ok:
        try:
            SMOKE_MARCA.write_text(f"{plataforma} ok {time.strftime('%Y-%m-%d')}\n",
                                   encoding="utf-8")
        except Exception:
            pass
        return wiring
    print("  !         el timeout NO contiene en esta maquina: NO se cablea el disparo del")
    print("            runner en SessionStart. El resto del cableado sigue. Corre a mano")
    print("            'python nexus/tools/smoke_timeout.py --verbose' para ver por que.")
    return [f for f in wiring if f[2] not in DEPENDE_DEL_SMOKE]


def main():
    argv = sys.argv[1:]
    uninstall = "--uninstall" in argv
    dry = "--dry-run" in argv
    settings_path = Path.home() / ".claude" / "settings.json"
    if "--settings" in argv:
        settings_path = Path(argv[argv.index("--settings") + 1]).expanduser().resolve()

    print(f"[nexus-framework] {'desinstalando' if uninstall else 'instalando'} cableado de hooks de framework")
    print(f"  hooks   : {HOOKS_DIR}")
    print(f"  settings: {settings_path}")

    # Verificar que los scripts existan antes de cablearlos (no cablear a la nada).
    if not uninstall:
        faltan = [s for _, _, s, _ in WIRING if not (HOOKS_DIR / s).is_file()]
        if faltan:
            print(f"  ! faltan scripts en {HOOKS_DIR}: {faltan}. Abortando.")
            sys.exit(1)

    # Smoke test de contencion: el timeout del runner depende del SO (taskkill /T en Windows,
    # killpg en POSIX). Si en ESTA maquina no mata el arbol, un verificador colgado deja procesos
    # vivos y el background de cada arranque se acumula. Se prueba antes de cablear y, si falla,
    # se cablea todo MENOS el hook que dispara el runner. No abortamos la instalacion entera: el
    # resto del enforcement es independiente y quitarlo por esto seria peor.
    wiring = list(WIRING)
    if not uninstall and not dry:
        wiring = _smoke_o_excluir(wiring)

    settings = load_settings(settings_path)
    hooks = settings.setdefault("hooks", {})

    changed, added, removed = [], 0, 0
    # La purga es POR EVENTO y ocurre UNA sola vez, antes de anexar. Hacerla dentro del bucle
    # de WIRING borraba las filas ya anexadas del mismo evento: con >1 script en un mismo
    # evento (p.ej. dos SessionStart), la ultima fila se comia a las anteriores.
    # Recorre TODOS los eventos ya presentes, no solo los de WIRING: si un script
    # migra de evento, su entry vieja no debe sobrevivir huerfana (ver el mismo
    # fix en skills/nexus-anclaje/install/install.py, H-02).
    for event in set(hooks) | {e for e, _, _, _ in WIRING}:
        arr = hooks.setdefault(event, [])
        before = len(arr)
        arr[:] = [e for e in arr if not is_ours(e) and not is_legacy(event, e)]
        removed += before - len(arr)

    for event, matcher, script, timeout in wiring:
        if not uninstall:
            hooks.setdefault(event, []).append(entry_for(matcher, script, timeout))
            added += 1
            changed.append(f"+ {event:13} ({matcher or 'todos'}) -> {script}")

    for event in [e for e in list(hooks) if not hooks[e]]:
        del hooks[event]                               # no dejar eventos vacios tras desinstalar
    if not hooks:
        del settings["hooks"]

    if uninstall:
        print(f"  quitadas {removed} entries del gate de framework")
    else:
        for line in changed:
            print(f"  {line}")
        if removed:
            print(f"  (reemplazadas {removed} entries previas - idempotente)")

    if dry:
        print("  --dry-run: no se escribio nada.")
        return

    # Backup antes de escribir (si el archivo existia).
    if settings_path.is_file():
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        bak = settings_path.with_name(settings_path.name + f".bak-{stamp}-proyecto-gate")
        shutil.copy2(str(settings_path), str(bak))
        print(f"  backup  : {bak.name}")

    atomic_write(settings_path, settings)
    print(f"  OK - settings.json {'actualizado' if not uninstall else 'limpiado'}.")
    if not uninstall:
        print("  Reinicia la sesion de Claude Code para que tome los hooks nuevos.")

if __name__ == "__main__":
    main()
