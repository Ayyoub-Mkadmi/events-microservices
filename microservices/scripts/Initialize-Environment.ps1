$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$envPath = Join-Path $projectRoot '.env'
if (Test-Path -LiteralPath $envPath) { Write-Host '.env already exists; preserved.'; exit 0 }
function New-Secret {
    $secretBytes = New-Object byte[] 32
    $secretGenerator = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $secretGenerator.GetBytes($secretBytes) } finally { $secretGenerator.Dispose() }
    return [Convert]::ToBase64String($secretBytes)
}
$lines = @('DEMO_USERNAME=etudiant')
foreach ($key in @('DEMO_PASSWORD','PARTICIPANT_DB_PASSWORD','PARTICIPANT_DB_ROOT_PASSWORD','ROLE_DB_PASSWORD','ROLE_DB_ROOT_PASSWORD','GRAFANA_PASSWORD')) {
    $lines += "$key=$(New-Secret)"
}
[System.IO.File]::WriteAllLines($envPath, $lines, (New-Object System.Text.UTF8Encoding($false)))
Write-Host 'Generated local .env; no credentials printed.'
