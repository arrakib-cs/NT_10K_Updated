$ErrorActionPreference='Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $env:PYTHONUTF8='1'
    $env:PYTHONNOUSERSITE='1'
    $env:PYTHONHASHSEED='104729'
    $env:OMP_NUM_THREADS='1'
    $env:OPENBLAS_NUM_THREADS='1'
    $env:MKL_NUM_THREADS='1'
    $env:MPLCONFIGDIR=Join-Path $PSScriptRoot 'output/professor/cache/mpl'
    $python=Join-Path $PSScriptRoot '.venv_nt10k/Scripts/python.exe'
    if (-not (Test-Path -LiteralPath 'output/professor/deps/pyarrow/__init__.py')) {
        $source=@()
        if (Test-Path -LiteralPath 'output/professor/wheels/pyarrow-18.1.0-cp312-cp312-win_amd64.whl') {
            $source=@('--no-index','--find-links','output/professor/wheels')
        }
        & $python -B -m pip install --disable-pip-version-check --no-deps --require-hashes --only-binary=:all: --no-compile --target output/professor/deps @source -r professor/parquet.lock
        if ($LASTEXITCODE -ne 0) {throw 'Parquet dependency unavailable.'}
    }
    & $python -B -u -m professor.run
    if ($LASTEXITCODE -ne 0) {throw 'Analysis stopped. See console and local test log.'}
} finally {Pop-Location}
