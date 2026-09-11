#!/usr/bin/env python3
"""bitacora.py — persiste lo que el pipeline dice y calcula cuanto lleva.

POR QUE EXISTE (T-25, pedido tras la primera instalacion real del equipo, 2026-09-02)
  Cada skill rinde su Tarjeta en la terminal y nada la guardaba: lo que NEXUS observo sobre el
  repo a mitad del analisis se perdia con el scroll. Y el avance del pipeline solo se veia
  abriendo el plan. Berenice lo dijo: no se puede estar atento a todo el flujo, y ver el
  progreso descansa.

DOS COSAS, Y SOLO ESAS
  append   anexa una Tarjeta (o cualquier observacion) a <repo>/.nexus/bitacora.md, con
           fecha, skill, outcome y run_id. Es CONOCIMIENTO del proyecto: se versiona y viaja
           con el repo (regla del .gitignore de NEXUS). Un `.nexus/_bitacora` con guion bajo
           seria estado de sesion y se ignoraria: por eso no lleva guion bajo.
  avance   lee <repo>/.nexus/_state.yaml#pipeline y devuelve "etapa N de 6 · nn%", calculado
           de los `status` que las skills ya escriben. No se escribe ningun porcentaje a mano
           (misma doctrina que progreso.py): si el estado no lo dice, no suma.

QUE NO HACE
  No juzga si una Tarjeta esta bien. No decide que es "hecho": lo lee del estado. No borra
  nada de la bitacora: es un registro que solo crece, y si algun dia estorba se rota, no se
  edita.

USO
  python nexus/tools/bitacora.py avance [--repo <ruta>] [--json]
  python nexus/tools/bitacora.py append --skill nexus-map --outcome done --run-id map-... \\
                                        [--texto "<la Tarjeta>" | --archivo <ruta> | - (stdin)]
"""
import argparse
import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validar_artefacto  # noqa: E402

ETAPAS = ["inventory", "discover", "map", "extract", "audit", "registry"]
# Lo que cada skill del pipeline escribe en .nexus/. `append` corre el validador sobre esto y
# agrega la fila `artifact_validates_mech` el mismo: medido el 2026-09-06 (VER-spring_petclinic-002),
# 0 de 5 Tarjetas persistidas la traian aunque el validador habia corrido 10 veces en la corrida.
# La fila que se le pide recordar al modelo se cumple a veces; la que calcula la herramienta, siempre.
ARTEFACTOS_POR_SKILL = {
    "nexus-inventory": ["inventory.yaml", "coverage_ledger.yaml"],
    "nexus-discover": ["project.yaml", "architecture.yaml", "project_profile.yaml"],
    "nexus-map": ["operational_map.yaml"],
    "nexus-extract": ["flows.yaml"],
    "nexus-audit": ["audit.yaml"],
}
ETAPA_DE_SKILL = {"nexus-" + e: i + 1 for i, e in enumerate(ETAPAS)}
# El nombre que ve una persona. Los nombres de skill NO cambian: esto es la capa de lectura,
# y la usan el parte de la corrida, el atlas y NEXUS Desktop. Fijados por el architect el
# 2026-09-02 (D10) tras la primera prueba con alguien del equipo, que no podia decir en que
# paso iba el pipeline. Si se agrega una etapa, va aca tambien (fila B56 del manifiesto).
NOMBRES = {"inventory": "Inventario", "discover": "Identidad", "map": "Mapa",
           "extract": "Flujos", "audit": "Auditoría", "registry": "Registro"}
# `dormant` y `skipped` no corren a proposito: el registro esta dormido por defecto (nexus-registry,
# «estado correcto, no falla»). Contarlos como pendientes dejaba al 83 % 12 de 32 proyectos con el
# pipeline completo (2026-09-11). La app cuenta igual (derivacion.rs#HECHO, fila B86).
NO_CORRE = {"dormant", "skipped"}
HECHO = {"done", "approved", "promoted", "review_pending", "done_corrupted"} | NO_CORRE


def _repo(ruta=None):
    r = os.path.abspath(ruta or os.getcwd())
    while True:
        if os.path.isdir(os.path.join(r, ".nexus")):
            return r
        p = os.path.dirname(r)
        if p == r:
            return os.path.abspath(ruta or os.getcwd())
        r = p


def _leer_state(repo):
    ruta = os.path.join(repo, ".nexus", "_state.yaml")
    if not os.path.isfile(ruta):
        return None
    try:
        import yaml
        return yaml.safe_load(open(ruta, encoding="utf-8")) or {}
    except Exception:
        # sin PyYAML: lectura minima de `pipeline:` por regex, suficiente para los status
        txt = open(ruta, encoding="utf-8", errors="replace").read()
        pipeline = {}
        for et in ETAPAS:
            m = re.search(rf"^\s{{2}}{et}:\s*\n((?:\s{{4,}}.*\n?)+)", txt, re.M)
            if m:
                st = re.search(r"^\s+status:\s*([\w-]+)", m.group(1), re.M)
                pipeline[et] = {"status": st.group(1) if st else None}
        return {"pipeline": pipeline}


def avance(repo=None):
    repo = _repo(repo)
    st = _leer_state(repo)
    if not st:
        return {"ok": False, "repo": repo, "motivo": "sin .nexus/_state.yaml: el pipeline no ha corrido"}
    pipeline = st.get("pipeline") or {}
    etapas = []
    hechas = 0
    for et in ETAPAS:
        e = pipeline.get(et) or {}
        status = e.get("status") if isinstance(e, dict) else None
        ok = status in HECHO
        hechas += 1 if ok else 0
        etapas.append({"etapa": et, "nombre": NOMBRES.get(et, et),
                       "status": status or "pendiente", "hecha": ok})
    # "actual" = la primera no hecha; si todas estan hechas, la ultima
    actual = next((i + 1 for i, e in enumerate(etapas) if not e["hecha"]), len(ETAPAS))
    pct = round(100 * hechas / len(ETAPAS))
    nombre_actual = etapas[actual - 1]["nombre"] if 0 < actual <= len(etapas) else "?"
    linea = f"pipeline: {nombre_actual}, etapa {actual} de {len(ETAPAS)} · {pct}% · " + " ".join(
        ("[-]" if e["status"] in NO_CORRE else "[x]" if e["hecha"] else "[ ]") + e["nombre"] for e in etapas)
    return {"ok": True, "repo": repo, "hechas": hechas, "total": len(ETAPAS), "actual": actual,
            "porcentaje": pct, "etapas": etapas, "linea": linea}


def append(repo, skill, outcome, run_id, texto):
    repo = _repo(repo)
    d = os.path.join(repo, ".nexus")
    if not os.path.isdir(d):
        return {"ok": False, "motivo": f"no hay .nexus/ en {repo}"}
    ruta = os.path.join(d, "bitacora.md")
    nuevo = not os.path.isfile(ruta)
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    av = avance(repo)
    fila, validos, total, fallas = fila_validador(d, skill)
    tarde = anexada_tarde(skill, av)
    cuerpo = (texto or "").rstrip()
    if fila:
        # Al FINAL del cuerpo: `derivacion.rs#cerrar` toma las secciones 1 y 2 como resumen y
        # pega lo que sigue a la ultima seccion; una linea antepuesta desplazaria el resumen (B57).
        cuerpo = (cuerpo + "\n" if cuerpo else "") + fila
    bloque = [
        "",
        f"## {ts} · {skill} · {outcome}" + (f" · {run_id}" if run_id else ""),
        "",
        (av["linea"] if av.get("ok") else ""),
    ]
    if tarde:
        bloque.append(tarde)
    bloque += ["", "```", cuerpo, "```", ""]
    with open(ruta, "a", encoding="utf-8", errors="replace") as f:
        if nuevo:
            f.write("# Bitácora de NEXUS en este proyecto\n\n"
                    "Cada entrada es la Tarjeta que una skill rindió al terminar, con el avance del pipeline en\n"
                    "ese momento. Solo crece. Es conocimiento del proyecto y se versiona.\n")
        f.write("\n".join(bloque))
    try:
        registro = asegurar_registro(repo, skill)
    except Exception as e:  # la bitacora registra, no bloquea: un alta que falla se reporta
        registro = {"ok": False, "motivo": "el alta fallo: %r" % e}
    return {"ok": True, "archivo": ruta, "nuevo": nuevo, "avance": av.get("linea"),
            "validador": {"fila": fila, "validos": validos, "total": total, "fallas": fallas},
            "anexada_tarde": tarde, "registro": registro}


# NEXUS Desktop solo ve los repos que estan en `registry_of_projects.yaml`, y hasta el 2026-09-10
# el unico alta era el paso P.6 de nexus-inventory, que ejecuta el modelo: en la maquina del
# architect se lo salto en 13 de 37 repos con el pipeline completo. `append` corre al cerrar las
# 24 skills que producen conocimiento (B75), asi que el alta hecha aqui ya no depende de nadie.
def _ruta_registry():
    base = os.environ.get("NEXUS_CLAUDE_DIR")
    if base:
        return os.path.join(base, "nexus", "registry_of_projects.yaml")
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "registry_of_projects.yaml")


def _misma_ruta(a, b):
    n = lambda r: os.path.normcase(os.path.abspath(r)).replace("\\", "/").rstrip("/")
    return bool(a) and bool(b) and n(a) == n(b)


def _project_id(repo):
    """El de `_state.yaml` si es valido; si no, el nombre de la carpeta como lo sanea P.6."""
    pid = (_leer_state(repo) or {}).get("project_id")
    if isinstance(pid, str) and re.match(r"^[a-z0-9_]{3,50}$", pid):
        return pid
    base = re.sub(r"[^a-z0-9_]+", "_", os.path.basename(os.path.abspath(repo)).lower()).strip("_")[:50]
    return base if len(base) >= 3 else None


def _con_candado(ruta_lock, hacer):
    """El candado global de P.6 (CORE §13): ausente -> se toma; ajeno de menos de 2 h -> se espera
    un poco; mas viejo -> se toma. Sin candado no se escribe: el alta se reintenta en la proxima."""
    import time
    for _ in range(4):
        try:
            fd = os.open(ruta_lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            try:
                viejo = time.time() - os.path.getmtime(ruta_lock) >= 7200
            except OSError:
                continue
            if viejo:
                try:
                    os.remove(ruta_lock)
                except OSError:
                    pass
                continue
            time.sleep(0.5)
            continue
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        try:
            return hacer()
        finally:
            try:
                os.remove(ruta_lock)
            except OSError:
                pass
    return {"ok": False, "motivo": "registry_global_lock_contended: otra sesion tiene el registro; "
                                   "se reintenta al anexar la proxima Tarjeta"}


def asegurar_registro(repo=None, skill=None):
    """Da de alta el repo en el registro de proyectos si falta, con `registry.py alta`.

    Tres casos no son un alta: el repo ya esta (por `repo_root` o como clon declarado); su
    `project_id` ya esta registrado en OTRA ruta que sigue viva, y entonces es un clon y no se
    toca (los clones de asistente-voz comparten `adv`: un alta moveria el proyecto principal);
    o su `project_id` esta registrado en una ruta que ya no existe, y entonces se corrige la ruta.
    """
    repo = _repo(repo)
    if not any(os.path.isfile(os.path.join(repo, ".nexus", n)) for n in ("_state.yaml", "inventory.yaml")):
        return {"ok": False, "motivo": "sin conocimiento de NEXUS en %s" % repo}
    ruta = _ruta_registry()
    if not os.path.isfile(ruta):
        if not os.path.isdir(os.path.dirname(ruta)):
            return {"ok": False, "motivo": "no hay instalacion de NEXUS en %s" % os.path.dirname(ruta)}
        # La misma forma que deja el motor en una instalacion nueva (engine.py#REGISTRY_VACIO).
        with open(ruta, "w", encoding="utf-8", newline="\n") as f:
            f.write("schema_version: 1\nartifact_type: registry_of_projects\nlast_updated: %s\nprojects: []\n"
                    % datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    import registry as _registry

    def hacer():
        import yaml
        datos = yaml.safe_load(open(ruta, encoding="utf-8")) or {}
        proyectos = [p for p in (datos.get("projects") or []) if isinstance(p, dict)]
        for p in proyectos:
            if any(_misma_ruta(r, repo) for r in [p.get("repo_root")] + list(p.get("otros_clones_locales") or [])):
                return {"ok": True, "accion": "ya_registrado", "project_id": p.get("project_id")}
        pid = _project_id(repo)
        if not pid:
            return {"ok": False, "motivo": "no se pudo derivar un project_id valido de %s" % repo}
        campos = {"last_nexus_action": skill} if skill else {}
        mismo = next((p for p in proyectos if p.get("project_id") == pid), None)
        if mismo is not None:
            otra = mismo.get("repo_root") or ""
            if otra and os.path.isdir(os.path.join(otra, ".nexus")):
                return {"ok": True, "accion": "clon_no_registrado", "project_id": pid,
                        "motivo": "`%s` ya esta registrado en %s; este repo es un clon y NEXUS Desktop "
                                  "muestra el otro" % (pid, otra)}
            r = _registry.alta(ruta, pid, repo.replace("\\", "/"), campos)
            r.update(accion="ruta_actualizada", antes=otra)
            return r
        r = _registry.alta(ruta, pid, repo.replace("\\", "/"), campos)
        r["accion"] = "alta"
        return r

    return _con_candado(os.path.join(os.path.dirname(ruta), ".registry.lock"), hacer)


def fila_validador(carpeta_nexus, skill):
    """(fila, validos, total, fallas) para los artefactos que la skill escribe. Sin artefactos
    conocidos para esa skill: (None, 0, 0, [])."""
    nombres = ARTEFACTOS_POR_SKILL.get(skill)
    if not nombres:
        return None, 0, 0, []
    presentes = [n for n in nombres if os.path.isfile(os.path.join(carpeta_nexus, n))]
    if not presentes:
        return f"artifact_validates_mech  validar_artefacto.py -> sin artefacto en .nexus/ ({', '.join(nombres)})", 0, 0, nombres
    fallas = []
    for n in presentes:
        r = validar_artefacto.validar(os.path.join(carpeta_nexus, n), n[:-5])
        if not r.get("ok"):
            fallas.append("%s: %s" % (n, (r.get("detalle") or r.get("error") or "")[:120]))
    rc = 1 if fallas else 0
    fila = f"artifact_validates_mech  validar_artefacto.py -> {rc} ({len(presentes) - len(fallas)}/{len(presentes)} artefactos)"
    if fallas:
        fila += "  " + " | ".join(fallas)
    return fila, len(presentes) - len(fallas), len(presentes), fallas


def anexada_tarde(skill, av):
    """La entrada de una skill que llega cuando el pipeline ya va mas de una etapa adelante. Sin
    esto, 7 entradas escritas en lote al final parecen cumplimiento (medido el 2026-09-06)."""
    etapa = ETAPA_DE_SKILL.get(skill)
    if not etapa or not av.get("ok"):
        return None
    if av["actual"] > etapa + 1 or (av["hechas"] == av["total"] and etapa < av["total"]):
        return (f"anexada_tarde: la skill es la etapa {etapa} de {av['total']} y el pipeline ya iba en "
                f"la {av['actual']} al escribirse")
    return None


def main():
    ap = argparse.ArgumentParser(description="Bitácora y avance del pipeline de NEXUS")
    ap.add_argument("accion", choices=["avance", "append", "registrar"])
    ap.add_argument("--repo")
    ap.add_argument("--skill")
    ap.add_argument("--outcome", default="done")
    ap.add_argument("--run-id", default="")
    ap.add_argument("--texto")
    ap.add_argument("--archivo")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if a.accion == "avance":
        r = avance(a.repo)
        print(json.dumps(r, ensure_ascii=False, indent=2) if a.json else (r.get("linea") or r.get("motivo")))
        return 0 if r.get("ok") else 1

    if a.accion == "registrar":
        r = asegurar_registro(a.repo)
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return 0 if r.get("ok") else 1

    if not a.skill:
        print("append: falta --skill", file=sys.stderr)
        return 2
    texto = a.texto
    if a.archivo and a.archivo != "-":
        texto = open(a.archivo, encoding="utf-8", errors="replace").read()
    elif a.archivo == "-" or (texto is None and not sys.stdin.isatty()):
        # Bytes, no texto: la consola de Windows entrega la Tarjeta (con sus bordes) en cp1252
        # con sustitutos, y escribirlos como utf-8 revienta. Medido al probar el primer append.
        texto = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    r = append(a.repo, a.skill, a.outcome, a.run_id, texto or "")
    if a.json:
        print(json.dumps(r, ensure_ascii=False))
    elif r.get("ok"):
        print(f"[bitacora] {r['archivo']} · {r.get('avance') or ''}")
        if r.get("validador", {}).get("fila"):
            print("[bitacora] " + r["validador"]["fila"])
        if r.get("anexada_tarde"):
            print("[bitacora] " + r["anexada_tarde"])
        reg = r.get("registro") or {}
        if reg.get("accion") in ("alta", "ruta_actualizada"):
            print("[bitacora] NEXUS Desktop ya ve este proyecto: %s en el registro (%s)"
                  % (reg.get("project_id"), reg["accion"]))
        elif not reg.get("ok") or reg.get("accion") == "clon_no_registrado":
            print("[bitacora] AVISO NEXUS Desktop no vera este proyecto: %s" % (reg.get("motivo") or reg.get("error")))
    else:
        print(f"[bitacora] {r.get('motivo')}")
    if not r.get("ok"):
        return 1
    # Escribe siempre y avisa despues: la bitacora registra, no bloquea (fase C sobre gates).
    return 1 if r.get("validador", {}).get("fallas") else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
