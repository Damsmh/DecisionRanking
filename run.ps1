# Запуск приложения в виртуальном окружении проекта.
$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) {
    Write-Host 'Виртуальное окружение не найдено. Создаю...'
    python -m venv (Join-Path $PSScriptRoot '.venv')
    & $python -m pip install -r (Join-Path $PSScriptRoot 'requirements.txt')
}
& $python -m app.main
