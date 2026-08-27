import subprocess, sys, time
# lanza un NIETO que duerme mucho, con marcador unico para poder buscarlo despues
subprocess.Popen([sys.executable, "-c", "import time;time.sleep(300)  # MARCA_RUNNER_TEST"])
time.sleep(300)
