#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ancla.py — la UNICA fuente del ancla de un repositorio: contra que estado del codigo se escribio
el conocimiento. Con git es el commit; sin git es el hash del arbol.

POR QUE (DESIGN_entrega-equipo.md §3b, 2026-09-06): el architect decidio que git es opcional (repos
de investigacion). Hasta hoy el ancla era `git rev-parse HEAD` repetido en las skills, y sin git
quedaba `pending`: el conocimiento se escribia sin poder saber despues si seguia vigente. Un hash
del arbol —sha256 de (ruta, content_hash) de todos los archivos en scope— cumple lo mismo que un
commit para lo que NEXUS necesita: decir si algo cambio y que archivos.

QUE HACE
  ancla(repo)  ->  {"tipo": "git", "hash": <sha del HEAD>, "rama": <rama>}
              o   {"tipo": "arbol", "hash": <sha256>, "archivos": <n>}
  Para el arbol escanea el repo con las mismas exclusiones por defecto de INVENTORY (P.1.1) y
  calcula sha256 por archivo. `cambios(repo)` devuelve los archivos cuyo content_hash ya no es
  el del inventario: es la base de la vigencia sin git.

QUE NO HACE
  No corre `git init` ni decide si el repo va a estar en git: eso lo pregunta prepare y lo guarda
  en `_state.yaml#repo.vcs`. No sustituye a sentinel: dice QUE cambio, no que significa.

uso:
  python ancla.py <repo> [--json] [--arbol]
  python ancla.py <repo> --cambios
"""
import argparse
import hashlib
import io
import json
import os
import subprocess
import sys

EXCLUIDOS = {"node_modules", ".git", "dist", "build", "__pycache__", ".venv", "venv", ".pytest_cache",
             ".mypy_cache", ".tox", "htmlcov", ".nexus", ".nexus_preview", ".claude", ".atl", ".deepeval",
             "solo_temporal", "target", ".idea", ".vscode"}
SECRETOS = (".pem", ".key", ".crt", ".p12", ".pfx")


def _git(repo):
    try:
        sha = subprocess.run(["git", "-C", repo, "rev-parse", "HEAD"], capture_output=True, text=True,
                             timeout=10).stdout.strip()
        if not sha or len(sha) != 40 or not all(c in "0123456789abcdef" for c in sha):
            return None
        rama = subprocess.run(["git", "-C", repo, "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True,
                              text=True, timeout=10).stdout.strip() or None
        return {"tipo": "git", "hash": sha, "rama": rama}
    except Exception:
        return None


def es_git(repo):
    """True si `repo` esta dentro de un repositorio git con al menos un commit."""
    return _git(os.path.abspath(repo)) is not None


def _sha_archivo(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 16), b""):
            h.update(bloque)
    return h.hexdigest()


def _no_ignorados_por_git(repo):
    """Lo que git NO ignora (rastreado + sin rastrear fuera del .gitignore), o None sin git.

    Es la regla 1.1b de INVENTORY (`.gitignore` como exclusiones, default on) hecha con git
    mismo en vez de reimplementar wildmatch. Medido el 2026-09-10 en asistente-voz: sin esto el
    plan del delta traia 60 "nuevos" que eran logs, tars, exports y hasta `.env` y llaves.
    """
    try:
        p = subprocess.run(["git", "-C", repo, "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
                           capture_output=True, timeout=120)
        if p.returncode != 0:
            return None
        return {x.decode("utf-8", "replace").replace("\\", "/") for x in p.stdout.split(b"\x00") if x}
    except Exception:
        return None


def _exclusiones_del_inventario(repo):
    """Los patrones que el inventario declara haber aplicado (`exclusions_applied`), o []."""
    ruta = os.path.join(repo, ".nexus", "inventory.yaml")
    if not os.path.isfile(ruta):
        return []
    try:
        import yaml
        datos = yaml.safe_load(io.open(ruta, encoding="utf-8")) or {}
        return [str(x) for x in (datos.get("exclusions_applied") or []) if x]
    except Exception:
        return []


def archivos_en_scope(repo):
    """Rutas relativas (con `/`) de los archivos que INVENTORY escanearia, ordenadas.

    Mismas exclusiones que INVENTORY: las fijas de aca, lo que git ignora (1.1b) y lo que el
    inventario ya declaro en `exclusions_applied`. Los secretos y `.nexus/` salen siempre.
    """
    import fnmatch
    repo = os.path.abspath(repo)
    permitidos = _no_ignorados_por_git(repo)
    patrones = _exclusiones_del_inventario(repo)
    salida = []
    for raiz, dirs, nombres in os.walk(repo):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUIDOS and not d.endswith(".egg-info")
                         and not os.path.isfile(os.path.join(raiz, d, ".git")))
        for n in nombres:
            if n.startswith(".env") or n.endswith(SECRETOS) or n in ("secrets.yaml", "credentials.json"):
                continue
            rel = os.path.relpath(os.path.join(raiz, n), repo).replace("\\", "/")
            if permitidos is not None and rel not in permitidos:
                continue
            if any(fnmatch.fnmatch(rel, pat) or fnmatch.fnmatch(n, pat) for pat in patrones):
                continue
            salida.append(rel)
    return sorted(salida)


def hashes_actuales(repo):
    return {rel: _sha_archivo(os.path.join(repo, rel)) for rel in archivos_en_scope(repo)}


def hashes_inventario(repo):
    """{ruta: content_hash} de `.nexus/inventory.yaml`, o None si no hay inventario legible."""
    ruta = os.path.join(repo, ".nexus", "inventory.yaml")
    if not os.path.isfile(ruta):
        return None
    try:
        import yaml
        datos = yaml.safe_load(io.open(ruta, encoding="utf-8")) or {}
        return {f.get("path", "").replace("\\", "/"): f.get("content_hash")
                for f in datos.get("files", []) if isinstance(f, dict) and f.get("content_hash")}
    except Exception:
        return None


def hash_arbol(hashes):
    h = hashlib.sha256()
    for rel in sorted(hashes):
        h.update(rel.encode("utf-8")); h.update(b"\0"); h.update(str(hashes[rel]).encode("utf-8")); h.update(b"\n")
    return h.hexdigest()


def ancla(repo, forzar_arbol=False):
    repo = os.path.abspath(repo)
    if not forzar_arbol:
        g = _git(repo)
        if g:
            return g
    hashes = hashes_actuales(repo)
    return {"tipo": "arbol", "hash": hash_arbol(hashes), "archivos": len(hashes)}


def cambios(repo):
    """Archivos cuyo contenido difiere del inventario: {cambiados, nuevos, borrados}."""
    repo = os.path.abspath(repo)
    inv = hashes_inventario(repo)
    if inv is None:
        return {"ok": False, "motivo": "sin .nexus/inventory.yaml legible: no hay contra que comparar"}
    ahora = hashes_actuales(repo)
    cambiados = sorted(r for r in ahora if r in inv and inv[r] != ahora[r])
    nuevos = sorted(r for r in ahora if r not in inv)
    borrados = sorted(r for r in inv if r not in ahora)
    return {"ok": True, "cambiados": cambiados, "nuevos": nuevos, "borrados": borrados,
            "total": len(cambiados) + len(nuevos) + len(borrados),
            "ancla_inventario": hash_arbol(inv), "ancla_actual": hash_arbol(ahora)}


def main():
    ap = argparse.ArgumentParser(description="ancla del repositorio: commit si hay git, hash del arbol si no")
    ap.add_argument("repo")
    ap.add_argument("--cambios", action="store_true", help="archivos que cambiaron desde el inventario")
    ap.add_argument("--arbol", action="store_true", help="forzar el hash del arbol aunque haya git")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    r = cambios(a.repo) if a.cambios else ancla(a.repo, a.arbol)
    if a.json or a.cambios:
        print(json.dumps(r, ensure_ascii=False, indent=1))
    else:
        print("%s %s" % (r["tipo"], r["hash"]))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
