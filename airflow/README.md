# Running the NCDB pipeline with Airflow (local, no Docker, no AWS)

The DAG `ncdb_yearly_pipeline` processes ONE year per run:
`check_input -> ingest -> transform (PySpark) -> validate (SQL checks) -> reconcile_report`.
Airflow only runs the commands; all logic stays in `ingestion/`, `pipeline/`, `quality/` and `scripts/`.
Pinned to Airflow 3.3.2 (needs Python >= 3.10). Airflow lives in its own virtualenv (`.venv-airflow`); the tasks use the project
virtualenv (`.venv`) that already has PySpark, so the two never mix.

## One-time setup
```bash
cd ~/ncdb-pipeline
# the three source CSVs must be in data/incoming/ as ncdb_2019.csv, ncdb_2020.csv, ncdb_2021.csv
bash airflow/setup_airflow.sh        # creates .venv-airflow, about 1-2 minutes
```

## Start Airflow (one terminal, leave it running)
```bash
cd ~/ncdb-pipeline
source airflow/airflow_env.sh
airflow standalone
```
It prints a login (username `admin` and a generated password; if you miss it, look in `airflow/home/` for the generated passwords file).
Open http://localhost:8080.

## Run a year
UI: DAGs -> `ncdb_yearly_pipeline` -> Trigger -> choose the year. **Tick `french_headers` for 2021** (the file has French headers).
Run one year at a time (`max_active_runs=1`).

Command line (no UI needed, in a second terminal after `source airflow/airflow_env.sh`):
```bash
airflow dags test ncdb_yearly_pipeline --conf '{"year":"2020","french_headers":false}'
airflow dags test ncdb_yearly_pipeline --conf '{"year":"2021","french_headers":true}'
```
A good run ends with `RECONCILIATION OK` in the `reconcile_report` task log.

## What to test
1. **Idempotency:** run 2020 twice; `data/run_logs/summary_2020.json` must be identical (`diff` a saved copy).
2. **Failure:** move `data/incoming/ncdb_2019.csv` away and run 2019; `check_input` fails at once and nothing else starts. Move it back.
3. **Retries:** rename `quality/checks.py` to `checks.py.bak`, run a year, watch `validate` fail and retry twice (1 minute apart), then rename it back.
4. **Backfill:** run 2019, 2020 and 2021 one after another; all three years must coexist under `data/curated/*/year=YYYY`.

## Stop / reset
Ctrl+C stops it. `rm -rf airflow/home` resets Airflow's database and logs (the pipeline outputs in `data/` are untouched).

## Troubleshooting
- `.venv/bin/python: No such file`: set `export NCDB_PYTHON=/full/path/to/python` (the python that has pyspark) before starting Airflow.
- `java: command not found` in a task: install JDK 17 (see the main README).
- Task fails instantly with a Python import error: you probably started Airflow without `source airflow/airflow_env.sh`.
- Port 8080 busy: stop whatever uses it, or `airflow standalone` will tell you which port it picked.

## Status
Run in the Airflow UI (`airflow standalone`, Airflow 3.3.2, Python 3.10) on the real 2020 file: all five tasks green, `RECONCILIATION OK`.
Retries: with `quality/checks.py` temporarily renamed, `validate` failed 3 times (1 + 2 retries), `reconcile_report` ended upstream-failed;
after restoring the file, clearing `validate` and its downstream task completed the run without repeating the transform.
All three years (2019, 2020, French 2021) were run through the UI and coexist under `data/curated/*/year=YYYY`; rerunning 2020 left `summary_2020.json` identical; a missing input file stopped the run at `check_input`.
`airflow dags test` also ran 2020, the French 2021 file and a missing-input failure.
AWS tasks (publish to S3, register Athena partitions) are NOT in this DAG; they are added at the AWS step.
