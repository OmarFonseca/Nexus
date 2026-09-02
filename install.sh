#!/usr/bin/env bash
# NEXUS Installer — bash (macOS / Linux / WSL)
# Usage: bash install.sh [--claude-dir <path>] [--role <rol>]
#
# Instala o actualiza NEXUS desde https://git.seguritech.org:92/bigdata-seguritech/skills-nexus.git
# Target por defecto: ~/.claude  (Claude Code global skills)
#
# ESTE SCRIPT ES UN ENVOLTORIO. Todo lo que decide QUÉ se instala, en qué orden, con qué
# exclusiones y cómo se verifica vive en hooks/install/engine.py, que es Python y corre igual
# acá y en Windows. Acá solo queda lo que hay que hacer ANTES de que exista Python en la
# ecuación: comprobar prerequisitos y traer el repo.
#
# Por qué se hizo así (2026-09-02): este script y su gemelo install.ps1 mantenían cada uno su
# copia de las reglas de exclusión, del trato del registry y del orden de cableado. La copia de
# Windows se corrigió dos veces —el mismatch de nombre corto 8.3, el --settings explícito— sin
# que esta se enterara. Con una sola implementación eso no puede volver a pasar.

set -euo pipefail

# Origen sobreescribible SOLO para poder probar el instalador de punta a punta (banco de
# maquina limpia, CI). Un instalador que no se puede ejecutar en una prueba es exactamente el
# que diverge sin que nadie lo note. En uso normal nadie define esta variable.
NEXUS_REPO="${NEXUS_REPO:-https://git.seguritech.org:92/bigdata-seguritech/skills-nexus.git}"
CLAUDE_DIR="${CLAUDE_DIR:-$HOME/.claude}"
ROLE=""

while [[ $# -gt 0 ]]; do
  case $1 in
    --claude-dir) CLAUDE_DIR="$2"; shift 2 ;;
    --role)       ROLE="$2"; shift 2 ;;
    *) echo "Uso: bash install.sh [--claude-dir <path>] [--role <rol>]"; exit 1 ;;
  esac
done

# ─── Prerequisitos ────────────────────────────────────────────────────────────
if ! command -v git &>/dev/null; then
  echo "ERROR: git no está instalado. Instálalo antes de continuar." >&2
  exit 1
fi

# El enforcement y los checks del framework son Python. Sin intérprete la instalación queda
# con skills que responden y cero gates — el modo de fallo que no avisa. Se aborta acá en vez
# de instalar algo que sólo parece funcionar.
#
# python3 primero: en macOS 12.3+ el binario `python` no existe, y probarlo antes daría un
# intérprete distinto al que el usuario tiene por defecto en las distros que aún lo traen.
PY=""
for cand in python3 python py; do
  if command -v "$cand" &>/dev/null && "$cand" -c "print(1)" &>/dev/null; then
    PY="$cand"; break
  fi
done
if [ -z "$PY" ]; then
  echo "ERROR: Python no está disponible (probé: python3, python, py)." >&2
  echo "NEXUS lo necesita para el enforcement: los hooks y los checks del framework son Python." >&2
  echo "Instala Python 3 y vuelve a correr este instalador." >&2
  exit 1
fi

# ─── Banner ───────────────────────────────────────────────────────────────────
echo ""
echo "╔══════════════════════════════════════╗"
echo "║        NEXUS Framework Installer     ║"
echo "╚══════════════════════════════════════╝"
echo ""
echo "  Repositorio : $NEXUS_REPO"
echo "  Destino     : $CLAUDE_DIR"
[ -n "$ROLE" ] && echo "  Rol         : $ROLE"
echo ""

# ─── Clone a temp dir ─────────────────────────────────────────────────────────
TMPDIR_INSTALL=$(mktemp -d)
trap 'rm -rf "$TMPDIR_INSTALL"' EXIT

echo "→ Clonando el framework (depth=1)..."
git clone --depth=1 --quiet "$NEXUS_REPO" "$TMPDIR_INSTALL/repo"
REPO="$TMPDIR_INSTALL/repo"

# El motor del CLON, no el instalado: una versión nueva se instala con SU propio motor.
ENGINE="$REPO/hooks/install/engine.py"
if [ ! -f "$ENGINE" ]; then
  echo "ERROR: el repo clonado no trae hooks/install/engine.py." >&2
  echo "Es una versión anterior al motor de instalación (2026-09-02) o el clone falló." >&2
  exit 1
fi

echo "→ Instalando (archivos, cableado, doctrina, manifiesto)..."
ENGINE_ARGS=("$ENGINE" install --source "$REPO" --claude-dir "$CLAUDE_DIR")
[ -n "$ROLE" ] && ENGINE_ARGS+=(--role "$ROLE")

# set -e mataría el script antes de poder explicar el fallo: se captura el código a mano.
set +e
"$PY" "${ENGINE_ARGS[@]}"
CODE=$?
set -e

# El motor ya imprimió el reporte completo. Acá solo se propaga el veredicto.
if [ "$CODE" -ne 0 ]; then
  echo "  La instalación terminó con problemas (exit $CODE)."
  echo "  Diagnóstico: $PY \"$CLAUDE_DIR/hooks/install/engine.py\" verify"
  exit "$CODE"
fi
