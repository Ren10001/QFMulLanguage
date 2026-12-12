param([string[]]$OnlyIds=@())
$ErrorActionPreference='Stop'
$speaker=New-Object -ComObject SAPI.SpVoice
$voices=@($speaker.GetVoices())
$voice=$voices | Where-Object {$_.GetDescription() -match 'Zira|David|English'} | Select-Object -First 1
if(!$voice){throw 'No offline English voice available.'}
$speaker.Voice=$voice
$speaker.Rate=-1
$bank=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'assets\bank.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$wordDir=Join-Path $PSScriptRoot 'assets\words'
$tempDir=Join-Path $PSScriptRoot 'build\speech'
New-Item -ItemType Directory -Path $wordDir,$tempDir -Force | Out-Null
$ffmpegFile=Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'tools\imageio_ffmpeg\binaries') -Filter '*ffmpeg*.exe' | Select-Object -First 1
if(!$ffmpegFile){throw 'Audio encoder missing.'}
$total=$bank.items.Count
$i=0
foreach($word in $bank.items){
 $i++
 $target=Join-Path $wordDir ($word.id+'.ogg')
 if($OnlyIds.Count -gt 0 -and $OnlyIds -notcontains $word.id){continue}
 if((Test-Path -LiteralPath $target) -and $OnlyIds.Count -eq 0){continue}
 $wavFile=Join-Path $tempDir ($word.id+'.wav')
 $stream=New-Object -ComObject SAPI.SpFileStream
 $stream.Format.Type=22
 $stream.Open($wavFile,3,$false)
 try{
  $speaker.AudioOutputStream=$stream
  $spoken=if($word.speech){$word.speech}else{$word.word}
  [void]$speaker.Speak($spoken,0)
 }finally{$stream.Close()}
 & $ffmpegFile.FullName -hide_banner -loglevel error -nostdin -y -i $wavFile -ar 22050 -ac 1 -c:a libvorbis -q:a 3 $target
 if($LASTEXITCODE -ne 0){throw ('Audio encoding failed: '+$word.word)}
 Remove-Item -LiteralPath $wavFile
 if($i % 200 -eq 0){Write-Output "English audio $i / $total"}
}
$voice.GetDescription() | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'build\audio-voice.txt') -Encoding UTF8
Write-Output "English audio ready: $total"
