param(
    [string]$BasePython = 'D:\conda_envs\cosyvoice\python.exe',
    [switch]$SkipModelDownload
)

$ErrorActionPreference = 'Stop'
$app = Split-Path -Parent $PSScriptRoot
$root = Join-Path $app 'build\sovits'
$source = Join-Path $root 'GPT-SoVITS-20250606v2pro'
$py = Join-Path $root 'env\Scripts\python.exe'
New-Item -ItemType Directory -Force -Path $root,"$root\downloads","$root\temp","$root\bin" | Out-Null

function Check([string]$step) {
    if ($LASTEXITCODE -ne 0) { throw "$step failed with exit code $LASTEXITCODE." }
}

if (!(Test-Path -LiteralPath "$source\api_v2.py")) {
    $zip = Join-Path $root 'downloads\source-v2pro.zip'
    & curl.exe -fsSL --retry 2 --connect-timeout 10 'https://codeload.github.com/RVC-Boss/GPT-SoVITS/zip/refs/tags/20250606v2pro' -o $zip
    Check 'GPT-SoVITS source download'
    Expand-Archive -LiteralPath $zip -DestinationPath $root -Force
}

$ffmpeg = Get-Command ffmpeg.exe -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1
if (!$ffmpeg) {
    $tools = Join-Path (Split-Path -Parent $app) 'english-app\tools'
    if (Test-Path -LiteralPath $tools) {
        $ffmpeg = Get-ChildItem -LiteralPath $tools -Recurse -Filter 'ffmpeg*.exe' |
            Select-Object -ExpandProperty FullName -First 1
    }
}
if (!$ffmpeg) { throw 'FFmpeg is required. Add ffmpeg.exe to PATH, then run setup again.' }
Copy-Item -LiteralPath $ffmpeg -Destination "$root\bin\ffmpeg.exe" -Force

if (!(Test-Path -LiteralPath $BasePython)) { $BasePython = (Get-Command python.exe).Source }
$base = Split-Path -Parent $BasePython
$env:Path = "$base\Library\bin;$env:Path"
$env:TEMP = "$root\temp"
$env:TMP = "$root\temp"
$env:PIP_CACHE_DIR = "$root\pip-cache"
$env:PIP_REQUIRE_VIRTUALENV = '1'
$env:PYTHONUTF8 = '1'
& $BasePython -B -c 'import sys; sys.exit(sys.version_info[:2] != (3, 10))'
Check 'Python 3.10 check'
if (!(Test-Path -LiteralPath $py)) {
    & $BasePython -m venv --system-site-packages "$root\env"
    Check 'Isolated environment setup'
}
& $py -B -c 'import torch, torchaudio'
if ($LASTEXITCODE -ne 0) {
    & $py -m pip install --index-url https://download.pytorch.org/whl/cpu 'torch==2.5.1' 'torchaudio==2.5.1'
    Check 'CPU PyTorch install'
}

$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
if (Test-Path -LiteralPath $vswhere) {
    $vs = & $vswhere -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -latest -property installationPath
    if ($vs) { & "$vs\Common7\Tools\Launch-VsDevShell.ps1" -Arch amd64 -HostArch amd64 -SkipAutomaticLocation }
}
& $py -m pip --disable-pip-version-check install --index-url https://pypi.org/simple --timeout 30 --retries 2 -r "$PSScriptRoot\requirements-cpu.txt"
Check 'Inference dependency install'
if (!$SkipModelDownload) {
    & $py -B "$PSScriptRoot\download_models.py" "$source\GPT_SoVITS\pretrained_models"
    Check 'Inference model download'
}
