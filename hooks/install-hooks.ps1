# Activa los git hooks versionados de NEXUS (carpeta hooks/).
# Correr UNA vez en el clon de desarrollo del repo NEXUS:  .\hooks\install-hooks.ps1
$ErrorActionPreference = "Stop"
$root = (git rev-parse --show-toplevel)
if (-not $root) { Write-Error "No es un repo git."; exit 1 }
Set-Location $root
git config core.hooksPath hooks
Write-Host "[NEXUS] git hooks activados (core.hooksPath=hooks)."
Write-Host "        pre-commit guard de encoding: ON (rechaza BOM/mojibake en archivos operacionales)."
