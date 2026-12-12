$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$destination = Join-Path $root 'release/粤语配音工作台-PC-1.0.0'
New-Item -ItemType Directory -Force -Path $destination | Out-Null
$compiler = 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$executable = Join-Path $destination '粤语配音工作台.exe'
& 'D:\conda_envs\cosyvoice\python.exe' -B (Join-Path $root 'desktop/make_icon.py')
if ($LASTEXITCODE -ne 0) { throw 'Desktop icon generation failed' }
& $compiler /nologo /target:winexe /platform:anycpu /optimize+ "/win32icon:$root/desktop/studio.ico" "/out:$executable" /reference:System.Windows.Forms.dll /reference:System.Web.Extensions.dll (Join-Path $root 'desktop/StudioLauncher.cs')
if ($LASTEXITCODE -ne 0) { throw 'Desktop compilation failed' }
@{project_root=$root;python='D:\conda_envs\cosyvoice\python.exe';port=7860} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $destination 'app-config.json') -Encoding UTF8
Copy-Item -LiteralPath (Join-Path $root '使用说明书.md') -Destination $destination -Force
@'
双击「粤语配音工作台.exe」打开独立应用窗口。已运行的工作台会直接复用，未运行时自动启动。
这是适配本电脑现有 Python、语音模型和项目目录的本机版；不是内置全部模型的通用离线安装器。
app-config.json 可修改实际项目路径、Python 路径和端口。工作台录音、音色和成品仍保存在原项目中。
窗口关闭后后台工作台继续运行，以免打断合成。在线新文稿需联网；本地模型不需要联网。
安卓端连接电脑模型：在电脑「手机连接」菜单开启连接，再把地址和配对码填写到手机 App。
'@ | Set-Content -LiteralPath (Join-Path $destination '电脑版使用说明.txt') -Encoding UTF8
Compress-Archive -LiteralPath $destination -DestinationPath (Join-Path $root 'release/粤语配音工作台-PC-1.0.0.zip') -Force
Write-Output $executable
