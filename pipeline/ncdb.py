"""Read, validate, decode and reshape one year of NCDB records (PySpark).

Changes from the guide, forced by the real files:
  * numeric codes are normalised (leading zeros stripped): 2019 is unpadded ("1"), 2020/2021 padded ("01")
  * '*' / '**' placeholder values (found in 2020 V_ID and C_VEHS) get their own status 'unlisted_symbol'
"""
from pyspark.sql import Column, DataFrame, Window
from pyspark.sql import functions as F

EXPECTED_COLS = [
    "C_YEAR", "C_MNTH", "C_WDAY", "C_HOUR", "C_SEV", "C_VEHS", "C_CONF", "C_RCFG", "C_WTHR",
    "C_RSUR", "C_RALN", "C_TRAF", "V_ID", "V_TYPE", "V_YEAR", "P_ID", "P_SEX", "P_AGE",
    "P_PSN", "P_ISEV", "P_SAFE", "P_USER", "C_CASE",
]
SENTINELS = {
    "unknown": ["U", "UU", "UUUU"], "not_provided": ["X", "XX", "XXXX"],
    "other": ["Q", "QQ"], "not_applicable": ["N", "NN", "NNNN"],
}
# Domains use the NORMALISED form (no leading zeros).
DOMAIN = {
    "C_MNTH": [str(i) for i in range(1, 13)], "C_WDAY": [str(i) for i in range(1, 8)],
    "C_HOUR": [str(i) for i in range(0, 24)], "C_SEV": ["1", "2"],
    "C_WTHR": [str(i) for i in range(1, 8)], "C_RSUR": [str(i) for i in range(1, 10)],
    "P_ISEV": ["1", "2", "3"], "P_USER": [str(i) for i in range(1, 6)], "P_SEX": ["F", "M"],
}
COLLISION_FIELDS = [
    ("C_MNTH", "collision_month", "int"), ("C_WDAY", "collision_weekday", "int"),
    ("C_HOUR", "collision_hour", "int"), ("C_SEV", "severity", "int"),
    ("C_VEHS", "vehicles_declared", "int"), ("C_CONF", "configuration", None),
    ("C_RCFG", "roadway_config", None), ("C_WTHR", "weather", None),
    ("C_RSUR", "road_surface", None), ("C_RALN", "road_alignment", None),
    ("C_TRAF", "traffic_control", None),
]
VEHICLE_FIELDS = [("V_TYPE", "vehicle_type", None), ("V_YEAR", "model_year", "int")]
PERSON_FIELDS = [
    ("P_SEX", "sex", None), ("P_AGE", "age", "int"), ("P_PSN", "seat_position", None),
    ("P_ISEV", "injury_severity", "int"), ("P_SAFE", "safety_device", None),
    ("P_USER", "user_type", "int"),
]


def read_year(spark, path: str, encoding: str = "utf-8", rename_by_position: bool = False) -> DataFrame:
    """Read one year as all-string columns, check schema, normalise codes, add a file-order row id."""
    df = spark.read.option("header", True).option("encoding", encoding).csv(path)
    if rename_by_position and len(df.columns) == len(EXPECTED_COLS):
        df = df.toDF(*EXPECTED_COLS)
    missing = [c for c in EXPECTED_COLS if c not in df.columns]
    if missing:
        raise ValueError(f"Source is missing required columns: {missing}. Found: {df.columns}")

    def clean(c):
        t = F.trim(F.col(c))
        t = F.when(t == "", None).otherwise(t)
        if c != "C_CASE":  # '01' -> '1', '00' -> '0'; letters and symbols untouched
            t = F.regexp_replace(t, r"^0+(?=[0-9])", "")
        return t.alias(c)

    # Must run right after the read (before any shuffle) so ids follow file order.
    return df.select(*[clean(c) for c in EXPECTED_COLS]).withColumn(
        "source_row_id", F.monotonically_increasing_id())


def status(field: str) -> Column:
    v = F.upper(F.col(field))
    return (F.when(v.isNull(), "missing")
            .when(v.isin(SENTINELS["unknown"]), "unknown")
            .when(v.isin(SENTINELS["not_provided"]), "not_provided")
            .when(v.isin(SENTINELS["other"]), "other")
            .when(v.isin(SENTINELS["not_applicable"]), "not_applicable")
            .when(v.rlike(r"^\*+$"), "unlisted_symbol")
            .otherwise("known"))


def tag_rejections(df: DataFrame, year: str) -> DataFrame:
    """Add reject_reason. One bad row sends its WHOLE collision to quarantine."""
    c = F.col
    checks = [(c("C_CASE").isNull(), "missing_case_id"),
              (F.coalesce(c("C_YEAR") != F.lit(year), F.lit(True)), "year_mismatch")]
    for field, valid in DOMAIN.items():
        checks.append(((status(field) == "known") & ~c(field).isin(valid), f"invalid_code_{field}"))
    own = None
    for cond, name in checks:
        own = F.when(cond, name) if own is None else own.when(cond, name)
    df = df.withColumn("own_reason", own)
    case_bad = F.max(F.when(c("own_reason").isNotNull(), 1).otherwise(0)).over(Window.partitionBy("C_CASE"))
    reason = F.coalesce(c("own_reason"), F.when(case_bad == 1, F.lit("case_has_invalid_row")))
    return df.withColumn("reject_reason", reason).drop("own_reason")


def coded(field: str, name: str, cast: str = None) -> list:
    value = F.when(status(field) == "known", F.col(field))
    if cast:
        value = value.cast(cast)
    return [value.alias(name), status(field).alias(f"{name}_status")]


def decode(accepted: DataFrame) -> DataFrame:
    w = Window.partitionBy("C_CASE").orderBy("source_row_id")
    vehicle_kind = (F.when(F.col("V_ID") == "99", "pedestrian_placeholder")
                    .when(F.col("V_ID") == "UU", "unmatched")
                    .when(F.col("V_ID").rlike("^[1-9][0-9]?$"), "vehicle")
                    .otherwise("other"))
    cols = [F.col("C_CASE").alias("case_id"), F.col("source_row_id"),
            F.row_number().over(w).alias("row_seq"),
            F.col("V_ID").alias("vehicle_ref"), F.col("P_ID").alias("person_ref"),
            vehicle_kind.alias("vehicle_kind")]
    for spec in COLLISION_FIELDS + VEHICLE_FIELDS + PERSON_FIELDS:
        cols += coded(*spec)
    return accepted.select(*cols)


def build_persons(wide: DataFrame) -> DataFrame:
    cols = ["case_id", "row_seq", "vehicle_ref", "person_ref", "vehicle_kind"]
    for _, name, _ in PERSON_FIELDS:
        cols += [name, f"{name}_status"]
    return wide.select(*cols)


def build_vehicles(wide: DataFrame) -> DataFrame:
    aggs = [F.min("vehicle_kind").alias("vehicle_kind"), F.count("*").alias("person_rows")]
    for _, name, _ in VEHICLE_FIELDS:
        aggs += [F.min(name).alias(name), F.min(f"{name}_status").alias(f"{name}_status")]
    return wide.groupBy("case_id", "vehicle_ref").agg(*aggs)


def build_collisions(wide: DataFrame) -> DataFrame:
    veh = F.when(F.col("vehicle_kind") == "vehicle", F.col("vehicle_ref"))
    aggs = [
        F.count("*").alias("person_rows"),
        F.countDistinct(veh).alias("vehicles_observed"),
        F.sum(F.when(F.col("injury_severity") == 3, 1).otherwise(0)).alias("fatal_persons"),
        ((F.countDistinct("vehicles_declared") > 1)
         | (F.countDistinct("vehicles_declared_status") > 1)).alias("vehicles_declared_conflict"),
    ]
    for _, name, _ in COLLISION_FIELDS:
        pick = F.max if name == "vehicles_declared" else F.min
        aggs += [pick(name).alias(name), F.min(f"{name}_status").alias(f"{name}_status")]
    return wide.groupBy("case_id").agg(*aggs)


def with_label(df, lookup, field, col_in, col_out):
    lk = (lookup.filter(F.col("field") == field)
          .select(F.col("code").alias("_code"), F.col("description").alias("_desc")))
    joined = df.join(F.broadcast(lk), F.col(col_in).cast("string") == F.col("_code"), "left")
    fallback = F.when(F.col(f"{col_in}_status") == "known", F.lit("Unlisted code")).otherwise(
        F.initcap(F.regexp_replace(F.col(f"{col_in}_status"), "_", " ")))
    return joined.withColumn(col_out, F.coalesce(F.col("_desc"), fallback)).drop("_code", "_desc")


def _fatal(col="severity"):
    return F.sum(F.when(F.col(col) == 1, 1).otherwise(0)).alias("fatal_collisions")


def collisions_by_time(collisions):
    return (collisions.groupBy("collision_month", "collision_weekday", "collision_hour")
            .agg(F.count("*").alias("collisions"), _fatal()))


def collisions_by_conditions(collisions, lookup):
    d = with_label(collisions, lookup, "C_WTHR", "weather", "weather_label")
    d = with_label(d, lookup, "C_RSUR", "road_surface", "road_surface_label")
    return d.groupBy("weather_label", "road_surface_label").agg(F.count("*").alias("collisions"), _fatal())


def persons_by_user_age(persons, lookup):
    d = with_label(persons, lookup, "P_USER", "user_type", "user_type_label")
    # dictionary: P_USER code U = "Not stated / Other / Unknown"
    d = d.withColumn("user_type_label", F.when(F.col("user_type_status") == "unknown",
                     F.lit("Not stated / other / unknown")).otherwise(F.col("user_type_label")))
    band = (F.when(F.col("age").isNull(), "Unknown").when(F.col("age") <= 15, "00-15")
            .when(F.col("age") <= 24, "16-24").when(F.col("age") <= 44, "25-44")
            .when(F.col("age") <= 64, "45-64").otherwise("65+"))
    return (d.withColumn("age_band", band).groupBy("user_type_label", "age_band")
            .agg(F.count("*").alias("person_records"),
                 F.sum(F.when(F.col("injury_severity") == 2, 1).otherwise(0)).alias("injured"),
                 F.sum(F.when(F.col("injury_severity") == 3, 1).otherwise(0)).alias("killed")))


def status_rates(wide):
    names = [n for _, n, _ in COLLISION_FIELDS + VEHICLE_FIELDS + PERSON_FIELDS]
    states = ["unknown", "not_provided", "other", "not_applicable", "unlisted_symbol", "missing"]
    exprs = [F.round(100 * F.avg((F.col(f"{n}_status") == s).cast("int")), 2).alias(f"{n}|{s}")
             for n in names for s in states]
    row = wide.agg(*exprs).first().asDict()
    out = {}
    for key, val in row.items():
        n, s = key.split("|")
        if val:
            out.setdefault(n, {})[s] = float(val)
    return out
