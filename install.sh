#!/usr/bin/env bash
# NEXUS Installer — bash (macOS / Linux / WSL)
# Usage: bash install.sh [--claude-dir <path>]
#
# Instala o actualiza NEXUS desde https://git.seguritech.org:92/bigdata-seguritech/skills-nexus.git
# Target por defecto: ~/.claude  (Claude Code global skills)

set -euo pipefail

NEXUS_REPO="https://git.seguritech.org:92/bigdata-seguritech/skills-nexus.git"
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

# Las 10 hooks de enforcement y los checks del framework son Python. Sin intérprete
# la instalación queda con skills que responden y cero gates — el modo de fallo que
# no avisa. Se aborta acá en vez de instalar algo que sólo parece funcionar.
PY=""
for cand in python3 python py; do
  if command -v "$cand" &>/dev/null && "$cand" -c "print(1)" &>/dev/null; then
    PY="$cand"; break
  fi
done
if [ -z "$PY" ]; then
  echo "ERROR: Python no está disponible (probé: python3, python, py)." >&2
  echo "NEXUS lo necesita para el enforcement: los 10 hooks y los checks del framework son Python." >&2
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
echo ""

# ─── Clone a temp dir ─────────────────────────────────────────────────────────
TMPDIR_INSTALL=$(mktemp -d)
trap 'rm -rf "$TMPDIR_INSTALL"' EXIT

echo "→ Clonando el framework (depth=1)..."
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
      # El registry es estado de ESTA máquina (qué proyectos hay y dónde): nunca se copia el
      # del repo, que lleva los proyectos y rutas de quien lo publicó. Se conserva el existente
      # o se escribe uno vacío.
      if [[ "$rel" == "/registry_of_projects.yaml" ]]; then
        if [[ -s "$CLAUDE_DIR/nexus/registry_of_projects.yaml" ]]; then
          echo "  (conservando registry_of_projects.yaml existente)"
        else
          printf 'schema_version: 1
artifact_type: registry_of_projects
last_updated: %s
projects: []
'             "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$CLAUDE_DIR/nexus/registry_of_projects.yaml"
          echo "  (registry_of_projects.yaml nuevo, vacío)"
        fi
        continue
      fi
      cp "$file" "$CLAUDE_DIR/nexus$rel"
      ;;
  esac
done

# ─── Copiar skills (skills/nexus*/) ──────────────────────────────────────────
# nexus* y no nexus-*: el alias `skills/nexus/` no lleva guion y quedaba fuera.
echo "→ Instalando skills..."
for skill_dir in "$REPO/skills"/nexus*/; do
  skill_name=$(basename "$skill_dir")
  dest="$CLAUDE_DIR/skills/$skill_name"
  mkdir -p "$dest"
  # Dir COMPLETO de la skill (SKILL.md + hooks/ install/ references/ assets/),
  # sin cache/backups. Antes solo se copiaba SKILL.md -> se perdian los hooks de
  # nexus-anclaje (scope_guard, precompact, ...) y su instalador.
  find "$skill_dir" -type f | while read -r file; do
    rel="${file#$skill_dir}"
    case "$rel" in
      */__pycache__/*|*.pyc|*.bak_*) continue ;;
      *) mkdir -p "$dest/$(dirname "$rel")"; cp "$file" "$dest/$rel" ;;
    esac
  done
done

# ─── Copiar hooks/ (capa de enforcement: gate, injector, checkers, installers) ─
# install.ps1/sh NO copiaban hooks/ -> el enforcement (proyecto_gate, sessionstart,
# knowledge_first, hooks/install/) no llegaba a instalaciones por script.
echo "→ Instalando hooks (capa de enforcement)..."
find "$REPO/hooks" -type f | while read -r file; do
  rel="${file#$REPO/hooks}"
  case "$rel" in
    */__pycache__/*|*.pyc) continue ;;
    *) mkdir -p "$CLAUDE_DIR/hooks$(dirname "$rel")"; cp "$file" "$CLAUDE_DIR/hooks$rel" ;;
  esac
done

# ─── Cablear el enforcement ───────────────────────────────────────────────────
# Antes esto se IMPRIMIA como sugerencia: quien no corría los dos comandos quedaba
# con las skills andando y los hooks apagados, sin una sola señal. Ambos instaladores
# son idempotentes, así que re-correr el install no duplica entries.
echo "→ Cableando hooks de enforcement..."
WIRING_FAILED=0
# --settings explícito: los dos install.py resuelven ~/.claude/settings.json por su cuenta,
# así que con -ClaudeDir/$CLAUDE_DIR a otra ruta copiaban los archivos a un lado y cableaban
# el otro (medido el 2026-08-31 al probar la instalación limpia).
for installer in "$CLAUDE_DIR/hooks/install/install.py" \
                 "$CLAUDE_DIR/skills/nexus-anclaje/install/install.py"; do
  if [ ! -f "$installer" ]; then
    echo "  AVISO: no encontrado: $installer" >&2
    WIRING_FAILED=1
    continue
  fi
  if ! "$PY" "$installer" --settings "$CLAUDE_DIR/settings.json"; then
    echo "  AVISO: falló: $installer" >&2
    WIRING_FAILED=1
  fi
done

# Bloque de doctrina en el CLAUDE.md global. No se copia el archivo: es del usuario y lleva
# sus reglas. Se inyecta un bloque firmado (B42) y no se toca nada afuera. Sin esto, las
# reglas que NEXUS necesita para trabajar —dónde van los archivos de trabajo, qué se
# versiona— no llegan a la máquina, y quien instala arranca sin ellas.
echo "→ Instalando el bloque de doctrina en CLAUDE.md..."
DOCTRINA="$CLAUDE_DIR/nexus/install/claude_md.py"
if [ -f "$DOCTRINA" ]; then
  if ! "$PY" "$DOCTRINA" --claude-md "$CLAUDE_DIR/CLAUDE.md"; then
    echo "  AVISO: falló: $DOCTRINA" >&2
    WIRING_FAILED=1
  fi
else
  echo "  AVISO: no encontrado: $DOCTRINA" >&2
  WIRING_FAILED=1
fi

# ─── Resultado ────────────────────────────────────────────────────────────────
VERSION=$(grep 'version:' "$CLAUDE_DIR/nexus/CORE.md" 2>/dev/null | head -1 | sed 's/.*version: *//' | tr -d '"' || echo "desconocida")
SKILLS_COUNT=$(find "$CLAUDE_DIR/skills" -maxdepth 1 -name "nexus*" -type d 2>/dev/null | wc -l | tr -d ' ')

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
if [ "$WIRING_FAILED" -ne 0 ]; then
  echo "  ATENCIÓN: el cableado de hooks no quedó completo (ver avisos arriba)."
  echo "  Sin eso NEXUS responde pero no aplica ningún gate. Corrige y vuelve a correr este instalador."
  echo ""
else
  echo "  Enforcement : hooks cableados en settings.json"
  echo ""
  echo "  REINICIA Claude Code para que los hooks tomen efecto."
  echo ""
fi
