# Killed persons vs Transport Canada published fatalities

Pipeline count = persons with `P_ISEV = 3` in the curated persons table (`killed` in `docs/results.md`).

| Year | Pipeline | TC original yearly report | Later TC figure |
|---|---|---|---|
| 2019 | 1,762 | 1,762 | 1,756 (2023 report, multi-year table) |
| 2020 | 1,746 | 1,746 | 1,746 |
| 2021 | 1,768 | 1,768 | 1,821 (2022 report text); 1,768 again in the 2023 report table |

Result: exact match with the originally published totals in all three years.

Notes
- TC's totals come from the same National Collision Database, so this checks that the pipeline loses or double-counts nothing and reads the severity code correctly. It is not an independent check of the underlying police data.
- Both use the same definition: death within 30 days of a reported collision.
- TC later revised some years (2019 down by 6, 2021 up to 1,821 in one edition). The 2023 edition lists 2021 as 1,768 again, so TC's own publications disagree; cause not investigated.

Sources (Transport Canada, Canadian Motor Vehicle Traffic Collision Statistics): editions 2019, 2021, 2022 and 2023 at
https://tc.canada.ca/en/road-transportation/statistics-data/canadian-motor-vehicle-traffic-collision-statistics
