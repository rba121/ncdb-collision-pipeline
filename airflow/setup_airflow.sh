#!/usr/bin/env bash
# One-time: create a SEPARATE virtualenv for Airflow (keeps it away from the project's PySpark env).
# Usage: bash airflow/setup_airflow.sh      Pinned to Airflow 3.3.2 with the official constraints file.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
AF=3.3.2
PYV=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
python3 -m venv .venv-airflow
. .venv-airflow/bin/activate
pip install -q --upgrade pip
pip install "apache-airflow==$AF" --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-$AF/constraints-$PYV.txt"
airflow version
