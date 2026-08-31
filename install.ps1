# NEXUS Installer - PowerShell (Windows)
# Uso: .\install.ps1 [-ClaudeDir <ruta>]
#
# Instala o actualiza NEXUS desde https://git.seguritech.org:92/bigdata-seguritech/skills-nexus.git
# Destino por defecto: %USERPROFILE%\.claude  (Claude Code global skills)

param(
    [string]$ClaudeDir = "$env:USERPROFILE\.claude"
)

$ErrorActionPreference = "Stop"
$NexusRepo = "https://git.seguritech.org:92/bigdata-seguritech/skills-nexus.git"

# --- Prerequisitos ---------------------------------------------------------
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Error "git no esta instalado. Instalalo antes de continuar."
    exit 1
}

# Las 10 hooks de enforcement y los checks del framework son Python. Sin interprete
# la instalacion queda con skills que responden y cero gates - el modo de fallo que
# no avisa. Se aborta aca en vez de instalar algo que solo parece funcionar.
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
    Write-Host "NEXUS lo necesita para el enforcement: los 10 hooks y los checks son Python."
    Write-Host "Instala Python 3 y volve a correr este instalador."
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
Write-Host ""

# --- Clone a temp dir ------------------------------------------------------
$TmpDir = Join-Path $env:TEMP "nexus_install_$(Get-Random)"
New-Item -ItemType Directory -Path $TmpDir | Out-Null

try {
    Write-Host "-> Clonando el framework (depth=1)..."
    git clone --depth=1 --quiet $NexusRepo "$TmpDir\repo"
    $Repo = "$TmpDir\repo"

    # --- Directorios destino -----------------------------------------------
    Write-Host "-> Preparando directorios..."
    @("nexus\health_reports", "nexus\probe_history", "nexus\migrations", "nexus\stack_profiles", "skills", "hooks") | ForEach-Object {
        New-Item -ItemType Directory -Force -Path "$ClaudeDir\$_" | Out-Null
    }

    # --- Copiar framework (nexus\) -----------------------------------------
    Write-Host "-> Instalando archivos del framework..."
    # forma canonica: coincide con .FullName de los hijos (evita mismatch 8.3 short-name,
    # ver mismo fix en $HooksRoot). $env:TEMP puede resolver en 8.3 (MIXTLI~1.FON) mientras
    # Get-ChildItem devuelve .FullName en forma larga (mixtli.fonseca) -> el Substring por
    # longitud quedaba corto y CORE.md terminaba en nexusus\CORE.md, no nexus\CORE.md.
    $NexusRoot = (Get-Item "$Repo\nexus").FullName
    Get-ChildItem $NexusRoot -Recurse | ForEach-Object {
        $RelPath = $_.FullName.Substring($NexusRoot.Length)

        # Excluir backups y directorios de runtime
        if ($RelPath -match "\\health_reports\\" -or $RelPath -match "\\probe_history\\" -or $_.Name -like "*.bak_*") {
            return
        }

        $Dest = "$ClaudeDir\nexus$RelPath"

        if ($_.PSIsContainer) {
            New-Item -ItemType Directory -Force -Path $Dest | Out-Null
        } else {
            # El registry es estado de ESTA maquina (que proyectos hay y donde): nunca se copia
            # el del repo, que lleva los proyectos y rutas de quien lo publico. Se conserva el
            # existente o se escribe uno vacio.
            if ($_.Name -eq "registry_of_projects.yaml") {
                if ((Test-Path $Dest) -and (Get-Item $Dest).Length -gt 50) {
                    Write-Host "  (conservando registry_of_projects.yaml existente)"
                } else {
                    $Stamp = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
                    $Vacio = "schema_version: 1`nartifact_type: registry_of_projects`nlast_updated: $Stamp`nprojects: []`n"
                    [System.IO.File]::WriteAllText($Dest, $Vacio, (New-Object System.Text.UTF8Encoding $false))
                    Write-Host "  (registry_of_projects.yaml nuevo, vacio)"
                }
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

    # --- Cablear el enforcement --------------------------------------------
    # Antes esto se IMPRIMIA como sugerencia: quien no corria los dos comandos quedaba
    # con las skills andando y los hooks apagados, sin una sola senal. Ambos
    # instaladores son idempotentes, asi que re-correr el install no duplica entries.
    Write-Host "-> Cableando hooks de enforcement..."
    $WiringFailed = $false
    # --settings explicito: los dos install.py resuelven ~/.claude/settings.json por su
    # cuenta, asi que con -ClaudeDir a otra ruta copiaban los archivos a un lado y cableaban
    # el otro (medido el 2026-08-31 al probar la instalacion limpia).
    foreach ($Installer in @("$ClaudeDir\hooks\install\install.py",
                             "$ClaudeDir\skills\nexus-anclaje\install\install.py")) {
        if (-not (Test-Path $Installer)) {
            Write-Warning "  no encontrado: $Installer"
            $WiringFailed = $true
            continue
        }
        & $Py $Installer --settings "$ClaudeDir\settings.json"
        if ($LASTEXITCODE -ne 0) {
            Write-Warning "  fallo: $Installer (exit $LASTEXITCODE)"
            $WiringFailed = $true
        }
    }

    # Bloque de doctrina en el CLAUDE.md global. No se copia el archivo: es del usuario y
    # lleva sus reglas. Se inyecta un bloque firmado (B42) y no se toca nada afuera. Sin
    # esto, las reglas que NEXUS necesita para trabajar - donde van los archivos de trabajo,
    # que se versiona - no llegan a la maquina, y quien instala arranca sin ellas.
    Write-Host "-> Instalando el bloque de doctrina en CLAUDE.md..."
    $Doctrina = "$ClaudeDir\nexus\install\claude_md.py"
    if (Test-Path $Doctrina) {
        & $Py $Doctrina --claude-md "$ClaudeDir\CLAUDE.md"
        if ($LASTEXITCODE -ne 0) {
            Write-Warning "  fallo: $Doctrina (exit $LASTEXITCODE)"
            $WiringFailed = $true
        }
    } else {
        Write-Warning "  no encontrado: $Doctrina"
        $WiringFailed = $true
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
    if ($WiringFailed) {
        Write-Host "  ATENCION: el cableado de hooks no quedo completo (ver avisos arriba)."
        Write-Host "  Sin eso NEXUS responde pero no aplica ningun gate. Corregi y re-corre este instalador."
        Write-Host ""
    } else {
        Write-Host "  Enforcement : hooks cableados en settings.json"
        Write-Host ""
        Write-Host "  REINICIA Claude Code para que los hooks tomen efecto."
        Write-Host ""
    }

} finally {
    Remove-Item -Recurse -Force $TmpDir -ErrorAction SilentlyContinue
}
