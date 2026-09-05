# -*- coding: utf-8 -*-
"""check_perfiles.py — verificador de la fila B37: un perfil de stack no declara claves que el
contrato no conoce.

POR QUE (medido el 2026-09-05, EVAL_verificacion-correcciones.md VER-spring_rw-001): la fase P
agrego `path_signals` a `stack_profiles/sql.yaml` y nada cambio, porque el ALGORITMO que confirma
un perfil vive en `stack_profile.contract.md` §4 y la clave no estaba ni en el schema (§2) ni en
la regla. El dato existia, el consumidor no lo leia, y ningun gate lo dijo. Este check cruza las
claves de `detection:` de cada perfil contra las que el §2 del contrato declara: una clave que el
contrato no conoce es un dato que ninguna skill va a leer.

QUE COMPRUEBA
  1. Toda clave bajo `detection:` de cada `stack_profiles/*.yaml` esta declarada en el bloque
     `detection:` del §2 del contrato.
  2. Toda clave que el §2 declara y que algun perfil usa aparece ademas en la regla de seleccion
     (§4): declararla en el schema y no decir como se aplica es el mismo hueco por otra puerta.

LO QUE NO VERIFICA (CORE §2.6)
  - Que `nexus-inventory` APLIQUE la regla del contrato en una corrida real: eso solo lo dice
    correr la skill sobre un repo (la falsacion de la fase T es esa corrida).
  - Las secciones distintas de `detection:` (inventory_rules, state_rules...): B39 las cubre.

uso: python check_perfiles.py     ->  0 si verde, 1 si rojo
"""
import glob
import io
import os
import re
import sys

import yaml

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTRATO = os.path.join(RAIZ, "stack_profile.contract.md")
PERFILES = os.path.join(RAIZ, "stack_profiles", "*.yaml")


def claves_del_contrato(texto):
    """Las claves del bloque `detection:` del schema (§2) y el texto de la regla (§4)."""
    m = re.search(r"^detection:\n((?:[ \t]+.*\n|[ \t]*#.*\n)+)", texto, re.M)
    if not m:
        return set(), ""
    claves = set(re.findall(r"^[ \t]+([a-z_]+):", m.group(1), re.M))
    i = texto.find("## 4")
    regla = texto[i:] if i >= 0 else ""
    return claves, regla


def main():
    print("nexus check-perfiles - claves de deteccion declaradas en el contrato (B37)")
    texto = io.open(CONTRATO, encoding="utf-8").read() if os.path.isfile(CONTRATO) else ""
    if not texto:
        print("  [FALTA] %s" % CONTRATO)
        print("resultado: ROJO")
        return 1
    declaradas, regla = claves_del_contrato(texto)
    print("  claves de detection en el contrato: %s" % ", ".join(sorted(declaradas)))
    problemas = []
    perfiles = [p for p in sorted(glob.glob(PERFILES)) if not os.path.basename(p).startswith("_")]
    for ruta in perfiles:
        try:
            d = yaml.safe_load(io.open(ruta, encoding="utf-8")) or {}
        except yaml.YAMLError as e:
            problemas.append("%s no parsea: %s" % (os.path.basename(ruta), str(e).splitlines()[0]))
            continue
        det = d.get("detection") or {}
        for k in det:
            if k not in declaradas:
                problemas.append("%s: `detection.%s` no esta en el §2 del contrato — dato que ninguna "
                                 "skill lee (B37)" % (os.path.basename(ruta), k))
            elif k not in regla:
                problemas.append("%s: `detection.%s` esta en el schema pero la regla de seleccion (§4) "
                                 "no dice como se aplica (B37)" % (os.path.basename(ruta), k))
    print("  perfiles revisados: %d" % len(perfiles))
    for p in problemas:
        print("  [FALTA] %s" % p)
    print("  [NO VERIFICA] que nexus-inventory aplique la regla en una corrida real: eso lo dice")
    print("  correr la skill sobre un repo con el caso (falsacion de la fase T)")
    print("resultado: %s" % ("ROJO" if problemas else "VERDE"))
    return 1 if problemas else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
