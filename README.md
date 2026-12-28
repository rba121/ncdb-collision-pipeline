# NCDB Collision Data Pipeline

Batch pipeline for Transport Canada's National Collision Database (NCDB): one year per run. It validates and decodes the
coded, flattened person-level CSV, splits it into **collisions / vehicles / persons**, quarantines invalid collisions,
builds three summary tables, runs SQL quality checks and writes a reconciliation summary. Built and run on the **real 2019, 2020 and 2021 files**.

Business questions (descriptive only; fatal and injury collisions only, no causes): when are fatal collisions most likely, how do weather
and road surface relate to severity, which road users are killed by age band, and how trustworthy is each field.

## What is verified and what is not
| Part | Status |
|---|---|
| Ingest, PySpark transform, quarantine, analytics tables, run summaries | Built, run on real 2019/2020/2021, reconciles |
| SQL quality checks (10 critical, 7 warning) | Run on real output, all critical pass |
| pytest (14 tests, real rows sliced from the files) | Pass |
| Idempotency (rerun 2020) | Row-level hashes identical |
| Deliberate failures (month 13; renamed column) | Quarantine of whole collision; loud failure |
| S3 publish, Glue Data Catalog tables, Athena queries | Run on a real AWS account for 2019-2021; see `docs/athena-results.md` |
| Airflow AWS publish DAG (`ncdb_publish_aws`) and optional chain from the yearly DAG | Run in the Airflow UI against the real AWS account; Athena counts reconciled to the local run summary |
| Airflow DAG (local, Airflow 3.3.2; see `airflow/README.md`) | Run in the Airflow UI on the real 2020 file (all 5 tasks green, reconciliation OK); a deliberately broken task retried 3 times and was recovered by clearing it; also run via `airflow dags test` on 2020, French 2021 and a missing-input failure |
| Scala port (`spark-scala/`) | Sketch, **not compiled** |

## Real run summaries
| Year | Rows in | Rejected | Collisions | Vehicles | Persons | Killed persons |
|---|---|---|---|---|---|---|
| 2019 | 272,301 | 0 | 105,782 | 201,994 | 272,301 | 1,762 |
| 2020 | 198,745 | 0 | 79,990 | 148,387 | 198,745 | 1,746 |
| 2021 (French file) | 204,428 | 0 | 83,590 | 156,293 | 204,428 | 1,768 |

Killed persons match Transport Canada's published totals (see `docs/external-reconciliation.md`).

Details: `docs/results.md`, `docs/data-rules.md`, `docs/run_logs/`, `docs/charts/`.

## Screenshots

**Airflow yearly dag all green**

![Airflow yearly dag all green](docs/screenshots/01-airflow-yearly-dag-all-green.png)

**Airflow publish aws dag green**

![Airflow publish aws dag green](docs/screenshots/02-airflow-publish-aws-dag-green.png)

**Airflow athena reconcile log**

![Airflow athena reconcile log](docs/screenshots/03-airflow-athena-reconcile-log.png)

**Airflow retry then recovery**

![Airflow retry then recovery](docs/screenshots/04-airflow-retry-then-recovery.png)

**Athena partition scan comparison**

![Athena partition scan comparison](docs/screenshots/05-athena-partition-scan-comparison.png)

**S3 bucket folders**

![S3 bucket folders](docs/screenshots/06-s3-bucket-folders.png)

**Glue catalog tables**

![Glue catalog tables](docs/screenshots/07-glue-catalog-tables.png)

**Athena query results**

![Athena query results](docs/screenshots/08-athena-query-results.png)

## Findings from the real data (they shaped the design)
- 2019 codes are unpadded (`1`), 2020/2021 padded (`01`): codes are normalised on read.
- `*` / `**` placeholder values in 2020 are undocumented: status `unlisted_symbol`.
- Rows of a collision are contiguous by the undocumented `C_CASE` column; full-row duplicates are real placeholder people, so no full-row dedupe.
- The 2021 file has French headers and Windows-1252 encoding: ingest records the encoding, `--rename-by-position` maps headers.

## Run it (Ubuntu or WSL2, Python 3.11/3.12, JDK 17)
```bash
pip install -r requirements.txt
# put the three source CSVs in data/incoming/ as ncdb_2019.csv, ncdb_2020.csv, ncdb_2021.csv
make ingest && make run && make check && make test && make results
```
Per year: `python -m pipeline.run_year --year 2020` (add `--rename-by-position` for the French file), then `python quality/checks.py 2020`.
AWS: set `BUCKET`, create tables with `python scripts/make_ddl.py 2020 BUCKET`, then `bash scripts/publish.sh 2020` and `bash scripts/register_partitions.sh 2020`.

## Layout
`ingestion/` profile and register raw files | `pipeline/` transform and runner | `quality/` SQL checks | `reference/` code lookup |
`scripts/` AWS scripts, DDL, results | `airflow/` DAG | `spark-scala/` sketch | `tests/` pytest + real-row fixtures | `docs/` rules, decisions, results.

## Limitations
Fatal/injury collisions only; no province, location or exact date; static data; 2020-2021 are COVID years; large unknown/other/not-applicable shares
(safety device is about 21% special codes in 2021); one year is ~200-270k rows, so Spark is more than needed (used to learn scalable patterns).
Code labels were verified against the official NCDB data dictionary (2022 PDF), which is itself out of date (no C_CASE column, no `*` codes).

## Data and licence
NCDB, Transport Canada, via Open Canada. Contains information licensed under the Open Government Licence - Canada. Raw data is not committed.
