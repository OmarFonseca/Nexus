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


def que_tiene(pid):
    """(n_datos, n_simbolos) del proyecto, leidos directo del indice.

    Deciden que comandos ofrece la regla. Medido el 2026-09-05: ofrecer ejemplos de
    `DATA:esquema.tabla` a un proyecto con cero unidades de datos, y no ofrecer `--usos` a uno
    lleno de codigo, es lo que dejo las 15 preguntas del banco en Grep (EVAL C2). Si el indice
    no se puede leer, se devuelven ceros y la regla queda con lo generico: nunca se inventa.
    """
    ruta = os.path.join(raiz_framework(), "nexus", ".indice", "indice.sqlite")
    if not os.path.isfile(ruta):
        return 0, 0
    try:
        import sqlite3
        con = sqlite3.connect("file:%s?mode=ro" % ruta.replace("?", "%3f"), uri=True)
        try:
            n_d = con.execute("SELECT COUNT(*) FROM datos WHERE project_id = ?", (pid,)).fetchone()[0]
            n_s = con.execute("SELECT COUNT(*) FROM simbolos WHERE project_id = ?", (pid,)).fetchone()[0]
            return n_d, n_s
        finally:
            con.close()
    except Exception:
        return 0, 0


def texto(pid, adelante, n_datos=0, n_simbolos=0):
    """El texto es imperativo y con ejemplo a proposito.

    Medido el 2026-09-04 (fase A): con una version que solo DESCRIBIA la via ("consultalo antes
    de barrer con grep"), el hook disparo —654 caracteres inyectados, confirmado en
    `invocations.log`— y la sesion la ignoro: 24 llamadas, todas Grep/Read/Glob, cero consultas.
    Una via disponible no cambia por si sola que herramienta elige el modelo; hace falta una
    REGLA con su disparador ("si la pregunta es de este tipo") y el comando ya armado, no un
    placeholder que haya que completar.
    """
    lineas = [
        "[NEXUS] Este repo tiene su conocimiento INDEXADO y consultable. REGLA para esta sesion:",
        "",
        "Si la pregunta es de alguno de estos tipos, tu PRIMERA accion es consultar el indice,",
        "antes de Grep/Glob/Read:",
        "  - que se rompe si cambio X / quien usa X / de que depende X",
        "  - donde esta X / en que archivo se define o se carga X",
        ] + (["  - que sabemos de la tabla X / que reglas tiene"] if n_datos else []) + [
        "  - que NO sabemos todavia de este proyecto",
        "",
        "Comandos (copialos tal cual, ya llevan el proyecto):",
        # Los comandos se eligen por lo que el proyecto TIENE. Medido el 2026-09-05
        # (EVAL_cobertura-universal.md C2): la regla ofrecia solo comandos de tablas, y las
        # 15 preguntas del banco eran de codigo -- ninguna tenia aca el comando que la
        # responde, asi que las 15 terminaron en Grep. Una regla que recomienda la
        # herramienta equivocada no se obedece: se ignora.
        ] + ([
            "  python ~/.claude/nexus/tools/indice_consulta.py --impacto %s \"DATA:esquema.tabla\"" % pid,
            "  python ~/.claude/nexus/tools/indice_consulta.py --tabla %s \"DATA:esquema.tabla\"" % pid,
        ] if n_datos else []) + ([
            "  python ~/.claude/nexus/tools/indice_consulta.py --usos %s NombreDeLaFuncion" % pid,
            "  python ~/.claude/nexus/tools/indice_consulta.py --simbolo %s NombreDeLaClase" % pid,
        ] if n_simbolos else []) + [
        "  python ~/.claude/nexus/tools/indice_consulta.py --buscar \"terminos sueltos\"",
        "  python ~/.claude/nexus/tools/indice_consulta.py --huecos %s" % pid,
        "",
        "Devuelven JSON con archivo:linea en cientos de tokens, donde barrer el repo cuesta",
        "decenas de miles. Son PISTAS con ancla, no evidencia: verificalas en el codigo antes de",
        "afirmar. Si el indice no responde lo que necesitas, ahi si usa Grep, y no antes.",
    ]
    if adelante:
        lineas.append("AVISO: el indice va %s commits atras del repo; lo que cite puede haberse movido."
                      % adelante)
    return "\n".join(lineas)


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
