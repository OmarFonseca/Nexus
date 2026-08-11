#!/usr/bin/env python3
"""Verifica qué conocimiento NEXUS existe en un proyecto y qué fase queda degradada sin él.

Uso:   python check_precondicion.py [ruta_del_repo]
Salida: JSON por stdout.
Exit:  0 = se puede derivar (hay inventario) · 1 = falta el inventario, detenerse.
"""
import json
import os
import sys

# inventory es la unica precondicion dura: sin el no hay de donde derivar candidatas.
# El resto degrada fases concretas en vez de abortar (CORE 20.5).
ARTEFACTOS = {
    "inventory.yaml": ("duro", "FASE 1 — sin inventario no hay evidencia de repeticion"),
    "project.yaml": ("blando", "FASE 2 — sin stack detectado, la particion pierde ejemplos"),
    "operational_map.yaml": ("blando", "FASE 1 (b) — sin topologia, 'procedimiento estable' se juzga a ciegas"),
    "flows.yaml": ("blando", "FASE 1 (b) — sin flujos no se ven los pasos que se repiten"),
    "registry.yaml": ("blando", "FASE 3 — sin BRs no se detecta que una candidata ya es contrato"),
}


def revisar(repo):
    nexus_dir = os.path.join(repo, ".nexus")
    presentes, faltantes, degradadas = [], [], []
    duro_ok = True

    for nombre, (peso, efecto) in ARTEFACTOS.items():
        ruta = os.path.join(nexus_dir, nombre)
        # >0 bytes: un artefacto vacio es tan inutil como uno ausente y mas enganoso.
        if os.path.isfile(ruta) and os.path.getsize(ruta) > 0:
            presentes.append(nombre)
        else:
            faltantes.append(nombre)
            degradadas.append(efecto)
            if peso == "duro":
                duro_ok = False

    return {
        "repo": os.path.abspath(repo),
        "nexus_dir_existe": os.path.isdir(nexus_dir),
        "presentes": presentes,
        "faltantes": faltantes,
        "degradadas": degradadas,
        "puede_derivar": duro_ok,
    }


def main():
    repo = sys.argv[1] if len(sys.argv) > 1 else "."
    if not os.path.isdir(repo):
        print(json.dumps({"error": f"no existe el directorio: {repo}", "puede_derivar": False}))
        return 1
    r = revisar(repo)
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0 if r["puede_derivar"] else 1


if __name__ == "__main__":
    sys.exit(main())
