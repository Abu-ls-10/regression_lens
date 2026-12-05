# One-command setup for Windows PowerShell. macOS/Linux: scripts/setup.sh.
#
#   powershell -ExecutionPolicy Bypass -File scripts\setup.ps1                  # core
#   powershell -ExecutionPolicy Bypass -File scripts\setup.ps1 diffspot fc-siam  # + extras
#
# Profiles: core, diffspot, fc-siam, dino, uiclip. Creates .venv\ (override with
# $env:VENV), installs the package in editable mode, creates .env from
# .env.example if missing, then runs the tests ($env:SKIP_TESTS = "1" skips them).
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$venv = if ($env:VENV) { $env:VENV } else { ".venv" }

$extras = "dev,evaluation,figures"
foreach ($p in $args) {
    if ($p -eq "core") { continue }
    if (@("diffspot", "fc-siam", "dino", "uiclip") -notcontains $p) {
        throw "Unknown profile '$p'. Use: core, diffspot, fc-siam, dino, uiclip."
    }
    $extras = "$extras,$p"
}

function Invoke-Checked {
    param([string]$Exe, [string[]]$Arguments)
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Failed: $Exe $($Arguments -join ' ')" }
}

$python = Join-Path $venv "Scripts\python.exe"
if (-not (Test-Path $python)) {
    # The py launcher picks an installed Python 3.10 or later.
    Invoke-Checked "py" @("-3", "-c", "import sys; sys.exit(sys.version_info < (3, 10))")
    Write-Host "Creating $venv"
    Invoke-Checked "py" @("-3", "-m", "venv", $venv)
}
Invoke-Checked $python @("-m", "pip", "install", "--quiet", "--upgrade", "pip")
Write-Host "Installing regression-lens[$extras]"
Invoke-Checked $python @("-m", "pip", "install", "--quiet", "-e", ".[$extras]")

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example. Add OPENROUTER_API_KEY only if you will call Kimi or the judge."
}

if ($env:SKIP_TESTS -ne "1") { Invoke-Checked $python @("-m", "pytest", "-q") }

Write-Host ""
Write-Host "Ready. Use $python for every command."
Write-Host "Next: py -3 scripts\sanity_check.py   (checks each stage on its own and prints fixes)"
