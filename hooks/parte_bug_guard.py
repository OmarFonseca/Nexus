#!/usr/bin/env python3
"""
NEXUS framework - guard de PARTE-BUG para la puerta «roto» (track exploracion)

Spec: nexus/SPEC-PARTE-BUG.md · puertas: nexus/GUIA-PUERTAS.md

QUE ATACA
---------
El estado peor de la entrega anterior: formulario perfecto con puerta abierta. El
parte-bug quedo construido y verificado, pero NADA OBLIGABA A ESCRIBIRLO — ilusion de
avance sin lazo cerrado, y el problema fundacional del arco (protocolo, no virtud) seguia
abierto justo en la puerta que mas importa.

POLITICA — AVISA, NO BLOQUEA
----------------------------
  puerta=roto + contrato activo + sin parte-bug valido -> AVISO (exit 0 + contexto)

No bloquea, y eso NO es timidez: hooks/PROMOTION.md exige >=2 avisos ignorados-y-dolidos
antes de promover a bloqueo. Un guard que estrena bloqueando lo primero que ve se desactiva
por friccion antes de haber probado su valor — y un guard desactivado enforza 0%.

POR QUE PreToolUse SI HOY SOLO AVISA
------------------------------------
Porque es donde va a terminar. Si naciera en PostToolUse, promoverlo a bloqueo exigiria
MIGRAR DE EVENTO, y esa migracion es exactamente la que deja residuos huerfanos en
settings.json — el bug B16 que W3 tuvo que aprender a cazar. El evento se elige por donde
termina el mecanismo, no por lo que hace en su primera version.

ANTI-RUIDO
----------
El EVENTO se emite siempre (es la metrica que decidira el bloqueo); el TEXTO del aviso se
muestra UNA VEZ por tarea. Un aviso en cada Edit es la forma mas rapida de que se lo ignore,
y "ignorado por ruidoso" contaminaria justamente la evidencia que el gate esta juntando.

Input : JSON por stdin (PreToolUse): {tool_name, tool_input, cwd, ...}
Output: exit 0 siempre. Con aviso: JSON con additionalContext.
"""
import sys, json, os, glob, subprocess, hashlib

_ACTOR = "parte_bug_guard"
EDIT_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
PUERTA_VIGILADA = "roto"
SELLO = "_parte_bug_aviso.json"


def _raiz_framework():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _ev(root, event, outcome, **detail):
    """Evento al log del framework. Fail-safe: si evlog falta, no-op."""
    try:
        tools = os.path.join(_raiz_framework(), "nexus", "tools")
        if tools not in sys.path:
            sys.path.insert(0, tools)
        from evlog import log
        return log(root, actor=_ACTOR, event=event, outcome=outcome,
                   detail=detail or None)
    except Exception:
        return False


def _contrato(cwd):
    """Sube desde cwd buscando el contrato. Devuelve (datos, root) o (None, None)."""
    d = os.path.abspath(cwd or os.getcwd())
    for _ in range(25):
        p = os.path.join(d, ".nexus", "_task_contract.json")
        if os.path.isfile(p):
            try:
                with open(p, encoding="utf-8") as f:
                    return json.load(f), d
            except Exception:
                return None, d
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
    return None, None


def _partes_bug(root):
    return sorted(glob.glob(os.path.join(root, ".nexus", "_parte-bug-*.yaml")))


def _valido(root, partes):
    """¿Hay al menos un parte-bug que PASE el check? Delegado, no reimplementado: el
    formato lo define check_procedencia y tener dos jueces del mismo artefacto es como se
    empieza a divergir."""
    check = os.path.join(_raiz_framework(), "nexus", "tools", "check_procedencia.py")
    if not os.path.isfile(check):
        return None                      # no verificable: distinto de invalido
    for p in partes:
        try:
            r = subprocess.run([sys.executable, check, "--json", p],
                               capture_output=True, timeout=30)
            payload = json.loads(r.stdout.decode("utf-8", "replace") or "{}")
            if payload.get("estado") == "limpio":
                return True
        except Exception:
            return None
    return False


def _ya_aviso(root, tarea):
    """Un aviso por tarea. El sello se ata al TEXTO de la tarea: cambiar de tarea vuelve a
    avisar, re-editar cien veces la misma no."""
    p = os.path.join(root, ".nexus", SELLO)
    firma = hashlib.sha1((tarea or "").encode("utf-8", "replace")).hexdigest()[:12]
    try:
        with open(p, encoding="utf-8") as f:
            if json.load(f).get("firma") == firma:
                return True
    except Exception:
        pass
    try:
        with open(p, "w", encoding="utf-8") as f:
            json.dump({"firma": firma}, f)
    except Exception:
        pass
    return False


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)

    if data.get("tool_name") not in EDIT_TOOLS:
        sys.exit(0)

    contrato, root = _contrato(data.get("cwd"))
    if not root:
        sys.exit(0)                      # fuera de un repo con .nexus/: nada que exigir
    if not contrato or not contrato.get("active"):
        _ev(root, "parte_bug_check", "precondition_absent", motivo="contrato_inactivo")
        sys.exit(0)

    puerta = str(contrato.get("puerta") or "").strip().lower()
    if puerta != PUERTA_VIGILADA:
        _ev(root, "parte_bug_check", "precondition_absent",
            motivo="puerta_%s" % (puerta or "no_declarada"))
        sys.exit(0)

    # Atadura parte<->tarea. Sin el campo `parte_bug`, el guard preguntaba "¿hay UN parte?"
    # cuando la pregunta es "¿hay un parte DE ESTO?": un parte valido de otro bug satisfacia
    # la tarea en curso. Medido 2026-08-24 — el parte del piloto 1 dejaba mudo al guard
    # durante el piloto 2. Lo escribe `nexus/tools/feed_scope.py` al alimentar el contrato.
    declarado = str(contrato.get("parte_bug") or "").strip()
    sin_atar = False
    if declarado:
        ruta = os.path.join(root, declarado.replace("/", os.sep))
        partes = [ruta] if os.path.isfile(ruta) else []
    else:
        partes = _partes_bug(root)
        sin_atar = bool(partes)   # hay partes, pero ninguno declarado como el de esta tarea

    estado = _valido(root, partes) if partes else False

    if estado is True:
        _ev(root, "parte_bug_check", "passed", partes=len(partes),
            atado=not sin_atar)
        sys.exit(0)
    if estado is None:
        _ev(root, "parte_bug_check", "error", motivo="check_no_ejecutable")
        sys.exit(0)

    # Condicion cumplida: se edita bajo puerta «roto» sin parte-bug valido.
    # El evento va SIEMPRE — es la metrica que decide la promocion a bloqueo.
    motivo = ("parte_declarado_ausente" if declarado and not partes
              else "sin_parte_bug" if not partes else "parte_bug_invalido")
    _ev(root, "parte_bug_check", "fired", motivo=motivo, politica="avisa",
        archivo=os.path.basename((data.get("tool_input") or {}).get("file_path") or ""))

    if _ya_aviso(root, contrato.get("task")):
        sys.exit(0)                      # ya se dijo en esta tarea; el evento igual quedo

    detalle = ("el contrato declara `parte_bug: %s` y ese archivo no existe" % declarado
               if declarado and not partes
               else "no hay `.nexus/_parte-bug-*.yaml`" if not partes
               else "el parte-bug existe pero no pasa check_procedencia")
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "additionalContext":
            "[parte_bug_guard] La tarea declara puerta «roto» y %s.\n"
            "  El testimonio localiza el bug; solo el barrido delimita la FAMILIA. Sin §6 "
            "se arregla la instancia y la clase queda viva.\n"
            "  Plantilla: skills/nexus-explorar/assets/_parte-bug.yaml -> "
            ".nexus/_parte-bug-<tarea>.yaml\n"
            "  Presentar el diagnostico: python nexus/tools/render_parte_bug.py <parte> "
            "--diagnostico\n"
            "  AVISO, no bloqueo: la edicion sigue. Se registra para decidir con datos si "
            "esto debe bloquear." % detalle}}))
    sys.exit(0)


if __name__ == "__main__":
    main()
