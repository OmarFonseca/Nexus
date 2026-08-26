#!/usr/bin/env python3
"""Cedazo de citas `file:line` del conocimiento NEXUS contra el codigo de hoy.

QUE ES: un CEDAZO, no un veredicto. Marca citas SOSPECHOSAS para que alguien las
revise. Nunca decide que una cita esta rota.

HONESTIDAD DE GARANTIA (medida el 2026-08-26 sobre 48 citas de adv auditadas a mano,
nexus/EVAL_conocimiento-desfasado-reporte.md):

    recall    100%  — de 12 citas rotas, marco las 12. Nada roto se le escapa.
    precision  ~40% — marco 30 donde habia 12. De cada 5 sospechas, 3 estan sanas.
    falsos-vigentes: 0 — nunca declaro sana una cita rota. Esa es la unica
                        garantia fuerte, y es la que importa: absolver de mas
                        destruye el valor del numero.

    => El NUMERO no sale de aca. Sale de auditar a mano lo que esto marca.
       Sobre 536 citas de adv marco 347 sospechas donde la estimacion por muestra
       da ~146 rotas reales.

QUE NO CUBRE:
  - prosa sin ancla `file:line` — que es la MAYORIA del conocimiento declarado;
  - citas cuya ruta no resuelve a un archivo unico (`Agent.py` tiene 9 candidatos
    en adv): salen `no_concluyente`, y son un defecto de PROCEDENCIA, no de frescura;
  - afirmaciones sobre comportamiento en runtime, sobre datos, o sobre posicion en
    un flujo. Nada de eso es una arista de codigo.

Uso:
    python nexus/tools/check_citas.py <repo> [--artefacto flows|partes|registry|familias]
    python nexus/tools/check_citas.py <repo> --json
"""
import argparse, ast, collections, glob, json, os, re, sys, warnings

# parsear codigo ajeno no debe emitir SUS warnings por nuestra salida
warnings.simplefilter("ignore", SyntaxWarning)

TOL = 5  # lineas de tolerancia: la cita apunta a una region, no a un caracter
RUIDO = {"py", "self", "yaml", "true", "false", "none", "file", "line", "evidence", "src"}
IDENT = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]{3,})\b")
CITA = re.compile(r"([A-Za-z0-9_][A-Za-z0-9_/\.\\-]*\.py):(\d+)")


def artefactos(repo):
    reg = [p for p in glob.glob(os.path.join(repo, ".nexus/registry/*.yaml"))
           if ".backup" not in p and ".prepromo" not in p]
    return {
        "flows": [os.path.join(repo, ".nexus/flows.yaml")],
        "registry": reg,
        "partes": sorted(glob.glob(os.path.join(repo, ".nexus/_parte-*.yaml"))),
        "familias": [os.path.join(repo, "docs/nexus/familias.yaml")],
    }


def indexar(repo):
    """Archivos .py reales y sus simbolos. Excluye lo que no es codigo del proyecto."""
    reales = []
    for p in glob.glob(os.path.join(repo, "**/*.py"), recursive=True):
        q = os.path.relpath(p, repo).replace("\\", "/")
        if "/.venv/" in "/" + q or "/worktrees/" in "/" + q or q.startswith("solo_temporal/"):
            continue
        reales.append(q)
    por_sufijo = collections.defaultdict(list)
    for r in reales:
        ps = r.split("/")
        for i in range(len(ps)):
            por_sufijo["/".join(ps[i:])].append(r)
    simbolos = collections.defaultdict(list)
    for r in reales:
        try:
            t = ast.parse(open(os.path.join(repo, r), encoding="utf-8", errors="replace").read())
        except Exception:
            continue
        for n in ast.walk(t):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                simbolos[n.name].append((r, n.lineno))
            elif isinstance(n, ast.Assign):
                for tg in n.targets:
                    if isinstance(tg, ast.Name):
                        simbolos[tg.id].append((r, n.lineno))
    return por_sufijo, simbolos


def revisar(repo, filtro=None):
    por_sufijo, simbolos = indexar(repo)
    salida = []
    for art, paths in artefactos(repo).items():
        if filtro and art != filtro:
            continue
        for path in paths:
            if not os.path.exists(path):
                continue
            txt = open(path, encoding="utf-8", errors="replace").read()
            for m in CITA.finditer(txt):
                ruta, linea = m.group(1).replace("\\", "/"), int(m.group(2))
                ctx = txt[max(0, m.start() - 260):m.end() + 160]
                cands = por_sufijo.get(ruta, [])
                fila = {"artefacto": art, "origen": os.path.relpath(path, repo).replace("\\", "/"),
                        "cita": f"{ruta}:{linea}"}
                if len(cands) != 1:
                    fila.update(estado="no_concluyente",
                                razon=f"la ruta no identifica un archivo ({len(cands)} candidatos)")
                    salida.append(fila)
                    continue
                arch = cands[0]
                syms = [s for s in dict.fromkeys(IDENT.findall(ctx))
                        if s.lower() not in RUIDO and s in simbolos]
                syms.sort(key=lambda s: (0 if any(p == arch for p, _ in simbolos[s]) else 1, -len(s)))
                if not syms:
                    fila.update(estado="no_concluyente",
                                razon="el contexto no nombra ningun simbolo conocido")
                    salida.append(fila)
                    continue
                s = syms[0]
                aqui = sorted(l for (p, l) in simbolos[s] if p == arch)
                if any(abs(l - linea) <= TOL for l in aqui):
                    fila.update(estado="sin_sospecha", razon=f"`{s}` esta en {arch}:{aqui[:3]}")
                elif aqui:
                    fila.update(estado="sospecha",
                                razon=f"`{s}` esta en {aqui[:3]}, la cita dice {linea}")
                else:
                    otros = [(p, l) for (p, l) in simbolos[s] if p != arch][:2]
                    fila.update(estado="sospecha",
                                razon=f"`{s}` vive en {otros}, no en {arch}" if otros
                                else f"`{s}` no existe")
                salida.append(fila)
    return salida


AVISO = (
    "SOSPECHAS, NO VEREDICTOS. recall 100% / precision ~40% (medido 2026-08-26): de cada 5\n"
    "sospechas, ~3 estan sanas. El numero de citas rotas sale de AUDITAR A MANO lo que esto\n"
    "marca, nunca de este conteo. `no_concluyente` no significa sana: significa que la cita\n"
    "no es falsable — ver nexus/EVAL_conocimiento-desfasado-reporte.md"
)


def main():
    ap = argparse.ArgumentParser(description="Cedazo de citas file:line del conocimiento NEXUS.")
    ap.add_argument("repo")
    ap.add_argument("--artefacto", choices=["flows", "partes", "registry", "familias"])
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not os.path.isdir(os.path.join(a.repo, ".nexus")):
        print(f"[check_citas] {a.repo} no tiene .nexus/ — nada que revisar", file=sys.stderr)
        return 2
    filas = revisar(a.repo, a.artefacto)
    if a.json:
        print(json.dumps({"aviso": AVISO, "citas": filas}, ensure_ascii=False, indent=1))
        return 0
    c = collections.Counter(f["estado"] for f in filas)
    porart = collections.defaultdict(collections.Counter)
    for f in filas:
        porart[f["artefacto"]][f["estado"]] += 1
    print(f"[check_citas] {len(filas)} citas file:line en {a.repo}\n")
    print(f"  {'artefacto':11} {'total':>6} {'sospecha':>10} {'sin sospecha':>14} {'no concluyente':>16}")
    for art in sorted(porart):
        x = porart[art]
        print(f"  {art:11} {sum(x.values()):>6} {x['sospecha']:>10} "
              f"{x['sin_sospecha']:>14} {x['no_concluyente']:>16}")
    print(f"\n  {'TOTAL':11} {len(filas):>6} {c['sospecha']:>10} "
          f"{c['sin_sospecha']:>14} {c['no_concluyente']:>16}")
    print("\n" + AVISO)
    return 0


if __name__ == "__main__":
    sys.exit(main())
