#!/usr/bin/env bash
# NEXUS framework — instalador del cableado de hooks de framework (wrapper Unix/macOS).
# Corre el merge real en Python (install.py). Re-correr es seguro (idempotente).
#   Instalar:    ./install.sh
#   Desinstalar: ./install.sh --uninstall
#   Dry-run:     ./install.sh --dry-run
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$here/install.py" "$@"
