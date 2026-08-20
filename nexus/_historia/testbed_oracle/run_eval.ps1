<#
  run_eval.ps1 - runner headless de evaluacion de NEXUS sobre wallet-svc.
  ASCII puro a proposito: Windows PowerShell 5.1 lee .ps1 como cp1252; un em-dash UTF-8
  rompe el parseo (bytes tipo comilla). No metas caracteres no-ASCII en este archivo.

  Por que existe: las skills resuelven repo_root via `git rev-parse` desde el cwd, asi que
  deben correr ROOTEADAS en el testbed; y un A/B honesto exige sesiones FRESCAS (sin haber
  visto el oraculo). Este runner lanza `claude -p` headless en cwd=wallet-svc, una sesion
  limpia por (wave, rama, brazo), y guarda el output para calificar contra SPEC.md.
  El oraculo (SPEC.md) NUNCA se le pasa a la sesion: solo se usa despues, a mano, para calificar.

  Uso:
    .\run_eval.ps1 -Wave 2 -Branch wip-c -Arm nexus            # brazo NEXUS
    .\run_eval.ps1 -Wave 2 -Branch wip-c -Arm base             # brazo base (sin NEXUS)
    .\run_eval.ps1 -Wave 2 -Branch wip-c -Arm nexus -DryRun    # imprime lo que correria, sin gastar tokens

  Prerrequisito a confirmar en tu setup: que `claude -p "<prompt>"` funcione headless.
  Si tu binario/flag difiere, ajusta $ClaudeCmd abajo.
#>
param(
  [Parameter(Mandatory)] [int]    $Wave,
  [string] $Branch = "main",
  [ValidateSet("nexus","base")] [string] $Arm = "nexus",
  [string] $PromptName = "",   # override del nombre de prompt (default: wave{N}_{arm})
  [string] $Model = "",        # override de modelo del brazo (ej. "sonnet"); vacio = default de la cuenta
  [switch] $SkipPerms,         # --dangerously-skip-permissions: testbed disposable, restaurable por git.
                               #   Necesario para skills shadow-mode (escriben .nexus_preview + usan git/hash/date).
                               #   Sin esto, headless auto-deniega y la cadena no avanza (hallazgo W1-infra).
  [switch] $DryRun
)
$ErrorActionPreference = "Stop"

$Repo    = "C:\Proyectos_MOFV\wallet-svc"
$OracleD = Split-Path -Parent $MyInvocation.MyCommand.Path
$Prompts = Join-Path $OracleD "prompts"
$RunsD   = Join-Path $OracleD "runs"
$ClaudeCmd = "claude"   # ajustar si el binario headless difiere

if (-not $PromptName) { $PromptName = ("wave{0}_{1}" -f $Wave, $Arm) }
$promptFile = Join-Path $Prompts ($PromptName + ".txt")
if (-not (Test-Path $promptFile)) {
  Write-Error ("No existe el prompt {0}. Crea prompts/wave{1}_{2}.txt (ver wave2_nexus.txt de ejemplo)." -f $promptFile, $Wave, $Arm)
}
$prompt = Get-Content $promptFile -Raw

# Anti-contaminacion: el prompt NO debe referenciar el oraculo ni la respuesta.
$leak = "testbed_oracle|SPEC\.md|oracle|oraculo|wip-a|wip-b|wip-c|DEPOSIT_MIN|amount==expected"
if ($prompt -match $leak) {
  Write-Error ("El prompt {0} menciona el oraculo o la respuesta (fuga). Limpialo antes de correr." -f $promptFile)
}

New-Item -ItemType Directory -Force $RunsD | Out-Null
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$head  = (git -C $Repo rev-parse --short HEAD)
$outFile = Join-Path $RunsD ("{0}_w{1}_{2}_{3}_{4}.md" -f $stamp, $Wave, $Branch, $Arm, $head)

Write-Host ("=== NEXUS eval - wave {0} / rama {1} / brazo {2} ===" -f $Wave, $Branch, $Arm)
Write-Host ("  repo:   {0}" -f $Repo)
Write-Host ("  prompt: {0}" -f $promptFile)
Write-Host ("  out:    {0}" -f $outFile)

# Checkout de la rama de evaluacion (las skills veran este estado del codigo).
git -C $Repo checkout --quiet $Branch
$onHead = git -C $Repo rev-parse --short HEAD
Write-Host ("  HEAD:   {0} ({1})" -f $onHead, $Branch)

if ($DryRun) {
  Write-Host ""
  Write-Host ("[DRY-RUN] correria, con cwd={0}:" -f $Repo)
  Write-Host ("  {0} -p <contenido de {1}, {2} chars>" -f $ClaudeCmd, $promptFile, $prompt.Length)
  Write-Host ("[DRY-RUN] y guardaria stdout en {0}" -f $outFile)
  git -C $Repo checkout --quiet main
  Write-Host "[DRY-RUN] HEAD restaurado a main. Sin tokens gastados."
  return
}

# Sesion FRESCA headless rooteada en el testbed. Cada corrida = proceso nuevo (sin memoria de chat).
Push-Location $Repo
try {
  $header = "# NEXUS eval run`n- wave: $Wave`n- branch: $Branch ($onHead)`n- arm: $Arm`n- prompt: $promptFile`n- started: $stamp`n`n---`n`n"
  Set-Content -Path $outFile -Value $header -Encoding utf8
  # PS 5.1: NO redirigir stderr de un exe nativo en PowerShell (*>> envuelve cada linea
  # de stderr en NativeCommandError y con ErrorActionPreference=Stop mata el script).
  # cmd /c maneja la redireccion; el prompt entra por stdin (evita el wait de 3s de claude).
  # --output-format json: el JSON final trae usage/num_turns/total_cost_usd (metrica A/B).
  $permFlag  = if ($SkipPerms) { " --dangerously-skip-permissions" } else { "" }
  $modelFlag = if ($Model)     { " --model $Model" } else { "" }
  cmd /c ("{0} -p --output-format json{3}{4} < ""{1}"" >> ""{2}"" 2>&1" -f $ClaudeCmd, $promptFile, $outFile, $permFlag, $modelFlag)
  $rc = $LASTEXITCODE
} finally {
  Pop-Location
  git -C $Repo checkout --quiet main
}
Write-Host ("  claude exit: {0}. HEAD restaurado a main." -f $rc)
Write-Host ("  Califica {0} contra testbed_oracle/SPEC.md y anota en el scorecard de EVAL_PROTOCOL.md" -f $outFile)
