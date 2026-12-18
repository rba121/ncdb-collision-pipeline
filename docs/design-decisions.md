# Design decisions
| Decision | Choice | Why |
|---|---|---|
| Batch unit | One year | Source is published per year; also the partition key |
| year column | Folder name only (`year=YYYY`), never inside the files | Avoids duplicate-column errors in Athena |
| Codes | Value + status columns | Keeps unknown vs other vs not applicable distinguishable |
| Normalisation | Strip leading zeros on read | 2019 is unpadded, 2020/2021 padded (found in real files) |
| Invalid rows | Quarantine the whole collision | Keeps collisions/vehicles/persons consistent |
| Unknown/other codes | Keep, never reject | Legitimate values; rejecting would discard much of the data |
| Row key | case_id + row_seq from file order | No source key; rows are contiguous per case (verified) |
| Dedupe | None on full rows | Identical rows are real placeholder records |
| Idempotency | Deterministic folder per year, overwrite | Verified: rerun of 2020 gave identical row hashes |
| Checks | Critical stop the run, warnings are reported | Real data has known oddities |
| Local first | Develop locally, then publish to AWS | Faster debugging, near-zero cost |
