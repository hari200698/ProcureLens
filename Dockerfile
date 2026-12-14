FROM apache/airflow:3.1.7-python3.12
ENV PROCURE_HOME=/opt/airflow/project PROCURE_STATE=/opt/airflow/output PROCURE_MODE=demo AIRFLOW__CORE__LOAD_EXAMPLES=False AIRFLOW__CORE__EXECUTOR=LocalExecutor
RUN mkdir -p /opt/airflow/project /opt/airflow/output
WORKDIR /opt/airflow/project
COPY --chown=airflow:root requirements.txt ./
RUN python -m venv .venv && .venv/bin/python -m pip install --no-cache-dir -r requirements.txt
COPY --chown=airflow:root . .
COPY --chown=airflow:root dags/procurelens.py /opt/airflow/dags/procurelens.py
CMD ["bash","-ec","airflow db migrate && airflow dags test procurelens_reconciliation && test -s /opt/airflow/output/$PROCURE_MODE/latest.html"]

