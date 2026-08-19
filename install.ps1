# NEXUS Installer - PowerShell (Windows)
# Uso: .\install.ps1 [-ClaudeDir <ruta>]
#
# Instala o actualiza NEXUS desde https://github.com/OmarFonseca/Nexus.git
# Destino por defecto: %USERPROFILE%\.claude  (Claude Code global skills)

param(
    [string]$ClaudeDir = "$env:USERPROFILE\.claude"
)

$ErrorActionPreference = "Stop"
$NexusRepo = "https://github.com/OmarFonseca/Nexus.git"

# --- Prerequisitos ---------------------------------------------------------
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Error "git no esta instalado. Instalalo antes de continuar."
    exit 1
}

# --- Banner ----------------------------------------------------------------
Write-Host ""
Write-Host "+======================================+"
Write-Host "|        NEXUS Framework Installer     |"
Write-Host "+======================================+"
Write-Host ""
Write-Host "  Repositorio : $NexusRepo"
Write-Host "  Destino     : $ClaudeDir"
Write-Host ""

# --- Clone a temp dir ------------------------------------------------------
$TmpDir = Join-Path $env:TEMP "nexus_install_$(Get-Random)"
New-Item -ItemType Directory -Path $TmpDir | Out-Null

try {
    Write-Host "-> Clonando desde GitHub (depth=1)..."
    git clone --depth=1 --quiet $NexusRepo "$TmpDir\repo"
    $Repo = "$TmpDir\repo"

    # --- Directorios destino -----------------------------------------------
    Write-Host "-> Preparando directorios..."
    @("nexus\health_reports", "nexus\probe_history", "nexus\migrations", "nexus\stack_profiles", "skills", "hooks") | ForEach-Object {
        New-Item -ItemType Directory -Force -Path "$ClaudeDir\$_" | Out-Null
    }

    # --- Copiar framework (nexus\) -----------------------------------------
    Write-Host "-> Instalando archivos del framework..."
    Get-ChildItem "$Repo\nexus" -Recurse | ForEach-Object {
        $RelPath = $_.FullName.Substring("$Repo\nexus".Length)

        # Excluir backups y directorios de runtime
        if ($RelPath -match "\\health_reports\\" -or $RelPath -match "\\probe_history\\" -or $_.Name -like "*.bak_*") {
            return
        }

        $Dest = "$ClaudeDir\nexus$RelPath"

        if ($_.PSIsContainer) {
            New-Item -ItemType Directory -Force -Path $Dest | Out-Null
        } else {
            # No sobreescribir registry_of_projects si ya existe con datos
            if ($_.Name -eq "registry_of_projects.yaml" -and (Test-Path $Dest) -and (Get-Item $Dest).Length -gt 50) {
                Write-Host "  (conservando registry_of_projects.yaml existente)"
                return
            }
            Copy-Item $_.FullName $Dest -Force
        }
    }

    # --- Copiar skills (skills\nexus*\) - dir COMPLETO --------------------
    # Antes solo SKILL.md -> se perdian los hooks de nexus-anclaje y su instalador.
    # nexus* y no nexus-*: el alias `skills\nexus\` no lleva guion y quedaba fuera.
    Write-Host "-> Instalando skills..."
    Get-ChildItem "$Repo\skills" -Directory | Where-Object { $_.Name -like "nexus*" } | ForEach-Object {
        $SkillRoot = $_.FullName
        $DestSkill = "$ClaudeDir\skills\$($_.Name)"
        New-Item -ItemType Directory -Force -Path $DestSkill | Out-Null
        Get-ChildItem $SkillRoot -Recurse -File | ForEach-Object {
            $RelPath = $_.FullName.Substring($SkillRoot.Length)
            if ($RelPath -match "\\__pycache__\\" -or $_.Extension -eq ".pyc" -or $_.Name -like "*.bak_*") { return }
            $Dest = "$DestSkill$RelPath"
            New-Item -ItemType Directory -Force -Path (Split-Path $Dest) | Out-Null
            Copy-Item $_.FullName $Dest -Force
        }
    }

    # --- Copiar hooks\ (capa de enforcement: gate, injector, checkers, installers) -
    # install.ps1/sh NO copiaban hooks\ -> el enforcement no llegaba a instalaciones por script.
    Write-Host "-> Instalando hooks (capa de enforcement)..."
    $HooksRoot = (Get-Item "$Repo\hooks").FullName   # forma canonica: coincide con .FullName de los hijos (evita mismatch 8.3 short-name)
    Get-ChildItem $HooksRoot -Recurse -File | ForEach-Object {
        $RelPath = $_.FullName.Substring($HooksRoot.Length)
        if ($RelPath -match "\\__pycache__\\" -or $_.Extension -eq ".pyc") { return }
        $Dest = "$ClaudeDir\hooks$RelPath"
        New-Item -ItemType Directory -Force -Path (Split-Path $Dest) | Out-Null
        Copy-Item $_.FullName $Dest -Force
    }

    # --- Resultado ---------------------------------------------------------
    $VersionLine = Get-Content "$ClaudeDir\nexus\CORE.md" | Select-String "version:" | Select-Object -First 1
    $Version = if ($VersionLine) { $VersionLine.Line.Trim() -replace ".*version:\s*", "" -replace '"', "" } else { "desconocida" }
    $SkillsCount = (Get-ChildItem "$ClaudeDir\skills" -Directory | Where-Object { $_.Name -like "nexus*" }).Count

    Write-Host ""
    Write-Host "+======================================+"
    Write-Host "|      NEXUS instalado correctamente   |"
    Write-Host "+======================================+"
    Write-Host ""
    Write-Host "  Version  : CORE $Version"
    Write-Host "  Skills   : $SkillsCount skills instaladas"
    Write-Host "  Ubicacion: $ClaudeDir"
    Write-Host ""
    Write-Host "  Verificar instalacion (en Claude Code):"
    Write-Host "    /nexus-health"
    Write-Host ""
    Write-Host "  Primer uso en un proyecto:"
    Write-Host "    /nexus-entrypoint"
    Write-Host ""
    Write-Host "  Activar el enforcement de hooks (una vez; luego reinicia Claude Code):"
    Write-Host "    python '$ClaudeDir\hooks\install\install.py'"
    Write-Host "    python '$ClaudeDir\skills\nexus-anclaje\install\install.py'"
    Write-Host ""

} finally {
    Remove-Item -Recurse -Force $TmpDir -ErrorAction SilentlyContinue
}
