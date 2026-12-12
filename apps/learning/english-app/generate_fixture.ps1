$ErrorActionPreference='Stop'
$speaker=New-Object -ComObject SAPI.SpVoice
$voice=@($speaker.GetVoices()) | Where-Object {$_.GetDescription() -match 'Zira|David|English'} | Select-Object -First 1
if(!$voice){throw 'No English voice'}
$speaker.Voice=$voice
$speaker.Rate=-1
$targets='avoid, gather, enable, matter, main, appointment, invent, invention, rise, turn, expect, achieve, collect, improve, library, decision, challenge, protect, environment, opportunity.'
$destination=Join-Path $PSScriptRoot 'build\english-20-words.wav'
$stream=New-Object -ComObject SAPI.SpFileStream
$stream.Format.Type=22
$stream.Open($destination,3,$false)
try{$speaker.AudioOutputStream=$stream;[void]$speaker.Speak($targets,0)}finally{$stream.Close()}
Get-Item -LiteralPath $destination | Select-Object Name,Length
