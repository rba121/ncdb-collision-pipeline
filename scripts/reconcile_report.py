"""Final gate for one year: read the run summary and checks JSON, print a short report, exit 1 on any problem.
Usage: python scripts/reconcile_report.py 2020"""
import json, sys
from pathlib import Path

year = sys.argv[1]
root = Path(sys.argv[2] if len(sys.argv) > 2 else "data") / "run_logs"
s = json.loads((root / f"summary_{year}.json").read_text())
checks = json.loads((root / f"checks_{year}.json").read_text())
fails = [c["check"] for c in checks if c["verdict"] == "FAIL"]
warns = {c["check"]: c["result"] for c in checks if c["verdict"] == "WARN"}
print(f"year {year}: source {s['source_rows']:,} = accepted {s['accepted_rows']:,} + rejected {s['rejected_rows']:,}")
print(f"collisions {s['collisions']:,} | vehicles {s['vehicles']:,} | persons {s['persons']:,} | rejects by reason {s['reject_reasons']}")
print(f"critical checks failed: {fails or 'none'} | warnings: {warns or 'none'}")
problems = []
if s["status"] != "SUCCESS": problems.append(f"status {s['status']}")
if s["source_rows"] != s["accepted_rows"] + s["rejected_rows"]: problems.append("source != accepted + rejected")
if s["persons"] != s["accepted_rows"]: problems.append("persons != accepted rows")
if fails: problems.append(f"critical checks failed: {fails}")
if problems:
    sys.exit("RECONCILIATION FAILED: " + "; ".join(problems))
print("RECONCILIATION OK")
