# -*- coding: utf-8 -*-
"""B60 y B61 del manifiesto de acoplamiento.

B60: las 5 skills que escriben un artefacto de `.nexus/` invocan `validar_artefacto.py` antes
     del `rename`, cada una con su `--tipo`, Y lo declaran como regla `artifact_validates_mechanically`
     del `objective_check` con su fila en la Tarjeta (una instruccion en prosa se cumple a veces).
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
    "paths[].sequence[].step": ("step", "Paso"),
    # Las decisiones viven en dos artefactos; sin la struct del log, un proyecto entero daba 0.
    "_decision_log.yaml#entries": ("entries", "DecisionLog"),
}


def skills_que_anexan(claude):
    """(obligadas, sin_bloque): las skills cuyo `produces:` escribe algo durable —en `.nexus`,
    `docs/`, `PROYECTO.md` o el working tree, y no marcado efimero— y las que de esas no traen
    el `bitacora.py append` con su linea de Compliance."""
    obligadas, sin_bloque = [], []
    for skill in sorted(os.listdir(os.path.join(claude, "skills"))):
        ruta = os.path.join(claude, "skills", skill, "SKILL.md")
        if not os.path.isfile(ruta):
            continue
        texto = io.open(ruta, encoding="utf-8").read()
        m = re.search(r"^produces:(.*?)(?=^\S)", texto, re.M | re.S)
        if not m:
            continue
        lineas = [l for l in m.group(1).splitlines() if l.strip()] or [m.group(0)]
        if not any(re.search(r"\.nexus|docs/|PROYECTO\.md|working-tree", l) and "fímer" not in l
                   for l in lineas):
            continue
        obligadas.append(skill)
        if ("bitacora.py append --skill %s" % skill not in texto
                or "Anexa esa Tarjeta a `.nexus/bitacora.md`" not in texto):
            sin_bloque.append(skill)
    return obligadas, sin_bloque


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
        # La llamada como PROSA no alcanza: medido el 2026-09-05, con el mismo texto spring_rw
        # la omitio 5/5 y react_rw la reporto 5/5. Lo que la skill ejecuta y transcribe siempre
        # es la lista `objective_check` y su fila en la Tarjeta; ahi tiene que estar.
        if not re.search(r"^  - rule: artifact_validates_mechanically\s*$", texto, re.M):
            problemas.append("%s no declara `artifact_validates_mechanically` en su objective_check (B60)" % skill)
        if "artifact_validates_mech" not in texto.split("¿CÓMO SÉ QUE ESTÁ BIEN?")[-1][:1200]:
            problemas.append("%s no tiene la fila del validador en la Tarjeta (B60)" % skill)

    if not os.path.isfile(os.path.join(RAIZ, "tools", "validar_artefacto.py")):
        problemas.append("falta nexus/tools/validar_artefacto.py, que las 5 skills invocan (B60)")

    # La fila de la Tarjeta PERSISTIDA la calcula bitacora.py, no la recuerda el modelo (medido
    # el 2026-09-06: 0/5 entradas la traian aunque el validador corrio 10 veces). Las 5 skills
    # tienen que estar en su tabla; una que falte vuelve a depender de la memoria del modelo.
    ruta_b = os.path.join(RAIZ, "tools", "bitacora.py")
    texto_b = io.open(ruta_b, encoding="utf-8").read() if os.path.isfile(ruta_b) else ""
    if "ARTEFACTOS_POR_SKILL" not in texto_b:
        problemas.append("bitacora.py no tiene ARTEFACTOS_POR_SKILL: la fila del validador vuelve a ser prosa (B60)")
    else:
        for skill in SKILLS:
            if '"%s"' % skill not in texto_b.split("ARTEFACTOS_POR_SKILL", 1)[1][:800]:
                problemas.append("bitacora.py#ARTEFACTOS_POR_SKILL no lista %s (B60)" % skill)

    # B75: toda skill cuyo contrato produce conocimiento durable anexa su Tarjeta a la bitacora.
    # La lista no se escribe a mano: se deriva del `produces:` de cada SKILL.md. Medido el
    # 2026-09-10: 11 de 24 anexaban, y un dia de design + build no dejo ninguna corrida en la app.
    obligadas, sin_bloque = skills_que_anexan(CLAUDE)
    for skill in sin_bloque:
        problemas.append("%s produce conocimiento y no anexa su Tarjeta: falta `bitacora.py append "
                         "--skill %s` y su linea en Compliance (B75)" % (skill, skill))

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
    print("  skills que producen conocimiento y anexan su Tarjeta (B75): %d de %d" % (
        len(obligadas) - len(sin_bloque), len(obligadas)))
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
