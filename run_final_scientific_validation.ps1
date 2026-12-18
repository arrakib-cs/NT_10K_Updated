param([switch]$Rebuild, [string]$Through = "release")
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:PYTHONUTF8 = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:PYTHONHASHSEED = '104729'
$env:MPLCONFIGDIR = Join-Path $PSScriptRoot 'NT10K_FINAL_SCIENTIFIC_VALIDATION/private/mpl'
$Python = Join-Path $PSScriptRoot '.venv_nt10k/Scripts/python.exe'
$Arguments = @('-B','-u','-m','NT10K_FINAL_SCIENTIFIC_VALIDATION.src.runner',$Through)
if ($Rebuild) { $Arguments += '--rebuild' }
& $Python @Arguments
if ($LASTEXITCODE -ne 0) { throw 'Validation failed. Inspect the private stage log.' }
