"""Run the statements of a .sql file in Athena via the AWS CLI, one by one.
Usage:  python scripts/athena_run.py FILE.sql [--show]
Needs BUCKET set (results go to s3://$BUCKET/athena-results/) and AWS_PROFILE / region configured.
--show prints the rows of SELECT statements. Every statement reports the bytes Athena scanned."""
import json, os, subprocess, sys, time

def aws(*a):
    r = subprocess.run(["aws", *a, "--output", "json"], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"aws {a[0]} {a[1]} failed:\n{r.stderr.strip()}")
    return json.loads(r.stdout) if r.stdout.strip() else {}

def statements(text):
    body = "\n".join(l for l in text.splitlines() if not l.strip().startswith("--"))
    return [s.strip() for s in body.split(";") if s.strip()]

def run(sql, bucket, show):
    args = ["athena", "start-query-execution", "--query-string", sql,
            "--result-configuration", f"OutputLocation=s3://{bucket}/athena-results/"]
    if not sql.upper().startswith("CREATE DATABASE"):
        args += ["--query-execution-context", "Database=ncdb_lake"]
    qid = aws(*args)["QueryExecutionId"]
    while True:
        ex = aws("athena", "get-query-execution", "--query-execution-id", qid)["QueryExecution"]
        state = ex["Status"]["State"]
        if state in ("SUCCEEDED", "FAILED", "CANCELLED"):
            break
        time.sleep(1)
    label = " ".join(sql.split())[:80]
    if state != "SUCCEEDED":
        sys.exit(f"{state}: {label}\n  {ex['Status'].get('StateChangeReason', '')}")
    scanned = ex.get("Statistics", {}).get("DataScannedInBytes", 0)
    print(f"SUCCEEDED  scanned {scanned:>10,} bytes  | {label}")
    if show and sql.upper().startswith(("SELECT", "WITH")):
        rows = aws("athena", "get-query-results", "--query-execution-id", qid, "--max-items", "30")["ResultSet"]["Rows"]
        table = [[c.get("VarCharValue", "") for c in r["Data"]] for r in rows]
        widths = [max(len(r[i]) for r in table) for i in range(len(table[0]))]
        for r in table:
            print("   " + "  ".join(v.ljust(w) for v, w in zip(r, widths)))
        print()

if __name__ == "__main__":
    if len(sys.argv) < 2 or "BUCKET" not in os.environ:
        sys.exit("usage: BUCKET=your-bucket python scripts/athena_run.py FILE.sql [--show]")
    for s in statements(open(sys.argv[1]).read()):
        run(s, os.environ["BUCKET"], "--show" in sys.argv)
