$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$pythonPath = Join-Path $projectRoot ".venv\Scripts\python.exe"
$backendPath = Join-Path $projectRoot "backend"
$frontendPath = Join-Path $projectRoot "frontend"
$apiProcess = $null

Push-Location $projectRoot
try {
    if (-not (Test-Path $pythonPath)) {
        py -3.11 -m venv (Join-Path $projectRoot ".venv")
        if ($LASTEXITCODE -ne 0) { throw "Could not create the Python virtual environment." }
    }
    & $pythonPath -m pip install -r (Join-Path $backendPath "requirements.txt")
    if ($LASTEXITCODE -ne 0) { throw "Could not install the API requirements." }

    Push-Location $frontendPath
    try {
        npm install
        if ($LASTEXITCODE -ne 0) { throw "Could not install frontend requirements." }
    }
    finally { Pop-Location }

    $apiOut = Join-Path $env:TEMP "quantum-intelligence-api.out.log"
    $apiErr = Join-Path $env:TEMP "quantum-intelligence-api.err.log"
    $apiProcess = Start-Process -FilePath $pythonPath `
        -ArgumentList @("-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000") `
        -WorkingDirectory $backendPath -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput $apiOut -RedirectStandardError $apiErr

    $healthy = $false
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        try {
            $response = Invoke-WebRequest -Uri "http://127.0.0.1:8000/health" -TimeoutSec 2
            if ($response.StatusCode -eq 200) { $healthy = $true; break }
        }
        catch { Start-Sleep -Seconds 1 }
        if ($apiProcess.HasExited) { throw "The API exited during startup. See $apiErr" }
    }
    if (-not $healthy) { throw "The API did not become healthy. See $apiErr" }

    Write-Host "API: http://127.0.0.1:8000"
    Write-Host "UI:  http://127.0.0.1:3000"
    Push-Location $frontendPath
    try {
        npm run dev -- --hostname 127.0.0.1
        if ($LASTEXITCODE -ne 0) { throw "The frontend exited with an error." }
    }
    finally { Pop-Location }
}
finally {
    if ($apiProcess -and -not $apiProcess.HasExited) { Stop-Process -Id $apiProcess.Id -Force }
    Pop-Location
}
