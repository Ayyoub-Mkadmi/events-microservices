param([switch]$WithPresentation)
$ErrorActionPreference='Stop'
$projectRoot=Split-Path $PSScriptRoot -Parent
foreach($script in @('verify.py','verify_failures.py','verify_platform.py','seed_demo.py','verify_browser.py','run_postman.py','verify_observability.py','capture_evidence.py','summarize_quality.py','prepare_delivery.py')) {
    python (Join-Path $PSScriptRoot $script)
    if($LASTEXITCODE -ne 0) { throw "Validation failed: $script" }
}
if($WithPresentation) {
    $presentationScript=Join-Path $projectRoot '../docs/presentation/Build-Presentation.ps1'
    powershell -NoProfile -ExecutionPolicy Bypass -File $presentationScript
    if($LASTEXITCODE -ne 0) { throw 'Presentation build failed.' }
    python (Join-Path $projectRoot '../docs/presentation/Validate-Presentation.py')
    if($LASTEXITCODE -ne 0) { throw 'Presentation validation failed.' }
}
Write-Host 'All technical validation scripts passed. See docs/evidence/runtime and docs/evidence/screenshots.'
exit 0
