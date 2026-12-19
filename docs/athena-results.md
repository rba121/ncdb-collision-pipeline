# Athena results (real AWS account: S3, Glue Data Catalog, Athena)

Setup: Parquet tables for 2019, 2020 and 2021 published to S3 (raw, curated, quarantine, analytics), partitioned by `year`,
registered in the Glue Data Catalog (database `ncdb_lake`, 6 tables) and queried with Athena.

| Check | Result |
|---|---|
| Reconciliation, 2020 (sum of the by-time table vs rows in `collisions`) | 79,990 = 79,990 |
| Persons in the road-user table, 2020 | 198,745 (equals source rows) |
| Killed persons in the road-user table, 2020 | 1,746 (matches the local pipeline and Transport Canada) |

## Partition pruning (same query, all three years loaded)
| Query | Data scanned |
|---|---|
| `WHERE year = '2020'` | 266,477 bytes |
| no year filter | 897,076 bytes |

About 70% less data scanned with the partition filter. Athena reports actual bytes scanned per query.

## Example answer (2020 only)
Fatal share by hour is highest at 4 a.m. (6.34% of collisions that hour) and lowest at 8 a.m. (1.06%).
The "unknown" user type group (`P_USER` = U) has about 50% unknown ages. Descriptive only: fatal and injury collisions, no causes.
