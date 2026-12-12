param(
 [string]$SdkRoot='F:\sizhubazi\Vscode2022\BaziAndroid\.tools\android-sdk',
 [string]$JdkRoot='F:\sizhubazi\Vscode2022\BaziAndroid\.tools\jdk\jdk-17.0.18+8'
)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$tools=Join-Path $SdkRoot 'build-tools\35.0.0'
$androidJar=Join-Path $SdkRoot 'platforms\android-35\android.jar'
$java=Join-Path $JdkRoot 'bin\java.exe'
$javac=Join-Path $JdkRoot 'bin\javac.exe'
$jar=Join-Path $JdkRoot 'bin\jar.exe'
$keytool=Join-Path $JdkRoot 'bin\keytool.exe'
$apk='release\chongqing-recite-check-1.0.0.apk'
function Check-Exit([string]$phase){if($LASTEXITCODE -ne 0){throw "$phase failed ($LASTEXITCODE)"}}
New-Item -ItemType Directory -Path 'build\classes','build\dex','build\native-sense','build\assets-sense','release','.signing' -Force | Out-Null
foreach($name in @('index.html','model-sense.zip','praise.wav','NOTICE.txt')){Copy-Item -LiteralPath "assets\$name" -Destination 'build\assets-sense' -Force}
& (Join-Path $tools 'aapt2.exe') compile --dir res -o build\resources.zip
Check-Exit 'Resource compile'
& (Join-Path $tools 'aapt2.exe') link -o build\unsigned.apk --manifest AndroidManifest.xml -I $androidJar -A build\assets-sense -0 wav build\resources.zip
Check-Exit 'Resource link'
$sherpa='vendor\sherpa-cpu\classes.jar'
$kotlin='vendor\kotlin-stdlib-1.9.25.jar'
$classPath="$androidJar;$sherpa;$kotlin"
$sources=@(Get-ChildItem -LiteralPath src -Recurse -Filter '*.java' | ForEach-Object FullName)
& $javac -encoding UTF-8 -source 8 -target 8 -classpath $classPath -d build\classes @sources
Check-Exit 'Java compile'
& $jar cf build\classes.jar -C build\classes .
Check-Exit 'Class archive'
& $java -cp (Join-Path $tools 'lib\d8.jar') com.android.tools.r8.D8 --release --min-api 26 --lib $androidJar --output build\dex build\classes.jar $sherpa $kotlin
Check-Exit 'DEX compile'
& $jar uf build\unsigned.apk -C build\dex classes.dex
Check-Exit 'DEX packaging'
foreach($abi in @('arm64-v8a','armeabi-v7a','x86','x86_64')){
 $target=Join-Path 'build\native-sense\lib' $abi
 New-Item -ItemType Directory -Path $target -Force | Out-Null
 Copy-Item -LiteralPath "vendor\sherpa-cpu\jni\$abi\libsherpa-onnx-jni.so" -Destination $target -Force
 if(Test-Path -LiteralPath "vendor\sherpa-cpu\jni\$abi\libonnxruntime.so"){Copy-Item -LiteralPath "vendor\sherpa-cpu\jni\$abi\libonnxruntime.so" -Destination $target -Force}
}
& $jar uf build\unsigned.apk -C build\native-sense lib
Check-Exit 'Native libraries'
& (Join-Path $tools 'zipalign.exe') -f -p 4 build\unsigned.apk build\aligned.apk
Check-Exit 'ZIP alignment'
if(!(Test-Path -LiteralPath '.signing\password.txt')){
 $bytes=New-Object byte[] 32
 [System.Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
 [Convert]::ToBase64String($bytes) | Set-Content -LiteralPath '.signing\password.txt' -NoNewline
}
$env:RECITATION_SIGNING_PASSWORD=Get-Content -LiteralPath '.signing\password.txt' -Raw
try{
 if(!(Test-Path -LiteralPath '.signing\release.p12')){
  & $keytool -genkeypair -keystore .signing\release.p12 -storetype PKCS12 -storepass:env RECITATION_SIGNING_PASSWORD -keypass:env RECITATION_SIGNING_PASSWORD -alias recitation -keyalg RSA -keysize 3072 -validity 10000 -dname 'CN=Chongqing Recitation Check, O=Personal Study, C=CN'
  Check-Exit 'Signing key generation'
 }
 & $java -jar (Join-Path $tools 'lib\apksigner.jar') sign --ks .signing\release.p12 --ks-key-alias recitation --ks-pass env:RECITATION_SIGNING_PASSWORD --v4-signing-enabled false --out $apk build\aligned.apk
 Check-Exit 'APK signing'
}finally{Remove-Item Env:\RECITATION_SIGNING_PASSWORD -ErrorAction SilentlyContinue}
& $java -jar (Join-Path $tools 'lib\apksigner.jar') verify --verbose --print-certs $apk
Check-Exit 'Signature verification'
& (Join-Path $tools 'zipalign.exe') -c -p 4 $apk
Check-Exit 'Alignment verification'
$digest=(Get-FileHash -LiteralPath $apk -Algorithm SHA256).Hash.ToLower()
"$digest  chongqing-recite-check-1.0.0.apk" | Set-Content -LiteralPath release\SHA256.txt
Get-Item -LiteralPath $apk | Select-Object FullName,Length
