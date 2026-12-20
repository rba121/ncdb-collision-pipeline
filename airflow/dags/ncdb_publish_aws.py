"""NCDB publish-to-AWS DAG: take ONE already-processed local year to S3 and Athena.

check_local_outputs -> check_aws_access -> publish_to_s3 -> register_partitions -> athena_reconcile

Run ncdb_yearly_pipeline for the year first (or tick `publish_to_aws` there to chain this DAG automatically).
Needs BUCKET, AWS_PROFILE and AWS_DEFAULT_REGION in the environment Airflow was started from
(see airflow/aws_env.example.sh). The Athena tables must already exist (python scripts/athena_run.py data/create_tables.sql).
"""
import os
from datetime import timedelta
from pathlib import Path

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, Param

PROJECT_DIR = os.environ.get("PROJECT_DIR") or str(Path(__file__).resolve().parents[2])
PY = os.environ.get("NCDB_PYTHON") or f"{PROJECT_DIR}/.venv/bin/python"
Y = "{{ params.year }}"

with DAG(
    dag_id="ncdb_publish_aws",
    description="Publish one processed NCDB year to S3, register Athena partitions, reconcile counts in Athena",
    schedule=None,
    catchup=False,
    is_paused_upon_creation=False,
    max_active_runs=1,
    params={"year": Param("2020", type="string", enum=["2019", "2020", "2021"], description="Year to publish")},
    default_args={"retries": 2, "retry_delay": timedelta(minutes=1), "execution_timeout": timedelta(minutes=20)},
    tags=["ncdb", "portfolio", "aws"],
    doc_md=__doc__,
) as dag:
    check_local = BashOperator(
        task_id="check_local_outputs", retries=0, cwd=PROJECT_DIR,
        bash_command=f"{PY} scripts/reconcile_report.py {Y}",       # refuses to publish a year that did not reconcile locally
    )
    check_aws = BashOperator(
        task_id="check_aws_access", retries=0, cwd=PROJECT_DIR,
        bash_command=('test -n "$BUCKET" || { echo "BUCKET is not set: create airflow/aws_env.sh '
                      '(see airflow/aws_env.example.sh) and restart Airflow"; exit 1; }; '
                      'aws sts get-caller-identity --query Arn --output text'),
    )
    publish = BashOperator(task_id="publish_to_s3", cwd=PROJECT_DIR, bash_command=f"bash scripts/publish.sh {Y}")
    register = BashOperator(task_id="register_partitions", cwd=PROJECT_DIR, bash_command=f"bash scripts/register_partitions.sh {Y}")
    reconcile = BashOperator(task_id="athena_reconcile", retries=0, cwd=PROJECT_DIR, bash_command=f"{PY} scripts/athena_reconcile.py {Y}")
    check_local >> check_aws >> publish >> register >> reconcile
