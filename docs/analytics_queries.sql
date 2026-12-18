-- Athena queries (run after tables exist and partitions are registered). Untested in Athena; the same logic ran locally (see results.md).
-- 1. Fatal share by hour
SELECT collision_hour, SUM(collisions) AS collisions, SUM(fatal_collisions) AS fatal,
       ROUND(100.0 * SUM(fatal_collisions) / SUM(collisions), 2) AS pct_fatal
FROM ncdb_lake.collisions_by_time WHERE year = '2020' AND collision_hour IS NOT NULL
GROUP BY collision_hour ORDER BY collision_hour;
-- 2. Weather x road surface
SELECT weather_label, road_surface_label, collisions, fatal_collisions,
       ROUND(100.0 * fatal_collisions / collisions, 2) AS pct_fatal
FROM ncdb_lake.collisions_by_conditions WHERE year = '2020' AND collisions >= 200
ORDER BY pct_fatal DESC LIMIT 10;
-- 3. Who is killed most
WITH t AS (SELECT user_type_label, SUM(person_records) AS people, SUM(killed) AS killed
           FROM ncdb_lake.persons_by_user_age WHERE year = '2020' GROUP BY user_type_label)
SELECT user_type_label, people, killed, ROUND(100.0 * killed / people, 2) AS pct_killed,
       RANK() OVER (ORDER BY killed DESC) AS rnk FROM t ORDER BY rnk;
-- 4. Age unknown by road user type
SELECT user_type_label, ROUND(100.0 * SUM(CASE WHEN age_band = 'Unknown' THEN person_records ELSE 0 END) / SUM(person_records), 1) AS pct_age_unknown
FROM ncdb_lake.persons_by_user_age WHERE year = '2020' GROUP BY user_type_label ORDER BY pct_age_unknown DESC;
-- 5. Reconciliation
SELECT (SELECT SUM(collisions) FROM ncdb_lake.collisions_by_time WHERE year = '2020') AS agg_total,
       (SELECT COUNT(*) FROM ncdb_lake.collisions WHERE year = '2020') AS detail_total;
