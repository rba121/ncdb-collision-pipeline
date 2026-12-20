"""After publishing a year: check that Athena sees the same row counts as the local run summary.
Usage: BUCKET=your-bucket python scripts/athena_reconcile.py 2020   (exit 1 on any mismatch)"""
import json, os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from athena_run import aws

year = sys.argv[1]
bucket = os.environ.get("BUCKET") or sys.exit("BUCKET is not set")
summary = json.loads(Path(f"data/run_logs/summary_{year}.json").read_text())
sql = (f"SELECT (SELECT COUNT(*) FROM ncdb_lake.collisions WHERE year = '{year}'), "
       f"(SELECT COUNT(*) FROM ncdb_lake.vehicles WHERE year = '{year}'), "
       f"(SELECT COUNT(*) FROM ncdb_lake.persons WHERE year = '{year}'), "
       f"(SELECT SUM(collisions) FROM ncdb_lake.collisions_by_time WHERE year = '{year}')")
qid = aws("athena", "start-query-execution", "--query-string", sql,
          "--query-execution-context", "Database=ncdb_lake",
          "--result-configuration", f"OutputLocation=s3://{bucket}/athena-results/")["QueryExecutionId"]
while True:
    ex = aws("athena", "get-query-execution", "--query-execution-id", qid)["QueryExecution"]
    if ex["Status"]["State"] in ("SUCCEEDED", "FAILED", "CANCELLED"):
        break
    time.sleep(1)
if ex["Status"]["State"] != "SUCCEEDED":
    sys.exit(f"Athena query {ex['Status']['State']}: {ex['Status'].get('StateChangeReason', '')}")
row = aws("athena", "get-query-results", "--query-execution-id", qid)["ResultSet"]["Rows"][1]["Data"]
got = [int(float(c.get("VarCharValue", "0"))) for c in row]
want = [summary["collisions"], summary["vehicles"], summary["persons"], summary["collisions"]]
names = ["collisions", "vehicles", "persons", "by_time total"]
bad = []
for n, g, w in zip(names, got, want):
    print(f"{n:14} athena {g:>9,}  local {w:>9,}  {'OK' if g == w else 'MISMATCH'}")
    if g != w:
        bad.append(n)
if bad:
    sys.exit(f"ATHENA RECONCILIATION FAILED for {year}: {bad}")
print(f"ATHENA RECONCILIATION OK for {year}")
