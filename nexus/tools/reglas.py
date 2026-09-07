#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""reglas.py — aplica las reglas de un perfil de stack sobre un repo y devuelve cada acierto con
archivo:linea (o archivo:celda N:linea en un notebook). Lo mecanico de INVENTORY 2.2 y MAP 4b.2
hecho por un programa, no por el ejecutor.

POR QUE (corrida 2 sobre crewAI-examples, 2026-09-06): EXTRACT hizo halt porque "el detector de
handlers no es multiline-aware para Task(description=...) con el kwarg en la linea siguiente".
El patron del perfil SI lo cubre: `\\s*` cruza renglon en `re`. Lo que no lo cubre es aplicarlo con
grep linea por linea, que es lo que un ejecutor hace cuando la skill dice "grep". Toda regla con
`\\s*`, `\\n` o `[^\\n]*(?:\\n...)` (cadenas de PySpark, constructores con kwargs, MERGE de varias
lineas) depende del motor. Aqui el motor es uno: `re.finditer(patron, texto, re.M)` sobre el
archivo entero, y el resultado es el mismo en cualquier maquina.

QUE HACE
  - Lee el perfil (id de stack_profiles/ o ruta) y recorre los archivos de `language_extensions`
    mas `data_rules.scan_extensions`, saltando las exclusiones de INVENTORY (ancla.EXCLUIDOS) y
    respetando `applies_to` de cada state_rule. En los archivos que vienen SOLO de
    `scan_extensions` se aplican firmas, linaje, orm, dispatch y map_hints, no las reglas que
    crean unidades o clasifican el archivo (state/endpoint/handler): esas exigen `applies_to`.
  - Un .ipynb se lee por celdas (celdas.py); la cita es `archivo:celda N:linea`.
  - Secciones: signature · handler (handler_hint_patterns) · endpoint · state · lineage · orm ·
    dispatch · map (cli/worker/scheduled). `--seccion all` es el default.

QUE NO HACE
  - No descarta texto comentado (`--`, `/* */`, `#`): eso lo hacen INVENTORY 2.2 y MAP 4b.2 con
    el dialecto en la mano. Un CREATE dentro de un comentario SQL aparece aqui.
  - No resuelve los tres saltos de orm_rules ni deduplica unidades: entrega los aciertos crudos.

USO
  python nexus/tools/reglas.py <perfil> <repo> [--seccion state|lineage|orm|handler|endpoint|map|signature|dispatch|all] [--json]
  exit 0 · 2 perfil o repo inexistente
"""
import argparse
import fnmatch
import io
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import celdas  # noqa: E402
from ancla import EXCLUIDOS  # noqa: E402

PERFILES = os.path.join(os.path.dirname(AQUI), "stack_profiles")
MARCADOR = re.compile(r"^# === celda (\d+) ===$", re.M)


def cargar_perfil(perfil):
    import yaml
    ruta = perfil if os.path.isfile(perfil) else os.path.join(PERFILES, perfil + ".yaml")
    if not os.path.isfile(ruta):
        raise FileNotFoundError(ruta)
    return yaml.safe_load(io.open(ruta, encoding="utf-8"))


def reglas_de(p, seccion):
    """[(seccion, rule_id, patron, extra)] en el orden del perfil."""
    out = []
    todo = seccion == "all"
    inv = p.get("inventory_rules") or {}
    dat = p.get("data_rules") or {}
    if todo or seccion == "signature":
        for i, pat in enumerate((p.get("detection") or {}).get("signature_patterns") or [], 1):
            out.append(("signature", "SIG-%d" % i, pat, {}))
    if todo or seccion == "handler":
        for i, pat in enumerate(inv.get("handler_hint_patterns") or [], 1):
            out.append(("handler", "HINT-%d" % i, pat, {"kind": "handler"}))
    if todo or seccion == "endpoint":
        for r in inv.get("endpoint_rules") or []:
            out.append(("endpoint", r["rule_id"], r["pattern"], {"kind": "endpoint", "classification_confidence": r.get("classification_confidence")}))
    if todo or seccion == "state":
        for r in inv.get("state_rules") or []:
            out.append(("state", r["rule_id"], r["pattern"], {"state_kind": r.get("state_kind"), "applies_to": r.get("applies_to"),
                                                            "name_from": r.get("name_from", "pattern_group"),
                                                            "classification_confidence": r.get("classification_confidence")}))
    if todo or seccion == "lineage":
        for r in dat.get("lineage_rules") or []:
            out.append(("lineage", r["rule_id"], r["pattern"], {"edge_kind": r.get("edge_kind"), "target_section": r.get("target_section"),
                                                              "classification_confidence": r.get("classification_confidence")}))
        for r in dat.get("template_rules") or []:
            out.append(("lineage", r["rule_id"], r["placeholder_pattern"], {"template": True}))
    if todo or seccion == "orm":
        orm = dat.get("orm_rules") or {}
        for grupo in ("entity_table", "repository_entity", "access"):
            for r in orm.get(grupo) or []:
                out.append(("orm", r["rule_id"], r["pattern"], {"grupo": grupo, "edge_kind": r.get("edge_kind"), "default_table": r.get("default_table")}))
    if todo or seccion == "dispatch":
        for i, pat in enumerate((p.get("discover_hints") or {}).get("dynamic_dispatch_signals") or [], 1):
            out.append(("dispatch", "DISPATCH-%d" % i, pat, {}))
    if todo or seccion == "map":
        for grupo, kind in (("cli_patterns", "cli"), ("worker_patterns", "worker"), ("scheduled_patterns", "scheduled")):
            for r in (p.get("map_hints") or {}).get(grupo) or []:
                out.append(("map", r["rule_id"], r["pattern"], {"command_kind": kind, "confidence": r.get("confidence")}))
    return out


def archivos(repo, exts, extra_globs=()):
    for root, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in EXCLUIDOS]
        for f in files:
            ruta = os.path.join(root, f)
            rel = os.path.relpath(ruta, repo).replace(os.sep, "/")
            if os.path.splitext(f)[1] in exts or any(fnmatch.fnmatch(rel, g) for g in extra_globs):
                yield rel, ruta


def leer(ruta):
    if ruta.lower().endswith(".ipynb"):
        return celdas.texto(ruta), True
    return io.open(ruta, encoding="utf-8", errors="replace").read(), False


def cita(texto, pos, es_nb):
    """(celda, linea): linea absoluta, o la linea dentro de la celda si es notebook."""
    linea = texto.count("\n", 0, pos) + 1
    if not es_nb:
        return None, linea
    ultimo = None
    for m in MARCADOR.finditer(texto, 0, pos):
        ultimo = m
    if not ultimo:
        return None, linea
    return int(ultimo.group(1)), texto.count("\n", ultimo.end(), pos)


def aplicar(perfil, repo, seccion="all"):
    p = cargar_perfil(perfil)
    lista = reglas_de(p, seccion)
    exts = set((p.get("inventory_rules") or {}).get("language_extensions") or {})
    scan = set((p.get("data_rules") or {}).get("scan_extensions") or [])
    globs = [g for _, _, _, x in lista for g in (x.get("applies_to") or [])]
    compiladas = []
    for sec, rid, pat, extra in lista:
        try:
            compiladas.append((sec, rid, re.compile(pat, re.M), extra))
        except re.error as e:
            compiladas.append((sec, rid, None, dict(extra, error=str(e))))
    hits, errores = [], [(rid, x["error"]) for _, rid, rx, x in compiladas if rx is None]
    for rel, ruta in archivos(repo, exts | scan, globs):
        ext = os.path.splitext(rel)[1]
        try:
            texto, es_nb = leer(ruta)
        except (ValueError, OSError):
            continue
        for sec, rid, rx, extra in compiladas:
            if rx is None:
                continue
            # `scan_extensions` dice "el codigo de este perfil tambien vive aca": vale para el
            # linaje Y para las FIRMAS (contrato §4 paso 2). Lo que NO viaja por ahi son las
            # reglas que crean unidades o clasifican el archivo (state/endpoint/handler): esas
            # solo con `applies_to`. Medido el 2026-09-07: con signature fuera, `python-pyspark`
            # daba 0 firmas en delta-examples, donde 22 notebooks importan pyspark.
            if ext in scan and ext not in exts and sec not in ("lineage", "orm", "signature", "dispatch", "map"):
                continue
            ap = extra.get("applies_to")
            if ap and not any(fnmatch.fnmatch(rel, g) for g in ap):
                continue
            if not ap and ext not in exts and ext not in scan:
                continue
            for m in rx.finditer(texto):
                celda, linea = cita(texto, m.start(), es_nb)
                grupos = {k: v for k, v in m.groupdict().items() if v}
                if extra.get("name_from") == "file_basename":
                    grupos["name"] = os.path.splitext(os.path.basename(rel))[0]
                h = {"seccion": sec, "rule_id": rid, "file": rel, "line": linea}
                if celda is not None:
                    h["celda"] = celda
                for k in ("kind", "state_kind", "edge_kind", "target_section", "grupo", "command_kind", "classification_confidence", "confidence", "default_table"):
                    if extra.get(k):
                        h[k] = extra[k]
                h.update(grupos)
                hits.append(h)
    return {"profile_id": p.get("profile_id"), "repo": os.path.abspath(repo), "seccion": seccion,
            "reglas": len(lista), "hits": hits, "errores": errores}


def main(argv):
    ap = argparse.ArgumentParser(description="aplica las reglas de un perfil sobre un repo")
    ap.add_argument("perfil")
    ap.add_argument("repo")
    ap.add_argument("--seccion", default="all", choices=["all", "signature", "handler", "endpoint", "state", "lineage", "orm", "dispatch", "map"])
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if not os.path.isdir(a.repo):
        print("no existe el repo: %s" % a.repo, file=sys.stderr)
        return 2
    try:
        r = aplicar(a.perfil, a.repo, a.seccion)
    except FileNotFoundError as e:
        print("no existe el perfil: %s" % e, file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return 0
    print("%s sobre %s · %d reglas · %d aciertos" % (r["profile_id"], os.path.basename(r["repo"]), r["reglas"], len(r["hits"])))
    for rid, err in r["errores"]:
        print("  [REGEX INVALIDA] %s: %s" % (rid, err))
    por = {}
    for h in r["hits"]:
        por.setdefault((h["seccion"], h["rule_id"]), []).append(h)
    for (sec, rid), hs in por.items():
        print("  %-9s %-36s %5d" % (sec, rid[:36], len(hs)))
        for h in hs[:3]:
            donde = "%s:%s" % (h["file"], ("celda %d:%d" % (h["celda"], h["line"])) if "celda" in h else h["line"])
            valor = next((h[k] for k in ("name", "name2", "name3", "target", "target2", "source", "source2", "entity", "entity2", "var", "fn") if k in h), "")
            print("      %-60s %s" % (donde[:60], valor))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
