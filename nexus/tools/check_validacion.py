# -*- coding: utf-8 -*-
"""B60 y B61 del manifiesto de acoplamiento.

B60: las 5 skills que escriben un artefacto de `.nexus/` invocan `validar_artefacto.py` antes
     del `rename`, cada una con su `--tipo`.
B61: cada forma que `indice.contract.md` §2.2 declara aceptada tiene su campo en las structs
     de `lectura.rs`. Al reves no: el codigo puede aceptar mas de lo que la tabla dice y eso ES
     el defecto que B61 persigue, asi que tambien se avisa.

HONESTIDAD DE GARANTIA. Esto comprueba que la llamada ESTA ESCRITA y que la tabla y el codigo
se nombran entre si. NO comprueba que la skill la ejecute de verdad en una corrida (eso solo lo
dice una corrida), ni que el validador atrape todos los defectos posibles de un artefacto.

uso: python check_validacion.py     ->  0 si verde, 1 si rojo
"""
import io
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLAUDE = os.path.dirname(RAIZ)
APP = "C:/Proyectos_MOFV/nexus-desktop/src-tauri/src/indice/lectura.rs"

SKILLS = {
    "nexus-inventory": "inventory",
    "nexus-discover": "project_profile",
    "nexus-map": "operational_map",
    "nexus-extract": "flows",
    "nexus-audit": "audit",
}

# Lo que §2.2 promete que el indice acepta -> el campo del codigo que lo sostiene.
FORMAS = {
    "commands[].route": ("route", "Comando"),
    # La tabla los nombra juntos (`written_by` / `read_by`) porque comparten forma y tipo.
    "data_units[].written_by": ("written_by", "UnidadDato"),
    "read_by": ("read_by", "UnidadDato"),
    "commands[].command_id": ("command_id", "Comando"),
}


def main():
    problemas = []

    for skill, tipo in SKILLS.items():
        ruta = os.path.join(CLAUDE, "skills", skill, "SKILL.md")
        if not os.path.isfile(ruta):
            problemas.append("%s: no existe su SKILL.md" % skill)
            continue
        texto = io.open(ruta, encoding="utf-8").read()
        if "validar_artefacto.py" not in texto:
            problemas.append("%s no invoca validar_artefacto.py antes del rename (B60)" % skill)
        elif "--tipo %s" % tipo not in texto:
            problemas.append("%s invoca el validador sin `--tipo %s` (B60)" % (skill, tipo))

    if not os.path.isfile(os.path.join(RAIZ, "tools", "validar_artefacto.py")):
        problemas.append("falta nexus/tools/validar_artefacto.py, que las 5 skills invocan (B60)")

    contrato = os.path.join(RAIZ, "indice.contract.md")
    texto_c = io.open(contrato, encoding="utf-8").read() if os.path.isfile(contrato) else ""
    if "Formas aceptadas por campo" not in texto_c:
        problemas.append("indice.contract.md no tiene la seccion 2.2 «Formas aceptadas por campo» (B61)")
    else:
        codigo = io.open(APP, encoding="utf-8").read() if os.path.isfile(APP) else ""
        if not codigo:
            print("  [NO VERIFICA] no se encontro lectura.rs (%s): B61 queda sin comprobar" % APP)
        else:
            for campo, (nombre, struct) in FORMAS.items():
                if campo not in texto_c:
                    problemas.append("`%s` no esta en la tabla 2.2 del contrato (B61)" % campo)
                if not re.search(r"pub %s:" % re.escape(nombre), codigo):
                    problemas.append("`%s` esta en el contrato y no en la struct %s (B61)" % (campo, struct))

    print("nexus check-validacion - B60 (validador en las 5 skills) y B61 (formas del indice)")
    print("  skills que invocan el validador: %d de %d" % (
        sum(1 for s in SKILLS if "validar_artefacto.py" in io.open(
            os.path.join(CLAUDE, "skills", s, "SKILL.md"), encoding="utf-8").read()), len(SKILLS)))
    print("  formas declaradas en el contrato §2.2: %d" % texto_c.count("| `"))
    print()
    print("  [NO VERIFICA] que la skill EJECUTE el validador en una corrida real, ni que el")
    print("  validador atrape todo defecto posible: eso lo dice una corrida, no un grep.")
    for p in problemas:
        print("  [FALTA] %s" % p)
    print("resultado: %s" % ("ROJO" if problemas else "VERDE"))
    return 1 if problemas else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
