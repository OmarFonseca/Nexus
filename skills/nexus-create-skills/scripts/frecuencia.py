#!/usr/bin/env python3
"""Cuenta evidencia de repeticion en un repo, para ordenar las candidatas de la FASE 1.

Ordenar por frecuencia observada es aritmetica. Dejarlo en prosa produce listas
ordenadas por lo interesante que parece cada candidata, que es lo que la FASE 1 prohibe.

Uso:   python frecuencia.py [ruta_del_repo] [--commits N]
Salida: JSON por stdout.  Exit: 0 siempre que el repo exista (la ausencia de senales
        es un dato valido, no un error).
"""
import collections
import json
import os
import re
import subprocess
import sys

TARGETS = {
    "Makefile": r"^([a-zA-Z0-9_.-]+):(?!=)",
    "package.json": None,      # se parsea como JSON
    "pyproject.toml": r"^\[tool\.([a-z0-9_.-]+)\]",
}


def git(repo, *args):
    try:
        r = subprocess.run(["git", "-C", repo] + list(args),
                           capture_output=True, text=True, timeout=30)
        return r.stdout if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def verbos_de_commits(repo, n):
    """Primera palabra del asunto, tras el scope. Un verbo que se repite es una tarea que se repite."""
    salida = git(repo, "log", f"-{n}", "--format=%s")
    cuenta = collections.Counter()
    for linea in salida.splitlines():
        asunto = linea.split(":", 1)[1] if ":" in linea[:30] else linea
        palabras = re.findall(r"[a-zA-Zaeiouniu]+", asunto.lower())
        if palabras:
            cuenta[palabras[0]] += 1
    return cuenta


def targets(repo):
    encontrados = {}
    for archivo, patron in TARGETS.items():
        ruta = os.path.join(repo, archivo)
        if not os.path.isfile(ruta):
            continue
        try:
            texto = open(ruta, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        if archivo == "package.json":
            try:
                encontrados[archivo] = sorted(json.loads(texto).get("scripts", {}))
            except (ValueError, AttributeError):
                encontrados[archivo] = []
        else:
            encontrados[archivo] = sorted(set(re.findall(patron, texto, re.M)))
    return encontrados


def extensiones(repo):
    salida = git(repo, "ls-files")
    cuenta = collections.Counter()
    for f in salida.splitlines():
        ext = os.path.splitext(f)[1].lower()
        if ext:
            cuenta[ext] += 1
    return cuenta


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    repo = args[0] if args else "."
    n = 200
    if "--commits" in sys.argv:
        try:
            n = int(sys.argv[sys.argv.index("--commits") + 1])
        except (IndexError, ValueError):
            pass

    if not os.path.isdir(repo):
        print(json.dumps({"error": f"no existe el directorio: {repo}"}))
        return 1

    es_git = bool(git(repo, "rev-parse", "--git-dir").strip())
    verbos = verbos_de_commits(repo, n) if es_git else collections.Counter()
    exts = extensiones(repo) if es_git else collections.Counter()

    print(json.dumps({
        "repo": os.path.abspath(repo),
        "es_git": es_git,
        "verbos_de_commit_top": verbos.most_common(15),
        "targets": targets(repo),
        "extensiones_top": exts.most_common(10),
        "nota": "sin git no hay historial: la FASE 1 se apoya solo en targets y extensiones"
                if not es_git else "",
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
