#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""yaml_guard.py — ningun pilar deja un YAML que no parsea.

EL DEFECTO QUE CIERRA (familia pilar-escribe-yaml-sin-validar-el-parse)
  Dos casos medidos, de dos pilares distintos:
    · `nexus-inventory` escribio la entrada `orderflow` de `registry_of_projects.yaml` como MAPA
      cuando la lista es de SECUENCIA. La skill reporto exito y dejo el registro global del
      framework ilegible para cualquier lector.
    · `nexus-extract` escribio `flows.yaml` con excerpts de codigo sin escapar, dejandolo no
      parseable en TODOS los proyectos.
  El defecto de fondo no es de ninguna de las dos: es que **nadie relee lo que acaba de escribir**.
  21 de las 33 skills declaran emitir YAML; poner la guarda en cada SKILL.md serian 21 copias de
  una instruccion en prosa que se cumple ~70%. Un hook se cumple ~100% y vive en un solo lugar.

DOS EVENTOS, DOS ALCANCES — y la diferencia importa
  PreToolUse sobre Write   : tiene el contenido COMPLETO antes de tocar disco. Si no parsea,
                             DENIEGA. El archivo anterior queda intacto: no hay "a medias".
  PostToolUse sobre Edit   : el contenido final no esta en el input del tool, asi que no se puede
                             validar antes. Se revalida el archivo YA escrito y se avisa fuerte.
                             Limite declarado: aca el archivo si pudo quedar roto — lo que la
                             guarda garantiza es que se sepa en el acto y no dos semanas despues,
                             que es lo que paso con el registry.

LO QUE NO VE (declarado, no disimulado)
  Escrituras por Bash (heredoc, `python -c`, `>>`). El hook de Bash no puede saber que archivo
  produce un comando arbitrario sin ejecutarlo. Si un pilar escribe YAML por esa via, esta guarda
  no lo cubre.

Fail-safe: sin PyYAML o ante cualquier excepcion propia, sale 0 y calla. Una guarda que tumba la
sesion por no poder validar es peor que la ausencia de guarda.
Exit: 0 permite · 2 deniega (PreToolUse).
"""
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT = (".yaml", ".yml")


def _ev(outcome, **detail):
    try:
        sys.path.insert(0, os.path.join(REPO, "nexus", "tools"))
        from evlog import log
        return log(REPO, actor="yaml_guard", event="yaml_parse", outcome=outcome,
                   detail=detail or None)
    except Exception:
        return False


def main():
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except Exception:
        return 0
    ti = payload.get("tool_input") or {}
    path = ti.get("file_path") or ti.get("notebook_path") or ""
    if not str(path).lower().endswith(EXT):
        return 0                       # no es YAML: no es asunto de esta guarda

    try:
        import yaml
    except ImportError:
        _ev("precondition_absent", motivo="sin PyYAML")
        return 0                       # no se puede validar: no se inventa un veredicto

    evento = payload.get("hook_event_name") or ""
    nombre = os.path.basename(str(path))

    if evento == "PreToolUse":
        contenido = ti.get("content")
        if contenido is None:
            _ev("precondition_absent", motivo="tool sin content", archivo=nombre)
            return 0                   # Edit/MultiEdit: se revisa en PostToolUse
        try:
            yaml.safe_load(contenido)
        except Exception as e:
            msg = str(e).replace("\n", " ")[:300]
            _ev("fired", archivo=nombre, error=type(e).__name__)
            print(json.dumps({"hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason":
                    f"[yaml_guard] {nombre} NO parsea y no se escribe: {msg}\n"
                    f"Un artefacto YAML invalido deja ilegible el conocimiento para todo lector "
                    f"posterior, y la skill que lo escribe reporta exito igual. Corrige la "
                    f"estructura y vuelve a intentar (familia "
                    f"pilar-escribe-yaml-sin-validar-el-parse)."}}))
            return 0                   # la decision viaja en el JSON, no en el exit code
        _ev("passed", archivo=nombre)
        return 0

    # PostToolUse: el archivo ya se escribio; se revalida en disco
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            yaml.safe_load(fh.read())
    except FileNotFoundError:
        return 0
    except Exception as e:
        msg = str(e).replace("\n", " ")[:300]
        _ev("fired", archivo=nombre, error=type(e).__name__, evento="post")
        print(f"[yaml_guard] *** {nombre} quedo SIN PARSEAR tras la edicion: {msg}\n"
              f"    El archivo ya se escribio (Edit no expone el resultado antes de aplicarlo). "
              f"Arreglalo AHORA: un YAML roto no da error a quien lo escribio, se lo da al "
              f"proximo que intente leerlo, en otra sesion y por otro motivo.", file=sys.stderr)
        return 0
    _ev("passed", archivo=nombre, evento="post")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
