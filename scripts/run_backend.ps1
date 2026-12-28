$repo = Split-Path -Parent $PSScriptRoot
Set-Location "$repo\backend"

& "$repo\.venv\Scripts\python.exe" -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
