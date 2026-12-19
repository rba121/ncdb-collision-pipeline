# Architecture
```
NCDB CSV (one file per year)
  -> Python ingest (copy, checksum, encoding)  -> raw/            (immutable)
  -> Spark validate + decode                   -> quarantine/     (rejected collisions + reason)
                                               -> curated/        (collisions, vehicles, persons)
  -> Spark aggregates                          -> analytics/      (3 tables)
  -> SQL quality checks (critical / warning)   -> run_logs/       (summary + checks JSON)
  -> publish (aws s3 sync --delete) -> Glue Data Catalog -> Athena
Airflow runs the stages in order per year with retries.
```
Layout: `s3://BUCKET/{raw,reference,curated,quarantine,analytics,run_logs,athena-results}/...year=YYYY/`.
Tables: collisions (case_id), vehicles (case_id + vehicle_ref), persons (case_id + row_seq), code_lookup, three analytics tables.
Status: local pipeline built and run on real data. S3/Glue/Athena have been run on a real AWS account (see docs/athena-results.md). A local Airflow DAG (no AWS tasks) has been run on real data.
