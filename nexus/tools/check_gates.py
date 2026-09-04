#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_gates.py — verificador de la fila B59: cada gate declara si pregunta o detiene.

QUE COMPRUEBA
  1. Las 6 skills del pipeline declaran `gate_class:` en su contrato.
  2. Toda clase declarada esta en el dominio cerrado: `pregunta`, `detencion`,
     `pregunta_o_detencion`. Un typo deja MUDO al orquestador, que no sabria que hacer con ese
     gate; es el mismo modo de fallo que `scope_guard` ya vigila para los campos del contrato
     de tarea (`puerta`, `bash_write_policy`, `active`), y falla igual hacia el lado inseguro.
  3. `nexus-prepare` tiene la tabla que las consume y el cuestionario de cierre (1.0e).
  4. CORE declara §22.6, que es la fuente canonica de la distincion.

POR QUE IMPORTA (medido el 2026-09-04, EVAL_promesa-de-nexus.md §7.6)
  Un gate mal clasificado falla hacia el lado peor en las dos direcciones. Si una `detencion`
  queda marcada `pregunta`, el pipeline sigue sobre conocimiento falso y nadie se entera. Si una
  `pregunta` queda marcada `detencion`, vuelve el defecto que todo esto arregla: la cadena se
  detiene, el proyecto nunca llega al final, y su conocimiento queda incompleto para siempre
  (medido en el almacen del equipo: 168 unidades sin linaje, cero flujos, cero reglas).

LO QUE NO VERIFICA (honestidad de garantia, CORE §2.6)
  - No verifica que la clase asignada sea la CORRECTA. Que `map_review` sea una pregunta y no
    una detencion es juicio de diseno, no algo que un check pueda deducir.
  - No verifica que el orquestador se comporte como la clase dice: eso solo lo prueba una
    corrida del pipeline sobre un repo real.

USO
  python nexus/tools/check_gates.py
"""
import io
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SKILLS = ["nexus-inventory", "nexus-discover", "nexus-map", "nexus-extract",
          "nexus-audit", "nexus-registry"]
CLASES = {"pregunta", "detencion", "pregunta_o_detencion"}


def leer(ruta):
    try:
        return io.open(ruta, encoding="utf-8").read()
    except OSError:
        return None


def clases_de(texto):
    """Las clases declaradas bajo `gate_class:`, hasta la siguiente clave de nivel 0."""
    m = re.search(r"^gate_class:\s*$", texto, re.MULTILINE)
    if not m:
        return None
    resto = texto[m.end():]
    fin = re.search(r"^[a-zA-Z_]", resto, re.MULTILINE)
    bloque = resto[:fin.start()] if fin else resto
    return dict(re.findall(r"^\s+(\w+):\s*([a-z_]+)", bloque, re.MULTILINE))


def main():
    print("nexus check-gates - la clase de cada gate (B59)")
    fallos, total = [], 0

    for skill in SKILLS:
        ruta = os.path.join(RAIZ, "skills", skill, "SKILL.md")
        texto = leer(ruta)
        if texto is None:
            fallos.append("falta %s" % ruta)
            continue
        clases = clases_de(texto)
        if not clases:
            fallos.append("%s no declara `gate_class:`: el orquestador no sabe si sus pausas "
                          "se difieren o detienen" % skill)
            continue
        total += len(clases)
        for gate, clase in clases.items():
            if clase not in CLASES:
                fallos.append("%s: el gate `%s` declara la clase `%s`, que no existe. "
                              "Dominio: %s" % (skill, gate, clase, ", ".join(sorted(CLASES))))

    prep = leer(os.path.join(RAIZ, "skills", "nexus-prepare", "SKILL.md"))
    if prep is None:
        fallos.append("falta nexus-prepare")
    else:
        if "detenciones que paran" not in prep:
            fallos.append("nexus-prepare no tiene la tabla que consume las clases")
        if not re.search(r"^\*\*1\.0e", prep, re.MULTILINE):
            fallos.append("nexus-prepare no tiene el cuestionario de cierre (1.0e): sin el, "
                          "diferir una pregunta la haria desaparecer en vez de posponerla")

    core = leer(os.path.join(RAIZ, "nexus", "CORE.md"))
    if core is None:
        fallos.append("falta CORE.md")
    elif not re.search(r"^###\s+22\.6\s", core, re.MULTILINE):
        fallos.append("CORE no declara §22.6: es la fuente canonica de la distincion entre "
                      "pregunta y detencion")

    print("  gates clasificados: %d en %d skills" % (total, len(SKILLS)))
    for f in fallos:
        print("  [FALLA] %s" % f)
    print("  [NO VERIFICA] que la clase asignada sea la CORRECTA (es juicio de diseno), ni que "
          "el orquestador se comporte como dice: eso lo prueba una corrida real del pipeline")
    print("resultado: %s" % ("ROJO" if fallos else "VERDE"))
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
