#requires -Version 5.1
param(
  [string]$ChatModel = "",
  [string]$EmbeddingModel = "embeddinggemma",
  [switch]$Gpu
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoDir = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$EnvFile = Join-Path $RepoDir ".env"
if (-not (Test-Path -LiteralPath $EnvFile)) {
  throw "JAI .env file not found. Run the JAI installer first."
}

function Assert-ModelName([string]$Name, [string]$Label) {
  if ([string]::IsNullOrWhiteSpace($Name) -or $Name -notmatch '^[A-Za-z0-9._:/-]+$') {
    throw "$Label is invalid. Use an Ollama model name such as gemma4:e2b or embeddinggemma."
  }
}

function Get-EnvValue([string]$Key) {
  $line = Get-Content -LiteralPath $EnvFile | Where-Object { $_ -match ("^" + [regex]::Escape($Key) + "=") } | Select-Object -First 1
  if ($line) { return ($line -split "=", 2)[1].Trim() }
  return ""
}

function Set-EnvValue([string]$Key, [string]$Value) {
  $lines = @(Get-Content -LiteralPath $EnvFile)
  $pattern = "^" + [regex]::Escape($Key) + "="
  $found = $false
  for ($i = 0; $i -lt $lines.Count; $i++) {
    if ($lines[$i] -match $pattern) {
      $lines[$i] = "$Key=$Value"
      $found = $true
    }
  }
  if (-not $found) { $lines += "$Key=$Value" }
  $lines | Set-Content -LiteralPath $EnvFile -Encoding UTF8

  $identity = [Security.Principal.WindowsIdentity]::GetCurrent().Name
  & icacls.exe $EnvFile /inheritance:r /grant:r "*S-1-5-18:(F)" "*S-1-5-32-544:(F)" "$($identity):(F)" | Out-Null
  if ($LASTEXITCODE -ne 0) { throw "Could not secure the JAI .env file after updating model settings." }
}

Assert-ModelName $EmbeddingModel "Embedding model"
if ([string]::IsNullOrWhiteSpace($ChatModel)) {
  $ChatModel = Get-EnvValue "JAI_CHAT_MODEL"
}
if (-not [string]::IsNullOrWhiteSpace($ChatModel)) {
  Assert-ModelName $ChatModel "Chat model"
}

$composeRuntimeArgs = @("-f", "docker-compose.yml")
$composeDownloadArgs = @("-f", "docker-compose.yml", "-f", "docker-compose.ai-download.yml")
if ($Gpu) {
  $gpuFile = Join-Path $RepoDir "docker-compose.ai-gpu.yml"
  if (-not (Test-Path -LiteralPath $gpuFile)) { throw "GPU Compose overlay is missing." }
  $composeRuntimeArgs += @("-f", "docker-compose.ai-gpu.yml")
  $composeDownloadArgs += @("-f", "docker-compose.ai-gpu.yml")
}

Push-Location $RepoDir
$downloadNetworkAttached = $false
try {
  Write-Host "Starting the private Ollama runtime..." -ForegroundColor Cyan
  & docker compose @composeDownloadArgs --profile ai up -d ollama
  if ($LASTEXITCODE -ne 0) { throw "Could not start the Ollama runtime." }
  $downloadNetworkAttached = $true

  $ready = $false
  for ($attempt = 1; $attempt -le 60; $attempt++) {
    & docker compose @composeDownloadArgs --profile ai exec -T ollama ollama list *> $null
    if ($LASTEXITCODE -eq 0) { $ready = $true; break }
    Start-Sleep -Seconds 2
  }
  if (-not $ready) { throw "Ollama did not become ready within 120 seconds." }

  Set-EnvValue "JAI_OLLAMA_BASE_URL" "http://ollama:11434"
  Set-EnvValue "JAI_EMBEDDING_MODEL" $EmbeddingModel

  Write-Host "Pulling embedding model: $EmbeddingModel" -ForegroundColor Cyan
  & docker compose @composeDownloadArgs --profile ai exec -T ollama ollama pull $EmbeddingModel
  if ($LASTEXITCODE -ne 0) { throw "Embedding model download failed." }

  if (-not [string]::IsNullOrWhiteSpace($ChatModel)) {
    Set-EnvValue "JAI_CHAT_MODEL" $ChatModel
    Write-Host "Pulling chat model: $ChatModel" -ForegroundColor Cyan
    & docker compose @composeDownloadArgs --profile ai exec -T ollama ollama pull $ChatModel
    if ($LASTEXITCODE -ne 0) { throw "Chat model download failed." }
  } else {
    Write-Host "No chat model selected. Local embeddings are ready; set JAI_CHAT_MODEL after selecting a model for this hardware." -ForegroundColor Yellow
  }

  Write-Host "Removing temporary Internet access from the Ollama container..." -ForegroundColor Cyan
  & docker compose @composeRuntimeArgs --profile ai up -d --force-recreate ollama
  if ($LASTEXITCODE -ne 0) { throw "Could not return Ollama to the private network." }
  $downloadNetworkAttached = $false

  Write-Host "Restarting JAI API and web gateway with the selected model configuration..." -ForegroundColor Cyan
  & docker compose @composeRuntimeArgs --profile ai up -d api web ollama
  if ($LASTEXITCODE -ne 0) { throw "Could not restart JAI services after model setup." }

  Write-Host "Local AI runtime setup completed." -ForegroundColor Green
  Write-Host "Check model availability in the JAI AI Assistant page."
} finally {
  if ($downloadNetworkAttached) {
    Write-Warning "Model provisioning did not finish cleanly. Removing temporary Internet access from Ollama."
    & docker compose @composeRuntimeArgs --profile ai up -d --force-recreate ollama
    if ($LASTEXITCODE -ne 0) {
      Write-Warning "Could not detach the temporary Ollama download network. Inspect Docker networking before using JAI AI features."
    }
  }
  Pop-Location
}
