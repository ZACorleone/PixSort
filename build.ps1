param([string]$Python="python", [string]$Iscc="ISCC.exe", [switch]$LocalEntry)
$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
$platform=$env:QT_QPA_PLATFORM
try {
    $env:QT_QPA_PLATFORM=$null
    & $Python tools/models.py
    if($LASTEXITCODE){throw "Offline AI verification failed"}
    & $Python make_brand.py
    if($LASTEXITCODE){throw "Icon generation failed"}
    & $Python -m PyInstaller --noconfirm PixSort.spec
    if($LASTEXITCODE){throw "App build failed"}
    $test=Start-Process -FilePath "$PSScriptRoot\dist\PixSort\PixSort.exe" -ArgumentList '--self-test' -WindowStyle Hidden -WorkingDirectory "$PSScriptRoot\build" -PassThru -Wait
    if($test.ExitCode -ne 0){throw "Runtime check failed. See build/check.log"}
    & $Python installer/prepare.py --local-entry dist/PixSort
    if($LASTEXITCODE){throw "Payload verification failed"}
    & $Iscc /Q installer/setup.iss
    if($LASTEXITCODE){throw "Setup build failed"}
    if($LocalEntry){
        & $Iscc /Q /DLocalEntry installer/setup.iss
        if($LASTEXITCODE){throw "Local entry build failed"}
    }
} finally {
    $env:QT_QPA_PLATFORM=$platform
    Pop-Location
}
