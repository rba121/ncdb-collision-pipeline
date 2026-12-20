# Source this in every terminal you use for Airflow:  source airflow/airflow_env.sh
_here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PROJECT_DIR="$_here"
export AIRFLOW_HOME="$_here/airflow/home"
export AIRFLOW__CORE__DAGS_FOLDER="$_here/airflow/dags"
export AIRFLOW__CORE__LOAD_EXAMPLES=False
unset PYTHONPATH                                  # a sourced ROS install adds its own python paths, which can shadow packages
export NCDB_PYTHON="$_here/.venv/bin/python"      # project env with pyspark (tasks use this, not Airflow's python)
[ -f "$_here/airflow/aws_env.sh" ] && source "$_here/airflow/aws_env.sh"   # optional: AWS_PROFILE, AWS_DEFAULT_REGION, BUCKET
source "$_here/.venv-airflow/bin/activate"
unset _here
echo "Airflow env ready. AIRFLOW_HOME=$AIRFLOW_HOME"
