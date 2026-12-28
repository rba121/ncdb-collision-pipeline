# NCDB Road Collision Data Pipeline

A batch data pipeline for Transport Canada's National Collision Database (NCDB), one year per run. It validates and decodes the coded, person-level CSV files, splits them into **collision, vehicle and person tables**, quarantines invalid collisions with a reason, runs SQL quality checks and reconciliation, and publishes partitioned Parquet to **S3**, queryable in **Athena** through the **Glue Data Catalog**. **Airflow** runs the stages per year.

Built and run on the real 2019, 2020 and 2021 files (675,474 person-level records across 269,362 collisions). No synthetic data.

Questions it answers (descriptive only, fatal and injury collisions, no causes): when are fatal collisions most likely, how do weather and road surface relate to severity, which road users are killed by age band, and how trustworthy is each field.

## Results

| Year | Source rows | Rejected | Collisions | Vehicles | Persons | Killed persons |
|---|---|---|---|---|---|---|
| 2019 | 272,301 | 0 | 105,782 | 201,994 | 272,301 | 1,762 |
| 2020 | 198,745 | 0 | 79,990 | 148,387 | 198,745 | 1,746 |
| 2021 (French file) | 204,428 | 0 | 83,590 | 156,293 | 204,428 | 1,768 |

- **Reconciliation:** every run checks source = accepted + rejected and that written tables match expected counts; in Athena, row counts for 2020 equal the local run summary (79,990 collisions).
- **External check:** killed-person totals match Transport Canada's published fatality figures as first published, for all three years ([details](docs/external-reconciliation.md)).
- **Partition pruning:** the same Athena query scanned 266,477 bytes with `WHERE year = '2020'` and 897,076 bytes without (about 70% less, with all three years loaded).
- **Quality:** 17 SQL checks (10 critical, 7 warning), 14 pytest tests on real-data slices, idempotent reruns (a rerun produces identical output).
- Full results and charts: [docs/results.md](docs/results.md), [docs/athena-results.md](docs/athena-results.md).

## Architecture

```
NCDB CSV (one file per year)
  -> ingest (checksum, encoding)       -> raw zone (never modified)
  -> PySpark validate + decode         -> quarantine (rejected collisions + reason)
                                       -> curated: collisions, vehicles, persons (Parquet)
                                       -> analytics: 3 summary tables
  -> SQL quality checks + reconciliation (run summary and checks JSON)
  -> S3 (partitioned by year) -> Glue Data Catalog -> Athena -> Athena count check vs local summary

Airflow: ncdb_yearly_pipeline (local steps) -> optional trigger -> ncdb_publish_aws (S3, partitions, Athena check)
```

## Screenshots

**Airflow: full run with the AWS publish chained on (all tasks green)**

![Airflow yearly pipeline DAG, all tasks green](docs/screenshots/01-airflow-yearly-dag-all-green.png)

**Athena: same query with and without the partition filter**

![Athena partition scan comparison](docs/screenshots/05-athena-partition-scan-comparison.png)

**Glue Data Catalog: the six tables**

![Glue Data Catalog tables](docs/screenshots/07-glue-catalog-tables.png)

**Athena: road-user results**

![Athena query results](docs/screenshots/08-athena-query-results.png)

More: [screenshot gallery](docs/screenshots.md).

## Findings from the real data (they shaped the design)
- 2019 codes are unpadded (`1`), 2020 and 2021 padded (`01`): codes are normalised on read.
- An undocumented `C_CASE` column groups the rows of each collision, and rows of a collision are contiguous.
- Identical-looking rows are different people (placeholder records), so there is no full-row deduplication; every record is kept with a row sequence per collision.
- Undocumented `*`, `**` and `00` values exist in 2020 and 2021; they get status `unlisted_symbol` and are reported by a warning. Their meaning is unknown.
- The 2021 file has French headers and Windows-1252 encoding: ingest records the encoding and headers are renamed by position.
- Declared vs observed vehicle counts disagree in 0.4-0.7% of collisions; the cause is unknown and documented rather than guessed ([docs/data-rules.md](docs/data-rules.md)).

## Data model

| Table | One row per | Key |
|---|---|---|
| collisions | collision | case_id |
| vehicles | vehicle in a collision | case_id + vehicle_ref |
| persons | source record (includes placeholder rows) | case_id + row_seq |

Every decoded field has a value and a status (known, unknown, not provided, other, not applicable, unlisted symbol, missing), so unknown and not-applicable data stays measurable instead of collapsing to null. Invalid rows quarantine their whole collision with a rejection reason. Details: [docs/data-rules.md](docs/data-rules.md), [docs/design-decisions.md](docs/design-decisions.md).

## Tech stack

| Area | Tools |
|---|---|
| Languages | Python, SQL (Spark SQL, Athena), Bash |
| Processing | PySpark 3.5 (local mode), pandas, PyArrow, Parquet |
| Orchestration | Apache Airflow 3.3 (two DAGs, retries, failure gating, DAG chaining) |
| Cloud | AWS S3, Glue Data Catalog, Athena, IAM (least-privilege user), AWS CLI |
| Quality | pytest, SQL checks, reconciliation scripts |
| Tooling | Git and GitHub, Make, matplotlib, Ubuntu |

## Run it (Ubuntu, Python 3.10+, JDK 17)

```bash
sudo apt install -y openjdk-17-jdk python3-venv
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# download the three yearly CSVs from the Open Canada NCDB page and copy them as:
#   data/incoming/ncdb_2019.csv  ncdb_2020.csv  ncdb_2021.csv   (2021 is the French file)
make ingest && make run && make check && make test && make results
```

One year at a time: `python -m pipeline.run_year --year 2020` (add `--rename-by-position` for the French file), then `python quality/checks.py 2020`.

**Airflow** (separate local virtualenv): see [airflow/README.md](airflow/README.md).

**AWS** (use one region for everything):
- Create an S3 bucket and set `BUCKET`, `AWS_PROFILE` and `AWS_DEFAULT_REGION`.
- Publish a year: `bash scripts/publish.sh 2020`
- Generate the table definitions: `python scripts/make_ddl.py 2020 $BUCKET > data/create_tables.sql`
- Create the Glue database and tables in Athena: `python scripts/athena_run.py data/create_tables.sql`
- Register the year's partitions: `bash scripts/register_partitions.sh 2020`
- Run the example queries: [docs/analytics_queries.sql](docs/analytics_queries.sql)

## Layout
- `ingestion/` registers and profiles the raw files
- `pipeline/` PySpark transform and runner
- `quality/` SQL quality checks
- `reference/` code lookup, verified against the official data dictionary
- `scripts/` AWS, Athena and reporting scripts
- `airflow/` DAGs and setup
- `tests/` pytest and real-row fixtures
- `docs/` rules, decisions, results and screenshots

## Limitations
- Fatal and injury collisions only; a subset of fields; no province, location or exact date. Static data (no new releases planned).
- 2020 and 2021 are COVID years, so no trend conclusions are drawn.
- Large unknown, other or not-applicable shares in some fields (for example the safety device field is about 21% special codes in 2021).
- One year is about 200,000 to 270,000 rows, so Spark is more than needed; it was used to learn patterns that scale.
- Athena bills a 10 MB minimum per query, so the 70% reduction demonstrates pruning, not cost savings at this size.
- Killed-person totals are compared with Transport Canada's figures as first published; later editions revised some years, and both come from the same database, so the match checks the pipeline rather than the police data.

## Data and licence
National Collision Database, Transport Canada, via Open Canada. Contains information licensed under the Open Government Licence - Canada. Raw data is not committed to this repository.
