$ErrorActionPreference = 'Continue'
Set-Location $PSScriptRoot
$dest = Join-Path $PWD 'state/airflow-local'
New-Item -ItemType Directory -Force $dest | Out-Null
$log = Join-Path $dest 'airflow-test.log'
docker build -t procurelens-check:local . 2>&1 | Tee-Object -FilePath $log
if ($LASTEXITCODE) { throw 'Image build failed' }
docker run --rm --mount "type=bind,source=$dest,target=/opt/airflow/output" procurelens-check:local 2>&1 | Tee-Object -Append -FilePath $log
if ($LASTEXITCODE) { throw 'Airflow test failed' }
Write-Output 'Check state/airflow-local/demo/latest.html'

