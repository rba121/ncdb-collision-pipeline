# Results from the real NCDB files

Descriptive only: fatal and injury collisions, police-reported, no cause claims.

## 1. Fatal share by hour (all years combined)

Highest five hours:

|   collision_hour |   collisions |   fatal_collisions |   pct_fatal |
|-----------------:|-------------:|-------------------:|------------:|
|                4 |         2005 |                102 |        5.09 |
|                2 |         2485 |                115 |        4.63 |
|                3 |         2148 |                 89 |        4.14 |
|                1 |         2973 |                122 |        4.1  |
|                0 |         3768 |                148 |        3.93 |

## 2. Weather x road surface, groups with >= 200 collisions (top 10 by fatal share)

| weather_label                         | road_surface_label   |   collisions |   fatal_collisions |   pct_fatal |
|:--------------------------------------|:---------------------|-------------:|-------------------:|------------:|
| Unknown                               | Unknown              |         1948 |                116 |        5.95 |
| Visibility limitation                 | Dry, normal          |          781 |                 33 |        4.23 |
| Clear and sunny                       | Sand/gravel/dirt     |         1129 |                 38 |        3.37 |
| Raining                               | Icy, packed snow     |          309 |                 10 |        3.24 |
| Unknown                               | Wet                  |          200 |                  6 |        3    |
| Visibility limitation                 | Wet                  |          784 |                 23 |        2.93 |
| Strong wind                           | Dry, normal          |          362 |                  8 |        2.21 |
| Raining                               | Slush, wet snow      |          253 |                  5 |        1.98 |
| Overcast, cloudy but no precipitation | Wet                  |         6006 |                114 |        1.9  |
| Clear and sunny                       | Dry, normal          |       164960 |               3102 |        1.88 |

## 3. Persons killed by road user type

| user_type_label              |   person_records |   injured |   killed |   pct_killed |
|:-----------------------------|-----------------:|----------:|---------:|-------------:|
| Motor vehicle driver         |           427122 |    214482 |     2541 |         0.59 |
| Pedestrian                   |            31994 |     25930 |      908 |         2.84 |
| Motor vehicle passenger      |           145398 |     76671 |      835 |         0.57 |
| Motorcyclist                 |            17646 |     15742 |      659 |         3.73 |
| Not stated / other / unknown |            39488 |      7695 |      197 |         0.5  |
| Bicyclist                    |            13826 |     13098 |      136 |         0.98 |

## 4. Share of records with unknown age, by road user type

| user_type_label              |   pct_age_unknown |
|:-----------------------------|------------------:|
| Not stated / other / unknown |              53.3 |
| Pedestrian                   |              10.9 |
| Motor vehicle passenger      |               6.6 |
| Bicyclist                    |               4.2 |
| Motor vehicle driver         |               2.7 |
| Motorcyclist                 |               1.9 |

## 5. Reconciliation and killed persons per year

agg_total must equal collisions.

|   year |   source_rows |   rejected |   collisions |   agg_total |   killed_persons |
|-------:|--------------:|-----------:|-------------:|------------:|-----------------:|
|   2019 |        272301 |          0 |       105782 |      105782 |             1762 |
|   2020 |        198745 |          0 |        79990 |       79990 |             1746 |
|   2021 |        204428 |          0 |        83590 |       83590 |             1768 |

Compare killed_persons with Transport Canada's published fatalities for the same year and document any gap (not done here).

## 6. Special-code rates by field, 2021

| field             |   unknown |   other |   not_applicable |   total |
|:------------------|----------:|--------:|-----------------:|--------:|
| collision_month   |       0   |     0   |              0   |     0   |
| collision_weekday |       0   |     0   |              0   |     0   |
| vehicles_declared |       0   |     0   |              0   |     0   |
| collision_hour    |       0.8 |     0   |              0   |     0.8 |
| weather           |       1.4 |     0.2 |              0   |     1.6 |
| seat_position     |       1.5 |     1.2 |              1   |     3.6 |
| road_surface      |       0.9 |     2.8 |              0   |     3.8 |
| user_type         |       5.1 |     0   |              0   |     5.1 |
| road_alignment    |       5.4 |     0.1 |              0   |     5.5 |
| injury_severity   |       3   |     0   |              2.6 |     5.5 |
| sex               |       4.8 |     0   |              0.8 |     5.6 |
| vehicle_type      |       1   |     0.5 |              4.7 |     6.1 |
| age               |       5.5 |     0   |              0.9 |     6.4 |
| traffic_control   |       5.4 |     1.6 |              0   |     7   |
| configuration     |       3.8 |     5.7 |              0   |     9.5 |
| roadway_config    |       5.7 |     4.1 |              0   |     9.8 |
| model_year        |       6.4 |     0   |              5.3 |    11.7 |
| safety_device     |      11.9 |     1.2 |              7.9 |    21   |
