$ErrorActionPreference = "Stop"
Write-Host "JAI bootstrap - Windows"
function Require-Command($name) {
  if (-not (Get-Command $name -ErrorAction SilentlyContinue)) { Write-Error "$name is not installed or not on PATH." }
}
Require-Command git
Require-Command docker
if (-not (Get-Command wsl.exe -ErrorAction SilentlyContinue)) { throw "WSL2 is not installed." }
wsl --status
if ($LASTEXITCODE -ne 0) { throw "WSL status check failed (exit $LASTEXITCODE)." }
docker compose version
if ($LASTEXITCODE -ne 0) { throw "Docker Compose is unavailable." }
Write-Host "Prerequisite check complete."
