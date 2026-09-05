#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""indice_sessionstart.py — que la sesion sepa que puede PREGUNTARLE al conocimiento.

POR QUE (medido el 2026-09-04, `nexus/EVAL_promesa-de-nexus.md` §7): en 24 corridas de un banco
sobre dos repos con `.nexus/` completo, la sesion leyo `.nexus/` UNA vez y no invoco ninguna
skill. Contesto igual de bien que un Claude limpio, con 40% mas de tokens. La causa no era que
el conocimiento fuera malo: era que NADA le decia a la sesion que existiera una via de consulta.
El bloque de routing vivia en el `CLAUDE.md` del proyecto y `nexus-prepare` solo lo escribia al
llegar a READY, cosa que ningun proyecto real habia logrado (§7.6).

QUE HACE
  Al arrancar la sesion, si el repo tiene `.nexus/` y el proyecto esta en el indice de maquina,
  inyecta UNA linea corta con los comandos de consulta. Nada mas.

QUE NO HACE
  - No inyecta conocimiento: inyecta la VIA. El contenido lo pide la sesion cuando lo necesita,
    y eso es justamente lo que lo hace barato (§8.1: leer los artefactos cuesta 1.17M tokens en
    el almacen del equipo; una consulta cuesta cientos).
  - No corre si el proyecto no esta indexado: sin indice la via no responde, y una instruccion
    que no funciona es peor que ninguna.
  - No lee el indice: pregunta por el proyecto con `--vigencia` y usa el codigo de salida. El
    contenido no le interesa.

PRESUPUESTO DECLARADO (§4.3 del DESIGN): el texto inyectado debe costar menos de 300 tokens. Si
crece, repite el defecto D11 (contexto que se paga en cada turno y no se usa). `PRESUPUESTO_CHARS`
lo acota y la prueba lo verifica.

Self-contained y fail-safe: cualquier excepcion -> exit 0 sin salida.

Input : JSON por stdin (SessionStart): {cwd, source, ...}
Output: JSON hookSpecificOutput.additionalContext si hay indice; si no, nada.
"""
import json
import os
import subprocess
import sys

_ACTOR = "indice_sessionstart"
PRESUPUESTO_CHARS = 1200          # ~300 tokens (§4.3)
TIMEOUT_S = 6                     # el arranque de sesion no se bloquea por una consulta


def _ev(root, event, outcome, **detail):
    try:
        base = os.path.dirname(os.path.abspath(__file__))
        for _ in range(5):
            cand = os.path.join(base, "nexus", "tools")
            if os.path.isdir(cand):
                if cand not in sys.path:
                    sys.path.insert(0, cand)
                from evlog import log
                return log(root, actor=_ACTOR, event=event, outcome=outcome,
                           detail=detail or None)
            base = os.path.dirname(base)
    except Exception:
        pass
    return False


def raiz_framework():
    return os.environ.get("NEXUS_CLAUDE_DIR") or os.path.join(os.path.expanduser("~"), ".claude")


def find_nexus(cwd):
    """Sube hasta 25 niveles buscando un `.nexus/`. Devuelve la raiz del repo, o None."""
    d = os.path.abspath(cwd or os.getcwd())
    for _ in range(25):
        if os.path.isdir(os.path.join(d, ".nexus")):
            return d
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
    return None


def project_id(repo):
    """El id con el que el indexador registro el proyecto: `sanitize(basename)` (contrato §3)."""
    base = os.path.basename(repo.rstrip("\\/")).lower()
    return "".join(c if (c.isalnum() or c == "_") else "_" for c in base)


def indexado(tool, pid):
    """(esta_en_el_indice, commits_adelante). Usa --vigencia: si responde ok, hay conocimiento."""
    try:
        p = subprocess.run([sys.executable, tool, "--vigencia", pid],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=TIMEOUT_S)
        d = json.loads(p.stdout)
    except Exception:
        return False, None
    if not d.get("ok"):
        return False, None
    return True, (d.get("proyecto") or {}).get("commits_adelante")


def regla_cero():
    """La UNICA fuente de la Regla 0: `nexus/tools/regla_cero.py`. El hook no arma el texto —
    hasta el 2026-09-05 lo armaba, y la plantilla de prepare tenia su propia copia; se corrigio
    una y la otra siguio ofreciendo tablas a un frontend sin tablas (VER-react_rw-003)."""
    sys.path.insert(0, os.path.join(raiz_framework(), "nexus", "tools"))
    import regla_cero as rc
    return rc


def que_tiene(pid):
    """(n_datos, n_simbolos) del proyecto, via regla_cero.que_tiene."""
    _, n_d, n_s = regla_cero().que_tiene(pid, raiz_framework())
    return n_d, n_s


def texto(pid, adelante, n_datos=0, n_simbolos=0):
    return regla_cero().texto_hook(pid, adelante, n_datos, n_simbolos)


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    cwd = data.get("cwd") or os.getcwd()
    try:
        repo = find_nexus(cwd)
        if not repo:
            _ev(cwd, "routing_indice", "precondition_absent", motivo="sin .nexus/ en el arbol")
            sys.exit(0)
        tool = os.path.join(raiz_framework(), "nexus", "tools", "indice_consulta.py")
        if not os.path.isfile(tool):
            _ev(repo, "routing_indice", "precondition_absent", motivo="sin indice_consulta.py")
            sys.exit(0)
        if not os.path.isfile(os.path.join(raiz_framework(), "nexus", "tools", "regla_cero.py")):
            _ev(repo, "routing_indice", "precondition_absent", motivo="sin regla_cero.py")
            sys.exit(0)
        pid = project_id(repo)
        hay, adelante = indexado(tool, pid)
        if not hay:
            # Sin indice la via no responde. Callar es correcto: una instruccion que falla al
            # primer intento entrena a la sesion a ignorarla.
            _ev(repo, "routing_indice", "precondition_absent",
                motivo="proyecto no esta en el indice", project_id=pid)
            sys.exit(0)
        n_datos, n_simbolos = que_tiene(pid)
        ctx = texto(pid, adelante, n_datos, n_simbolos)
        if len(ctx) > PRESUPUESTO_CHARS:
            ctx = ctx[:PRESUPUESTO_CHARS]
        _ev(repo, "routing_indice", "fired", project_id=pid, chars=len(ctx),
            commits_adelante=adelante)
    except Exception:
        sys.exit(0)
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "SessionStart",
        "additionalContext": ctx}}))
    sys.exit(0)


if __name__ == "__main__":
    main()
