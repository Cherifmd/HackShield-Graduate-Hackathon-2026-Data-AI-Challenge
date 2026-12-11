param(
    [switch]$Full,
    [ValidateSet('local','hybrid')][string]$Mode = 'local'
)
$ErrorActionPreference = 'Stop'
$demoRoot = Split-Path $PSScriptRoot -Parent
$previousMode = $env:APP_MODE
Push-Location -LiteralPath $demoRoot
try {
    $composeArguments = @('compose', '-f', 'compose.yaml')
    if ($Full) {
        $requiredModels = @('models/yolo/VeriClaim_YOLO_pilot/best.pt', 'models/audio/faster-whisper-base/model.bin', 'models/e5/multilingual-e5-small-int8/onnx/model_qint8_avx512_vnni.onnx', 'models/ocr/PP-OCRv5_mobile_det/inference.pdiparams', 'models/ocr/latin_PP-OCRv5_mobile_rec/inference.pdiparams')
        foreach ($modelFile in $requiredModels) {
            if (-not (Test-Path -LiteralPath $modelFile)) { throw ('Missing private model: ' + $modelFile + '. See README model preparation commands.') }
        }
        foreach ($override in @('compose.models.yaml', 'compose.audio.yaml', 'compose.e5.yaml', 'compose.ocr.yaml')) { $composeArguments += @('-f', $override) }
    }
    $env:APP_MODE = $Mode
    & docker @composeArguments up --build -d
    if ($LASTEXITCODE -ne 0) { throw 'Docker startup failed' }
    New-Item -ItemType Directory -Path '.runtime' -Force | Out-Null
    & docker @composeArguments cp 'api:/storage/manager-access.json' '.runtime/docker-manager-access.json'
    if ($LASTEXITCODE -ne 0) { throw 'Operator access file was not copied' }
    Write-Output 'VeriClaim: http://localhost:3000'
    Write-Output 'Private manager access: .runtime/docker-manager-access.json'
} finally {
    $env:APP_MODE = $previousMode
    Pop-Location
}
