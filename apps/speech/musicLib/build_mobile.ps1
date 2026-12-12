param([string]$SdkRoot='F:\sizhubazi\Vscode2022\BaziAndroid\.tools\android-sdk',[string]$JdkRoot='F:\sizhubazi\Vscode2022\BaziAndroid\.tools\jdk\jdk-17.0.18+8')
$ErrorActionPreference='Stop'
$root=Join-Path $PSScriptRoot 'mobile'
$build=Join-Path $root 'build'
$release=Join-Path $PSScriptRoot 'release'
$tools=Join-Path $SdkRoot 'build-tools/35.0.0'
$android=Join-Path $SdkRoot 'platforms/android-35/android.jar'
$java=Join-Path $JdkRoot 'bin/java.exe'
$javac=Join-Path $JdkRoot 'bin/javac.exe'
$jar=Join-Path $JdkRoot 'bin/jar.exe'
$libraries=Join-Path $PSScriptRoot '../../learning/cantonese-app/libs'
New-Item -ItemType Directory -Force -Path $build,"$build/classes","$build/dex",$release,"$root/.signing" | Out-Null
function Invoke-Tool([string]$Tool,[string[]]$Arguments){& $Tool @Arguments;if($LASTEXITCODE -ne 0){throw "$Tool failed: $LASTEXITCODE"}}
$packAssets=Join-Path $build 'assets'
New-Item -ItemType Directory -Force -Path $packAssets | Out-Null
Get-ChildItem -LiteralPath "$root/assets" | Copy-Item -Destination $packAssets -Recurse -Force
Invoke-Tool 'node' @((Join-Path $PSScriptRoot '../../learning/cantonese-app/build_android_scripts.cjs'),$packAssets)
$jars=@(Get-ChildItem -LiteralPath $libraries -Filter '*.jar' | ForEach-Object FullName)
$checks=Get-Content -LiteralPath (Join-Path $libraries 'checksums.json') -Raw | ConvertFrom-Json
foreach($file in $jars){$name=Split-Path -Leaf $file;if((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant() -ne $checks.$name){throw "Dependency mismatch: $name"}}
Invoke-Tool (Join-Path $tools 'aapt2.exe') @('compile','--dir',"$root/res",'-o',"$build/resources.zip")
Invoke-Tool (Join-Path $tools 'aapt2.exe') @('link','-o',"$build/unsigned.apk",'--manifest',"$root/AndroidManifest.xml",'-I',$android,"$build/resources.zip")
$sources=@(Get-ChildItem -LiteralPath "$root/src" -Recurse -Filter '*.java' | ForEach-Object FullName)
Invoke-Tool $javac (@('-encoding','UTF-8','--release','8','-classpath',((@($android)+$jars)-join ';'),'-d',"$build/classes")+$sources)
Invoke-Tool $jar @('cf',"$build/classes.jar",'-C',"$build/classes",'.')
Invoke-Tool $java (@('-cp',"$tools/lib/d8.jar",'com.android.tools.r8.D8','--release','--min-api','26','--lib',$android,'--output',"$build/dex","$build/classes.jar")+$jars)
Invoke-Tool $jar @('uf',"$build/unsigned.apk",'-C',"$build/dex",'classes.dex')
Invoke-Tool 'python' @((Join-Path $PSScriptRoot '../../learning/cantonese-app/package_android_assets.py'),"$build/unsigned.apk",$packAssets)
Invoke-Tool (Join-Path $tools 'zipalign.exe') @('-f','4',"$build/unsigned.apk","$build/aligned.apk")
$password="$root/.signing/password.txt"
$key="$root/.signing/yuestudio.p12"
if(!(Test-Path -LiteralPath $password)){$bytes=New-Object byte[] 32;$rng=[Security.Cryptography.RandomNumberGenerator]::Create();try{$rng.GetBytes($bytes)}finally{$rng.Dispose()};[Convert]::ToBase64String($bytes)|Set-Content -LiteralPath $password -NoNewline}
$env:YUESTUDIO_PASSWORD=Get-Content -LiteralPath $password -Raw
try{
 if(!(Test-Path -LiteralPath $key)){Invoke-Tool (Join-Path $JdkRoot 'bin/keytool.exe') @('-genkeypair','-keystore',$key,'-storetype','PKCS12','-storepass:env','YUESTUDIO_PASSWORD','-alias','yuestudio','-keyalg','RSA','-keysize','3072','-validity','10000','-dname','CN=Yue Studio')}
 $apk=Join-Path $release '粤语配音工作台-Android-1.0.0.apk'
 Invoke-Tool $java @('-jar',"$tools/lib/apksigner.jar",'sign','--ks',$key,'--ks-key-alias','yuestudio','--ks-pass','env:YUESTUDIO_PASSWORD','--v4-signing-enabled','false','--out',$apk,"$build/aligned.apk")
 Invoke-Tool $java @('-jar',"$tools/lib/apksigner.jar",'verify','--verbose',$apk)
 Invoke-Tool (Join-Path $tools 'zipalign.exe') @('-c','4',$apk)
 Get-Item -LiteralPath $apk|Select-Object FullName,Length
}finally{Remove-Item Env:YUESTUDIO_PASSWORD -ErrorAction SilentlyContinue}
