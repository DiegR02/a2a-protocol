$ErrorActionPreference = "Stop"

$ScriptsDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptsDir
$ProjectParent = Split-Path -Parent $ProjectRoot
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    throw "Virtual environment not found at $Python"
}

Start-Process `
    -FilePath $Python `
    -ArgumentList "-m", "a2a_project_template.runtime.example_agent.server" `
    -WorkingDirectory $ProjectParent `
    -WindowStyle Hidden

Write-Host "Started example_agent on port 9010."
