$ErrorActionPreference = 'Stop'
$studioRoot = Join-Path $PSScriptRoot '../../speech/musicLib'
$python = if ($env:MUSICLIB_PYTHON) { $env:MUSICLIB_PYTHON } else { 'D:\conda_envs\cosyvoice\python.exe' }
$env:PYTHONUTF8 = '1'
& $python -B -u (Join-Path $studioRoot 'microsoft_server.py') --open-app
if ($LASTEXITCODE -ne 0) { throw 'Microsoft online speech service stopped. See the error above.' }
