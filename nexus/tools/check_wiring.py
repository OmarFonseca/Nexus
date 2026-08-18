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

    print(f"nexus check-wiring — {declarados} cableados declarados en {len(INSTALADORES)} instaladores "
          f"· settings: {settings_path.name}")
    for f in fallas:
        print(f"  [FALLA] {f}")
    for a in avisos:
        print(f"  [AVISO] {a}")
    print("  [NO VERIFICA] que el evento dispare — eso exige observacion con las "
          "precondiciones del hook satisfechas (ver docstring, leccion H-02)")
    if not fallas and not avisos:
        print("  [OK] W1 scripts existen · W2 todos cableados · W3 sin residuos huerfanos")
    print(f"resultado: {'ROJO' if fallas else 'VERDE'}")
    return 1 if fallas else 0

if __name__ == "__main__":
    sys.exit(main())
