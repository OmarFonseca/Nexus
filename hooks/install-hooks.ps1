# Activa los git hooks versionados de NEXUS (carpeta hooks/).
# Correr UNA vez en el clon de desarrollo del repo NEXUS:  .\hooks\install-hooks.ps1
$ErrorActionPreference = "Stop"
$root = (git rev-parse --show-toplevel)
if (-not $root) { Write-Error "No es un repo git."; exit 1 }
Set-Location $root
git config core.hooksPath hooks
Write-Host "[NEXUS] git hooks activados (core.hooksPath=hooks)."
Write-Host "        pre-commit diagrama en vivo:      ON (autoregenera nexus/NEXUS_diagrama_flujo.html si cambian skills)."
Write-Host "        pre-commit guard de encoding:     ON (rechaza BOM/mojibake en archivos operacionales)."
Write-Host "        pre-commit guard de consistencia: ON (version/catalogo/routing/ASCII/contratos/diagrama cross-archivo)."
