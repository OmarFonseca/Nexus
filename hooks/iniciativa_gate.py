#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""iniciativa_gate.py — un plan de nivel INICIATIVA no ejecuta sin L1-L3.

QUE BLOQUEA
  Escritura de codigo cuando existe un plan de nivel iniciativa INCOMPLETO: sin `objetivo`
  (L1), sin `fuera_de_alcance` (L2), sin `dod` (L3), o con el front-matter ilegible. La idea
  es la del `proyecto_gate` y se le copia el molde entero, incluido su bias.

ARMING = opt-in por presencia, igual que el charter
  Un plan es de nivel iniciativa si declara `stages:` en su front-matter. Los planes de nivel
  TAREA —pasos con [ ] [>] [x], que son la mayoria y seguiran siendolo— no arman este gate:
  no tienen `stages:` y el gate ni los mira. Sin plan de iniciativa en `.nexus/`, INERTE.

  Se arma por lo que el plan DECLARA ser, no por lo que el repo tiene. Armar por ".nexus
  presente" bloquearia todo repo con NEXUS, incluido el framework, que casi nunca tiene una
  iniciativa abierta.

POR QUE EXIGE QUE EL FRONT-MATTER PARSEE, Y NO SOLO QUE LAS CLAVES ESTEN
  El plan de `puerta-de-entrada` paso dos veces los greps de sus propias claves con el YAML
  roto: un valor contenia la marca de cierre del front-matter y el lector cortaba ahi. Un gate
  que solo grepea claves da verde sobre un plan ilegible — y `yaml_guard` no lo cubre, porque
  un plan es `.md`. Por eso aca se parsea de verdad.

BIAS (heredado de proyecto_gate): el falso positivo es el peor fallo. Un gate que bloquea de
mas se desactiva por frustracion, y desactivado da 0% de enforcement contra el 70% de la prosa.
Ante la duda, ALLOW: solo se bloquea codigo de producto inequivoco, y nunca el propio plan,
docs, tests, config ni `.nexus/`.

Input : JSON por stdin (PreToolUse). Output: exit 0 sin salida = defer; exit 0 + JSON = deny.
"""
import glob
import json
import os
import re
import sys

GUARDED = ("Edit", "Write", "MultiEdit", "NotebookEdit")
EXCLUIDOS = (".nexus/", "docs/", "tests/", "test/", "nexus/", "hooks/", "skills/", ".github/")
EXT_CODIGO = (".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".rs", ".java", ".rb", ".php", ".cs")


def _ev(root, outcome, **detail):
    try:
        base = os.path.dirname(os.path.abspath(__file__))
        sys.path.insert(0, os.path.join(os.path.dirname(base), "nexus", "tools"))
        from evlog import log
        return log(root, actor="iniciativa_gate", event="l1l3_gate", outcome=outcome,
                   detail=detail or None)
    except Exception:
        return False


def allow(root, motivo):
    _ev(root or os.path.expanduser("~/.claude"), "precondition_absent", motivo=motivo)
    sys.exit(0)


def find_root(cwd):
    d = os.path.abspath(cwd or os.getcwd())
    for _ in range(25):
        if os.path.isdir(os.path.join(d, ".nexus")):
            return d
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
    return None


def planes_de_iniciativa(root):
    """Planes que DECLARAN ser de nivel iniciativa (tienen `stages:` en su front-matter).
    Devuelve [(path, faltantes)]; faltantes vacio = completo."""
    out = []
    for p in sorted(glob.glob(os.path.join(root, ".nexus", "_plan-*.md"))):
        try:
            txt = open(p, encoding="utf-8", errors="replace").read()
        except Exception:
            continue
        if not txt.startswith("---"):
            continue
        partes = txt.split("---", 2)
        if len(partes) < 3:
            continue
        fm = partes[1]
        if not re.search(r"^stages:", fm, re.M):
            continue                      # nivel TAREA: este gate no lo mira
        faltan = []
        try:
            import yaml
            d = yaml.safe_load(fm)
            if not isinstance(d, dict):
                faltan.append("front-matter ilegible (no es un mapa)")
                d = {}
        except ImportError:
            allow(None, "sin PyYAML")     # no se puede validar -> no se opina
        except Exception as e:
            out.append((p, [f"el front-matter NO parsea: {str(e).splitlines()[0][:120]}"]))
            continue
        for clave, ele in (("objetivo", "L1"), ("fuera_de_alcance", "L2"), ("dod", "L3")):
            v = d.get(clave)
            if not v:
                faltan.append(f"{ele}: falta `{clave}`")
        if faltan:
            out.append((p, faltan))
    return out


COMPLETO = '''---
iniciativa: prueba
objetivo: "hacer algo verificable"
fuera_de_alcance:
  - que: "otra cosa"
    por_que: "no toca"
stages:
  - id: S0
    nombre: X
    peso: 100
    entrada: null
    salida: "y"
    checkpoints:
      - id: S0.1
        nombre: "z"
        peso: 100
        verificador: pendiente
dod:
  - id: D1
    criterio: "funciona"
    verificador: pendiente
'''


def autotest():
    """Prueba el COMPORTAMIENTO del gate, no su texto fuente. La primera version del checkpoint
    grepeaba la cadena 'L1: falta' en este archivo y fallaba: esa cadena se construye en runtime.
    Un verificador que mira el fuente mide que el codigo se parece a lo que deberia hacer; este
    mide que lo hace."""
    import shutil
    import subprocess
    import tempfile
    fallos = []

    def ok(c, m):
        print(("  OK    " if c else "  *FALLA* ") + m)
        if not c:
            fallos.append(m)

    def decidir(root, fp):
        r = subprocess.run([sys.executable, os.path.abspath(__file__)],
                           input=json.dumps({"tool_name": "Write", "cwd": root,
                                             "tool_input": {"file_path": fp}}),
                           capture_output=True, text=True, timeout=60)
        try:
            d = json.loads(r.stdout)
            return d["hookSpecificOutput"]["permissionDecision"], \
                d["hookSpecificOutput"]["permissionDecisionReason"]
        except Exception:
            return None, r.stdout + r.stderr

    tmp = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(tmp, ".nexus"))
        os.makedirs(os.path.join(tmp, "src"))
        plan = os.path.join(tmp, ".nexus", "_plan-prueba.md")
        codigo = os.path.join(tmp, "src", "app.py")
        cierre = "-" * 3

        open(plan, "w", encoding="utf-8").write(
            "---\niniciativa: prueba\nstages:\n  - id: S0\n" + cierre + "\ncuerpo\n")
        dec, razon = decidir(tmp, codigo)
        ok(dec == "deny", f"sin L1-L3 -> deny ({dec})")
        for ele in ("L1", "L2", "L3"):
            ok(ele in str(razon), f"nombra {ele}")

        open(plan, "w", encoding="utf-8").write(COMPLETO + cierre + "\ncuerpo\n")
        dec, _ = decidir(tmp, codigo)
        ok(dec is None, f"con L1-L3 -> pasa ({dec})")

        open(plan, "w", encoding="utf-8").write(
            COMPLETO.replace('objetivo: "hacer algo verificable"', 'objetivo: "sin cerrar')
            + cierre + "\ncuerpo\n")
        dec, razon = decidir(tmp, codigo)
        ok(dec == "deny" and "NO parsea" in str(razon), "front-matter ilegible -> deny")

        os.remove(plan)
        open(os.path.join(tmp, ".nexus", "_plan-tarea.md"), "w", encoding="utf-8").write(
            "# PLAN\n\n- [x] 1. algo\n")
        dec, _ = decidir(tmp, codigo)
        ok(dec is None, "plan de nivel TAREA -> inerte")

        open(plan, "w", encoding="utf-8").write(
            "---\niniciativa: p\nstages:\n  - id: S0\n" + cierre + "\ncuerpo\n")
        dec, _ = decidir(tmp, os.path.join(tmp, "docs", "n.md"))
        ok(dec is None, "no bloquea lo que no es codigo de producto")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"[iniciativa_gate autotest] {'OK' if not fallos else str(len(fallos)) + ' FALLAS'}")
    return 1 if fallos else 0


def main():
    if "--autotest" in sys.argv:
        return autotest()
    try:
        data = json.load(sys.stdin)
    except Exception:
        allow(None, "stdin_ilegible")
    if data.get("tool_name") not in GUARDED:
        allow(None, "fuera_de_alcance")

    root = find_root(data.get("cwd"))
    if not root:
        allow(None, "sin_nexus")

    incompletos = planes_de_iniciativa(root)
    if not incompletos:
        allow(root, "sin_plan_de_iniciativa_incompleto")

    fp = (data.get("tool_input") or {}).get("file_path") or ""
    if not fp:
        allow(root, "sin_file_path")
    try:
        rel = os.path.relpath(os.path.abspath(fp), root).replace("\\", "/")
    except Exception:
        allow(root, "ruta_no_relativa")
    if rel.startswith("..") or rel.startswith(EXCLUIDOS) or not rel.endswith(EXT_CODIGO):
        allow(root, "no_es_codigo_de_producto")

    plan, faltan = incompletos[0]
    _ev(root, "fired", plan=os.path.basename(plan), faltan=len(faltan))
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason":
            f"[iniciativa_gate] `{os.path.basename(plan)}` declara ser de nivel iniciativa "
            f"(tiene `stages:`) y le falta:\n  - " + "\n  - ".join(faltan) +
            "\n\nUna iniciativa no ejecuta sin objetivo (L1), fuera_de_alcance (L2) y DoD (L3) "
            "declarados ANTES. Completa el plan y vuelve a intentar; la plantilla esta en "
            "nexus/plantillas/plan-iniciativa.plantilla.md"}}))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception:
        sys.exit(0)          # el gate jamas rompe la sesion
