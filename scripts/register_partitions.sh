#!/usr/bin/env bash
# Usage: BUCKET=my-bucket bash scripts/register_partitions.sh 2020   (UNTESTED; tables must exist)
set -euo pipefail
Y="$1"; : "${BUCKET:?set BUCKET to your bucket name}"; DB=ncdb_lake
declare -A LOC=( [collisions]=curated/collisions [vehicles]=curated/vehicles [persons]=curated/persons
  [collisions_by_time]=analytics/collisions_by_time [collisions_by_conditions]=analytics/collisions_by_conditions
  [persons_by_user_age]=analytics/persons_by_user_age )
for T in "${!LOC[@]}"; do
  Q="ALTER TABLE $DB.$T ADD IF NOT EXISTS PARTITION (year='$Y') LOCATION 's3://$BUCKET/${LOC[$T]}/year=$Y/'"
  ID=$(aws athena start-query-execution --query-string "$Q" --query-execution-context Database=$DB \
       --result-configuration OutputLocation="s3://$BUCKET/athena-results/" --query QueryExecutionId --output text)
  while true; do
    S=$(aws athena get-query-execution --query-execution-id "$ID" --query QueryExecution.Status.State --output text)
    [ "$S" = "SUCCEEDED" ] && break
    if [ "$S" = "FAILED" ] || [ "$S" = "CANCELLED" ]; then echo "$T: $S"; exit 1; fi
    sleep 2
  done
  echo "registered $T year=$Y"
done
