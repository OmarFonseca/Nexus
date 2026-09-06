#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ledger.py — la operacion UPDATE del coverage_ledger (contrato §6), como herramienta y no como
script que cada corrida reescribe.

POR QUE (medido el 2026-09-06, EVAL_pipeline-repo-nuevo.md VER-spring_petclinic-001): en una sola
corrida del pipeline sobre spring_petclinic el modelo escribio SIETE scripts ad hoc en
`solo_temporal/` para actualizar el ledger (build_ledger, update_ledger_discover, _map,
_extract, _extract2, _extract3, _extract4), uno por skill y uno por flujo, cada uno con su
Write + su corrida + su mv + su validacion. El contrato decia "UPDATE del ledger" y no decia con
que. Una operacion que se repite igual en tres skills y N flujos es una herramienta.

QUE HACE
  update   fija en una o varias units los campos que §6 permite subir (understanding,
           confidence, understood_at_repo_hash, topology_resolved, behavior_modeled,
           operational_criticality, source_files) y crea la unit si no existe (--crear, con --kind).
           Escribe a .tmp, valida con validar_artefacto (regla Q) y recien entonces reemplaza.
           Idempotente: la misma llamada dos veces no cambia el archivo la segunda.
  Solo lo pueden invocar las tres skills que el contrato autoriza a hacer UPDATE (discover, map,
  extract): --skill es obligatorio y se rechaza cualquier otro.

QUE NO HACE
  No hace INIT (INVENTORY, que crea todas las units) ni INVALIDATE (SENTINEL). No baja
  `understanding` (eso es INVALIDATE). No decide que valor va: lo trae la skill, que es quien
  entendio el codigo.

uso:
  python ledger.py update --repo <r> --skill nexus-extract --unit FLOW:create-owner [--unit ...] \\
      [--crear --kind flow] [--understanding modeled_confident] [--confidence INFERIDA] \\
      [--behavior-modeled] [--topology-resolved] [--criticality critical] \\
      [--source-file FILE:src/x.java ...] [--repo-hash <sha>]
salida: JSON; codigo 0 si escribio (o no habia nada que cambiar), 1 si algo impidio escribir.
"""
import argparse
import datetime
import io
import json
import os
import subprocess
import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validar_artefacto  # noqa: E402

SKILLS_UPDATE = ("nexus-discover", "nexus-map", "nexus-extract")
UNDERSTANDING = ("unknown", "modeled_partial", "modeled_confident", "stale")
ORDEN_UNDERSTANDING = {u: i for i, u in enumerate(UNDERSTANDING[:3])}
CONFIANZA = ("EXPLICITA", "INFERIDA", "HIPOTESIS")
CRITICIDAD = ("minimal", "low", "standard", "high", "critical")
KINDS = ("file", "module", "endpoint", "handler", "validator", "plugin", "feature_flag",
         "command", "command_path", "flow", "support")


def _repo_hash(repo):
    try:
        return subprocess.run(["git", "-C", repo, "rev-parse", "HEAD"], capture_output=True,
                              text=True, check=True).stdout.strip() or None
    except Exception:
        return None


def cargar(ruta):
    texto = io.open(ruta, encoding="utf-8").read()
    return yaml.load(texto, Loader=validar_artefacto.CargadorEstricto)


def update(repo, skill, unit_ids, cambios, crear=False, kind=None, repo_hash=None):
    """Aplica `cambios` a cada unit. Devuelve el informe; escribe solo si algo cambio."""
    if skill not in SKILLS_UPDATE:
        return {"ok": False, "error": "solo %s hacen UPDATE del ledger (contrato §6); %s no" % (
            ", ".join(SKILLS_UPDATE), skill)}
    ruta = os.path.join(repo, ".nexus", "coverage_ledger.yaml")
    if not os.path.isfile(ruta):
        return {"ok": False, "error": "no existe %s: INVENTORY no corrio (es quien hace INIT)" % ruta}
    try:
        datos = cargar(ruta)
    except yaml.YAMLError as e:
        return {"ok": False, "error": "el ledger no parsea", "detalle": str(e)[:200]}
    units = datos.setdefault("units", [])
    if not isinstance(units, list):
        return {"ok": False, "error": "`units` no es una lista"}
    por_id = {u.get("unit_id"): u for u in units if isinstance(u, dict)}
    hash_ = repo_hash or _repo_hash(repo) or datos.get("repo_hash_at_update")

    informe, cambio_alguno = [], False
    for uid in unit_ids:
        u = por_id.get(uid)
        estado = "actualizada"
        if u is None:
            if not crear:
                informe.append({"unit_id": uid, "estado": "no_existe", "nota": "sin --crear no se inventa una unit"})
                continue
            if not kind:
                return {"ok": False, "error": "--crear exige --kind (%s)" % "|".join(KINDS)}
            u = {"unit_id": uid, "kind": kind, "inventoried": False, "understanding": "unknown",
                 "confidence": None, "understood_at_repo_hash": None, "source_files": [],
                 "lifecycle": "active"}
            units.append(u)
            por_id[uid] = u
            estado = "creada"
        antes = json.dumps(u, sort_keys=True, default=str)
        nuevo_und = cambios.get("understanding")
        if nuevo_und:
            actual = u.get("understanding") or "unknown"
            if actual in ORDEN_UNDERSTANDING and nuevo_und in ORDEN_UNDERSTANDING \
                    and ORDEN_UNDERSTANDING[nuevo_und] < ORDEN_UNDERSTANDING[actual]:
                informe.append({"unit_id": uid, "estado": "rechazada",
                                "nota": "UPDATE no baja understanding (%s -> %s): eso es INVALIDATE" % (actual, nuevo_und)})
                continue
            u["understanding"] = nuevo_und
            if nuevo_und != "unknown":
                u["understood_at_repo_hash"] = hash_
        for campo in ("confidence", "operational_criticality"):
            if cambios.get(campo) is not None:
                u[campo] = cambios[campo]
        for campo in ("behavior_modeled", "topology_resolved"):
            if cambios.get(campo):
                u[campo] = True
        for sf in cambios.get("source_files") or []:
            u.setdefault("source_files", [])
            if sf not in u["source_files"]:
                u["source_files"].append(sf)
        if json.dumps(u, sort_keys=True, default=str) == antes and estado != "creada":
            estado = "sin_cambios"
        else:
            cambio_alguno = True
        informe.append({"unit_id": uid, "estado": estado})

    if not cambio_alguno:
        return {"ok": True, "archivo": ruta, "escrito": False, "units": informe}

    datos["last_updated"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if hash_:
        datos["repo_hash_at_update"] = hash_
    tmp = ruta + ".tmp"
    io.open(tmp, "w", encoding="utf-8", newline="\n").write(
        yaml.safe_dump(datos, sort_keys=False, allow_unicode=True, default_flow_style=False, width=120))
    v = validar_artefacto.validar(tmp, "coverage_ledger")
    if not v.get("ok"):
        os.remove(tmp)
        return {"ok": False, "error": "lo escrito no valida; no se reemplazo el ledger", "detalle": v}
    os.replace(tmp, ruta)
    return {"ok": True, "archivo": ruta, "escrito": True, "units": informe, "validador": 0}


def main():
    ap = argparse.ArgumentParser(description="UPDATE del coverage_ledger (contrato §6)")
    ap.add_argument("accion", choices=["update"])
    ap.add_argument("--repo", required=True)
    ap.add_argument("--skill", required=True)
    ap.add_argument("--unit", action="append", required=True, metavar="UNIT_ID")
    ap.add_argument("--crear", action="store_true", help="crear la unit si no existe (exige --kind)")
    ap.add_argument("--kind", choices=KINDS)
    ap.add_argument("--understanding", choices=UNDERSTANDING[:3])
    ap.add_argument("--confidence", choices=CONFIANZA)
    ap.add_argument("--criticality", choices=CRITICIDAD)
    ap.add_argument("--behavior-modeled", action="store_true")
    ap.add_argument("--topology-resolved", action="store_true")
    ap.add_argument("--source-file", action="append", default=[], metavar="FILE:ruta")
    ap.add_argument("--repo-hash")
    a = ap.parse_args()
    cambios = {"understanding": a.understanding, "confidence": a.confidence,
               "operational_criticality": a.criticality, "behavior_modeled": a.behavior_modeled,
               "topology_resolved": a.topology_resolved, "source_files": a.source_file}
    r = update(os.path.abspath(a.repo), a.skill, a.unit, cambios, a.crear, a.kind, a.repo_hash)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0 if r.get("ok") else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
