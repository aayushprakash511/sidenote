$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
function Check-Exit {
    if ($LASTEXITCODE -ne 0) { throw "Previous command failed ($LASTEXITCODE)." }
}
if (-not (Test-Path ".venv\Scripts\python.exe")) {
    py -m venv .venv
    Check-Exit
}
$Python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
& $Python -m pip install -r requirements-build.txt
Check-Exit
& $Python -m unittest discover -s tests -v
Check-Exit
& $Python -m PyInstaller --noconfirm --clean --windowed --onedir --name SideNote --icon assets/sidenote.ico run_sidenote.py
Check-Exit
Copy-Item LICENSE, README.md, THIRD_PARTY.md, TESTING.md -Destination "dist\SideNote"
& $Python collect_notices.py "dist\SideNote\licenses"
Check-Exit
Compress-Archive -Path "dist\SideNote" -DestinationPath "dist\SideNote-Windows.zip" -Force
Write-Host "Built dist\SideNote\SideNote.exe and dist\SideNote-Windows.zip"
