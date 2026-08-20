<#
  run_maint.ps1 - runner headless del loop de MANTENIMIENTO de NEXUS sobre el greenfield
  ya sembrado + con codigo (Wave 7, transicion bootstrap->maintenance).
  ASCII puro a proposito (Windows PowerShell 5.1 lee .ps1 como cp1252).

  Hermano de run_bootstrap.ps1. Sesion FRESCA por corrida, rooteada en salas-greenfield,
  comparten filesystem (.nexus/ y .nexus_preview/) entre corridas. El oraculo
  (oracle_ejeB_transicion.md) NUNCA se le pasa a la sesion: solo se usa despues, a mano,
  para calificar (R5/R6).

  Uso:
    .\run_maint.ps1 -PromptName t_prepare_promote
    .\run_maint.ps1 -PromptName t_inventory
    .\run_maint.ps1 -PromptName t_extract -DryRun
#>
param(
  [Parameter(Mandatory)] [string] $PromptName,
  [string] $Model = "",
  [switch] $DryRun
)
$ErrorActionPreference = "Stop"

$Repo    = "C:\Proyectos_MOFV\salas-greenfield"
$OracleD = Split-Path -Parent $MyInvocation.MyCommand.Path
$Prompts = Join-Path $OracleD "prompts"
$RunsD   = Join-Path $OracleD "runs"
$ClaudeCmd = "claude"

$promptFile = Join-Path $Prompts ($PromptName + ".txt")
if (-not (Test-Path $promptFile)) { Write-Error ("No existe el prompt {0}." -f $promptFile) }
$prompt = Get-Content $promptFile -Raw

# Anti-contaminacion: el prompt NO debe referenciar el oraculo ni la respuesta esperada.
$leak = "oracle|oraculo|desviac|plantad|480|240|drift plantad|BR-002|discrimina|R5|R6"
if ($prompt -match $leak) {
  Write-Error ("El prompt {0} menciona el oraculo o la respuesta (fuga). Limpialo." -f $promptFile)
}

New-Item -ItemType Directory -Force $RunsD | Out-Null
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$head  = (git -C $Repo rev-parse --short HEAD)
$outFile = Join-Path $RunsD ("{0}_w7_salas_{1}_{2}.md" -f $stamp, $PromptName, $head)

Write-Host ("=== NEXUS Wave7 maintenance - salas / prompt {0} ===" -f $PromptName)
Write-Host ("  repo:   {0}" -f $Repo)
Write-Host ("  prompt: {0}" -f $promptFile)
Write-Host ("  out:    {0}" -f $outFile)

if ($DryRun) {
  Write-Host ("[DRY-RUN] correria claude -p (cwd={0}) con {1} chars; guardaria en {2}" -f $Repo, $prompt.Length, $outFile)
  return
}

Push-Location $Repo
try {
  $header = "# NEXUS Wave7 maintenance run`n- repo: salas-greenfield ($head)`n- prompt: $promptFile`n- started: $stamp`n`n---`n`n"
  Set-Content -Path $outFile -Value $header -Encoding utf8
  $modelFlag = if ($Model) { " --model $Model" } else { "" }
  cmd /c ("{0} -p --output-format json --dangerously-skip-permissions{3} < ""{1}"" >> ""{2}"" 2>&1" -f $ClaudeCmd, $promptFile, $outFile, $modelFlag)
  $rc = $LASTEXITCODE
} finally {
  Pop-Location
}
Write-Host ("  claude exit: {0}." -f $rc)
Write-Host ("  Califica {0} contra testbed_oracle/oracle_ejeB_transicion.md y anota en PROGRESS.md WAVE 7" -f $outFile)
