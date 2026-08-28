#!/usr/bin/env python3
"""Gate de PROCEDENCIA sobre citas `file:line` del conocimiento NEXUS.

Rechaza citas cuya ruta NO resuelva a un archivo unico en el repo. `Agent.py:229`
tiene 9 candidatos en adv: una cita asi no es falsable por nadie, ni hoy ni nunca.

    El check no mejora el conocimiento; impide que empeore por una via concreta.

Esa frase es el alcance completo, y esta aca para que nadie lo lea de mas.

NO CUBRE:
  - la PROSA SIN ANCLAR — que es la MAYORIA del conocimiento declarado. Una
    afirmacion sin file:line no tiene procedencia que verificar, y este check no
    la mejora ni la empeora;
  - si la cita es CIERTA. Eso es frescura, no procedencia, y su cedazo ya existe
    (nexus/tools/check_citas.py). Aca solo se exige que la cita PUEDA verificarse;
  - afirmaciones sobre comportamiento en runtime o sobre datos;
  - citas a archivos que no son .py.

ESTADO: NO CABLEADO como hook. El criterio de hooks/PROMOTION.md (>=2 violaciones
ignoradas) no esta satisfecho — ver .nexus/_plan-gate-procedencia-conocimiento.md G1.
Se usa como herramienta de validacion manual.

CRITERIO DURO (del plan): cero falsos positivos sobre las citas legitimas del campo.
Un verificador que acusa citas sanas se desactiva por frustracion, y un guard
desactivado vale 0%.

Uso:
    python nexus/tools/check_procedencia_citas.py <repo> [--archivo <path>] [--json]
    exit 0 = sin citas ambiguas · exit 1 = hay ambiguas · exit 2 = no aplicable
"""
import argparse, collections, glob, json, os, re, sys, warnings

warnings.simplefilter("ignore", SyntaxWarning)

CITA = re.compile(r"([A-Za-z0-9_][A-Za-z0-9_/\.\\-]*\.py):(\d+)")


def indice_de_rutas(repo):
    """sufijo de ruta -> archivos reales que lo satisfacen. Excluye lo que no es
    codigo del proyecto: dependencias, worktrees y scratch (P0.2 de la Prueba A)."""
    reales = []
    for p in glob.glob(os.path.join(repo, "**/*.py"), recursive=True):
        q = os.path.relpath(p, repo).replace("\\", "/")
        if "/.venv/" in "/" + q or "/worktrees/" in "/" + q or q.startswith("solo_temporal/"):
            continue
        reales.append(q)
    idx = collections.defaultdict(list)
    for r in reales:
        ps = r.split("/")
        for i in range(len(ps)):
            idx["/".join(ps[i:])].append(r)
    return idx


def artefactos(repo):
    reg = [p for p in glob.glob(os.path.join(repo, ".nexus/registry/*.yaml"))
           if ".backup" not in p and ".prepromo" not in p]
    return ([os.path.join(repo, ".nexus/flows.yaml")] + reg
            + sorted(glob.glob(os.path.join(repo, ".nexus/_parte-*.yaml")))
            + [os.path.join(repo, "docs/nexus/familias.yaml")])


def revisar(repo, solo=None):
    idx = indice_de_rutas(repo)
    filas = []
    for path in (solo or artefactos(repo)):
        if not os.path.isfile(path):
            continue
        txt = open(path, encoding="utf-8", errors="replace").read()
        for m in CITA.finditer(txt):
            ruta, linea = m.group(1).replace("\\", "/"), int(m.group(2))
            cands = idx.get(ruta, [])
            fila = {"origen": os.path.relpath(path, repo).replace("\\", "/"),
                    "cita": f"{ruta}:{linea}", "candidatos": len(cands)}
            if len(cands) == 1:
                fila["estado"] = "resoluble"
            elif len(cands) == 0:
                fila["estado"] = "sin_candidato"
                fila["razon"] = "la ruta no existe en el repo"
            else:
                fila["estado"] = "AMBIGUA"
                fila["razon"] = f"{len(cands)} archivos satisfacen la ruta: {cands[:4]}"
            filas.append(fila)
    return filas


def main():
    ap = argparse.ArgumentParser(description="Gate de procedencia de citas file:line.")
    ap.add_argument("repo")
    ap.add_argument("--archivo", action="append",
                    help="revisar solo este artefacto (repetible)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not os.path.isdir(os.path.join(a.repo, ".nexus")):
        print(f"[procedencia] {a.repo} no tiene .nexus/ — no aplicable", file=sys.stderr)
        return 2
    solo = [os.path.join(a.repo, f) if not os.path.isabs(f) else f
            for f in (a.archivo or [])] or None
    filas = revisar(a.repo, solo)
    amb = [f for f in filas if f["estado"] == "AMBIGUA"]
    sin = [f for f in filas if f["estado"] == "sin_candidato"]
    if a.json:
        print(json.dumps({"total": len(filas), "ambiguas": len(amb),
                          "sin_candidato": len(sin), "citas": filas},
                         ensure_ascii=False, indent=1))
    else:
        print(f"[procedencia] {len(filas)} citas · {len(filas)-len(amb)-len(sin)} resolubles · "
              f"{len(amb)} AMBIGUAS · {len(sin)} sin candidato")
        por = collections.Counter(f["origen"] for f in amb)
        for o, n in por.most_common(10):
            print(f"    {n:>4} ambiguas en {o}")
        if amb:
            print("\n  Una cita ambigua no es falsable por nadie. Corrigela a ruta unica desde")
            print("  la raiz del repo, o degradala a prosa sin ancla — pero no la dejes")
            print("  disfrazada de evidencia [D].")
    return 1 if amb else 0


if __name__ == "__main__":
    sys.exit(main())
