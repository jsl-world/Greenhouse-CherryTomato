$repo = Split-Path -Parent $PSScriptRoot
Set-Location "$repo\backend"

& "$repo\.venv\Scripts\python.exe" -m pytest -q
