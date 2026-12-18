[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $env:PYTHONUTF8 = '1'
    $env:PYTHONHASHSEED = '104729'
    $env:OPENBLAS_NUM_THREADS = '1'
    $env:OMP_NUM_THREADS = '1'
    $env:MKL_NUM_THREADS = '1'
    $env:MPLCONFIGDIR = Join-Path $PSScriptRoot 'output\logs\mpl'
    & .\.venv_nt10k\Scripts\python.exe -B -u -m study.release
    if ($LASTEXITCODE -ne 0) { throw 'S1 stopped. Review the private log.' }
}
finally { Pop-Location }

