"""Airflow 3. One active run owns the publication slot for a staged snapshot."""
from datetime import datetime, timedelta, timezone

from airflow.sdk import DAG
from airflow.providers.standard.operators.bash import BashOperator

with DAG(
    dag_id="procurelens_reconciliation",
    description="Validate an XES snapshot and publish a reconciled procurement report",
    start_date=datetime(2025, 1, 1, tzinfo=timezone.utc),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    dagrun_timeout=timedelta(hours=2),
    tags=["procurement","dbt"],
) as dag:
    previous = None
    for stage in ("ingest","validate_source","build_models","reconcile","render","publish"):
        current = BashOperator(
            task_id=stage,
            bash_command='set -eu; cd "$PROCURE_HOME"; . .venv/bin/activate; python stages.py '+stage,
            env={"PROCURE_RUN": "{{ run_id }}"},
            append_env=True,
            do_xcom_push=False,
            retries=0 if stage in ("validate_source","reconcile") else 1,
            retry_delay=timedelta(seconds=15),
            retry_exponential_backoff=True,
            execution_timeout=timedelta(minutes=30),
        )
        if previous is not None:
            previous >> current
        previous = current
