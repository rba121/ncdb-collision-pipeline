"""Unit tests. Inputs are REAL rows sliced from the NCDB files (tests/fixtures); a few tests
mutate one field of a real row to prove a rule fires. No synthetic data generator is used."""
from pathlib import Path
import pytest
from pyspark.sql import functions as F
from pipeline import ncdb

FIX = Path(__file__).parent / "fixtures"
F20, F19, F21 = str(FIX / "real_2020.csv"), str(FIX / "real_2019.csv"), str(FIX / "real_2021_fr.csv")

def first_case(df):
    return df.orderBy("source_row_id").first()["C_CASE"]

def test_real_2020_slice_is_fully_accepted(spark):
    tagged = ncdb.tag_rejections(ncdb.read_year(spark, F20), "2020")
    assert tagged.filter(F.col("reject_reason").isNotNull()).count() == 0

def test_real_2019_unpadded_codes_are_accepted(spark):
    raw = ncdb.read_year(spark, F19)
    assert raw.first()["C_MNTH"] == "1"  # real 2019 values are unpadded
    assert ncdb.tag_rejections(raw, "2019").filter(F.col("reject_reason").isNotNull()).count() == 0

def test_padding_is_normalised_to_same_value(spark):
    r = ncdb.read_year(spark, F20).first()
    assert r["C_MNTH"] == "1" and r["V_ID"] == "1"  # '01' in the file

def test_invalid_month_rejects_whole_case(spark):
    raw = ncdb.read_year(spark, F20)
    target = first_case(raw)
    first_id = raw.orderBy("source_row_id").first()["source_row_id"]
    mutated = raw.withColumn("C_MNTH", F.when(F.col("source_row_id") == first_id, "13").otherwise(F.col("C_MNTH")))
    out = ncdb.tag_rejections(mutated, "2020")
    rows = out.filter(F.col("C_CASE") == target).orderBy("source_row_id").collect()
    assert rows[0]["reject_reason"] == "invalid_code_C_MNTH"
    assert all(r["reject_reason"] == "case_has_invalid_row" for r in rows[1:])
    others = out.filter(F.col("C_CASE") != target).filter(F.col("reject_reason").isNotNull()).count()
    assert others == 0

def test_year_mismatch_rejected(spark):
    out = ncdb.tag_rejections(ncdb.read_year(spark, F20), "2021")
    assert out.filter(F.col("reject_reason") != "year_mismatch").count() == 0
    assert out.count() > 0

def test_missing_case_id_rejected(spark):
    raw = ncdb.read_year(spark, F20)
    mutated = raw.withColumn("C_CASE", F.when(F.col("source_row_id") == 0, None).otherwise(F.col("C_CASE")))
    r = ncdb.tag_rejections(mutated, "2020").filter(F.col("source_row_id") == 0).first()
    assert r["reject_reason"] == "missing_case_id"

def test_unknown_codes_are_kept_not_rejected(spark):
    wide = ncdb.decode(ncdb.tag_rejections(ncdb.read_year(spark, F20), "2020"))
    unk = wide.filter(F.col("age_status") == "unknown").first()
    assert unk is not None and unk["age"] is None
    for name in ("age", "sex", "weather", "safety_device"):
        assert wide.filter((F.col(f"{name}_status") != "known") & F.col(name).isNotNull()).count() == 0

def test_row_seq_follows_file_order_within_case(spark):
    wide = ncdb.decode(ncdb.tag_rejections(ncdb.read_year(spark, F20), "2020")).orderBy("source_row_id").collect()
    seen = {}
    for r in wide:
        seen[r["case_id"]] = seen.get(r["case_id"], 0) + 1
        assert r["row_seq"] == seen[r["case_id"]]

def test_identical_placeholder_rows_are_not_dropped(spark):
    raw = ncdb.read_year(spark, F20)
    assert raw.count() > raw.dropDuplicates(ncdb.EXPECTED_COLS).count()  # real full-row duplicates exist
    wide = ncdb.decode(raw)
    assert ncdb.build_persons(wide).count() == raw.count()

def test_vehicle_kind_covers_real_values(spark):
    kinds = {r["vehicle_kind"] for r in ncdb.decode(ncdb.read_year(spark, F20)).select("vehicle_kind").distinct().collect()}
    assert {"vehicle", "pedestrian_placeholder"} <= kinds

def test_asterisk_codes_get_their_own_status(spark):
    wide = ncdb.decode(ncdb.read_year(spark, F20))
    assert wide.filter(F.col("vehicles_declared_status") == "unlisted_symbol").count() > 0
    assert wide.filter(F.col("vehicle_kind") == "other").count() > 0  # real V_ID '*' row

def test_real_vehicle_count_conflict_is_flagged(spark):
    c = ncdb.build_collisions(ncdb.decode(ncdb.read_year(spark, F20)))
    assert c.filter("vehicles_declared_conflict").count() >= 1

def test_collisions_rollup_matches_fatal_persons(spark):
    wide = ncdb.decode(ncdb.read_year(spark, F20))
    c = ncdb.build_collisions(wide)
    fatal = c.filter(F.col("severity") == 1)
    assert fatal.count() > 0 and fatal.filter(F.col("fatal_persons") == 0).count() == 0

def test_french_file_needs_position_rename(spark):
    with pytest.raises(ValueError):
        ncdb.read_year(spark, F21, "windows-1252")
    df = ncdb.read_year(spark, F21, "windows-1252", rename_by_position=True)
    assert df.columns[:-1] == ncdb.EXPECTED_COLS and df.count() > 0
    assert ncdb.tag_rejections(df, "2021").filter(F.col("reject_reason").isNotNull()).count() == 0
