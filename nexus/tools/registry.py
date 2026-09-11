#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""registry.py — alta y actualizacion de un proyecto en `registry_of_projects.yaml` SIN reescribir
el archivo: el texto que no es de ese proyecto queda byte a byte igual, comentarios incluidos.

POR QUE (MEJORAS T-29, medido dos veces): `nexus-inventory` cargaba el YAML, agregaba una entry y
volvia a serializar el archivo entero. Resultado: 409 lineas nuevas y 380 borradas para dar de
alta UN proyecto, y los 11 comentarios del registry (por que un duplicado se absorbio en otro,
que banco es ajeno y sin push...) a cero. Un registry es conocimiento versionado: se le anexa
o se le edita su bloque, no se le pasa por encima.

COMO
  alta        si el `project_id` no existe, anexa el bloque al final de `projects:`; si existe,
              actualiza (o agrega) SOLO las claves escalares que se le pasan, dentro del bloque
              de ese proyecto, y no toca ninguna otra linea del archivo.
  El bloque de un proyecto va desde su `  - project_id: X` hasta el siguiente `  - project_id:`
  (o el fin). La linea `last_updated:` del encabezado se actualiza en su lugar.
  Antes de reemplazar: el resultado se parsea con el cargador estricto (regla Q) y se comprueba
  que los comentarios del archivo sean los mismos que antes; si no, no se escribe.

uso:
  python registry.py alta --project-id <id> --repo-root <ruta> [--campo clave=valor ...]
                          [--registry <ruta>]     (default ~/.claude/nexus/registry_of_projects.yaml)
salida: JSON; 0 si escribio o no hacia falta, 1 si no pudo.
"""
import argparse
import datetime
import io
import json
import os
import re
import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validar_artefacto  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY = os.path.join(RAIZ, "registry_of_projects.yaml")
ENTRADA = re.compile(r"^  - project_id:\s*(\S+)\s*$")
ESCALAR = re.compile(r"^(    )([A-Za-z_][\w]*):(\s*)(.*)$")


def _valor(v):
    """Como lo escribiria una persona: strings con comillas si hace falta, numeros y booleanos tal cual."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    s = str(v)
    if re.match(r"^[A-Za-z0-9_./:-]+$", s) and not s.lower() in ("true", "false", "null", "yes", "no"):
        return s
    return json.dumps(s, ensure_ascii=False)


def comentarios(texto):
    """Solo el texto de cada comentario (de `#` al final), no la linea: al actualizar un valor con
    comentario de fin de linea, la linea cambia y el comentario tiene que seguir siendo el mismo."""
    out = []
    for l in texto.splitlines():
        m = re.search(r"(?:^|\s)#(.*)$", l)
        if m and not l.strip().startswith(("'", '"')):
            out.append(m.group(1))
    return out


def bloques(lineas):
    """[(project_id, inicio, fin)] con fin exclusivo, en orden de aparicion."""
    idx = [(m.group(1), i) for i, l in enumerate(lineas) if (m := ENTRADA.match(l))]
    out = []
    for n, (pid, ini) in enumerate(idx):
        fin = idx[n + 1][1] if n + 1 < len(idx) else len(lineas)
        out.append((pid, ini, fin))
    return out


def alta(ruta, project_id, repo_root, campos):
    texto = io.open(ruta, encoding="utf-8").read()
    salto = "\r\n" if "\r\n" in texto else "\n"
    lineas = texto.split(salto)
    if not any(l.startswith("projects:") for l in lineas):
        return {"ok": False, "error": "el registry no tiene la lista `projects:`"}
    hoy = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    campos = dict(campos)
    campos.setdefault("last_seen", hoy)
    existente = next((b for b in bloques(lineas) if b[0] == project_id), None)
    cambios = []
    if existente is None:
        # Una instalacion nueva deja `projects: []` (engine.py#REGISTRY_VACIO). Anexar el bloque
        # debajo daba YAML invalido y no se escribia: ninguna maquina nueva registraba nada.
        for i, l in enumerate(lineas):
            if re.match(r"^projects:\s*\[\s*\]\s*(#.*)?$", l):
                lineas[i] = re.sub(r"\[\s*\]\s*", "", l, count=1).rstrip()
                break
        campos.setdefault("registered_at", hoy)
        bloque = ["  - project_id: %s" % project_id, "    repo_root: %s" % _valor(repo_root)]
        bloque += ["    %s: %s" % (k, _valor(v)) for k, v in campos.items()]
        # Al final de la lista: despues del ultimo bloque, respetando las lineas en blanco finales.
        fin = len(lineas)
        while fin > 0 and lineas[fin - 1].strip() == "":
            fin -= 1
        lineas[fin:fin] = bloque
        cambios.append("alta")
    else:
        _, ini, fin = existente
        pendientes = dict(campos)
        if repo_root:
            pendientes["repo_root"] = repo_root
        for i in range(ini + 1, fin):
            m = ESCALAR.match(lineas[i])
            if m and m.group(2) in pendientes:
                k = m.group(2)
                resto = m.group(4)
                # Conservar el comentario de fin de linea si lo hay.
                com = ""
                mm = re.search(r"(\s+#.*)$", resto)
                if mm and not resto.strip().startswith(("'", '"')):
                    com = mm.group(1)
                lineas[i] = "%s%s:%s%s%s" % (m.group(1), k, m.group(3) or " ", _valor(pendientes[k]), com)
                cambios.append("actualizado:%s" % k)
                del pendientes[k]
        if pendientes:
            # Claves nuevas del proyecto: al final de su bloque, antes de una linea en blanco final.
            j = fin
            while j > ini + 1 and lineas[j - 1].strip() == "":
                j -= 1
            lineas[j:j] = ["    %s: %s" % (k, _valor(v)) for k, v in pendientes.items()]
            cambios += ["agregado:%s" % k for k in pendientes]
    for i, l in enumerate(lineas):
        if l.startswith("last_updated:"):
            lineas[i] = "last_updated: %s" % datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            break
    nuevo = salto.join(lineas)
    if comentarios(nuevo) != comentarios(texto):
        return {"ok": False, "error": "la edicion cambiaria los comentarios del registry; no se escribe (T-29)"}
    tmp = ruta + ".tmp"
    io.open(tmp, "w", encoding="utf-8", newline="").write(nuevo)
    v = validar_artefacto.validar(tmp, "registry_of_projects")
    if not v.get("ok"):
        os.remove(tmp)
        return {"ok": False, "error": "lo escrito no valida; no se reemplazo el registry", "detalle": v}
    os.replace(tmp, ruta)
    return {"ok": True, "archivo": ruta, "project_id": project_id, "cambios": cambios,
            "comentarios_conservados": len(comentarios(nuevo))}


def main():
    ap = argparse.ArgumentParser(description="alta/actualizacion de un proyecto en el registry sin reescribirlo")
    ap.add_argument("accion", choices=["alta"])
    ap.add_argument("--project-id", required=True)
    ap.add_argument("--repo-root", default=None)
    ap.add_argument("--campo", action="append", default=[], metavar="clave=valor")
    ap.add_argument("--registry", default=REGISTRY)
    a = ap.parse_args()
    campos = {}
    for c in a.campo:
        if "=" not in c:
            print(json.dumps({"ok": False, "error": "--campo espera clave=valor: %r" % c}))
            return 1
        k, v = c.split("=", 1)
        campos[k.strip()] = yaml.safe_load(v) if v.strip() else ""
    r = alta(a.registry, a.project_id, a.repo_root, campos)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0 if r.get("ok") else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
