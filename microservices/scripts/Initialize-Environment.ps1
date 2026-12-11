$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$envPath = Join-Path $projectRoot '.env'

function New-Secret {
    $secretBytes = New-Object byte[] 32
    $secretGenerator = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $secretGenerator.GetBytes($secretBytes) } finally { $secretGenerator.Dispose() }
    return [Convert]::ToBase64String($secretBytes)
}
$lines = if (Test-Path -LiteralPath $envPath) { @([System.IO.File]::ReadAllLines($envPath)) } else { @('DEMO_USERNAME=etudiant') }
$existingKeys = @($lines | Where-Object { $_ -match '^[A-Z_]+=' } | ForEach-Object { ($_ -split '=',2)[0] })
foreach ($key in @('DEMO_PASSWORD','PARTICIPANT_DB_PASSWORD','PARTICIPANT_DB_ROOT_PASSWORD','ROLE_DB_PASSWORD','ROLE_DB_ROOT_PASSWORD','GRAFANA_PASSWORD','EVENT_DB_PASSWORD','EVENT_DB_ROOT_PASSWORD','LOGISTICS_DB_PASSWORD','LOGISTICS_DB_ROOT_PASSWORD','FEEDBACK_DB_PASSWORD','FEEDBACK_DB_ROOT_PASSWORD','STATISTICS_DB_PASSWORD','STATISTICS_DB_ROOT_PASSWORD')) {
    if ($existingKeys -notcontains $key) { $lines += "$key=$(New-Secret)" }
}
[System.IO.File]::WriteAllLines($envPath, $lines, (New-Object System.Text.UTF8Encoding($false)))
Write-Host 'Preserved existing credentials and generated missing local keys; no credentials printed.'
