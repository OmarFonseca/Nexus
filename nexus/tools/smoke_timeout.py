#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""smoke_timeout.py — prueba que el timeout del runner MATA EL ARBOL en esta maquina.

POR QUE ES UN SMOKE TEST DE INSTALACION Y NO UNA PRUEBA DE DESARROLLO
  El mecanismo depende del sistema operativo: `taskkill /F /T` en Windows, `killpg` en POSIX.
  Se escribio y se probo en Windows; en Linux y macOS es codigo que nadie ejecuto todavia en la
  maquina donde va a correr. Si ahi falla, el runner no acota nada: un verificador colgado deja
  procesos vivos y bloquea el arranque de las sesiones de esa persona.

  Por eso el instalador lo corre ANTES de cablear el hook de SessionStart y **aborta el cableado
  si falla**. Un mecanismo de contencion que no se probo en la maquina donde corre no es
  contencion: es una suposicion con nombre de funcion.

Que hace: lanza un proceso que crea un NIETO con `sleep 300`, le pone timeout de 5 s, y verifica
(1) que retorne en ~5 s y (2) que no quede ningun descendiente vivo.

Uso:  python nexus/tools/smoke_timeout.py [--verbose]
Exit: 0 el timeout contiene · 1 NO contiene (no cablear) · 2 no se pudo probar.
"""
import os
import subprocess
import sys
import tempfile
import time

MARCA = "NEXUS_SMOKE_TIMEOUT_HIJO"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

HIJO = (
    "import subprocess, sys, time\n"
    f"subprocess.Popen([sys.executable, '-c', \"import time; time.sleep(300)  # {MARCA}\"])\n"
    "time.sleep(300)\n"
)


def descendientes_vivos():
    """Cuenta procesos que llevan la marca. Excluye al propio consultor: en Windows el comando
    de consulta lleva la marca en SU linea de comandos y se contaria a si mismo."""
    try:
        if os.name == "nt":
            ps = ("Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'python.exe' -and "
                  f"$_.CommandLine -like '*{MARCA}*' }} | Select-Object -ExpandProperty ProcessId")
            r = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                               capture_output=True, text=True, timeout=90)
            return [x for x in r.stdout.split() if x.strip().isdigit()]
        r = subprocess.run(["ps", "-eo", "pid,args"], capture_output=True, text=True, timeout=60)
        return [l.split()[0] for l in r.stdout.splitlines()
                if MARCA in l and "ps -eo" not in l and "grep" not in l]
    except Exception:
        return []


def main():
    verbose = "--verbose" in sys.argv
    try:
        from verificador_runner import ejecutar
    except Exception as e:
        print(f"[smoke] no se pudo importar el runner: {e}")
        return 2

    with tempfile.TemporaryDirectory() as d:
        script = os.path.join(d, "hijo.py")
        with open(script, "w", encoding="utf-8") as fh:
            fh.write(HIJO)
        previos = len(descendientes_vivos())
        t0 = time.time()
        rc, _, seg, expiro = ejecutar(f'"{sys.executable}" "{script}"', d, 5)
        dur = time.time() - t0
        time.sleep(1)
        vivos = [p for p in descendientes_vivos()]
        sobran = len(vivos) - previos

    ok_tiempo = dur < 20
    ok_arbol = sobran <= 0
    if verbose or not (ok_tiempo and ok_arbol):
        print(f"[smoke] so={os.name} · retorno en {dur:.1f}s (esperado ~5) · "
              f"expiro={expiro} · descendientes vivos despues={sobran}")
    if ok_tiempo and ok_arbol:
        print("[smoke] OK — el timeout mata el arbol en esta maquina")
        return 0
    if not ok_tiempo:
        print(f"[smoke] FALLA — el timeout de 5s tardo {dur:.1f}s en devolver el control")
    if not ok_arbol:
        print(f"[smoke] FALLA — quedaron {sobran} procesos hijos vivos tras el timeout: {vivos}")
        for p in vivos:
            try:
                subprocess.run(["taskkill", "/F", "/PID", p] if os.name == "nt"
                               else ["kill", "-9", p], capture_output=True, timeout=30)
            except Exception:
                pass
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(f"[smoke] no se pudo probar: {e}")
        sys.exit(2)
