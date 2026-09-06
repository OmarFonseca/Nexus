#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""vigencia.py — cuanto se movio el repo desde que NEXUS lo analizo, de quien, y que conocimiento
toca. Una sola fuente para el hook de arranque, el aviso por prompt y las pruebas.

POR QUE (DESIGN_entrega-equipo.md §3, decision del architect 2026-09-06): NEXUS tiene que detectar
solo los commits propios y los push de otros, decir que flujos y tablas quedaron en duda, y pedir
que se corra sentinel. Sentinel clasifica (necesita al modelo); esto solo MIDE, y es gratis.
Con git compara contra el commit anclado (y hace `git fetch` best-effort para ver lo de otros);
sin git compara los content_hash del inventario contra el arbol (`ancla.py --cambios`).

QUE DEVUELVE  vigencia(repo) ->
  {ok, vcs: git|ninguno, ancla, ancla_tipo, commits: {propios, otros, autores_otros, remotos, fetch},
   archivos: [...], afectados: {flujos: [...], unidades: [...], tablas: [...]}, total}
  `texto(v)` arma el aviso corto para la terminal.

QUE NO HACE: no clasifica el cambio ni invalida nada (sentinel); no corre `git fetch` si tarda mas
de 5 s o no hay red: lo dice y sigue con lo local.

uso: python vigencia.py <repo> [--json] [--sin-fetch]
"""
import argparse
import io
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ancla as _ancla  # noqa: E402

TIMEOUT_FETCH_S = 5
MAX_ARCHIVOS_EN_TEXTO = 6


def _git(repo, *args, timeout=10, crudo=False):
    """`crudo=True` no recorta el borde izquierdo: `status --porcelain` usa la primera columna
    (un espacio significa "indice limpio") y recortarla convertia ` M .gitignore` en `gitignore`."""
    try:
        p = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
        if p.returncode != 0:
            return None
        return p.stdout.rstrip("\n") if crudo else p.stdout.strip()
    except Exception:
        return None


def _yaml(ruta):
    try:
        import yaml
        return yaml.safe_load(io.open(ruta, encoding="utf-8")) or {}
    except Exception:
        return {}


def ancla_indexada(repo):
    """(hash, tipo) con la que se escribio el conocimiento: gana _state.yaml, luego inventory.yaml.
    Se lee del TEXTO, no del YAML parseado: un sha de puros digitos (o `0e12...`) YAML lo tipa como
    numero y pierde ceros o se vuelve 0.0; el ancla es una cadena hexadecimal, siempre."""
    import re
    nx = os.path.join(repo, ".nexus")
    for nombre in ("_state.yaml", "inventory.yaml"):
        ruta = os.path.join(nx, nombre)
        if not os.path.isfile(ruta):
            continue
        try:
            texto = io.open(ruta, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        m = re.search(r"^repo_hash_at_update:\s*['\"]?([0-9a-fA-F]{40}|[0-9a-fA-F]{64})['\"]?\s*$", texto, re.M)
        if not m:
            continue
        h = m.group(1).lower()
        t = re.search(r"^ancla_tipo:\s*['\"]?(git|arbol)['\"]?\s*$", texto, re.M)
        return h, (t.group(1) if t else ("git" if len(h) == 40 else "arbol"))
    return None, None


def vcs_declarado(repo):
    d = _yaml(os.path.join(repo, ".nexus", "_state.yaml"))
    r = d.get("repo") if isinstance(d.get("repo"), dict) else {}
    return r.get("vcs")


def _es_codigo(ruta):
    """`.nexus/` y `solo_temporal/` no son codigo: un commit que solo agrega conocimiento no lo deja
    viejo. `CLAUDE.md` lo escribe prepare y tampoco cuenta."""
    r = ruta.replace("\\", "/")
    return not r.startswith((".nexus", "solo_temporal")) and r != "CLAUDE.md"


def _cambios_git(repo, ancla, fetch=True):
    yo = _git(repo, "config", "user.email") or ""
    salida = {"propios": 0, "otros": 0, "autores_otros": [], "remotos": 0, "fetch": "sin_fetch"}
    archivos = set()
    if fetch:
        ok = _git(repo, "fetch", "--quiet", timeout=TIMEOUT_FETCH_S)
        salida["fetch"] = "ok" if ok is not None else "sin_red_o_sin_remoto"
    log = _git(repo, "log", "--format=%ae%x09%an", "%s..HEAD" % ancla)
    if log is not None:
        for linea in log.splitlines():
            email, nombre = (linea.split("\t") + [""])[:2]
            if yo and email.strip().lower() == yo.strip().lower():
                salida["propios"] += 1
            else:
                salida["otros"] += 1
                if nombre and nombre not in salida["autores_otros"]:
                    salida["autores_otros"].append(nombre)
        d = _git(repo, "diff", "--name-only", "%s..HEAD" % ancla)
        if d:
            archivos.update(x for x in d.splitlines() if _es_codigo(x))
    else:
        salida["ancla_perdida"] = True   # rebase o historia reescrita: no se puede contar
    # Cambios sin commitear tambien cuentan: sentinel los ve por content_hash.
    st = _git(repo, "status", "--porcelain", crudo=True)
    if st:
        for l in st.splitlines():
            if len(l) < 4:
                continue
            ruta = l[3:].strip().split(" -> ")[-1]
            if ruta and _es_codigo(ruta):
                archivos.add(ruta)
    remotos = _git(repo, "rev-list", "--count", "HEAD..@{upstream}")
    if remotos and remotos.isdigit():
        salida["remotos"] = int(remotos)
        if salida["remotos"]:
            dr = _git(repo, "diff", "--name-only", "HEAD..@{upstream}")
            if dr:
                archivos.update(x for x in dr.splitlines() if _es_codigo(x))
            lr = _git(repo, "log", "--format=%an", "HEAD..@{upstream}")
            for n in (lr or "").splitlines():
                if n and n not in salida["autores_otros"]:
                    salida["autores_otros"].append(n)
    return salida, sorted(a.replace("\\", "/") for a in archivos)


def _cambios_arbol(repo):
    c = _ancla.cambios(repo)
    if not c.get("ok"):
        return {"propios": 0, "otros": 0, "autores_otros": [], "remotos": 0, "fetch": "n/a"}, []
    archivos = [x for x in c["cambiados"] + c["nuevos"] + c["borrados"] if _es_codigo(x)]
    return ({"propios": 0, "otros": 0, "autores_otros": [], "remotos": 0, "fetch": "n/a",
             "archivos_cambiados": len(archivos)}, archivos)


def afectados(repo, archivos):
    """Que conocimiento toca cada archivo: units del ledger cuyos source_files lo citan (menos las
    FILE:), y unidades de datos del mapa declaradas/escritas/leidas en el."""
    nx = os.path.join(repo, ".nexus")
    arch = set(archivos)
    flujos, unidades, tablas = [], [], []
    ledger = _yaml(os.path.join(nx, "coverage_ledger.yaml"))
    units = ledger.get("units") or []
    if isinstance(units, dict):
        units = [dict(v, unit_id=k) for k, v in units.items() if isinstance(v, dict)]
    for u in units:
        if not isinstance(u, dict) or str(u.get("unit_id", "")).startswith("FILE:"):
            continue
        fuentes = {str(s)[5:] if str(s).startswith("FILE:") else str(s) for s in (u.get("source_files") or [])}
        if fuentes & arch:
            (flujos if str(u.get("unit_id", "")).startswith("FLOW:") else unidades).append(u["unit_id"])
    mapa = _yaml(os.path.join(nx, "operational_map.yaml"))
    du = mapa.get("data_units")
    lista = du.get("units") if isinstance(du, dict) else (du or [])
    for d in lista or []:
        if not isinstance(d, dict):
            continue
        citas = []
        for campo in ("declared_in", "written_by", "read_by"):
            for x in d.get(campo) or []:
                citas.append(x.get("file") if isinstance(x, dict) else str(x))
        if any(c and c.replace("\\", "/") in arch for c in citas):
            tablas.append(d.get("data_unit_id") or d.get("name"))
    return {"flujos": sorted(set(flujos)), "unidades": sorted(set(unidades)), "tablas": sorted(set(t for t in tablas if t))}


def vigencia(repo, fetch=True):
    repo = os.path.abspath(repo)
    if not os.path.isdir(os.path.join(repo, ".nexus")):
        return {"ok": False, "motivo": "sin .nexus/"}
    ancla, tipo = ancla_indexada(repo)
    if not ancla:
        return {"ok": False, "motivo": "el conocimiento no tiene ancla (repo_hash_at_update): no se puede medir la vigencia"}
    vcs = vcs_declarado(repo) or ("git" if _ancla.es_git(repo) else "ninguno")
    if vcs == "git" and tipo == "git":
        commits, archivos = _cambios_git(repo, ancla, fetch)
    else:
        commits, archivos = _cambios_arbol(repo)
    af = afectados(repo, archivos)
    return {"ok": True, "vcs": vcs, "ancla": ancla, "ancla_tipo": tipo, "commits": commits,
            "archivos": archivos, "afectados": af,
            "total": commits["propios"] + commits["otros"] + commits["remotos"] + (0 if vcs == "git" and tipo == "git" else len(archivos)),
            "al_dia": not archivos and not commits["remotos"] and not commits.get("ancla_perdida")}


def texto(v):
    if not v.get("ok"):
        return "[NEXUS] vigencia: %s" % v.get("motivo")
    if v["al_dia"]:
        return "[NEXUS] El conocimiento de este repo esta al dia con el codigo."
    c = v["commits"]
    if v["vcs"] == "git" and v["ancla_tipo"] == "git":
        partes = []
        if c["propios"]:
            partes.append("%d tuyo%s" % (c["propios"], "" if c["propios"] == 1 else "s"))
        if c["otros"]:
            partes.append("%d de %s" % (c["otros"], ", ".join(c["autores_otros"][:2]) or "otros"))
        if c["remotos"]:
            partes.append("%d en el remoto sin traer" % c["remotos"])
        n = c["propios"] + c["otros"] + c["remotos"]
        cabeza = "[NEXUS] El conocimiento de este repo va %d commit%s atras (%s)" % (n, "" if n == 1 else "s", "; ".join(partes)) if n \
            else "[NEXUS] Hay cambios sin commitear que el conocimiento no tiene"
        if c.get("ancla_perdida"):
            cabeza = "[NEXUS] El commit contra el que se verifico el conocimiento ya no existe (historia reescrita)"
    else:
        cabeza = "[NEXUS] El conocimiento de este repo va %d archivo%s atras (repo sin git: vigencia por contenido, sin autor)" % (
            len(v["archivos"]), "" if len(v["archivos"]) == 1 else "s")
    lineas = [cabeza + "."]
    af = v["afectados"]
    if af["flujos"] or af["unidades"] or af["tablas"]:
        lineas.append("        Quedan en duda: %s" % " · ".join(
            [x for x in [", ".join(af["flujos"][:4]), ", ".join(af["tablas"][:4]), ", ".join(af["unidades"][:3])] if x]))
    if v["archivos"]:
        extra = len(v["archivos"]) - MAX_ARCHIVOS_EN_TEXTO
        lineas.append("        Archivos: %s%s" % (", ".join(v["archivos"][:MAX_ARCHIVOS_EN_TEXTO]), " (+%d)" % extra if extra > 0 else ""))
    lineas.append("        Es importante mantener NEXUS al dia: corre /nexus-sentinel (ve el diff contra lo que tiene) y despues"
                  " /nexus-extract --next para lo que quede stale.")
    return "\n".join(lineas)


def main():
    ap = argparse.ArgumentParser(description="vigencia del conocimiento de un repo")
    ap.add_argument("repo")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--sin-fetch", action="store_true")
    a = ap.parse_args()
    v = vigencia(a.repo, fetch=not a.sin_fetch)
    print(json.dumps(v, ensure_ascii=False, indent=1) if a.json else texto(v))
    return 0 if v.get("ok") else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
