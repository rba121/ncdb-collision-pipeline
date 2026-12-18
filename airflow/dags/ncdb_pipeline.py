"""One DAG, one year per run. UNTESTED. Airflow 2.x imports; Airflow 3 moved some (use the docs for your version).
Place each year's raw file in data/incoming/ncdb_<year>.csv (the source never updates, so ingest copies it)."""
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator

CD = "cd /opt/project && "
Y = "{{ params.year }}"
with DAG(dag_id="ncdb_yearly_pipeline", start_date=datetime(2024, 1, 1), schedule=None, catchup=False,
         params={"year": "2020", "rename_by_position": ""},   # set "--rename-by-position" for the French file
         default_args={"retries": 2, "retry_delay": timedelta(minutes=2), "execution_timeout": timedelta(minutes=45)},
         tags=["ncdb", "portfolio"]) as dag:
    ingest = BashOperator(task_id="ingest", bash_command=CD + f"python ingestion/download_ncdb.py --year {Y} --local-file data/incoming/ncdb_{Y}.csv")
    transform = BashOperator(task_id="transform", bash_command=CD + f"python -m pipeline.run_year --year {Y} {{{{ params.rename_by_position }}}}")
    validate = BashOperator(task_id="validate", bash_command=CD + f"python quality/checks.py {Y}")
    publish = BashOperator(task_id="publish_to_s3", bash_command=CD + f"bash scripts/publish.sh {Y}")
    register = BashOperator(task_id="register_partitions", bash_command=CD + f"bash scripts/register_partitions.sh {Y}")
    ingest >> transform >> validate >> publish >> register
