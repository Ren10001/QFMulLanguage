$ErrorActionPreference = 'Stop'
$destination = Join-Path $PSScriptRoot 'assets\praise.wav'
$speaker = New-Object -ComObject SAPI.SpVoice
$available = @($speaker.GetVoices())
$chinese = $available | Where-Object { $_.GetDescription() -match 'Chinese|Huihui|Yaoyao|中文|汉语' } | Select-Object -First 1
if (!$chinese) { throw 'No Chinese offline synthesis voice is installed.' }
$speaker.Voice = $chinese
$speaker.Rate = 0
$stream = New-Object -ComObject SAPI.SpFileStream
$stream.Format.Type = 22
$stream.Open($destination, 3, $false)
try {
  $speaker.AudioOutputStream = $stream
  [void]$speaker.Speak('太棒了！这次背诵检查通过！坚持每天练习，你会越来越熟练。', 0)
} finally { $stream.Close() }
$fixtureStream = New-Object -ComObject SAPI.SpFileStream
$fixtureStream.Format.Type = 22
$fixtureStream.Open((Join-Path $PSScriptRoot 'build\recitation-fixture.wav'), 3, $false)
try {
  $speaker.AudioOutputStream = $fixtureStream
  [void]$speaker.Speak('风急天高猿啸哀，渚清沙白鸟飞回。无边落木萧萧下，不尽长江滚滚来。万里悲秋常作客，百年多病独登台。艰难苦恨繁霜鬓，潦倒新停浊酒杯。', 0)
} finally { $fixtureStream.Close() }
Get-Item -LiteralPath $destination | Select-Object Name,Length
$chinese.GetDescription()
