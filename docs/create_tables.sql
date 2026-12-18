CREATE DATABASE IF NOT EXISTS ncdb_lake;

CREATE EXTERNAL TABLE IF NOT EXISTS ncdb_lake.collisions (
  case_id string,
  person_rows bigint,
  vehicles_observed bigint,
  fatal_persons bigint,
  vehicles_declared_conflict boolean,
  collision_month int,
  collision_month_status string,
  collision_weekday int,
  collision_weekday_status string,
  collision_hour int,
  collision_hour_status string,
  severity int,
  severity_status string,
  vehicles_declared int,
  vehicles_declared_status string,
  configuration string,
  configuration_status string,
  roadway_config string,
  roadway_config_status string,
  weather string,
  weather_status string,
  road_surface string,
  road_surface_status string,
  road_alignment string,
  road_alignment_status string,
  traffic_control string,
  traffic_control_status string)
PARTITIONED BY (year string)
STORED AS PARQUET
LOCATION 's3://YOUR-BUCKET/curated/collisions/';

CREATE EXTERNAL TABLE IF NOT EXISTS ncdb_lake.vehicles (
  case_id string,
  vehicle_ref string,
  vehicle_kind string,
  person_rows bigint,
  vehicle_type string,
  vehicle_type_status string,
  model_year int,
  model_year_status string)
PARTITIONED BY (year string)
STORED AS PARQUET
LOCATION 's3://YOUR-BUCKET/curated/vehicles/';

CREATE EXTERNAL TABLE IF NOT EXISTS ncdb_lake.persons (
  case_id string,
  row_seq int,
  vehicle_ref string,
  person_ref string,
  vehicle_kind string,
  sex string,
  sex_status string,
  age int,
  age_status string,
  seat_position string,
  seat_position_status string,
  injury_severity int,
  injury_severity_status string,
  safety_device string,
  safety_device_status string,
  user_type int,
  user_type_status string)
PARTITIONED BY (year string)
STORED AS PARQUET
LOCATION 's3://YOUR-BUCKET/curated/persons/';

CREATE EXTERNAL TABLE IF NOT EXISTS ncdb_lake.collisions_by_time (
  collision_month int,
  collision_weekday int,
  collision_hour int,
  collisions bigint,
  fatal_collisions bigint)
PARTITIONED BY (year string)
STORED AS PARQUET
LOCATION 's3://YOUR-BUCKET/analytics/collisions_by_time/';

CREATE EXTERNAL TABLE IF NOT EXISTS ncdb_lake.collisions_by_conditions (
  weather_label string,
  road_surface_label string,
  collisions bigint,
  fatal_collisions bigint)
PARTITIONED BY (year string)
STORED AS PARQUET
LOCATION 's3://YOUR-BUCKET/analytics/collisions_by_conditions/';

CREATE EXTERNAL TABLE IF NOT EXISTS ncdb_lake.persons_by_user_age (
  user_type_label string,
  age_band string,
  person_records bigint,
  injured bigint,
  killed bigint)
PARTITIONED BY (year string)
STORED AS PARQUET
LOCATION 's3://YOUR-BUCKET/analytics/persons_by_user_age/';

