#!/usr/bin/env python3
"""
NEXUS framework - render del parte-bug: YAML -> Markdown de presentacion.

POR QUE EXISTE
--------------
El parte-bug se ESCRIBE en YAML porque es lo unico que el gate puede validar
(procedencia_gate matchea `_parte-*.ya?ml`, check_procedencia carga con yaml.safe_load).
Pero lo que el architect aprueba no es un YAML: es un diagnostico que se lee de un
vistazo, con el arbol de causa raiz al frente.

Este script resuelve esa tension sin duplicar la fuente: **el YAML es el original, el
Markdown es una vista**. Editar el Markdown no cambia nada — no hay camino de vuelta, a
proposito. Un formato de presentacion que tambien es fuente termina divergiendo del que
se valida, y entonces el gate mide una cosa y el architect aprueba otra.

USO
---
    python render_parte_bug.py <parte.yaml>                # el parte entero
    python render_parte_bug.py <parte.yaml> --diagnostico  # solo §1-§7, lo que se aprueba

SALIDA
------
    Markdown por stdout. exit 0 · exit 2 si no se puede leer o parsear.
"""
import sys, os

SECCIONES = [
    ("s1_resumen", "§1 Resumen"),
    ("s2_ubicacion_causa_raiz", "§2 Ubicacion de la causa raiz"),
    ("s3_mapa_propagacion", "§3 Mapa de propagacion"),
    ("s4_matriz_impacto", "§4 Matriz de impacto"),
    ("s5_dependencias", "§5 Dependencias"),
    ("s6_radio_impacto", "§6 Radio de impacto"),
    ("s7_causa_raiz_vs_sintomas", "§7 Causa raiz vs sintomas"),
    ("s8_puntos_modificacion", "§8 Puntos de modificacion"),
    ("s9_regresion", "§9 Regresion"),
    ("s10_verificacion_propagacion", "§10 Verificacion de propagacion"),
    ("s11_conclusion", "§11 Conclusion"),
]
HASTA_DIAGNOSTICO = 7


def _proc(p, ind="  "):
    """Un bloque de procedencia se muestra ENTERO. Es el punto del formato: el lector ve
    el comando y su salida, no una afirmacion que le pide confianza."""
    if not isinstance(p, dict):
        return []
    L = ["%s- comando: `%s`" % (ind, p.get("comando") or "(vacio)")]
    salida = str(p.get("salida") or "")
    if salida.strip():
        L.append("%s  ```" % ind)
        L += ["%s  %s" % (ind, ln) for ln in salida.rstrip().splitlines()]
        L.append("%s  ```" % ind)
    else:
        marca = p.get("salida_vacia_declarada")
        L.append("%s  salida VACIA (declarada: %s · exit_code: %s)"
                 % (ind, "si" if marca is True else "NO", p.get("exit_code")))
    return L


def _valor(k, v, ind="  "):
    L = []
    if isinstance(v, dict):
        if "procedencia" in v:
            claim = {kk: vv for kk, vv in v.items()
                     if kk not in ("procedencia", "_clase")}
            resumen = " · ".join("%s: %s" % (kk, vv) for kk, vv in claim.items()
                                 if not isinstance(vv, (list, dict)))
            L.append("%s**%s**%s" % (ind, k, " — " + resumen if resumen else ""))
            for kk, vv in claim.items():
                if isinstance(vv, list) and vv:
                    L += ["%s  - %s" % (ind, x) for x in vv]
            L += _proc(v.get("procedencia"), ind + "  ")
        else:
            L.append("%s**%s**" % (ind, k))
            for kk, vv in v.items():
                if kk == "_clase":
                    continue
                L += _valor(kk, vv, ind + "  ")
    elif isinstance(v, list):
        if not v:
            return L
        if all(isinstance(x, dict) for x in v):
            cols = [c for c in v[0].keys() if c != "procedencia"]
            L.append("%s**%s**" % (ind, k))
            L.append("%s| %s |" % (ind, " | ".join(cols)))
            L.append("%s|%s|" % (ind, "|".join("---" for _ in cols)))
            for fila in v:
                L.append("%s| %s |" % (ind, " | ".join(
                    str(fila.get(c, "")).replace("\n", " ") for c in cols)))
                if isinstance(fila.get("procedencia"), dict):
                    L += _proc(fila["procedencia"], ind + "  ")
        else:
            L.append("%s**%s**" % (ind, k))
            L += ["%s  - %s" % (ind, x) for x in v]
    else:
        if v is None or str(v).strip() == "":
            return L
        txt = str(v)
        if "\n" in txt:
            L.append("%s**%s**" % (ind, k))
            L.append("%s```" % ind)
            L += ["%s%s" % (ind, ln) for ln in txt.rstrip().splitlines()]
            L.append("%s```" % ind)
        else:
            L.append("%s- %s: %s" % (ind, k, txt))
    return L


def render(pb, solo_diagnostico=False):
    L = ["# PARTE-BUG · %s" % (pb.get("bug_id") or "(sin id)"),
         "nivel: %s · puerta: %s" % (pb.get("nivel") or "?", pb.get("puerta") or "roto"),
         "alcance-evidencia: %s" % (pb.get("alcance_evidencia") or "(no declarado)"), ""]

    for i, (clave, titulo) in enumerate(SECCIONES, start=1):
        if solo_diagnostico and i > HASTA_DIAGNOSTICO:
            break
        sec = pb.get(clave)
        if not isinstance(sec, dict) or not sec:
            continue
        L.append("## %s" % titulo)
        for k, v in sec.items():
            if k == "_clase":
                continue
            L += _valor(k, v)
        L.append("")

    ap = pb.get("aprobacion_architect")
    if solo_diagnostico:
        L.append("---")
        L.append("**Aprobacion del architect:** %s" % (ap or "PENDIENTE — §8 no se escribe "
                 "ni se toca codigo hasta el visto bueno sobre §1-§7"))
    elif ap:
        L.append("**Aprobacion del architect:** %s" % ap)
    return "\n".join(L)


def main(argv):
    rutas = [a for a in argv if not a.startswith("--")]
    if not rutas:
        sys.stderr.write("uso: render_parte_bug.py <parte.yaml> [--diagnostico]\n")
        return 2
    try:
        import yaml
    except ImportError:
        sys.stderr.write("[render_parte_bug] PyYAML no disponible\n")
        return 2
    try:
        with open(rutas[0], encoding="utf-8") as fh:
            datos = yaml.safe_load(fh)
    except Exception as e:
        sys.stderr.write("[render_parte_bug] %s no se pudo leer: %s\n"
                         % (os.path.basename(rutas[0]), str(e)[:160]))
        return 2
    pb = (datos or {}).get("parte_bug")
    if not isinstance(pb, dict):
        sys.stderr.write("[render_parte_bug] no tiene raiz `parte_bug`\n")
        return 2
    out = render(pb, solo_diagnostico="--diagnostico" in argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
