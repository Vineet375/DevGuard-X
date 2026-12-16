$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $root
$python = Join-Path $root ".venv\Scripts\python.exe"
if (!(Test-Path $python) -or !(Test-Path frontend/node_modules)) {
    throw "Complete the README installation steps first."
}
$server = Start-Process -FilePath $python -ArgumentList "-m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000" -WindowStyle Hidden -PassThru
try {
    Start-Sleep -Seconds 2
    if ($server.HasExited) { throw "API failed to start. Check port 8000." }
    npm.cmd --prefix frontend run dev
} finally {
    if (!$server.HasExited) { Stop-Process -Id $server.Id }
}
