#!/usr/bin/env bash
set -euo pipefail

PROFILE="${PROFILE:-default}"
REGION="${REGION:-us-east-1}"
ACCOUNT_ID="${ACCOUNT_ID:-571600852509}"
BRONZE_BUCKET="${BRONZE_BUCKET:-escale-bronze-${ACCOUNT_ID}}"
SILVER_BUCKET="${SILVER_BUCKET:-escale-silver-${ACCOUNT_ID}}"
GOLD_BUCKET="${GOLD_BUCKET:-escale-gold-${ACCOUNT_ID}}"
RUN_ID="${RUN_ID:-$(date -u +%Y%m%d)}"
YEARS="${YEARS:-2025}"
DATASETS="${DATASETS:-padron,padlocal}"
RUN_GOLD="${RUN_GOLD:-true}"
POLL_SECONDS="${POLL_SECONDS:-30}"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

aws sts get-caller-identity --profile "$PROFILE" >/dev/null

bronze_args="${TMP_DIR}/bronze-args.json"
gold_args="${TMP_DIR}/gold-args.json"

cat > "$bronze_args" <<JSON
{
  "--BRONZE_BUCKET": "${BRONZE_BUCKET}",
  "--SILVER_BUCKET": "${SILVER_BUCKET}",
  "--RUN_ID": "${RUN_ID}",
  "--YEARS": "${YEARS}",
  "--DATASETS": "${DATASETS}",
  "--AWS_REGION": "${REGION}"
}
JSON

cat > "$gold_args" <<JSON
{
  "--SILVER_BUCKET": "${SILVER_BUCKET}",
  "--GOLD_BUCKET": "${GOLD_BUCKET}",
  "--YEARS": "${YEARS}",
  "--DATASETS": "${DATASETS}",
  "--AWS_REGION": "${REGION}"
}
JSON

wait_for_job_run() {
  local job_name="$1"
  local run_id="$2"
  local state=""

  while true; do
    state="$(
      aws glue get-job-run \
        --job-name "$job_name" \
        --run-id "$run_id" \
        --region "$REGION" \
        --profile "$PROFILE" \
        --query 'JobRun.JobRunState' \
        --output text
    )"
    echo "${job_name} ${run_id}: ${state}"
    case "$state" in
      SUCCEEDED)
        return 0
        ;;
      FAILED|TIMEOUT|STOPPED|ERROR|EXPIRED)
        return 1
        ;;
    esac
    sleep "$POLL_SECONDS"
  done
}

bronze_run_id="$(
  aws glue start-job-run \
    --job-name escale_bronze_to_silver \
    --arguments "file://${bronze_args}" \
    --region "$REGION" \
    --profile "$PROFILE" \
    --query JobRunId \
    --output text
)"

echo "Started escale_bronze_to_silver: ${bronze_run_id}"

if [[ "$RUN_GOLD" == "true" ]]; then
  wait_for_job_run "escale_bronze_to_silver" "$bronze_run_id"
  gold_run_id="$(
    aws glue start-job-run \
      --job-name escale_silver_to_gold \
      --arguments "file://${gold_args}" \
      --region "$REGION" \
      --profile "$PROFILE" \
      --query JobRunId \
      --output text
  )"
  echo "Started escale_silver_to_gold: ${gold_run_id}"
fi
