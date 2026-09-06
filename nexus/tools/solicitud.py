#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""solicitud.py — lo que un repo le pide al framework y nadie veia: un perfil de stack que falta.

POR QUE (DESIGN_entrega-equipo.md §1.2, decision del architect 2026-09-06): INVENTORY ya detecta
`unknown_stack` y las familias sin perfil, pero lo deja en la Tarjeta y en el `.nexus/` del repo,
en la maquina de quien corrio. Para construir el perfil que falta, el architect tiene que
enterarse. Esto anexa la solicitud en `~/.claude/nexus/solicitudes/perfiles.yaml` (append, sin
reescribir), el motor la incluye en el reporte que viaja al canal del equipo, y el arranque de
sesion en el framework las lista.

uso:
  python solicitud.py perfil-faltante --project-id <id> --repo <ruta> --stack <texto> \
      [--familia <family> ...] [--n-archivos N] [--ejemplo <ruta> ...] [--quien <nombre>]
  python solicitud.py pendientes [--json]
  python solicitud.py cerrar --id <SOL-...> --motivo <texto>
"""
import argparse
import datetime
import getpass
import io
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVO = os.path.join(RAIZ, "solicitudes", "perfiles.yaml")
CABECERA = ("# Solicitudes de perfil de stack que los repos de esta maquina le hicieron al framework.\n"
            "# Las anexa `nexus/tools/solicitud.py` cuando INVENTORY termina en unknown_stack o con familias\n"
            "# sin perfil; viajan en el reporte del motor (engine.py report) al canal del equipo.\n"
            "schema_version: 1\nartifact_type: solicitudes_perfil\nsolicitudes:\n")


def _leer():
    if not os.path.isfile(ARCHIVO):
        return []
    try:
        import yaml
        d = yaml.safe_load(io.open(ARCHIVO, encoding="utf-8")) or {}
        sol = [s for s in (d.get("solicitudes") or []) if isinstance(s, dict)]
        for s in sol:  # YAML tipa la fecha como datetime y eso no viaja en JSON (reporte del motor)
            if hasattr(s.get("fecha"), "isoformat"):
                s["fecha"] = s["fecha"].strftime("%Y-%m-%dT%H:%M:%SZ")
        return sol
    except Exception:
        return []


def _valor(v):
    s = str(v)
    return s if re.match(r"^[A-Za-z0-9_./:@+-]+$", s) and s.lower() not in ("true", "false", "null") else json.dumps(s, ensure_ascii=False)


def perfil_faltante(project_id, repo, stack, familias=None, n_archivos=None, ejemplos=None, quien=None):
    familias = [f for f in (familias or []) if f]
    ejemplos = [e for e in (ejemplos or []) if e][:5]
    previas = _leer()
    for s in previas:
        if s.get("repo") == repo and s.get("stack") == stack and s.get("estado", "pendiente") == "pendiente":
            return {"ok": True, "id": s.get("id"), "repetida": True, "archivo": ARCHIVO}
    hoy = datetime.datetime.now(datetime.timezone.utc)
    sid = "SOL-%s-%03d" % (hoy.strftime("%Y%m%d"), sum(1 for s in previas if str(s.get("id", "")).startswith("SOL-%s" % hoy.strftime("%Y%m%d"))) + 1)
    os.makedirs(os.path.dirname(ARCHIVO), exist_ok=True)
    nuevo = not os.path.isfile(ARCHIVO)
    lineas = ["  - id: %s" % sid,
              "    tipo: perfil_faltante",
              "    estado: pendiente",
              "    fecha: %s" % hoy.strftime("%Y-%m-%dT%H:%M:%SZ"),
              "    quien: %s" % _valor(quien or getpass.getuser()),
              "    project_id: %s" % _valor(project_id),
              "    repo: %s" % _valor(repo),
              "    stack: %s" % _valor(stack)]
    if familias:
        lineas.append("    familias: [%s]" % ", ".join(_valor(f) for f in familias))
    if n_archivos is not None:
        lineas.append("    n_archivos: %s" % int(n_archivos))
    if ejemplos:
        lineas.append("    ejemplos: [%s]" % ", ".join(_valor(e) for e in ejemplos))
    with io.open(ARCHIVO, "a", encoding="utf-8", newline="\n") as f:
        if nuevo:
            f.write(CABECERA)
        f.write("\n".join(lineas) + "\n")
    return {"ok": True, "id": sid, "repetida": False, "archivo": ARCHIVO}


def pendientes():
    return [s for s in _leer() if s.get("estado", "pendiente") == "pendiente"]


def resumen():
    """Una linea para el arranque de sesion: 'N perfiles pedidos: pyspark (2 repos), mongo (1)'."""
    por_stack = {}
    for s in pendientes():
        por_stack.setdefault(s.get("stack", "?"), set()).add(s.get("repo"))
    if not por_stack:
        return None
    partes = ["%s (%d repo%s)" % (k, len(v), "" if len(v) == 1 else "s") for k, v in sorted(por_stack.items(), key=lambda x: -len(x[1]))]
    return "[NEXUS] %d perfil%s de stack pedido%s por los repos de esta maquina: %s. Detalle: `python nexus/tools/solicitud.py pendientes`" % (
        len(por_stack), "" if len(por_stack) == 1 else "es", "" if len(por_stack) == 1 else "s", ", ".join(partes))


def cerrar(sid, motivo):
    if not os.path.isfile(ARCHIVO):
        return {"ok": False, "error": "sin solicitudes"}
    texto = io.open(ARCHIVO, encoding="utf-8").read()
    bloque = re.search(r"(  - id: %s\n(?:    .*\n)*)" % re.escape(sid), texto)
    if not bloque:
        return {"ok": False, "error": "no existe %s" % sid}
    b = bloque.group(1)
    if "    estado: pendiente" not in b:
        return {"ok": False, "error": "%s no esta pendiente" % sid}
    b2 = b.replace("    estado: pendiente", "    estado: cerrada\n    cierre: %s" % _valor(motivo), 1)
    io.open(ARCHIVO, "w", encoding="utf-8", newline="\n").write(texto.replace(b, b2, 1))
    return {"ok": True, "id": sid}


def main():
    ap = argparse.ArgumentParser(description="solicitudes de perfil de stack al framework")
    ap.add_argument("accion", choices=["perfil-faltante", "pendientes", "cerrar"])
    ap.add_argument("--project-id"); ap.add_argument("--repo"); ap.add_argument("--stack")
    ap.add_argument("--familia", action="append", default=[]); ap.add_argument("--n-archivos", type=int)
    ap.add_argument("--ejemplo", action="append", default=[]); ap.add_argument("--quien")
    ap.add_argument("--id"); ap.add_argument("--motivo"); ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.accion == "perfil-faltante":
        if not (a.project_id and a.repo and a.stack):
            print(json.dumps({"ok": False, "error": "perfil-faltante necesita --project-id, --repo y --stack"})); return 1
        r = perfil_faltante(a.project_id, a.repo, a.stack, a.familia, a.n_archivos, a.ejemplo, a.quien)
    elif a.accion == "cerrar":
        r = cerrar(a.id or "", a.motivo or "")
    else:
        p = pendientes()
        r = {"ok": True, "n": len(p), "solicitudes": p, "resumen": resumen()}
    print(json.dumps(r, ensure_ascii=False, indent=1) if (a.json or a.accion != "pendientes") else (r["resumen"] or "sin solicitudes pendientes"))
    return 0 if r.get("ok") else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
