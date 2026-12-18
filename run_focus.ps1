[CmdletBinding()]
param([switch]$Recompute)
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $env:PYTHONUTF8 = '1'
    $env:PYTHONHASHSEED = '104729'
    $env:OPENBLAS_NUM_THREADS = '1'
    $env:MKL_NUM_THREADS = '1'
    $env:OMP_NUM_THREADS = '1'
    $env:MPLCONFIGDIR = Join-Path $PSScriptRoot 'output\logs\mpl'
    $python = '.\.venv_nt10k\Scripts\python.exe'
    $optionsList = @()
    if ($Recompute) { $optionsList += '--recompute' }
    & $python -B -u -m phase_next.run @optionsList
    if ($LASTEXITCODE -ne 0) { throw 'Focus stage stopped. Inspect output/next.' }
    & $python -B -u audit_tools/build_independent.py
    if ($LASTEXITCODE -ne 0) { throw 'Archive build stopped.' }
}
finally { Pop-Location }
