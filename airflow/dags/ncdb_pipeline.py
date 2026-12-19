"""NCDB yearly pipeline, local version (no AWS).

One DAG run processes ONE year: check the input file -> ingest -> transform (PySpark) -> SQL checks -> reconciliation report.
Trigger it by hand with a year (the source never updates, so there is no schedule). The DAG only runs commands: the logic
stays in ingestion/, pipeline/, quality/ and scripts/. Tested with Airflow 3.3.2.

Environment (set by airflow/airflow_env.sh):
  PROJECT_DIR   project root (default: two folders above this file)
  NCDB_PYTHON   python of the PROJECT virtualenv that has pyspark (default: $PROJECT_DIR/.venv/bin/python)
"""
import os
from datetime import timedelta
from pathlib import Path

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, Param

PROJECT_DIR = os.environ.get("PROJECT_DIR") or str(Path(__file__).resolve().parents[2])
PY = os.environ.get("NCDB_PYTHON") or f"{PROJECT_DIR}/.venv/bin/python"
Y = "{{ params.year }}"
FRENCH = "{{ '--rename-by-position' if params.french_headers else '' }}"

with DAG(
    dag_id="ncdb_yearly_pipeline",
    description="Process one NCDB year: ingest, PySpark transform, SQL checks, reconciliation",
    schedule=None,                      # source never updates: trigger by hand, one year per run
    catchup=False,
    is_paused_upon_creation=False,
    max_active_runs=1,                  # one Spark job at a time (laptop memory)
    params={
        "year": Param("2020", type="string", enum=["2019", "2020", "2021"], description="Year to process"),
        "french_headers": Param(False, type="boolean", description="Tick for the French 2021 file (renames headers by position)"),
    },
    default_args={"retries": 2, "retry_delay": timedelta(minutes=1), "execution_timeout": timedelta(minutes=45)},
    tags=["ncdb", "portfolio", "local"],
    doc_md=__doc__,
) as dag:
    check_input = BashOperator(
        task_id="check_input", retries=0, cwd=PROJECT_DIR,
        bash_command=(f'test -f data/incoming/ncdb_{Y}.csv || {{ echo "Missing data/incoming/ncdb_{Y}.csv: '
                      f'copy the source CSV there first"; exit 1; }}; ls -l data/incoming/ncdb_{Y}.csv'),
    )
    ingest = BashOperator(
        task_id="ingest", cwd=PROJECT_DIR,
        bash_command=f"{PY} ingestion/download_ncdb.py --year {Y} --local-file data/incoming/ncdb_{Y}.csv",
    )
    transform = BashOperator(
        task_id="transform", cwd=PROJECT_DIR,
        bash_command=f"{PY} -m pipeline.run_year --year {Y} {FRENCH}",
    )
    validate = BashOperator(
        task_id="validate", cwd=PROJECT_DIR, bash_command=f"{PY} quality/checks.py {Y}",
    )
    reconcile = BashOperator(
        task_id="reconcile_report", retries=0, cwd=PROJECT_DIR,
        bash_command=f"{PY} scripts/reconcile_report.py {Y}",
    )
    check_input >> ingest >> transform >> validate >> reconcile
