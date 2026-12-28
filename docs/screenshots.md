# Screenshot gallery

**1. Airflow: `ncdb_yearly_pipeline` with the AWS publish chained on (all tasks green)**

![Airflow yearly DAG](screenshots/01-airflow-yearly-dag-all-green.png)

**2. Airflow: `ncdb_publish_aws` (publish, partition registration, Athena check)**

![Airflow publish DAG](screenshots/02-airflow-publish-aws-dag-green.png)

**3. Airflow: Athena row counts reconciled against the local run summary**

![Athena reconcile log](screenshots/03-airflow-athena-reconcile-log.png)

**4. Airflow: retries on a deliberately broken task, then recovery by clearing it**

![Retry then recovery](screenshots/04-airflow-retry-then-recovery.png)

**5. Athena: same query with and without the partition filter**

![Partition scan comparison](screenshots/05-athena-partition-scan-comparison.png)

**6. S3: lake folders (raw, curated, analytics, quarantine, run logs)**

![S3 bucket folders](screenshots/06-s3-bucket-folders.png)

**7. Glue Data Catalog: the six tables**

![Glue tables](screenshots/07-glue-catalog-tables.png)

**8. Athena: road-user results**

![Athena results](screenshots/08-athena-query-results.png)
