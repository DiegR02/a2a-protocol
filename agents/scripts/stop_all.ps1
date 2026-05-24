$ErrorActionPreference = "Stop"

$ports = 9001, 9002, 9003, 9004, 9005, 9006, 9007, 9008
$connections = Get-NetTCPConnection -LocalPort $ports -ErrorAction SilentlyContinue |
    Where-Object { $_.State -eq "Listen" }

foreach ($connection in $connections) {
    Stop-Process -Id $connection.OwningProcess -Force
    Write-Host "Stopped process $($connection.OwningProcess) on port $($connection.LocalPort)"
}

if (-not $connections) {
    Write-Host "No A2A agent processes found on ports 9001-9008."
}
