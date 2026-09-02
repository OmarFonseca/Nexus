# NEXUS Installer - PowerShell (Windows)
# Uso: .\install.ps1 [-ClaudeDir <ruta>] [-Role <rol>]
#
# Instala o actualiza NEXUS desde https://git.seguritech.org:92/bigdata-seguritech/skills-nexus.git
# Destino por defecto: %USERPROFILE%\.claude  (Claude Code global skills)
#
# ESTE SCRIPT ES UN ENVOLTORIO. Todo lo que decide QUE se instala, en que orden, con que
# exclusiones y como se verifica vive en hooks/install/engine.py, que es Python y corre igual
# en Windows y en macOS. Aca solo queda lo que hay que hacer ANTES de que exista Python en la
# ecuacion: comprobar prerequisitos y traer el repo.
#
# Por que se hizo asi (2026-09-02): este script y su gemelo install.sh mantenian cada uno su
# copia de las reglas de exclusion, del trato del registry y del orden de cableado. La copia de
# Windows se corrigio dos veces -el mismatch de nombre corto 8.3, el --settings explicito- sin
# que la de POSIX se enterara. Con una sola implementacion eso no puede volver a pasar.

param(
    [string]$ClaudeDir = "$env:USERPROFILE\.claude",
    [string]$Role = ""
)

$ErrorActionPreference = "Stop"
# Origen sobreescribible SOLO para poder probar el instalador de punta a punta (banco de
# maquina limpia, CI). Un instalador que no se puede ejecutar en una prueba es exactamente el
# que diverge sin que nadie lo note. En uso normal nadie define esta variable.
$NexusRepo = if ($env:NEXUS_REPO) { $env:NEXUS_REPO } else { "https://git.seguritech.org:92/bigdata-seguritech/skills-nexus.git" }

# --- Prerequisitos ---------------------------------------------------------
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Error "git no esta instalado. Instalalo antes de continuar."
    exit 1
}

# El enforcement y los checks del framework son Python. Sin interprete la instalacion queda
# con skills que responden y cero gates - el modo de fallo que no avisa. Se aborta aca en vez
# de instalar algo que solo parece funcionar.
$Py = $null
foreach ($Cand in @("python", "py", "python3")) {
    if (Get-Command $Cand -ErrorAction SilentlyContinue) {
        try {
            $Probe = & $Cand -c "print(1)"
            if ($LASTEXITCODE -eq 0 -and "$Probe".Trim() -eq "1") { $Py = $Cand; break }
        } catch { }
    }
}
if (-not $Py) {
    Write-Host "ERROR: Python no esta disponible (probe: python, py, python3)."
    Write-Host "NEXUS lo necesita para el enforcement: los hooks y los checks son Python."
    Write-Host "Instala Python 3 y vuelve a correr este instalador."
    Write-Host "Si 'python' abre la Microsoft Store, desactiva el alias en"
    Write-Host "Configuracion > Aplicaciones > Alias de ejecucion de aplicaciones."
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
if ($Role) { Write-Host "  Rol         : $Role" }
Write-Host ""

# --- Clone a temp dir ------------------------------------------------------
$TmpDir = Join-Path $env:TEMP "nexus_install_$(Get-Random)"
New-Item -ItemType Directory -Path $TmpDir | Out-Null

try {
    Write-Host "-> Clonando el framework (depth=1)..."
    git clone --depth=1 --quiet $NexusRepo "$TmpDir\repo"
    $Repo = "$TmpDir\repo"

    # El motor del CLON, no el instalado: una version nueva se instala con SU propio motor.
    $Engine = "$Repo\hooks\install\engine.py"
    if (-not (Test-Path $Engine)) {
        Write-Host "ERROR: el repo clonado no trae hooks/install/engine.py."
        Write-Host "Es una version anterior al motor de instalacion (2026-09-02) o el clon fallo."
        exit 1
    }

    Write-Host "-> Instalando (archivos, cableado, doctrina, manifiesto)..."
    $EngineArgs = @($Engine, "install", "--source", $Repo, "--claude-dir", $ClaudeDir)
    if ($Role) { $EngineArgs += @("--role", $Role) }
    & $Py $EngineArgs
    $Code = $LASTEXITCODE

    # El motor ya imprimio el reporte completo. Aca solo se propaga el veredicto.
    if ($Code -ne 0) {
        Write-Host "  La instalacion termino con problemas (exit $Code)."
        Write-Host "  Diagnostico: $Py `"$ClaudeDir\hooks\install\engine.py`" verify"
        exit $Code
    }

} finally {
    Remove-Item -Recurse -Force $TmpDir -ErrorAction SilentlyContinue
}
