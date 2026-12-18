[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    & .\run_pipeline.ps1
    if ($LASTEXITCODE -ne 0) { throw 'Master run failed' }
    & .\.venv_nt10k\Scripts\python.exe -X utf8 audit_tools/release.py
    if ($LASTEXITCODE -ne 0) { throw 'Evaluation certification failed' }
}
finally { Pop-Location }
