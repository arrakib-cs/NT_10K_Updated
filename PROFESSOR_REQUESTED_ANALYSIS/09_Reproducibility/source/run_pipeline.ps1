[CmdletBinding()]
param([switch]$EvidenceOnly)
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$env:PYTHONNOUSERSITE = '1'
$env:PYTHONHASHSEED = '104729'
$env:OPENBLAS_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MPLCONFIGDIR = Join-Path $PSScriptRoot 'output\logs\mpl'
$interpreter = Join-Path $PSScriptRoot '.venv_nt10k\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $interpreter -PathType Leaf)) {
    throw 'Missing .venv_nt10k. See the locked 3.12 environment instructions in README.md.'
}
Push-Location -LiteralPath $PSScriptRoot
try {
    $pipelineArgs = @()
    if ($EvidenceOnly) { $pipelineArgs += '--evidence-only' }
    & $interpreter -u scripts/pipeline.py @pipelineArgs
    if ($LASTEXITCODE -ne 0) { throw "Pipeline stopped with exit code $LASTEXITCODE. Check output\logs." }
}
finally {
    Pop-Location
}
