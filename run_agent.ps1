param([int]$Port = 8502)

$ErrorActionPreference = 'Stop'
$projectPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$appPath = Join-Path $PSScriptRoot 'app.py'
if (-not (Test-Path -LiteralPath $projectPython)) {
    throw 'Project environment is missing. Create .venv and install requirements.txt first.'
}

Push-Location -LiteralPath $PSScriptRoot
try {
    & $projectPython -m streamlit run $appPath --server.address 127.0.0.1 --server.port $Port --server.headless true --browser.gatherUsageStats false
    if ($LASTEXITCODE -ne 0) { throw "Streamlit exited with code $LASTEXITCODE" }
}
finally {
    Pop-Location
}
