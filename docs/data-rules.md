# Data rules

Every rule, the reason, and what happens to violating rows. Evidence: profiling of the real 2019, 2020 and 2021 (French) files.

## Statuses (every decoded field keeps a value + a status)
known, unknown (U/UU/UUUU), not_provided (X/XX/XXXX), other (Q/QQ), not_applicable (N/NN/NNNN),
**unlisted_symbol (`*`, `**`)**, missing (empty cell). Only `known` values are typed and kept; the rest become null + status.
`not_provided` never occurs in 2019-2021.

## Rejection rules (whole collision quarantined)
missing_case_id, year_mismatch, invalid_code_<field> (known value outside the dictionary domain for C_MNTH, C_WDAY, C_HOUR, C_SEV,
C_WTHR, C_RSUR, P_ISEV, P_USER, P_SEX), case_has_invalid_row. Unknown/other/not-applicable codes are legitimate and kept.
Real result: **0 rejected rows in 2019, 2020 and 2021.**

## Findings from the real files that changed the design
1. **Zero-padding differs by year.** 2019 uses `1`, `0`; 2020/2021 use `01`, `00`. The reader strips leading zeros (all columns except C_CASE) so one domain works for all years.
2. **C_CASE** is 7 digits in 2019 and 15 digits (zero-padded) in 2020/2021. Case ids are only compared within a year.
3. **`*` and `**` placeholders** exist in 2020 (`V_ID`, `C_VEHS`) and are not in the dictionary. They get status `unlisted_symbol`; their meaning is unconfirmed.
4. **Undocumented 23rd column C_CASE** is the grouping key; rows of a collision are contiguous in every year (blocks == distinct cases).
5. **Full-row duplicates are real people** (placeholders), so no full-row dedupe. Rows sharing (case, vehicle id, person id): 965 in 2019, 1,355 in 2020, 318 in 2021.
6. **French 2021 file** is Windows-1252, same 23 columns by position, same codes as English.
7. `C_SEV` agrees with `P_ISEV` (fatal collision has a fatal person and vice versa) in all three years: 0 disagreements.

## Check results on the real output
| level    | check                                | 2019       | 2020       | 2021       |
|:---------|:-------------------------------------|:-----------|:-----------|:-----------|
| CRITICAL | collisions_unique_case               | 0 (PASS)   | 0 (PASS)   | 0 (PASS)   |
| CRITICAL | vehicles_unique_key                  | 0 (PASS)   | 0 (PASS)   | 0 (PASS)   |
| CRITICAL | persons_unique_key                   | 0 (PASS)   | 0 (PASS)   | 0 (PASS)   |
| CRITICAL | orphan_persons                       | 0 (PASS)   | 0 (PASS)   | 0 (PASS)   |
| CRITICAL | orphan_vehicles                      | 0 (PASS)   | 0 (PASS)   | 0 (PASS)   |
| CRITICAL | month_out_of_range                   | 0 (PASS)   | 0 (PASS)   | 0 (PASS)   |
| CRITICAL | hour_out_of_range                    | 0 (PASS)   | 0 (PASS)   | 0 (PASS)   |
| CRITICAL | severity_values                      | 0 (PASS)   | 0 (PASS)   | 0 (PASS)   |
| CRITICAL | age_cast_failures                    | 0 (PASS)   | 0 (PASS)   | 0 (PASS)   |
| CRITICAL | vehicles_declared_cast_failures      | 0 (PASS)   | 0 (PASS)   | 0 (PASS)   |
| WARN     | fatal_collision_without_fatal_person | 0 (PASS)   | 0 (PASS)   | 0 (PASS)   |
| WARN     | nonfatal_collision_with_fatal_person | 0 (PASS)   | 0 (PASS)   | 0 (PASS)   |
| WARN     | vehicles_declared_conflict           | 0 (PASS)   | 3 (WARN)   | 0 (PASS)   |
| WARN     | vehicles_declared_vs_observed        | 414 (WARN) | 406 (WARN) | 572 (WARN) |
| WARN     | real_key_duplicates                  | 79 (WARN)  | 180 (WARN) | 113 (WARN) |
| WARN     | vehicle_ref_unlisted_or_zero         | 0 (PASS)   | 67 (WARN)  | 16 (WARN)  |
| WARN     | safety_device_unknown_over_20pct     | 0 (PASS)   | 0 (PASS)   | 0 (PASS)   |

Warnings to explain in the README: `vehicles_declared_vs_observed` (declared C_VEHS differs from vehicle ids observed in 406-572 collisions per year; likely
vehicles with no injured/fatal person do not appear in this person-level file; hypothesis, not verified), `vehicles_declared_conflict` (3 collisions in 2020),
`vehicle_ref_unlisted_or_zero` (V_ID `*` or `0`).

## Unverified
- Lookup labels and validation domains were verified against the official data dictionary PDF. The dictionary does not list `*`/`**`, `V_ID` 0, or the C_CASE column, which confirms those are undocumented.
- Killed persons per year (see results.md) have not been compared with Transport Canada published totals.
