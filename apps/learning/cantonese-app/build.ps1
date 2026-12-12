param(
    [string]$SdkRoot = $env:ANDROID_SDK_ROOT,
    [string]$JdkRoot = $env:JAVA_HOME,
    [string]$Ffmpeg,
    [string]$TypeScript
)

$ErrorActionPreference = 'Stop'
$toolRoot = 'F:\sizhubazi\Vscode2022\BaziAndroid\.tools'
if (!$SdkRoot) { $SdkRoot = Join-Path $toolRoot 'android-sdk' }
if (!$JdkRoot) { $JdkRoot = Join-Path $toolRoot 'jdk\jdk-17.0.18+8' }
$androidTools = Join-Path $SdkRoot 'build-tools\35.0.0'
$androidJar = Join-Path $SdkRoot 'platforms\android-35\android.jar'
$java = Join-Path $JdkRoot 'bin\java.exe'
$javac = Join-Path $JdkRoot 'bin\javac.exe'
$jar = Join-Path $JdkRoot 'bin\jar.exe'
$keytool = Join-Path $JdkRoot 'bin\keytool.exe'
$aapt2 = Join-Path $androidTools 'aapt2.exe'
$zipalign = Join-Path $androidTools 'zipalign.exe'
$apksigner = Join-Path $androidTools 'lib\apksigner.jar'
$d8 = Join-Path $androidTools 'lib\d8.jar'

function Invoke-BuildTool([string]$Tool, [string[]]$Arguments) {
    & $Tool @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Tool failed with exit code $LASTEXITCODE." }
}

Push-Location -LiteralPath $PSScriptRoot
try {
    if (!$Ffmpeg) {
        $Ffmpeg = Join-Path $PSScriptRoot 'build/sovits/bin/ffmpeg.exe'
        if (!(Test-Path -LiteralPath $Ffmpeg)) { $Ffmpeg = (Get-Command ffmpeg.exe -ErrorAction Stop).Source }
    }
    $androidAssets = 'build/android-assets'
    New-Item -ItemType Directory -Force -Path build/classes,build/dex,release,.signing,$androidAssets | Out-Null
    Copy-Item -LiteralPath index.template.html -Destination "$androidAssets/index.html" -Force
    Copy-Item -LiteralPath assets/app.js,assets/courses.js,assets/jyutping.js,assets/pronunciation.js,assets/language.js,assets/lost-song.js,assets/song-qianqian.js,assets/video-songs.js,assets/microsoft-audio.js,assets/microsoft-speech.js,assets/reading-bank.js,assets/speech-audio.js,assets/style.css,assets/song-media,assets/android-video,assets/android-original,assets/vendor -Destination $androidAssets -Recurse -Force
    Invoke-BuildTool 'node' (@('build_android_scripts.cjs', $androidAssets) + @($TypeScript | Where-Object { $_ }))
    Invoke-BuildTool 'python' @('build_pc.py',$Ffmpeg,'--android-pcm',"$androidAssets/pcm")
    Invoke-BuildTool $aapt2 @('compile','--dir','res','-o','build/resources.zip')
    Invoke-BuildTool $aapt2 @('link','-o','build/unsigned.apk','--manifest','AndroidManifest.xml','-I',$androidJar,'build/resources.zip')
    $sources = @(Get-ChildItem -LiteralPath src -Recurse -Filter '*.java' | ForEach-Object FullName)
    $libraries = @(Get-ChildItem -LiteralPath libs -Filter '*.jar' | ForEach-Object FullName)
    $checksums = Get-Content -LiteralPath 'libs/checksums.json' -Raw | ConvertFrom-Json
    foreach ($library in $libraries) {
        $name = Split-Path -Leaf $library
        if ((Get-FileHash -LiteralPath $library -Algorithm SHA256).Hash.ToLowerInvariant() -ne $checksums.$name) { throw "Dependency checksum mismatch: $name" }
    }
    $classPath = (@($androidJar) + $libraries) -join ';'
    Invoke-BuildTool $javac (@('-encoding','UTF-8','--release','8','-classpath',$classPath,'-d','build/classes') + $sources)
    Invoke-BuildTool $jar @('cf','build/classes.jar','-C','build/classes','.')
    Invoke-BuildTool $java (@('-cp',$d8,'com.android.tools.r8.D8','--release','--min-api','26','--lib',$androidJar,'--output','build/dex','build/classes.jar') + $libraries)
    Invoke-BuildTool $jar @('uf','build/unsigned.apk','-C','build/dex','classes.dex')
    Invoke-BuildTool 'python' @('package_android_assets.py','build/unsigned.apk',$androidAssets)
    Invoke-BuildTool $zipalign @('-f','4','build/unsigned.apk','build/aligned.apk')

    $passwordPath = '.signing/password.txt'
    $keyPath = '.signing/yuechuang.p12'
    if (!(Test-Path -LiteralPath $passwordPath)) {
        $bytes = New-Object byte[] 32
        $random = [System.Security.Cryptography.RandomNumberGenerator]::Create()
        try { $random.GetBytes($bytes) } finally { $random.Dispose() }
        [Convert]::ToBase64String($bytes) | Set-Content -LiteralPath $passwordPath -NoNewline
    }
    $env:YUECHUANG_KEY_PASSWORD = Get-Content -LiteralPath $passwordPath -Raw
    try {
        if (!(Test-Path -LiteralPath $keyPath)) {
            Invoke-BuildTool $keytool @('-genkeypair','-keystore',$keyPath,'-storetype','PKCS12','-storepass:env','YUECHUANG_KEY_PASSWORD','-alias','yuechuang','-keyalg','RSA','-keysize','3072','-validity','10000','-dname','CN=Yue Journey')
        }
        [xml]$manifest = Get-Content -LiteralPath 'AndroidManifest.xml' -Raw -Encoding UTF8
        $androidNamespace = 'http://schemas.android.com/apk/res/android'
        $appLabel = $manifest.manifest.application.GetAttribute('label', $androidNamespace)
        $version = $manifest.manifest.GetAttribute('versionName', $androidNamespace)
        $apk = "release/$appLabel-$version.apk"
        Invoke-BuildTool $java @('-jar',$apksigner,'sign','--ks',$keyPath,'--ks-key-alias','yuechuang','--ks-pass','env:YUECHUANG_KEY_PASSWORD','--v4-signing-enabled','false','--out',$apk,'build/aligned.apk')
        Invoke-BuildTool $java @('-jar',$apksigner,'verify','--verbose',$apk)
        Invoke-BuildTool $zipalign @('-c','4',$apk)
        Get-Item -LiteralPath $apk | Select-Object FullName,Length
    } finally {
        Remove-Item Env:YUECHUANG_KEY_PASSWORD -ErrorAction SilentlyContinue
    }
} finally {
    Pop-Location
}
