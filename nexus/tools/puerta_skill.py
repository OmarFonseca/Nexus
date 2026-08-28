#!/usr/bin/env python3
"""
NEXUS framework - resuelve la PUERTA de una skill desde el manifiesto.

POR QUE EXISTE
--------------
La puerta vivia en dos artefactos que nadie cruzaba: `skills.yaml` declara `puertas:` por
skill, y `_task_contract.json` declara `puerta:` por tarea. Mismo vocabulario, ninguna
relacion. El agente que anclaba una tarea de `nexus-fix` tenia que ACORDARSE de escribir
`roto` — y acordarse es exactamente lo que el framework no le confia a nadie.

Esto no agrega un mecanismo: agrega una LECTURA al anclaje, que ya escribia el contrato.
La consecuencia util es que una skill NUEVA de puerta `roto` queda vigilada por
`parte_bug_guard` **sin cablear nada**: su puerta sale del manifiesto, no de una lista.

USO
---
    python puerta_skill.py nexus-fix              # -> roto
    python puerta_skill.py nexus-design --json    # -> {"skill":..., "puertas":[...]}
    python puerta_skill.py --listar roto          # todas las skills de esa puerta

SALIDA
------
    exit 0 = resuelta · 1 = skill sin puerta declarada o inexistente · 2 = manifiesto ilegible
"""
import sys, os, json

PUERTAS_VALIDAS = ("roto", "construir", "entender", "revisar")


def _manifiesto():
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "skills.yaml")


def cargar():
    try:
        import yaml
    except ImportError:
        return None, "PyYAML no disponible"
    p = _manifiesto()
    if not os.path.isfile(p):
        return None, "no existe %s" % p
    try:
        with open(p, encoding="utf-8") as fh:
            d = yaml.safe_load(fh) or {}
    except Exception as e:
        return None, "no parsea: %s" % str(e)[:120]
    sk = d.get("skills")
    if isinstance(sk, dict):
        sk = [dict(v, id=k) for k, v in sk.items()]
    return (sk or []), None


def puertas_de(skill):
    """Puertas declaradas de una skill. Lista vacia = no declara (no es error del lector)."""
    items, err = cargar()
    if err:
        return None, err
    for s in items:
        if str(s.get("id") or "").strip() == str(skill).strip():
            return [str(p).strip().lower() for p in (s.get("puertas") or [])], None
    return [], None


def main(argv):
    if not argv:
        sys.stderr.write("uso: puerta_skill.py <skill> [--json] | --listar <puerta>\n")
        return 2

    if argv[0] == "--listar":
        if len(argv) < 2 or argv[1].lower() not in PUERTAS_VALIDAS:
            sys.stderr.write("--listar exige una puerta de: %s\n" % " | ".join(PUERTAS_VALIDAS))
            return 2
        items, err = cargar()
        if err:
            sys.stderr.write("[puerta_skill] %s\n" % err)
            return 2
        objetivo = argv[1].lower()
        hall = [s.get("id") for s in items
                if objetivo in [str(p).strip().lower() for p in (s.get("puertas") or [])]]
        for h in sorted(x for x in hall if x):
            print(h)
        return 0

    skill = argv[0]
    ps, err = puertas_de(skill)
    if err:
        sys.stderr.write("[puerta_skill] %s\n" % err)
        return 2
    if not ps:
        sys.stderr.write("[puerta_skill] `%s` no declara `puertas:` en el manifiesto (o no "
                         "existe). El contrato NO se puebla solo: declarar la puerta a mano y "
                         "revisar si esa skill deberia declararla.\n" % skill)
        return 1

    if "--json" in argv:
        print(json.dumps({"skill": skill, "puertas": ps, "puerta_contrato": ps[0]},
                         ensure_ascii=False))
        return 0
    # Una skill puede declarar varias (nexus-rule-validator: construir + revisar). El contrato
    # lleva UNA: se toma la primera y se AVISA, en vez de elegir en silencio.
    if len(ps) > 1:
        sys.stderr.write("[puerta_skill] `%s` declara %d puertas (%s). El contrato lleva una: "
                         "se usa la primera. Si la tarea es de otra, declararla a mano.\n"
                         % (skill, len(ps), ", ".join(ps)))
    print(ps[0])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
