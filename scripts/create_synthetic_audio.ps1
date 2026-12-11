$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$audioFolder = Join-Path (Split-Path $PSScriptRoot -Parent) '.runtime/audio-smoke'
New-Item -ItemType Directory -Path $audioFolder -Force | Out-Null
$syntheticVoice = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    $syntheticVoice.SelectVoice('Microsoft Hortense Desktop')
    $syntheticVoice.Rate = -1
    $syntheticVoice.SetOutputToWaveFile((Join-Path $audioFolder 'clear.wav'))
    $syntheticVoice.Speak('Le sinistre est une collision en stationnement. La date du sinistre est le 17 novembre 2026. Le montant est de 1850 euros.')
} finally {
    $syntheticVoice.Dispose()
}
Write-Output 'Synthetic French audio generated in .runtime/audio-smoke/clear.wav'
