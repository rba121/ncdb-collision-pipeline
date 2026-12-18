"""SQL quality checks on the curated tables. CRITICAL failures stop the pipeline; WARN ones are reported."""
import json, sys
from pathlib import Path
from pyspark.sql import SparkSession

CRITICAL = [
    ("collisions_unique_case", "SELECT COUNT(*) - COUNT(DISTINCT case_id) FROM collisions"),
    ("vehicles_unique_key", "SELECT COUNT(*) - COUNT(DISTINCT concat(case_id, '|', vehicle_ref)) FROM vehicles"),
    ("persons_unique_key", "SELECT COUNT(*) - COUNT(DISTINCT concat(case_id, '|', row_seq)) FROM persons"),
    ("orphan_persons", "SELECT COUNT(*) FROM persons p LEFT JOIN collisions c ON p.case_id = c.case_id WHERE c.case_id IS NULL"),
    ("orphan_vehicles", "SELECT COUNT(*) FROM vehicles v LEFT JOIN collisions c ON v.case_id = c.case_id WHERE c.case_id IS NULL"),
    ("month_out_of_range", "SELECT COUNT(*) FROM collisions WHERE collision_month NOT BETWEEN 1 AND 12"),
    ("hour_out_of_range", "SELECT COUNT(*) FROM collisions WHERE collision_hour NOT BETWEEN 0 AND 23"),
    ("severity_values", "SELECT COUNT(*) FROM collisions WHERE severity IS NOT NULL AND severity NOT IN (1, 2)"),
    ("age_cast_failures", "SELECT COUNT(*) FROM persons WHERE age_status = 'known' AND age IS NULL"),
    ("vehicles_declared_cast_failures", "SELECT COUNT(*) FROM collisions WHERE vehicles_declared_status = 'known' AND vehicles_declared IS NULL"),
]
WARN = [
    ("fatal_collision_without_fatal_person", "SELECT COUNT(*) FROM collisions WHERE severity = 1 AND fatal_persons = 0"),
    ("nonfatal_collision_with_fatal_person", "SELECT COUNT(*) FROM collisions WHERE severity = 2 AND fatal_persons > 0"),
    ("vehicles_declared_conflict", "SELECT COUNT(*) FROM collisions WHERE vehicles_declared_conflict"),
    ("vehicles_declared_vs_observed", """SELECT COUNT(*) FROM collisions
        WHERE vehicles_declared IS NOT NULL AND vehicles_declared < 99 AND vehicles_declared <> vehicles_observed"""),
    ("real_key_duplicates", """SELECT COUNT(*) FROM (SELECT case_id, vehicle_ref, person_ref FROM persons
        WHERE vehicle_kind = 'vehicle' AND person_ref RLIKE '^[0-9]{1,2}$'
        GROUP BY case_id, vehicle_ref, person_ref HAVING COUNT(*) > 1) d"""),
    ("vehicle_ref_unlisted_or_zero", "SELECT COUNT(*) FROM persons WHERE vehicle_kind = 'other'"),
    ("safety_device_unknown_over_20pct", """SELECT CASE WHEN AVG(CASE WHEN safety_device_status = 'unknown'
        THEN 1.0 ELSE 0.0 END) > 0.20 THEN 1 ELSE 0 END FROM persons"""),
]

def main(year: str, root: str = "data") -> None:
    spark = (SparkSession.builder.master("local[*]").appName(f"dq_{year}")
             .config("spark.ui.enabled", "false").getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    for t in ["collisions", "vehicles", "persons"]:
        spark.read.parquet(f"{root}/curated/{t}/year={year}").createOrReplaceTempView(t)
    results, failed = [], []
    for level, checks in (("CRITICAL", CRITICAL), ("WARN", WARN)):
        for name, sql in checks:
            bad = spark.sql(sql).first()[0] or 0
            verdict = "PASS" if bad == 0 else ("FAIL" if level == "CRITICAL" else "WARN")
            print(f"{verdict:5} {level:8} {name} ({bad})")
            results.append({"check": name, "level": level, "result": bad, "verdict": verdict})
            if verdict == "FAIL":
                failed.append(name)
    Path(f"{root}/run_logs").mkdir(parents=True, exist_ok=True)
    Path(f"{root}/run_logs/checks_{year}.json").write_text(json.dumps(results, indent=2))
    spark.stop()
    if failed:
        sys.exit(f"CRITICAL quality checks failed: {failed}")

if __name__ == "__main__":
    main(sys.argv[1])
