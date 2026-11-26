$ErrorActionPreference='Stop'
[Console]::InputEncoding=[Text.UTF8Encoding]::new()
$payload=[Console]::In.ReadToEnd() | ConvertFrom-Json
Add-Type -AssemblyName System.Speech
$speaker=[System.Speech.Synthesis.SpeechSynthesizer]::new()
try {
 $speaker.Rate=[Math]::Max(-10,[Math]::Min(10,[int]$payload.rate))
 $speaker.Volume=[Math]::Max(0,[Math]::Min(100,[int]$payload.volume))
 $text=[string]$payload.text
 if ($text.Length -gt 400) {throw 'Speech input too long'}
 if ($payload.outputPath) {$speaker.SetOutputToWaveFile([string]$payload.outputPath)}
 $speaker.Speak($text)
} finally {$speaker.Dispose()}
