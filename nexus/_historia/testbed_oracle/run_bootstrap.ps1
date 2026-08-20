<#
  run_bootstrap.ps1 - runner headless del eje B (bootstrap greenfield) de NEXUS.
  ASCII puro a proposito (Windows PowerShell 5.1 lee .ps1 como cp1252).

  Hermano de run_eval.ps1 pero apuntado al repo GREENFIELD (sin codigo) para validar
  la cadena refine-hu -> rule-validator -> bootstrap. Sesion FRESCA por corrida, rooteada
  en el greenfield; comparten el filesystem (.nexus_preview/) entre corridas, asi que
  refine-hu deja el candidato y rule-validator lo lee. El oraculo (oracle_ejeB.md) NUNCA
  se le pasa a la sesion: solo se usa despues, a mano, para calificar.

  Uso:
    .\run_bootstrap.ps1 -PromptName ejeB_refine
    .\run_bootstrap.ps1 -PromptName ejeB_validate
    .\run_bootstrap.ps1 -PromptName ejeB_refine -DryRun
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
$leak = "oracle_ejeB|oracle|oraculo|contradicc|plantad|AC-3|AC-4|reject|needs_architect|seis sombreros"
if ($prompt -match $leak) {
  Write-Error ("El prompt {0} menciona el oraculo o la respuesta (fuga). Limpialo." -f $promptFile)
}

New-Item -ItemType Directory -Force $RunsD | Out-Null
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$head  = (git -C $Repo rev-parse --short HEAD)
$outFile = Join-Path $RunsD ("{0}_w6_salas_{1}_{2}.md" -f $stamp, $PromptName, $head)

Write-Host ("=== NEXUS eje-B - greenfield salas / prompt {0} ===" -f $PromptName)
Write-Host ("  repo:   {0}" -f $Repo)
Write-Host ("  prompt: {0}" -f $promptFile)
Write-Host ("  out:    {0}" -f $outFile)

if ($DryRun) {
  Write-Host ("[DRY-RUN] correria claude -p (cwd={0}) con {1} chars; guardaria en {2}" -f $Repo, $prompt.Length, $outFile)
  return
}

Push-Location $Repo
try {
  $header = "# NEXUS eje-B run`n- repo: salas-greenfield ($head)`n- prompt: $promptFile`n- started: $stamp`n`n---`n`n"
  Set-Content -Path $outFile -Value $header -Encoding utf8
  $modelFlag = if ($Model) { " --model $Model" } else { "" }
  # read-only para validator; refine-hu y rule-validator escriben .nexus_preview -> skip-perms (testbed disposable).
  cmd /c ("{0} -p --output-format json --dangerously-skip-permissions{3} < ""{1}"" >> ""{2}"" 2>&1" -f $ClaudeCmd, $promptFile, $outFile, $modelFlag)
  $rc = $LASTEXITCODE
} finally {
  Pop-Location
}
Write-Host ("  claude exit: {0}." -f $rc)
Write-Host ("  Califica {0} contra testbed_oracle/oracle_ejeB.md y anota en PROGRESS.md" -f $outFile)
