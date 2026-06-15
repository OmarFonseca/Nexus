#!/bin/sh
# Activa los git hooks versionados de NEXUS (carpeta hooks/).
# Correr UNA vez en el clon de desarrollo del repo NEXUS.
cd "$(git rev-parse --show-toplevel)" || { echo "No es un repo git."; exit 1; }
git config core.hooksPath hooks
chmod +x hooks/pre-commit 2>/dev/null
echo "[NEXUS] git hooks activados (core.hooksPath=hooks)."
echo "        pre-commit diagrama en vivo:      ON (autoregenera nexus/NEXUS_diagrama_flujo.html si cambian skills)."
echo "        pre-commit guard de encoding:     ON (rechaza BOM/mojibake en archivos operacionales)."
echo "        pre-commit guard de consistencia: ON (version/catalogo/routing/ASCII/contratos/diagrama cross-archivo)."
