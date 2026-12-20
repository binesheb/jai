#requires -Version 5.1
$ErrorActionPreference = "Continue"
$Root = Join-Path $env:ProgramData "JAI"
$Repo = Join-Path $Root "repo"
$LogDir = Join-Path $Root "logs"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$Log = Join-Path $LogDir ("health-" + (Get-Date -Format "yyyyMMdd-HHmmss") + ".log")

function Log([string]$Message, [string]$Level = "INFO") {
  "$(Get-Date -Format o) [$Level] $Message" | Tee-Object -FilePath $Log -Append
}

$script:Failed = $false

function Check([string]$Name, [scriptblock]$Action) {
  try {
    & $Action 2>&1 | ForEach-Object { Log "$Name :: $($_.ToString())" }
    if ($LASTEXITCODE -and $LASTEXITCODE -ne 0) {
      throw "Exit code $LASTEXITCODE"
    }
    Log ("{0}: OK" -f $Name)
  } catch {
    Log ("{0}: FAIL :: {1}" -f $Name, $_.Exception.Message) "ERROR"
    $script:Failed = $true
  }
}

Log "JAI health check started."
$machinePath = [Environment]::GetEnvironmentVariable("Path", "Machine")
$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
$env:Path = "$machinePath;$userPath"

Check "Git" { git --version }
Check "WSL" { wsl --status }
Check "Docker" { docker version }
Check "Docker Compose" { docker compose version }

if (Test-Path (Join-Path $Repo "docker-compose.yml")) {
  Push-Location $Repo
  try {
    Check "Compose config" { docker compose config --quiet }
    Check "Services" { docker compose ps }

    $apiPort = 8000
    $webPort = 8080
    $envFile = Join-Path $Repo ".env"
    if (Test-Path -LiteralPath $envFile) {
      $settings = Get-Content -LiteralPath $envFile
      $apiSetting = $settings | Where-Object { $_.StartsWith("JAI_API_PORT=") } | Select-Object -First 1
      $webSetting = $settings | Where-Object { $_.StartsWith("JAI_WEB_PORT=") } | Select-Object -First 1
      if ($apiSetting) {
        $parsedPort = 0
        $value = ($apiSetting -split "=", 2)[1]
        if ([int]::TryParse($value, [ref]$parsedPort) -and $parsedPort -gt 0 -and $parsedPort -le 65535) {
          $apiPort = $parsedPort
        }
      }
      if ($webSetting) {
        $parsedPort = 0
        $value = ($webSetting -split "=", 2)[1]
        if ([int]::TryParse($value, [ref]$parsedPort) -and $parsedPort -gt 0 -and $parsedPort -le 65535) {
          $webPort = $parsedPort
        }
      }
    }

    Check "JAI API readiness" {
      $response = Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:$apiPort/health/ready" -TimeoutSec 10
      if ($response.StatusCode -ne 200) {
        throw "API readiness returned HTTP $($response.StatusCode)"
      }
      "HTTP $($response.StatusCode)"
    }

    Check "JAI Web workspace" {
      $response = Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:$webPort/" -TimeoutSec 10
      if ($response.StatusCode -ne 200) {
        throw "Web workspace returned HTTP $($response.StatusCode)"
      }
      "HTTP $($response.StatusCode)"
    }
  } finally {
    Pop-Location
  }
}

if ($script:Failed) {
  Log "JAI health check FAILED." "ERROR"
  Write-Host "JAI health check FAILED. Log: $Log" -ForegroundColor Red
  exit 1
}

Log "JAI health check PASSED."
Write-Host "JAI health check PASSED. Log: $Log" -ForegroundColor Green
