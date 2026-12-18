"""Generate Athena DDL from the Parquet schema Spark wrote, so columns never drift.
Usage: python scripts/make_ddl.py 2020 YOUR-BUCKET > docs/create_tables.sql"""
import glob, sys
import pyarrow.parquet as pq
TABLES = {"collisions": "curated/collisions", "vehicles": "curated/vehicles", "persons": "curated/persons",
          "collisions_by_time": "analytics/collisions_by_time",
          "collisions_by_conditions": "analytics/collisions_by_conditions",
          "persons_by_user_age": "analytics/persons_by_user_age"}
def sql_type(t):
    s = str(t)
    return {"int32": "int", "int64": "bigint", "string": "string", "bool": "boolean", "double": "double"}.get(s, s)
year, bucket = sys.argv[1], sys.argv[2]
print("CREATE DATABASE IF NOT EXISTS ncdb_lake;\n")
for name, path in TABLES.items():
    f = sorted(glob.glob(f"data/{path}/year={year}/*.parquet"))[0]
    cols = ",\n  ".join(f"{fld.name} {sql_type(fld.type)}" for fld in pq.read_schema(f))
    print(f"CREATE EXTERNAL TABLE IF NOT EXISTS ncdb_lake.{name} (\n  {cols})\nPARTITIONED BY (year string)\n"
          f"STORED AS PARQUET\nLOCATION 's3://{bucket}/{path}/';\n")
