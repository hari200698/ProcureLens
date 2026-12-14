@echo off
setlocal
cd /d "%~dp0"
if not exist "state\bpi\BPI2019.xes" (
  echo Stage the original BPI archive in state\bpi\BPI2019.xes first.
  exit /b 1
)
if not exist "state\airflow-real" mkdir "state\airflow-real"
echo Testing the full BPI archive in the existing Airflow image. Allow several minutes.
docker run --rm --mount "type=bind,source=%cd%\state\bpi\BPI2019.xes,target=/input/BPI2019.xes,readonly" --mount "type=bind,source=%cd%\state\airflow-real,target=/opt/airflow/output" -e PROCURE_MODE=bpi -e PROCURE_INPUT=/input/BPI2019.xes procurelens-check:local > "state\airflow-real\airflow-test.log" 2>&1
if errorlevel 1 (
  echo See state\airflow-real\airflow-test.log
  exit /b 1
)
echo Full archive DAG completed. See state\airflow-real\bpi\latest.html
