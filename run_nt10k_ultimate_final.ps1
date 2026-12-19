[CmdletBinding()]
param([switch]$Rebuild)
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
$env:PYTHONUTF8 = "1"
$env:OPENBLAS_NUM_THREADS = "1"
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
$env:MPLCONFIGDIR = Join-Path $PSScriptRoot "NT10K_ULTIMATE_FINAL\private\mpl"
$python = Join-Path $PSScriptRoot ".venv_nt10k\Scripts\python.exe"
$opts = @()
if ($Rebuild) { $opts += "--rebuild" }
& $python -B -u -m NT10K_ULTIMATE_FINAL.src.runner @opts
if ($LASTEXITCODE -ne 0) { throw "Ultimate annual notice build failed at an audited stage." }
