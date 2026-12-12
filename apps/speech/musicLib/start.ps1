param([int]$Port = 7860)

$ErrorActionPreference = 'Stop'
$python = if ($env:MUSICLIB_PYTHON) { $env:MUSICLIB_PYTHON } else { 'D:\conda_envs\cosyvoice\python.exe' }
if (!(Test-Path -LiteralPath $python)) {
    throw 'CosyVoice Python was not found. Set MUSICLIB_PYTHON to python.exe.'
}
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:GRADIO_ANALYTICS_ENABLED = 'False'
$env:NO_PROXY = '127.0.0.1,localhost'
Push-Location -LiteralPath $PSScriptRoot
try {
    & $python -u .\webui.py --port $Port
    if ($LASTEXITCODE -ne 0) { throw "MusicLib exited with code $LASTEXITCODE." }
} finally {
    Pop-Location
}
