#!/usr/bin/env python3
"""
NEXUS framework - ALIMENTADOR: §8 del parte-bug -> `scope_in` del contrato de anclaje.

QUE ES Y QUE NO ES
------------------
NO es un enforcement nuevo. `scope_guard` ya bloquea fuera-de-scope, esta cableado y vivo.
Lo que faltaba era la ENTRADA: que el §8 aprobado ENCIENDA el contrato. Construir un segundo
guard "post-diff" habria sido el B10 que el veredicto extension-no-paralela prohibe — dos
mecanismos compitiendo por la misma responsabilidad, divergiendo en el primer cambio.

Con esto el lazo se cierra sin piezas nuevas de enforcement:

    aviso al editar sin parte  (parte_bug_guard)
      -> parte-bug             (plantilla + check_procedencia)
      -> aprobacion            (aprobacion_architect en el parte)
      -> ESTE FEEDER           (§8 -> scope_in, enciende el contrato)
      -> scope_guard acota el diff a §8   (enforcement que YA existia)

DOS PRECONDICIONES, Y NINGUNA ES NEGOCIABLE
-------------------------------------------
1. El parte PASA check_procedencia. Alimentar desde un parte invalido seria darle autoridad
   de scope a un documento que no probo sus afirmaciones.
2. El parte tiene `aprobacion_architect`. §8 es la fase PLAN, y el plan se ejecuta despues
   del visto bueno sobre §1-§7 — alimentar sin aprobacion saltearia la puerta que el formato
   existe para poner.

ATADURA PARTE<->TAREA
---------------------
El contrato gana `parte_bug` con la ruta. Sin ese campo, `parte_bug_guard` buscaba CUALQUIER
`_parte-bug-*.yaml` valido: el parte de un bug satisfacia la tarea de otro. El guard
preguntaba "¿hay un parte?" cuando la pregunta es "¿hay un parte DE ESTO?".

USO
---
    python feed_scope.py <parte.yaml> [--repo <dir>] [--dry-run]

SALIDA
------
    exit 0 = contrato encendido (o dry-run OK) · 1 = precondicion no cumplida · 2 = error
"""
import sys, os, json, subprocess

CAMPOS_PRESERVADOS = ("scope_out", "bash_write_policy")
ESCOTILLA = ".nexus/*"      # sin esto no se puede editar el propio contrato ni el parte


def valida(parte):
    """El parte pasa el check. Se delega, no se reimplementa: el formato lo define
    check_procedencia y dos jueces del mismo artefacto divergen al primer cambio."""
    # Mismo directorio, sin subir y volver a bajar: el patron `dirname(dirname(...))` que usan
    # los hooks vale desde hooks/, no desde nexus/tools/ — copiarlo aqui daba nexus/nexus/.
    check = os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_procedencia.py")
    if not os.path.isfile(check):
        return None, "check_procedencia no esta en el repo"
    try:
        r = subprocess.run([sys.executable, check, "--json", parte],
                           capture_output=True, timeout=30)
        payload = json.loads(r.stdout.decode("utf-8", "replace") or "{}")
    except Exception as e:
        return None, "no se pudo verificar: %s" % str(e)[:120]
    if payload.get("estado") == "limpio":
        return True, None
    return False, "; ".join(payload.get("fallas") or [payload.get("detalle") or "invalido"])[:300]


def archivos_de_s8(pb):
    """Los `archivo` de §8. Se ignoran los puntos que declaran NO tocarse: un punto que dice
    'no se toca' no debe abrir scope — seria lo contrario de lo que declara."""
    s8 = pb.get("s8_puntos_modificacion") or {}
    out, omitidos = [], []
    for p in (s8.get("puntos") or []):
        if not isinstance(p, dict):
            continue
        a = (p.get("archivo") or "").strip()
        if not a:
            continue
        cambio = (p.get("cambio") or "").upper()
        if "NO SE TOCA" in cambio or "NO_SE_TOCA" in cambio:
            omitidos.append(a)
            continue
        out.append(a)
    return out, omitidos


def main(argv):
    rutas = [a for a in argv if not a.startswith("--")]
    if not rutas:
        sys.stderr.write("uso: feed_scope.py <parte.yaml> [--repo <dir>] [--dry-run]\n")
        return 2
    parte = os.path.abspath(rutas[0])
    repo = os.path.abspath(rutas[1]) if len(rutas) > 1 and "--repo" in argv else None
    if not repo:
        d = os.path.dirname(parte)
        repo = os.path.dirname(d) if os.path.basename(d) == ".nexus" else os.getcwd()

    try:
        import yaml
        with open(parte, encoding="utf-8") as fh:
            pb = (yaml.safe_load(fh) or {}).get("parte_bug")
    except ImportError:
        sys.stderr.write("[feed_scope] PyYAML no disponible\n")
        return 2
    except Exception as e:
        sys.stderr.write("[feed_scope] %s no se pudo leer: %s\n" % (os.path.basename(parte), str(e)[:160]))
        return 2
    if not isinstance(pb, dict):
        sys.stderr.write("[feed_scope] no tiene raiz `parte_bug`\n")
        return 2

    ok, detalle = valida(parte)
    if ok is None:
        sys.stderr.write("[feed_scope] NO VERIFICABLE: %s\n" % detalle)
        return 2
    if not ok:
        sys.stderr.write("[feed_scope] el parte NO pasa check_procedencia — no se alimenta.\n"
                         "  %s\n" % detalle)
        return 1

    if not pb.get("aprobacion_architect"):
        sys.stderr.write("[feed_scope] el parte no tiene `aprobacion_architect`. §8 es la fase\n"
                         "  PLAN: se ejecuta despues del visto bueno sobre §1-§7. No se alimenta.\n")
        return 1

    archivos, omitidos = archivos_de_s8(pb)
    if not archivos:
        sys.stderr.write("[feed_scope] §8 no declara archivos que tocar — nada que alimentar.\n")
        return 1

    cpath = os.path.join(repo, ".nexus", "_task_contract.json")
    previo = {}
    try:
        with open(cpath, encoding="utf-8") as f:
            previo = json.load(f)
    except Exception:
        pass

    contrato = {
        "active": True,
        "puerta": str(pb.get("puerta") or "roto").strip().lower(),
        "parte_bug": os.path.relpath(parte, repo).replace("\\", "/"),
        "task": "%s — %s" % (pb.get("bug_id") or "?",
                             (pb.get("s1_resumen") or {}).get("problema") or ""),
        "criterio": "el diff queda contenido en §8 del parte; §10 cierra la familia",
        "scope_in": sorted(set(archivos + [ESCOTILLA])),
        "archivos_tocados": [],
    }
    for k in CAMPOS_PRESERVADOS:
        if k in previo:
            contrato[k] = previo[k]
    contrato.setdefault("scope_out", [])

    print("[feed_scope] parte : %s" % os.path.basename(parte))
    print("             §8    : %d archivo(s) -> scope_in" % len(archivos))
    for a in archivos:
        print("               + %s" % a)
    for a in omitidos:
        print("               - %s  (declara NO tocarse: no abre scope)" % a)
    print("             escotilla: %s" % ESCOTILLA)

    if "--dry-run" in argv:
        print("[feed_scope] dry-run: el contrato NO se escribio.")
        return 0

    try:
        os.makedirs(os.path.dirname(cpath), exist_ok=True)
        with open(cpath, "w", encoding="utf-8") as f:
            json.dump(contrato, f, ensure_ascii=False, indent=2)
    except Exception as e:
        sys.stderr.write("[feed_scope] no se pudo escribir el contrato: %s\n" % str(e)[:160])
        return 2

    print("[feed_scope] contrato ENCENDIDO. scope_guard ya acota el diff a §8.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
