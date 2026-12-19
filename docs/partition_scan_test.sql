-- Run after 2019, 2020 and 2021 are published and registered. Compare "scanned ... bytes" for A and B.
-- A. Same columns, WITH the partition filter (reads only year=2020 files)
SELECT user_type, COUNT(*) AS persons, ROUND(AVG(age), 1) AS avg_age FROM ncdb_lake.persons WHERE year = '2020' GROUP BY user_type ORDER BY user_type;
-- B. Same query WITHOUT the partition filter (reads all three years)
SELECT user_type, COUNT(*) AS persons, ROUND(AVG(age), 1) AS avg_age FROM ncdb_lake.persons GROUP BY user_type ORDER BY user_type;
