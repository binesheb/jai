#requires -Version 5.1
$ErrorActionPreference = "Continue"
$Root = Join-Path $env:ProgramData "JAI"
$Repo = Join-Path $Root "repo"
$LogDir = Join-Path $Root "logs"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$Log = Join-Path $LogDir ("health-" + (Get-Date -Format "yyyyMMdd-HHmmss") + ".log")
function Log([string]$m,[string]$l="INFO"){ "$(Get-Date -Format o) [$l] $m" | Tee-Object -FilePath $Log -Append }
$failed=$false
function Check([string]$name,[scriptblock]$action){
  try {
    & $action 2>&1 | ForEach-Object { Log "$name :: $($_.ToString())" }
    if($LASTEXITCODE -and $LASTEXITCODE -ne 0){ throw "Exit code $LASTEXITCODE" }
    Log "${name}: OK"
  } catch { Log ("{0}: FAIL :: {1}" -f $name, $_.Exception.Message) "ERROR"; $script:failed=$true }
}
Log "JAI health check started."
$env:Path = "$([Environment]::GetEnvironmentVariable("Path","Machine"));$([Environment]::GetEnvironmentVariable("Path","User"))"
Check "Git" { git --version }
Check "WSL" { wsl --status }
Check "Docker" { docker version }
Check "Docker Compose" { docker compose version }
if(Test-Path (Join-Path $Repo "docker-compose.yml")){
  Push-Location $Repo
  try {
    Check "Compose config" { docker compose config --quiet }
    Check "Services" { docker compose ps }
    $apiPort = 8000
    $webPort = 8080
    $envFile = Join-Path $Repo ".env"
    if(Test-Path -LiteralPath $envFile){
      $settings = Get-Content -LiteralPath $envFile
      foreach($setting in $settings){
        if($setting -match '^JAI_API_PORT=(\d+)
  }
  finally { Pop-Location }
}
if($failed){ Log "JAI health check FAILED." "ERROR"; Write-Host "JAI health check FAILED. Log: $Log" -ForegroundColor Red; exit 1 }
Log "JAI health check PASSED."
Write-Host "JAI health check PASSED. Log: $Log" -ForegroundColor Green
){ $apiPort = [int]$Matches[1] }
        if($setting -match '^JAI_WEB_PORT=(\d+)
  }
  finally { Pop-Location }
}
if($failed){ Log "JAI health check FAILED." "ERROR"; Write-Host "JAI health check FAILED. Log: $Log" -ForegroundColor Red; exit 1 }
Log "JAI health check PASSED."
Write-Host "JAI health check PASSED. Log: $Log" -ForegroundColor Green
){ $webPort = [int]$Matches[1] }
      }
    }
    Check "JAI API readiness" {
      $response = Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:$apiPort/health/ready" -TimeoutSec 10
      if($response.StatusCode -ne 200){ throw "API readiness returned HTTP $($response.StatusCode)" }
      "HTTP $($response.StatusCode)"
    }
    Check "JAI Web workspace" {
      $response = Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:$webPort/" -TimeoutSec 10
      if($response.StatusCode -ne 200){ throw "Web workspace returned HTTP $($response.StatusCode)" }
      "HTTP $($response.StatusCode)"
    }
  }
  finally { Pop-Location }
}
if($failed){ Log "JAI health check FAILED." "ERROR"; Write-Host "JAI health check FAILED. Log: $Log" -ForegroundColor Red; exit 1 }
Log "JAI health check PASSED."
Write-Host "JAI health check PASSED. Log: $Log" -ForegroundColor Green
