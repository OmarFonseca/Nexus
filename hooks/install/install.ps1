# NEXUS framework — instalador del cableado de hooks de framework (wrapper Windows).
# Corre el merge real en Python (install.py). Re-correr es seguro (idempotente).
#   Instalar:    .\install.ps1
#   Desinstalar: .\install.ps1 --uninstall
#   Dry-run:     .\install.ps1 --dry-run
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
python "$here\install.py" @args
