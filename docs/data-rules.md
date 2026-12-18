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

## Warning investigation (evidence from the real files; reproduce with `python scripts/investigate_warnings.py`)

### Declared vs observed vehicles (`vehicles_declared_vs_observed`)
`C_VEHS` (vehicles declared) differs from the number of distinct vehicle ids seen in the person rows in 414 / 406 / 572 collisions
(2019 / 2020 / 2021), which is 0.39% / 0.51% / 0.68% of collisions.

What the data shows:
- **Mostly declared > observed**: 411 / 399 / 412 collisions. About three quarters are off by exactly one vehicle.
- In most of those, the observed vehicle ids are a clean 1..n sequence, so the missing vehicles are the highest-numbered ones
  (383 / 383 / 397 collisions). In 18 / 13 / 14 collisions no vehicle id is observed at all (only pedestrian or unmatched rows).
- These collisions have fewer person rows than usual (median 1 vs 2 in 2019 and 2020).
- **My earlier explanation was wrong**: I guessed that uninjured people are missing from the file. They are not: about 40% of person
  records are "no injury" (`P_ISEV` = 1) in every year.
- Weak signal only: collisions with a missing vehicle are more likely to contain no uninjured person at all (64-67% vs 37-39% elsewhere).
  That fits "some vehicles have no recorded occupants", but it does not prove why.
- **2021 differs**: 160 collisions have declared < observed (only 3 and 7 in 2019 and 2020). Cause unknown.

Conclusion: **the cause is unknown**. The pipeline keeps the larger of the declared counts and reports the mismatch as a warning;
it does not correct anything. Do not use `vehicles_declared` and `vehicles_observed` interchangeably.

### The `*`, `**` and `00` values (`vehicle_ref_unlisted_or_zero`, status `unlisted_symbol`)
- 2020 only: `V_ID` = `*` in 39 rows and `C_VEHS` = `**` in 182 rows. `V_ID` = `00` also appears in 28 rows (2020) and 16 rows (2021).
  The warning counts of 67 (2020) and 16 (2021) are the `*` rows plus the `00` rows, not `*` alone.
- Together these touch 8 collisions in 2020 and 6 in 2021 (collisions in which a `*`/`**` or `00` appears); none in 2019.
- None of these values is in the official data dictionary (`V_ID` allows 01-98, 99 and UU; `C_VEHS` allows 01-98, 99, UU, XX).
- The rows look like ordinary records: real vehicle types, ages, seat positions and safety devices, not placeholders.
- Meaning: **unknown**. They may be a masked or overflowed vehicle number, but nothing in the files confirms that.
- Handling: the rows are kept, the symbol values become null with status `unlisted_symbol` (or `other` vehicle kind for the ids), and
  the collisions are reported by the warning. They are not rejected.

### Other warnings
`vehicles_declared_conflict`: 3 collisions in 2020 where `C_VEHS` differs between rows of the same collision (the larger value is kept).
`real_key_duplicates`: 79 / 180 / 113 collisions where a known vehicle and person id repeat; cause not investigated.

## Unverified
- Lookup labels and validation domains were verified against the official data dictionary PDF. The dictionary does not list `*`/`**`, `V_ID` 0, or the C_CASE column, which confirms those are undocumented.
- Killed persons per year match Transport Canada's originally published totals exactly; see docs/external-reconciliation.md.
