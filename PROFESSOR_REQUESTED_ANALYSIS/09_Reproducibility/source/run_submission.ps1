$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:PYTHONUTF8='1'
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:MPLCONFIGDIR=Join-Path $PSScriptRoot 'output/submission/private/mpl'
& .\.venv_nt10k\Scripts\python.exe -B -u -m submission.run
if ($LASTEXITCODE -ne 0) {throw 'Submission stopped. Inspect output/submission/private/tests.log and console.'}
