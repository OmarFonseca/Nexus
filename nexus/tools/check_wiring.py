#!/usr/bin/env python3
"""check_wiring.py — verifica que el mecanismo DECLARADO de los hooks sea el mecanismo
INSTALADO. Cierra (parcialmente) el punto ciego de nexus-health: sus 9 fases no miran
settings.json, cableado ni ejecucion, asi que ninguna verifica que lo que el framework
promete enforcar este realmente enchufado (framework_coupling B14: "mecanismo versionado
NO implica mecanismo activo").

QUE VERIFICA (mecanico, sin juicio):
  W1  todo script declarado en un WIRING existe en disco
  W2  todo (evento, script) declarado esta presente en settings.json de esta maquina
  W3  ningun script nuestro quedo HUERFANO en settings.json bajo un evento que ya no
      declara su WIRING (residuo de una migracion de evento — el bug B16)

QUE NO VERIFICA, Y POR QUE (honestidad de garantia, CORE §2.6):
  - Que el evento REALMENTE DISPARE. Eso no se deduce del cableado: exige observacion
    con las precondiciones del hook satisfechas. Leccion cara (H-02, 2026-08-18): se
    diagnostico un hook como "muerto 10 semanas" leyendo su contador congelado, cuando
    el hook salia temprano porque su contrato de tarea estaba inactivo. Un contador
    quieto NO prueba que el evento no dispare. Para probarlo: activar la precondicion
    y medir (asi se refuto el diagnostico).
  - Que el nombre del evento sea valido. No hay en el repo una lista canonica verificada
    de eventos del harness; inventar una arriesga rechazar cableados correctos. W3 cubre
    el dano real observado (residuos huerfanos) sin necesitar esa lista.

Uso: python nexus/tools/check_wiring.py [--settings <path>]
Exit: 0 sin fallas · 1 con fallas · 2 error de entorno.
"""
import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# Ventana minima antes de acusar a un hook de fantasma. N en SESIONES, no en dias: la sesion
# es la unidad de uso real, y un hook de SessionEnd puede tardar dias en un uso esporadico
# sin que eso signifique nada. 5 = cada evento del harness (startup/end/precompact) tuvo
# oportunidad razonable de ocurrir al menos una vez.
VENTANA_MINIMA = 5
INSTALADORES = [
    ROOT / "hooks" / "install" / "install.py",
    ROOT / "skills" / "nexus-anclaje" / "install" / "install.py",
]

def wiring_de(path):
    """Extrae el WIRING sin importar el modulo (no ejecutamos instaladores)."""
    try:
        arbol = ast.parse(path.read_text(encoding="utf-8"))
    except Exception as e:
        return None, f"no parsea: {e}"
    for nodo in arbol.body:
        if isinstance(nodo, ast.Assign):
            for t in nodo.targets:
                if isinstance(t, ast.Name) and t.id == "WIRING":
                    try:
                        return ast.literal_eval(nodo.value), None
                    except Exception as e:
                        return None, f"WIRING no es literal evaluable: {e}"
    return None, "no declara WIRING"

def dir_de_hooks(instalador):
    """hooks/install/install.py -> hooks/ ; <skill>/install/install.py -> <skill>/hooks/"""
    base = instalador.parent.parent
    return base if base.name == "hooks" else base / "hooks"

def main():
    argv = sys.argv[1:]
    settings_path = Path.home() / ".claude" / "settings.json"
    if "--settings" in argv:
        settings_path = Path(argv[argv.index("--settings") + 1]).expanduser().resolve()

    fallas, avisos, declarados = [], [], 0
    try:
        settings = json.loads(settings_path.read_text(encoding="utf-8")) if settings_path.is_file() else {}
    except Exception as e:
        print(f"[ERROR] settings.json no parsea ({e}) — no se puede verificar el cableado.")
        return 2
    hooks_cfg = settings.get("hooks", {})

    nuestros = set()
    for inst in INSTALADORES:
        if not inst.is_file():
            fallas.append(f"W1 instalador ausente: {inst.relative_to(ROOT)}")
            continue
        wiring, err = wiring_de(inst)
        if err:
            fallas.append(f"W1 {inst.relative_to(ROOT)}: {err}")
            continue
        hdir = dir_de_hooks(inst)
        for evento, _matcher, script, _timeout in wiring:
            declarados += 1
            nuestros.add(script)
            # W1 — el script existe
            if not (hdir / script).is_file():
                fallas.append(f"W1 {script}: declarado en {inst.relative_to(ROOT)} pero no existe en {hdir.relative_to(ROOT)}")
                continue
            # W2 — esta instalado en el evento declarado
            entradas = hooks_cfg.get(evento, [])
            presente = any(script in h.get("command", "")
                           for e in entradas for h in e.get("hooks", []))
            if not presente:
                avisos.append(f"W2 {script}: declarado para {evento} pero NO cableado en "
                              f"{settings_path.name} de esta maquina — correr el instalador "
                              f"({inst.relative_to(ROOT)})")

    # W3 — residuos huerfanos: script nuestro cableado bajo un evento que ya nadie declara
    declarado_por_evento = {}
    for inst in INSTALADORES:
        if not inst.is_file():
            continue
        wiring, err = wiring_de(inst)
        if not err:
            for evento, _m, script, _t in wiring:
                declarado_por_evento.setdefault(script, set()).add(evento)
    for evento, entradas in hooks_cfg.items():
        for e in entradas:
            for h in e.get("hooks", []):
                cmd = h.get("command", "")
                for script in nuestros:
                    if script in cmd and evento not in declarado_por_evento.get(script, set()):
                        fallas.append(f"W3 {script}: cableado en settings bajo '{evento}', que su "
                                      f"WIRING ya no declara (residuo de migracion de evento). "
                                      f"Declarado hoy en: {sorted(declarado_por_evento.get(script, []))}")

    # W4 — enforcement VIVO: ¿el mecanismo declarado tiene evidencia de haber corrido?
    # Cruza el WIRING contra .nexus/invocations.log (track PROPIOCEPCION).
    #
    # TRES estados, no dos — la leccion de H-02 hecha codigo. "No disparo" NO implica "no
    # corre": puede ser precondicion nunca dada. Y "sin eventos" tampoco implica muerto si el
    # script todavia no esta instrumentado. Confundir cualquiera de las dos produce un
    # ENFORCEMENT-FANTASMA falso — peor que no medir: un guard acusado en falso se desactiva
    # por frustracion, y eso deja 0% de enforcement.
    # resumen() y no leer(): incluye los agregados ya rotados a invocations_archive/. Con
    # solo el crudo, W4 perderia toda la historia en cada rotacion — y el gate de promocion
    # (>=2 violaciones, acumulables en semanas) quedaria sin base justo cuando empieza a servir.
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from evlog import resumen, sesiones_observadas
        agg = resumen(str(ROOT))
        ventana_sesiones = sesiones_observadas(str(ROOT))
    except Exception:
        agg = {}
        ventana_sesiones = 0
    por_actor = {}
    total_eventos = 0
    for (actor, _ev, outcome), n in agg.items():
        por_actor.setdefault(actor, []).extend([outcome] * n)
        total_eventos += n
    eventos = [1] * total_eventos   # solo se usa su cardinalidad en el reporte

    sin_instrumentar = []
    for inst in INSTALADORES:
        if not inst.is_file():
            continue
        wiring, err = wiring_de(inst)
        if err:
            continue
        hdir = dir_de_hooks(inst)
        for _ev, _m, script, _t in wiring:
            actor = script[:-3] if script.endswith(".py") else script
            try:
                instrumentado = "evlog" in (hdir / script).read_text(encoding="utf-8", errors="replace")
            except Exception:
                instrumentado = False
            outs = por_actor.get(actor, [])
            if not instrumentado:
                sin_instrumentar.append(script)
            elif not outs:
                # "Sin eventos" NO es fantasma todavia: puede ser que el evento del harness
                # aun no haya ocurrido desde que se instrumento (SessionStart ya paso,
                # SessionEnd no llego). Acusar aca reproduciria el error de H-02 en su
                # version automatizada — y un guard acusado en falso se desactiva.
                # Se necesita la dimension que falta: TIEMPO. Sin ventana suficiente, es aviso.
                if ventana_sesiones >= VENTANA_MINIMA:
                    fallas.append(f"W4 {script}: instrumentado y {ventana_sesiones} sesiones "
                                  f"despues sigue SIN NINGUN evento — candidato real a "
                                  f"ENFORCEMENT-FANTASMA")
                else:
                    avisos.append(f"W4 {script}: instrumentado, aun sin eventos "
                                  f"({ventana_sesiones}/{VENTANA_MINIMA} sesiones de ventana). "
                                  f"Su evento del harness puede no haber ocurrido todavia — "
                                  f"NO es hallazgo hasta cerrar la ventana")
            elif "fired" not in outs:
                avisos.append(f"W4 {script}: evaluado {len(outs)} veces, disparo 0 "
                              f"({dict((o, outs.count(o)) for o in set(outs))}). Puede ser sano "
                              f"(precondicion nunca dada) o umbral mal puesto — NO concluir 'muerto'")
    if sin_instrumentar:
        avisos.append(f"W4: {len(sin_instrumentar)} hooks SIN INSTRUMENTAR ({', '.join(sorted(sin_instrumentar))}) "
                      f"— su actividad no es medible todavia. NO es hallazgo de mecanismo muerto")

    print(f"nexus check-wiring — {declarados} cableados declarados en {len(INSTALADORES)} instaladores "
          f"· settings: {settings_path.name} · {len(eventos)} eventos en el log")
    for f in fallas:
        print(f"  [FALLA] {f}")
    for a in avisos:
        print(f"  [AVISO] {a}")
    if not eventos:
        print("  [NO VERIFICA] que el evento dispare — sin eventos en el log, W4 no puede "
              "distinguir 'no corre' de 'precondicion nunca dada' (leccion H-02)")
    if not fallas and not avisos:
        print("  [OK] W1 scripts existen · W2 todos cableados · W3 sin residuos huerfanos "
              "· W4 todos con actividad registrada")
    print(f"resultado: {'ROJO' if fallas else 'VERDE'}")
    return 1 if fallas else 0

if __name__ == "__main__":
    sys.exit(main())
