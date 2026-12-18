#!/usr/bin/env bash
# Usage: BUCKET=my-bucket bash scripts/publish.sh 2020   (UNTESTED against a real AWS account)
set -euo pipefail
Y="$1"; : "${BUCKET:?set BUCKET to your bucket name}"
for P in raw/ncdb curated/collisions curated/vehicles curated/persons quarantine/ncdb_rows \
         analytics/collisions_by_time analytics/collisions_by_conditions analytics/persons_by_user_age; do
  aws s3 sync "data/$P/year=$Y" "s3://$BUCKET/$P/year=$Y" --delete   # --delete => rerun replaces the year
done
aws s3 cp "data/run_logs/summary_$Y.json" "s3://$BUCKET/run_logs/"
aws s3 cp "data/run_logs/checks_$Y.json" "s3://$BUCKET/run_logs/"
aws s3 cp reference/code_lookup.csv "s3://$BUCKET/reference/code_lookup.csv"
