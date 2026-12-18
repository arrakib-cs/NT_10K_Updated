[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
  $env:PYTHONUTF8='1'
  $env:PYTHONHASHSEED='104729'
  $env:OPENBLAS_NUM_THREADS='1'
  $env:MKL_NUM_THREADS='1'
  $env:OMP_NUM_THREADS='1'
  $env:MPLCONFIGDIR=Join-Path $PSScriptRoot 'TRUST_SCORE_V2\private\mpl'
  & .\.venv_nt10k\Scripts\python.exe -B -u -m TRUST_SCORE_V2.run
  if ($LASTEXITCODE -ne 0) { throw 'Trust Score V2 stopped. See private logs.' }
}
finally { Pop-Location }

