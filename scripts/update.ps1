$ErrorActionPreference = "Stop"
$Root = Join-Path $env:ProgramData "JAI"
$Repo = Join-Path $Root "repo"
if (-not (Test-Path (Join-Path $Repo ".git"))) { throw "JAI repository not found at $Repo. Run the installer first." }
$env:Path = "$([Environment]::GetEnvironmentVariable("Path","Machine"));$([Environment]::GetEnvironmentVariable("Path","User"))"
function Invoke-Checked {
  param([string]$Command, [string[]]$Arguments)
  $result = & $Command @Arguments
  if ($LASTEXITCODE -ne 0) { throw "$Command $($Arguments[0]) failed (exit $LASTEXITCODE)." }
  return $result
}
Push-Location $Repo
try {
  $origin = (Invoke-Checked git @('remote','get-url','origin')).Trim()
  if ($origin -notin @('https://github.com/binesheb/jai.git','git@github.com:binesheb/jai.git','ssh://git@github.com/binesheb/jai.git')) {
    throw "Untrusted origin; refusing update."
  }
  if ((Invoke-Checked git @('rev-parse','--abbrev-ref','HEAD')).Trim() -ne 'main') { throw 'Switch to main before updating.' }
  if ((Invoke-Checked git @('status','--porcelain') | Out-String).Trim()) { throw 'Local changes detected; refusing update.' }
  Invoke-Checked git @('fetch','origin','main','--prune') | Out-Host
  $relation = (Invoke-Checked git @('rev-list','--left-right','--count','HEAD...origin/main')).Trim() -split '\s+'
  if ([int]$relation[0] -ne 0) { throw 'Local main is ahead or diverged; refusing update.' }
  $target = (Invoke-Checked git @('rev-parse','origin/main')).Trim()
  Invoke-Checked git @('merge','--ff-only',$target) | Out-Host
  Invoke-Checked docker @('compose','config','--quiet') | Out-Host
  Invoke-Checked docker @('compose','pull') | Out-Host
  Invoke-Checked docker @('compose','up','-d','--build') | Out-Host
  Invoke-Checked powershell.exe @('-NoProfile','-File',"$Repo\scripts\healthcheck.ps1") | Out-Host
  Write-Host "JAI updated to $target and health check passed."
} finally { Pop-Location }
