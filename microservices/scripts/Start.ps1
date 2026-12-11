$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
if (-not (Test-Path "$projectRoot/.env")) { throw 'Run Initialize-Environment.ps1 first.' }
docker info --format '{{.ServerVersion}}'
if ($LASTEXITCODE -ne 0) { throw 'Start the existing Docker Desktop application first.' }
# Explicit invocation of this script requests local image builds/pulls and containers.
docker compose --project-directory $projectRoot -f "$projectRoot/compose.yml" config --quiet
if ($LASTEXITCODE -ne 0) { throw 'Invalid Compose configuration.' }
docker compose --project-directory $projectRoot -f "$projectRoot/compose.yml" up -d --build --wait --wait-timeout 240
if ($LASTEXITCODE -ne 0) { throw 'Stack startup failed; inspect docker compose logs.' }
python (Join-Path $PSScriptRoot 'wait_ready.py')
if ($LASTEXITCODE -ne 0) { throw 'Gateway routing is not ready after discovery propagation.' }
Write-Host 'Containers requested. Run python scripts/verify.py for real readiness and scenario checks.'
exit 0
