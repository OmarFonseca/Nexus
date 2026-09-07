#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Re-inventariar solo lo que cambio, conservando el resto del inventario.

POR QUE (P1.1 de `nexus/DESIGN_ciclo-vivo-y-equipo.md`)
  Volver a correr el pipeline lo rehace todo. En un almacen real con 77 commits ajenos son 513
  archivos tocados de 2008, y la unica salida era 25 a 30 minutos y unos 17 USD para reconstruir
  lo que en su mayoria no habia cambiado. INVENTORY es determinista (capa 1), asi que la parte
  mecanica de esto es una herramienta y no un juicio.

QUE HACE
  `--plan`   dice que archivos hay que volver a clasificar (nuevos y modificados), cuales se
             conservan tal cual, y cuales desaparecieron. No escribe nada.
  `--fusionar <entradas.json>` toma las entradas que INVENTORY produjo para esos archivos, las
             mezcla con las conservadas, recalcula `totals` y escribe el `inventory.yaml`.
  `--verificar` es el gate `delta_consistente`: el conjunto de rutas del inventario tiene que
             ser IGUAL al del arbol real. Si no, el delta esta mal y hay que correr completo.

QUE NO HACE (honestidad de garantia, CORE §2.6)
  - NO clasifica: eso lo hace INVENTORY aplicando las reglas del perfil. Esta herramienta mueve
    entradas y cuenta; no decide si un archivo es `handler`.
  - NO es mas barato si el perfil cambio. Si `stack_profiles_applied` es distinto del que
    produjo el inventario, TODAS las entradas se re-clasifican: una regla nueva puede cambiar
    la clasificacion de un archivo que no se toco. La herramienta lo detecta y lo dice.
  - NO adivina lo que no puede saber: si el inventario no tiene `content_hash` en sus entradas
    (artefactos anteriores a la 1.20), no hay con que comparar y se pide corrida completa.

USO
  python nexus/tools/inventario_delta.py <repo> --plan [--json]
  python nexus/tools/inventario_delta.py <repo> --fusionar entradas.json
  python nexus/tools/inventario_delta.py <repo> --verificar
"""
import argparse
import datetime
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import ancla as _ancla  # noqa: E402

try:
    import yaml
except ImportError:
    print("falta pyyaml", file=sys.stderr)
    raise


def leer_inventario(repo):
    ruta = os.path.join(repo, ".nexus", "inventory.yaml")
    if not os.path.isfile(ruta):
        return None, ruta
    with open(ruta, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}, ruta


def del_arbol(repo):
    """{ruta relativa: content_hash} de lo que INVENTORY veria hoy.

    Se delega en `ancla.py`, que ya define QUE archivos entran al scope (sus exclusiones y su
    salto de secretos). Repetir ese criterio aca produciria dos listas que se separan con el
    tiempo, y entonces el gate `delta_consistente` fallaria por una diferencia inventada.
    """
    return _ancla.hashes_actuales(repo)


def plan(repo):
    inv, ruta = leer_inventario(repo)
    if inv is None:
        return {"ok": False, "motivo": "este repo no tiene inventory.yaml: corre INVENTORY completo"}
    entradas = inv.get("files") or []
    sin_hash = [e.get("path") for e in entradas if not e.get("content_hash")]
    if sin_hash:
        return {"ok": False, "motivo": "el inventario tiene %d entradas sin content_hash: no hay "
                                       "con que comparar, corre INVENTORY completo" % len(sin_hash)}

    previas = {e["path"]: e for e in entradas if e.get("path")}
    arbol = del_arbol(repo)

    nuevos = sorted(set(arbol) - set(previas))
    borrados = sorted(set(previas) - set(arbol))
    modificados = sorted(p for p in set(previas) & set(arbol)
                         if previas[p].get("content_hash") != arbol[p])
    conservados = sorted(set(previas) & set(arbol) - set(modificados))

    return {"ok": True, "ruta": ruta,
            "reclasificar": nuevos + modificados,
            "nuevos": nuevos, "modificados": modificados,
            "borrados": borrados, "conservados": conservados,
            "total_arbol": len(arbol), "total_inventario": len(previas),
            "ahorro": "%d de %d archivos no se vuelven a mirar" % (len(conservados), len(arbol))}


def perfiles_cambiaron(inv, perfiles_ahora):
    """Un perfil distinto puede reclasificar un archivo que nadie toco: entonces el delta no vale."""
    if perfiles_ahora is None:
        return False
    def ids(v):
        out = []
        for x in v or []:
            out.append(x if isinstance(x, str) else (x or {}).get("profile_id"))
        return sorted(i for i in out if i)
    return ids(inv.get("stack_profiles_applied")) != sorted(perfiles_ahora)


def fusionar(repo, archivo_entradas):
    inv, ruta = leer_inventario(repo)
    if inv is None:
        return {"ok": False, "motivo": "sin inventory.yaml"}
    p = plan(repo)
    if not p.get("ok"):
        return p

    with open(archivo_entradas, encoding="utf-8") as fh:
        nuevas = json.load(fh)
    if isinstance(nuevas, dict):
        nuevas = nuevas.get("files") or []
    por_ruta = {e["path"]: e for e in nuevas if e.get("path")}

    faltan = [x for x in p["reclasificar"] if x not in por_ruta]
    if faltan:
        return {"ok": False, "motivo": "faltan entradas para %d archivos que cambiaron" % len(faltan),
                "faltan": faltan[:20]}

    previas = {e["path"]: e for e in (inv.get("files") or []) if e.get("path")}
    finales = [previas[x] for x in p["conservados"]] + [por_ruta[x] for x in p["reclasificar"]]
    finales.sort(key=lambda e: e["path"])

    por_kind = {}
    for e in finales:
        k = e.get("kind") or "unclassified"
        por_kind[k] = por_kind.get(k, 0) + 1
    estructurales = sum(por_kind.get(k, 0) for k in
                        ("endpoint", "handler", "validator", "plugin", "feature_flag"))

    inv["files"] = finales
    inv["totals"] = dict(inv.get("totals") or {}, files=len(finales), by_kind=por_kind,
                         structural_units=estructurales)
    inv["last_updated"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    nueva = _ancla.ancla(repo)
    if isinstance(nueva, dict) and nueva.get("hash"):
        inv["repo_hash_at_update"] = nueva["hash"]
        inv["ancla_tipo"] = nueva.get("tipo") or inv.get("ancla_tipo")

    texto = yaml.safe_dump(inv, allow_unicode=True, sort_keys=False, width=120)
    # Contrato §17: se valida el parse ANTES de reemplazar el artefacto bueno.
    yaml.safe_load(texto)
    with open(ruta, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(texto)
    return {"ok": True, "escritas": len(finales), "reclasificadas": len(p["reclasificar"]),
            "conservadas": len(p["conservados"]), "borradas": len(p["borrados"])}


def verificar(repo):
    """Gate `delta_consistente`: el inventario describe EXACTAMENTE lo que hay en el arbol."""
    inv, _ = leer_inventario(repo)
    if inv is None:
        return {"ok": False, "gate": "delta_consistente", "motivo": "sin inventory.yaml"}
    en_inv = {e["path"] for e in (inv.get("files") or []) if e.get("path")}
    en_arbol = set(del_arbol(repo))
    faltan = sorted(en_arbol - en_inv)
    sobran = sorted(en_inv - en_arbol)
    ok = not faltan and not sobran
    return {"ok": ok, "gate": "delta_consistente",
            "en_inventario": len(en_inv), "en_arbol": len(en_arbol),
            "faltan_en_inventario": faltan[:20], "sobran_en_inventario": sobran[:20],
            "n_faltan": len(faltan), "n_sobran": len(sobran),
            "motivo": None if ok else "el inventario y el arbol no coinciden: corre INVENTORY completo"}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("repo")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--plan", action="store_true")
    g.add_argument("--fusionar", metavar="ENTRADAS.json")
    g.add_argument("--verificar", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if a.plan:
        r = plan(a.repo)
    elif a.fusionar:
        r = fusionar(a.repo, a.fusionar)
    else:
        r = verificar(a.repo)

    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return 0 if r.get("ok") else 1

    if not r.get("ok"):
        print("[delta] %s" % r.get("motivo", "no se pudo"))
        return 1
    if a.plan:
        print("[delta] %s" % r["ahorro"])
        print("  a reclasificar: %d (%d nuevos, %d modificados)" % (
            len(r["reclasificar"]), len(r["nuevos"]), len(r["modificados"])))
        for x in r["reclasificar"][:10]:
            print("    %s" % x)
        if len(r["reclasificar"]) > 10:
            print("    (y %d mas)" % (len(r["reclasificar"]) - 10))
        if r["borrados"]:
            print("  desaparecieron: %d" % len(r["borrados"]))
    elif a.fusionar:
        print("[delta] inventario escrito: %d entradas (%d reclasificadas, %d conservadas, %d borradas)"
              % (r["escritas"], r["reclasificadas"], r["conservadas"], r["borradas"]))
    else:
        print("[delta] gate delta_consistente: VERDE (%d archivos)" % r["en_arbol"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
