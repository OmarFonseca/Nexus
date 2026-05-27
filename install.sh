#!/usr/bin/env bash
# NEXUS Installer — bash (macOS / Linux / WSL)
# Usage: bash install.sh [--claude-dir <path>]
#
# Instala o actualiza NEXUS desde https://github.com/OmarFonseca/Nexus.git
# Target por defecto: ~/.claude  (Claude Code global skills)

set -euo pipefail

NEXUS_REPO="https://github.com/OmarFonseca/Nexus.git"
CLAUDE_DIR="${CLAUDE_DIR:-$HOME/.claude}"

# Parsear argumentos
while [[ $# -gt 0 ]]; do
  case $1 in
    --claude-dir) CLAUDE_DIR="$2"; shift 2 ;;
    *) echo "Uso: bash install.sh [--claude-dir <path>]"; exit 1 ;;
  esac
done

# ─── Prerequisitos ────────────────────────────────────────────────────────────
if ! command -v git &>/dev/null; then
  echo "ERROR: git no está instalado. Instalalo antes de continuar." >&2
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
echo ""

# ─── Clone a temp dir ─────────────────────────────────────────────────────────
TMPDIR_INSTALL=$(mktemp -d)
trap 'rm -rf "$TMPDIR_INSTALL"' EXIT

echo "→ Clonando desde GitHub (depth=1)..."
git clone --depth=1 --quiet "$NEXUS_REPO" "$TMPDIR_INSTALL/repo"

REPO="$TMPDIR_INSTALL/repo"

# ─── Directorios destino ──────────────────────────────────────────────────────
echo "→ Preparando directorios..."
mkdir -p \
  "$CLAUDE_DIR/nexus/health_reports" \
  "$CLAUDE_DIR/nexus/probe_history" \
  "$CLAUDE_DIR/nexus/migrations" \
  "$CLAUDE_DIR/nexus/stack_profiles" \
  "$CLAUDE_DIR/skills"

# ─── Copiar framework (nexus/) ────────────────────────────────────────────────
echo "→ Instalando archivos del framework..."

# Copiar nexus/ excluyendo backups y directorios de runtime
find "$REPO/nexus" -type d | while read -r dir; do
  rel="${dir#$REPO/nexus}"
  case "$rel" in
    */health_reports*|*/probe_history*) continue ;;
    *) mkdir -p "$CLAUDE_DIR/nexus$rel" ;;
  esac
done

find "$REPO/nexus" -type f | while read -r file; do
  rel="${file#$REPO/nexus}"
  # Excluir backups y runtime
  case "$rel" in
    *.bak_*|*/health_reports/*|*/probe_history/*) continue ;;
    *)
      # No sobreescribir registry_of_projects si ya existe con datos
      if [[ "$rel" == "/registry_of_projects.yaml" && -s "$CLAUDE_DIR/nexus/registry_of_projects.yaml" ]]; then
        echo "  (conservando registry_of_projects.yaml existente)"
        continue
      fi
      cp "$file" "$CLAUDE_DIR/nexus$rel"
      ;;
  esac
done

# ─── Copiar skills (skills/nexus-*/) ─────────────────────────────────────────
echo "→ Instalando skills..."
for skill_dir in "$REPO/skills"/nexus-*/; do
  skill_name=$(basename "$skill_dir")
  dest="$CLAUDE_DIR/skills/$skill_name"
  mkdir -p "$dest"
  # Solo SKILL.md — no backups
  if [[ -f "$skill_dir/SKILL.md" ]]; then
    cp "$skill_dir/SKILL.md" "$dest/SKILL.md"
  fi
done

# ─── Resultado ────────────────────────────────────────────────────────────────
VERSION=$(grep 'version:' "$CLAUDE_DIR/nexus/CORE.md" 2>/dev/null | head -1 | sed 's/.*version: *//' | tr -d '"' || echo "desconocida")
SKILLS_COUNT=$(find "$CLAUDE_DIR/skills" -name "nexus-*" -type d 2>/dev/null | wc -l | tr -d ' ')

echo ""
echo "╔══════════════════════════════════════╗"
echo "║      NEXUS instalado correctamente   ║"
echo "╚══════════════════════════════════════╝"
echo ""
echo "  Versión  : CORE $VERSION"
echo "  Skills   : $SKILLS_COUNT skills instaladas"
echo "  Ubicación: $CLAUDE_DIR"
echo ""
echo "  Verificar instalación (en Claude Code):"
echo "    /nexus-health"
echo ""
echo "  Primer uso en un proyecto:"
echo "    /nexus-entrypoint"
echo ""
