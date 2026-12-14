@echo off
setlocal
cd /d "%~dp0"
if not exist "state\airflow-local" mkdir "state\airflow-local"
echo Building the smaller Airflow test image. Progress is in state\airflow-local\lite.log.
docker build --progress=plain -f Dockerfile.lite -t procurelens-check:lite . > "state\airflow-local\lite.log" 2>&1
if errorlevel 1 goto failed
echo Running the six Airflow tasks...
docker run --rm --mount "type=bind,source=%cd%\state\airflow-local,target=/opt/airflow/output" procurelens-check:lite > "state\airflow-local\airflow-test.log" 2>&1
if errorlevel 1 goto failed
echo Test passed. Open state\airflow-local\demo\latest.html
exit /b 0
:failed
echo Test stopped. See state\airflow-local for logs.
exit /b 1
