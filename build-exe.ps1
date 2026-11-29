param([string]$Python = (Join-Path $PSScriptRoot '.venv\Scripts\python.exe'))

$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    New-Item -ItemType Directory -Force 'build' | Out-Null
    & $Python scripts/make_icon.py assets/decision-ranking.svg build/decision-ranking.ico
    if ($LASTEXITCODE) { throw 'Icon generation failed.' }
    $buildArgs = @(
        '--noconfirm', '--workpath', 'build/pyinstaller', 'scripts/DecisionRanking.spec'
    )
    & $Python -m PyInstaller @buildArgs
    if ($LASTEXITCODE) { throw 'Windows build failed.' }
} finally {
    Pop-Location
}
