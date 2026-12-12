param(
    [switch]$NoBrowser,
    [switch]$BrowserHttp
)

$ErrorActionPreference = 'Stop'
$app = Split-Path -Parent $PSScriptRoot
$root = Join-Path $app 'build\sovits'
$source = Join-Path $root 'GPT-SoVITS-20250606v2pro'
$py = Join-Path $root 'env\Scripts\python.exe'
$ffmpeg = Join-Path $root 'bin\ffmpeg.exe'
$session = Join-Path $root 'session.txt'
if (!(Test-Path -LiteralPath $py) -or !(Test-Path -LiteralPath "$source\api_v2.py") -or !(Test-Path -LiteralPath $ffmpeg)) {
    throw 'Run sovits\setup.ps1 before starting GPT-SoVITS.'
}

function Get-VoiceSession {
    if (!(Test-Path -LiteralPath $session)) { return }
    try {
        $candidate = ([string](Get-Content -LiteralPath $session -Raw)).Trim()
        if ($candidate -notmatch '^[A-Za-z0-9_-]{43}$') { return }
        $health = Invoke-RestMethod -UseBasicParsing -Uri 'http://127.0.0.1:9881/api/health' `
            -Headers @{Authorization="Bearer $candidate"} -TimeoutSec 4
        if ($health.ready -is [bool] -and $health.voices) {
            return @{Token = $candidate; Ready = $health.ready; Protocol = $health.protocol}
        }
    } catch {
        # An old session file can remain after the service stops.
    }
}

function Wait-VoiceSession($engine, $bridge) {
    $deadline = [DateTime]::UtcNow.AddMinutes(5)
    do {
        if ($engine -and $engine.HasExited) { throw "GPT-SoVITS stopped. See $root\logs\engine.err.log." }
        if ($bridge -and $bridge.HasExited) { throw "The voice bridge stopped. See $root\logs\bridge.err.log." }
        $current = Get-VoiceSession
        if ($current -and $current.Ready) { return $current.Token }
        Start-Sleep -Seconds 1
    } while ([DateTime]::UtcNow -lt $deadline)
    throw "GPT-SoVITS did not become ready within 5 minutes. See $root\logs."
}

function Quoted([string]$value) { return '"' + $value + '"' }

function Open-VoicePage([string]$token) {
    $entry = if ($BrowserHttp) { 'http://127.0.0.1:9881/' } else { ([Uri]::new("$app\assets\index.html")).AbsoluteUri }
    $page = "$entry#sovits=$token"
    $chrome = Join-Path $env:ProgramFiles 'Google\Chrome\Application\chrome.exe'
    if (Test-Path -LiteralPath $chrome) {
        Start-Process -FilePath $chrome -ArgumentList @((Quoted $page))
    } else {
        Start-Process $page
    }
}

$existing = Get-VoiceSession
if ($existing) {
    if ($existing.Protocol -ne 6) { throw 'Close the previous voice launcher, then run this launcher again to use the updated speech processing.' }
    Write-Host 'Reusing the running local voice service.'
    if (!$NoBrowser) {
        $token = if ($existing.Ready) { $existing.Token } else { Wait-VoiceSession }
        Open-VoicePage $token
    }
    return
}

foreach ($port in 9880,9881) {
    $client = [Net.Sockets.TcpClient]::new()
    try {
        $client.Connect('127.0.0.1', $port)
        throw "Port $port is already in use. Close the previous local voice session first."
    } catch [Net.Sockets.SocketException] {
        # The port is available.
    } finally {
        $client.Dispose()
    }
}

$venvHome = (Get-Content -LiteralPath "$root\env\pyvenv.cfg" | Where-Object { $_ -match '^home\s*=' } | Select-Object -First 1) -replace '^home\s*=\s*', ''
New-Item -ItemType Directory -Force -Path "$root\temp","$root\logs" | Out-Null
$env:Path = "$root\bin;$venvHome\Library\bin;$env:Path"
$env:TEMP = "$root\temp"
$env:TMP = "$root\temp"
$env:NLTK_DATA = "$root\nltk_data"
$env:PYTHONUTF8 = '1'
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:OMP_NUM_THREADS = '6'
$env:MKL_NUM_THREADS = '6'

$engine = $null
$bridge = $null
try {
    Write-Host 'Loading GPT-SoVITS. CPU startup can take a few minutes. Keep this window open.'
    $engine = Start-Process -FilePath $py -WorkingDirectory $source -ArgumentList @(
        '-B','-u',(Quoted "$PSScriptRoot\offline.py"),'api_v2.py','-a','127.0.0.1','-p','9880','-c',(Quoted "$PSScriptRoot\tts_cpu.yaml")
    ) -WindowStyle Hidden -PassThru -RedirectStandardOutput "$root\logs\engine.out.log" -RedirectStandardError "$root\logs\engine.err.log"
    $bridge = Start-Process -FilePath $py -WorkingDirectory $app -ArgumentList @(
        '-B','-u',(Quoted "$PSScriptRoot\server.py"),'--runtime',(Quoted $root),'--ffmpeg',(Quoted $ffmpeg)
    ) -WindowStyle Hidden -PassThru -RedirectStandardOutput "$root\logs\bridge.out.log" -RedirectStandardError "$root\logs\bridge.err.log"

    $token = Wait-VoiceSession $engine $bridge
    if (!$NoBrowser) { Open-VoicePage $token }
    Write-Host "Local voice session started. Close this window or press Ctrl+C to stop."
    Write-Host "Logs: $root\logs"
    while ($true) {
        $engine.Refresh()
        $bridge.Refresh()
        if ($engine.HasExited) { throw "GPT-SoVITS stopped. See $root\logs\engine.err.log." }
        if ($bridge.HasExited) { throw "The voice bridge stopped. See $root\logs\bridge.err.log." }
        Start-Sleep -Seconds 1
    }
} finally {
    foreach ($child in $bridge,$engine) {
        if ($child) {
            $child.Refresh()
            if (!$child.HasExited) { Stop-Process -Id $child.Id }
        }
    }
}
