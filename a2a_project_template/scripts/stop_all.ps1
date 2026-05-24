$ErrorActionPreference = "Stop"

$ports = 9010
$connections = Get-NetTCPConnection -LocalPort $ports -ErrorAction SilentlyContinue |
    Where-Object { $_.State -eq "Listen" }

foreach ($connection in $connections) {
    Stop-Process -Id $connection.OwningProcess -Force
    Write-Host "Stopped process $($connection.OwningProcess) on port $($connection.LocalPort)"
}

if (-not $connections) {
    Write-Host "No template agent processes found on port 9010."
}
