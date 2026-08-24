#!/usr/bin/env python3
"""
NEXUS framework - guard de registro linguistico (FAMILIA-REGISTRO-RIOPLATENSE)

Corre despues de cada Write/Edit sobre archivos de PROSA y detecta voseo
usando nexus/tools/check_lexico.py. La deteccion vive en el check; este hook
solo decide QUE HACER con el resultado.

POLITICA (asimetrica a proposito)
---------------------------------
  archivo NUEVO      -> BLOQUEA (exit 2). La evidencia de promocion ya esta
                        pagada: la violacion fundadora ocurrio y se corrigio
                        3 veces en conversacion. Nada nace ya en voseo.
  archivo PREEXISTENTE -> AVISA (exit 0 + contexto). No se castiga legacy que
                        otro proyecto todavia no barrio; se informa y sigue.

"Nuevo" = el archivo no existia antes de esta herramienta, determinado por
git: sin seguimiento en HEAD -> nuevo. Sin git, se degrada a AVISA (no se
puede distinguir, y bloquear a ciegas seria peor que avisar).

FAIL-SAFE
---------
Si el check no puede correr (ausente, lexicon roto, python raro), este hook
AVISA y deja pasar la edicion. Nunca rompe el trabajo por un problema del
instrumento: un guard que se cae no debe convertirse en un guard que bloquea.
Ese caso se registra como outcome=error, no como passed - la diferencia
importa para la propiocepcion.

Input : JSON por stdin (PostToolUse): {tool_name, tool_input, cwd, ...}
Output: exit 2 + stderr = bloquea · exit 0 + JSON = avisa · exit 0 = pasa
"""
import sys, json, os, subprocess

# El hook firma con SU nombre, no con el del check que invoca. Firmaba "check_lexico" hasta
# 2026-08-24: sin colision mientras check_lexico.py no emitiera, pero el riesgo era retroactivo
# —al instrumentar el check, las dos fuentes quedaban inseparables HACIA ATRAS, sin campo que
# las distinguiera—. Se renombro en su minimo historico de costo (16 eventos, 1 actor); la
# costura esta en el log como evento `actor_renamed`. El log NO se reescribio: es append-only.
_ACTOR = "lexico_guard"
EDIT_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
EXT_PROSA = (".md", ".txt", ".yaml", ".yml")


def _raiz_framework():
    base = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(base)                      # hooks/ -> ~/.claude


def _ev(root, event, outcome, **detail):
    """Evento al log del framework. Fail-safe: si evlog falta, no-op."""
    try:
        tools = os.path.join(_raiz_framework(), "nexus", "tools")
        if tools not in sys.path:
            sys.path.insert(0, tools)
        from evlog import log
        return log(root, actor=_ACTOR, event=event, outcome=outcome,
                   detail=detail or None)
    except Exception:
        return False


def _repo_de(path):
    try:
        r = subprocess.run(["git", "-C", os.path.dirname(path) or ".",
                            "rev-parse", "--show-toplevel"],
                           capture_output=True, timeout=10)
        if r.returncode == 0:
            return r.stdout.decode("utf-8", "replace").strip()
    except Exception:
        pass
    return None


def _es_nuevo(path, repo):
    r"""True si git no lo tiene en HEAD. None si no se puede determinar.

    Ambas rutas se canonicalizan con realpath ANTES de compararlas: en Windows
    `git rev-parse` devuelve la forma larga (mixtli.fonseca) mientras la ruta
    entrante puede venir en 8.3 (MIXTLI~1.FON). Son la misma carpeta, y un
    relpath entre las dos formas produce basura (`..\..\..`) que hace fallar
    el ls-files y marca TODO archivo como nuevo -> bloqueo indebido.
    Mismo defecto que framework_coupling B24, en otro lenguaje."""
    if not repo:
        return None
    try:
        path = os.path.realpath(path)
        repo = os.path.realpath(repo)
        rel = os.path.relpath(path, repo).replace("\\", "/")
        r = subprocess.run(["git", "-C", repo, "ls-files", "--error-unmatch", rel],
                           capture_output=True, timeout=10)
        return r.returncode != 0
    except Exception:
        return None


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)

    if data.get("tool_name") not in EDIT_TOOLS:
        sys.exit(0)

    ti = data.get("tool_input") or {}
    path = ti.get("file_path") or ti.get("notebook_path") or ""
    if not path or not path.endswith(EXT_PROSA) or not os.path.isfile(path):
        sys.exit(0)

    repo = _repo_de(path) or data.get("cwd") or os.getcwd()
    check = os.path.join(_raiz_framework(), "nexus", "tools", "check_lexico.py")

    if not os.path.isfile(check):
        _ev(repo, "lexico_check", "precondition_absent", motivo="check ausente")
        sys.exit(0)

    try:
        r = subprocess.run([sys.executable, check, "--json", path],
                           capture_output=True, timeout=30)
        payload = json.loads(r.stdout.decode("utf-8", "replace") or "{}")
    except Exception as e:
        # El instrumento fallo, no el texto. Avisa, no bloquea.
        _ev(repo, "lexico_check", "error", motivo=str(e)[:200])
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext":
                "[lexico_guard] no se pudo verificar el registro (%s). "
                "La edicion sigue; el registro queda sin verificar." % str(e)[:120]}}))
        sys.exit(0)

    hits = payload.get("hits") or []
    if not hits:
        _ev(repo, "lexico_check", "passed", archivo=os.path.basename(path))
        sys.exit(0)

    formas = sorted({h["forma"] for h in hits})
    detalle = ", ".join("%s:%s" % (h["linea"], h["forma"]) for h in hits[:8])
    nuevo = _es_nuevo(path, _repo_de(path))

    if nuevo is True:
        _ev(repo, "lexico_check", "fired", archivo=os.path.basename(path),
            politica="bloquea_nuevo", n=len(hits), formas=formas[:8])
        sys.stderr.write(
            "[lexico_guard] BLOQUEADO - voseo en archivo NUEVO: %s\n"
            "  %s\n"
            "  Registro objetivo: espanol mexicano neutro (FAMILIA-REGISTRO-RIOPLATENSE).\n"
            "  Equivalencias en nexus/lexico_prohibido.yaml. Reescribe y vuelve a guardar.\n"
            "  Si la linea CITA las formas para prohibirlas, marcala con `lexico:mencion`.\n"
            % (os.path.basename(path), detalle))
        sys.exit(2)

    motivo = "avisa_preexistente" if nuevo is False else "avisa_sin_git"
    _ev(repo, "lexico_check", "fired", archivo=os.path.basename(path),
        politica=motivo, n=len(hits), formas=formas[:8])
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PostToolUse",
        "additionalContext":
            "[lexico_guard] aviso - voseo en %s (%s): %s. Archivo preexistente, "
            "no se bloquea. Si lo estas editando de todos modos, dejalo en "
            "espanol neutro (FAMILIA-REGISTRO-RIOPLATENSE)."
            % (os.path.basename(path), motivo, detalle)}}))
    sys.exit(0)


if __name__ == "__main__":
    main()
