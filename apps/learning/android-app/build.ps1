param(
  [string]$SdkRoot = 'F:\sizhubazi\Vscode2022\BaziAndroid\.tools\android-sdk',
  [string]$JdkRoot = 'F:\sizhubazi\Vscode2022\BaziAndroid\.tools\jdk\jdk-17.0.18+8'
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$tools = Join-Path $SdkRoot 'build-tools\35.0.0'
$androidJar = Join-Path $SdkRoot 'platforms\android-35\android.jar'
$java = Join-Path $JdkRoot 'bin\java.exe'
$javac = Join-Path $JdkRoot 'bin\javac.exe'
$jar = Join-Path $JdkRoot 'bin\jar.exe'
$keytool = Join-Path $JdkRoot 'bin\keytool.exe'
$manifest = [xml](Get-Content -LiteralPath AndroidManifest.xml -Raw)
$appVersion = $manifest.manifest.GetAttribute('versionName', 'http://schemas.android.com/apk/res/android')
$apk = Join-Path 'release' "yuwen-daily-$appVersion.apk"
function Check-Exit([string]$phase) { if ($LASTEXITCODE -ne 0) { throw "$phase failed ($LASTEXITCODE)" } }
New-Item -ItemType Directory -Path 'build\classes','build\dex','release','.signing' -Force | Out-Null
& (Join-Path $tools 'aapt2.exe') compile --dir res -o build\resources.zip
Check-Exit 'Resource compile'
& (Join-Path $tools 'aapt2.exe') link -o build\unsigned.apk --manifest AndroidManifest.xml -I $androidJar -A assets build\resources.zip
Check-Exit 'Resource link'
$sources = @(Get-ChildItem -LiteralPath src -Recurse -Filter '*.java' | ForEach-Object FullName)
& $javac -encoding UTF-8 -source 8 -target 8 -classpath $androidJar -d build\classes @sources
Check-Exit 'Java compile'
& $jar cf build\classes.jar -C build\classes .
Check-Exit 'Class archive'
& $java -cp (Join-Path $tools 'lib\d8.jar') com.android.tools.r8.D8 --release --min-api 26 --lib $androidJar --output build\dex build\classes.jar
Check-Exit 'DEX compile'
& $jar uf build\unsigned.apk -C build\dex classes.dex
Check-Exit 'DEX packaging'
& (Join-Path $tools 'zipalign.exe') -f -p 4 build\unsigned.apk build\aligned.apk
Check-Exit 'ZIP alignment'
if (!(Test-Path -LiteralPath '.signing\password.txt')) {
  $passwordBytes = New-Object byte[] 32
  [System.Security.Cryptography.RandomNumberGenerator]::Fill($passwordBytes)
  [Convert]::ToBase64String($passwordBytes) | Set-Content -LiteralPath '.signing\password.txt' -NoNewline
}
$env:YUWEN_SIGNING_PASSWORD = Get-Content -LiteralPath '.signing\password.txt' -Raw
try {
  if (!(Test-Path -LiteralPath '.signing\release.p12')) {
    & $keytool -genkeypair -keystore .signing\release.p12 -storetype PKCS12 -storepass:env YUWEN_SIGNING_PASSWORD -keypass:env YUWEN_SIGNING_PASSWORD -alias yuwen -keyalg RSA -keysize 3072 -validity 10000 -dname 'CN=Yuwen Daily Offline App, OU=Personal Learning, O=Yuwen Daily, C=CN'
    Check-Exit 'Signing key generation'
  }
  & $java -jar (Join-Path $tools 'lib\apksigner.jar') sign --ks .signing\release.p12 --ks-key-alias yuwen --ks-pass env:YUWEN_SIGNING_PASSWORD --v4-signing-enabled false --out $apk build\aligned.apk
  Check-Exit 'APK signing'
} finally { Remove-Item Env:\YUWEN_SIGNING_PASSWORD -ErrorAction SilentlyContinue }
& $java -jar (Join-Path $tools 'lib\apksigner.jar') verify --verbose --print-certs $apk
Check-Exit 'Signature verification'
& (Join-Path $tools 'zipalign.exe') -c -p 4 $apk
Check-Exit 'Alignment verification'
$digest = (Get-FileHash -LiteralPath $apk -Algorithm SHA256).Hash.ToLower()
"$digest  yuwen-daily-$appVersion.apk" | Set-Content -LiteralPath "release\SHA256-$appVersion.txt"
Get-Item -LiteralPath $apk | Select-Object FullName,Length
