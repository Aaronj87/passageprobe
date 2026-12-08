# PassageProbe: one-command start (Windows PowerShell).
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (-not (Test-Path ".venv")) {
    python -m venv .venv
    .venv\Scripts\pip install -q -r requirements.txt
}
Write-Host "PassageProbe running at http://127.0.0.1:5000"
& .venv\Scripts\python app.py
