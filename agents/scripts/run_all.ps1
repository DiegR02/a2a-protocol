$ErrorActionPreference = "Stop"

$ScriptsDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$AgentsDir = Split-Path -Parent $ScriptsDir
$ProjectRoot = Split-Path -Parent $AgentsDir
$Python = Join-Path $AgentsDir ".venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    throw "Virtual environment not found at $Python"
}

$services = @(
    @{ Name = "scanner"; Module = "agents.runtime.scanner.server" },
    @{ Name = "evidence"; Module = "agents.runtime.evidence.server" },
    @{ Name = "classifier"; Module = "agents.runtime.classifier.server" },
    @{ Name = "planner"; Module = "agents.runtime.planner.server" },
    @{ Name = "orchestrator"; Module = "agents.runtime.orchestrator.server" },
    @{ Name = "advisor"; Module = "agents.runtime.advisor.server" },
    @{ Name = "workspace_worker"; Module = "agents.runtime.workspace_worker.server" },
    @{ Name = "publisher"; Module = "agents.runtime.publisher.server" }
)

foreach ($service in $services) {
    Start-Process `
        -FilePath $Python `
        -ArgumentList "-m", $service.Module `
        -WorkingDirectory $ProjectRoot `
        -WindowStyle Hidden

    Write-Host "Started $($service.Name)"
}

Write-Host "Agents available on ports 9001, 9002, 9003, 9004, 9005, 9006, 9007 and 9008."
