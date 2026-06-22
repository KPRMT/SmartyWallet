# Run this ONCE in your own terminal. It will prompt for the postgres
# superuser password (typed locally into psql, never logged anywhere).
#
#   powershell -ExecutionPolicy Bypass -File c:\KPRMT-Code\SmartyWallet\scripts\setup_db.ps1
#
$ErrorActionPreference = 'Stop'
$psql = "C:\Program Files\PostgreSQL\17\bin\psql.exe"
if (-not (Test-Path $psql)) { throw "psql not found at $psql" }

Write-Host "Creating role 'smarty' and databases (smartywallet, smartywallet_test)..."
Write-Host "Enter the postgres superuser password when prompted:" -ForegroundColor Yellow
& $psql -U postgres -h localhost -p 5432 -W -f "$PSScriptRoot\db_bootstrap.sql"

if ($LASTEXITCODE -eq 0) {
    Write-Host "`nDone. Role + databases are ready." -ForegroundColor Green
    Write-Host "Claude can now take over (schema, seed, tests) using smarty/smarty."
} else {
    Write-Host "`nBootstrap failed (exit $LASTEXITCODE). Check the password and try again." -ForegroundColor Red
}
