# Resume entry and interview notes (real numbers; claim only what you ran)
**Collision Data Lake Pipeline (NCDB)** | Python, PySpark, SQL, pytest  (add AWS S3/Glue/Athena, Airflow, Scala ONLY after you have run them)
- Built a yearly batch pipeline processing 675,474 police-reported collision person-records (2019-2021, 269,362 collisions) into partitioned Parquet collision / vehicle / person tables; every run reconciles source = accepted + rejected.
- Decoded sentinel-coded fields into value + status columns (unknown / other / not applicable), found an undocumented grouping column and year-specific code formats by profiling the real files, and quarantined invalid collisions as whole units.
- Added 17 SQL checks (10 critical, 7 warning), 14 pytest tests on real data slices, and idempotent per-year reruns verified by row-level hashes.

Do not call it big data (about 200-270k rows a year). Do not list Scala until it compiles and matches PySpark counts.
Real story for interviews: month 13 injected into one row of a copy of the real 2020 file quarantined all 4 rows of that collision and the run still reconciled; a renamed column stopped the run with a clear error.
