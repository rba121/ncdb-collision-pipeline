"""Process one NCDB year end to end: validate, decode, build tables, check, write, summarize."""
import argparse, json
from pathlib import Path
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pipeline import ncdb


def pick_encoding(raw_file: Path, override):
    if override:
        return override
    meta = raw_file.with_name(raw_file.name + ".meta.json")
    return json.loads(meta.read_text())["encoding"] if meta.exists() else "utf-8"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", required=True)
    ap.add_argument("--raw-root", default="data/raw")
    ap.add_argument("--out-root", default="data")
    ap.add_argument("--lookup", default="reference/code_lookup.csv")
    ap.add_argument("--encoding", default=None)
    ap.add_argument("--rename-by-position", action="store_true")
    a = ap.parse_args()
    y, out = a.year, a.out_root
    spark = (SparkSession.builder.appName(f"ncdb_{y}").master("local[*]")
             .config("spark.sql.shuffle.partitions", "8").config("spark.driver.memory", "2g")
             .config("spark.ui.enabled", "false").config("spark.ui.showConsoleProgress", "false").getOrCreate())
    spark.sparkContext.setLogLevel("WARN")

    raw_file = Path(a.raw_root) / "ncdb" / f"year={y}" / f"ncdb_{y}.csv"
    raw = ncdb.read_year(spark, str(raw_file), pick_encoding(raw_file, a.encoding), a.rename_by_position)
    tagged = ncdb.tag_rejections(raw, y).cache()
    source_rows = tagged.count()
    rejected = tagged.filter(F.col("reject_reason").isNotNull())
    accepted = tagged.filter(F.col("reject_reason").isNull())
    rejected_rows, accepted_rows = rejected.count(), accepted.count()

    wide = ncdb.decode(accepted).cache()
    persons, vehicles = ncdb.build_persons(wide), ncdb.build_vehicles(wide)
    collisions = ncdb.build_collisions(wide).cache()
    lookup = spark.read.option("header", True).csv(a.lookup)
    gold = {"collisions_by_time": ncdb.collisions_by_time(collisions),
            "collisions_by_conditions": ncdb.collisions_by_conditions(collisions, lookup),
            "persons_by_user_age": ncdb.persons_by_user_age(persons, lookup)}

    expected = {"persons": accepted_rows,
                "collisions": accepted.select("C_CASE").distinct().count(),
                "vehicles": accepted.select("C_CASE", "V_ID").distinct().count()}
    if source_rows != rejected_rows + accepted_rows:
        raise RuntimeError("Reconciliation failed: source != rejected + accepted")

    tables = {"curated/persons": persons, "curated/vehicles": vehicles, "curated/collisions": collisions,
              "quarantine/ncdb_rows": rejected, **{f"analytics/{k}": v for k, v in gold.items()}}
    for name, df in tables.items():
        df.write.mode("overwrite").parquet(f"{out}/{name}/year={y}")

    written = {k: spark.read.parquet(f"{out}/curated/{k}/year={y}").count() for k in expected}
    bad = {k: (written[k], expected[k]) for k in expected if written[k] != expected[k]}
    time_total = spark.read.parquet(f"{out}/analytics/collisions_by_time/year={y}").agg(F.sum("collisions")).first()[0]
    cond_total = spark.read.parquet(f"{out}/analytics/collisions_by_conditions/year={y}").agg(F.sum("collisions")).first()[0]
    if bad or time_total != expected["collisions"] or cond_total != expected["collisions"]:
        raise RuntimeError(f"Output mismatch: {bad}, by_time={time_total}, by_cond={cond_total}")

    reasons = {r["reject_reason"]: r["count"] for r in rejected.groupBy("reject_reason").count().collect()}
    summary = {"year": y, "source_rows": source_rows, "rejected_rows": rejected_rows,
               "accepted_rows": accepted_rows,
               "pct_accepted": round(100.0 * accepted_rows / source_rows, 2),
               "collisions": written["collisions"], "vehicles": written["vehicles"],
               "persons": written["persons"], "reject_reasons": reasons,
               "status_rates_pct": ncdb.status_rates(wide), "status": "SUCCESS"}
    Path(f"{out}/run_logs").mkdir(parents=True, exist_ok=True)
    Path(f"{out}/run_logs/summary_{y}.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps({k: v for k, v in summary.items() if k != "status_rates_pct"}, indent=2))
    spark.stop()


if __name__ == "__main__":
    main()
