#!/usr/bin/env bash
set -euo pipefail

PROFILE="${PROFILE:-default}"
REGION="${REGION:-us-east-1}"
ACCOUNT_ID="${ACCOUNT_ID:-571600852509}"
ARTIFACTS_BUCKET="${ARTIFACTS_BUCKET:-escale-artifacts-${ACCOUNT_ID}}"
BRONZE_BUCKET="${BRONZE_BUCKET:-escale-bronze-${ACCOUNT_ID}}"
SILVER_BUCKET="${SILVER_BUCKET:-escale-silver-${ACCOUNT_ID}}"
GOLD_BUCKET="${GOLD_BUCKET:-escale-gold-${ACCOUNT_ID}}"
RUN_ID="${RUN_ID:-$(date -u +%Y%m%d)}"
YEARS="${YEARS:-2025}"
DATASETS="${DATASETS:-padron,padlocal}"
: "${GLUE_ROLE_ARN:?Set GLUE_ROLE_ARN to an IAM role ARN usable by AWS Glue}"

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

aws sts get-caller-identity --profile "$PROFILE" >/dev/null

(cd src && python3 -m zipfile -c "${TMP_DIR}/escale_pipeline_src.zip" escale_pipeline)

aws s3 cp glue/bronze_to_silver.py "s3://${ARTIFACTS_BUCKET}/glue/bronze_to_silver.py" \
  --region "$REGION" --profile "$PROFILE" >/dev/null
aws s3 cp glue/silver_to_gold.py "s3://${ARTIFACTS_BUCKET}/glue/silver_to_gold.py" \
  --region "$REGION" --profile "$PROFILE" >/dev/null
aws s3 cp "${TMP_DIR}/escale_pipeline_src.zip" "s3://${ARTIFACTS_BUCKET}/glue/escale_pipeline_src.zip" \
  --region "$REGION" --profile "$PROFILE" >/dev/null

upsert_job() {
  local job_name="$1"
  local script_name="$2"
  local extra_args_file="${TMP_DIR}/${job_name}-args.json"
  local create_job_file="${TMP_DIR}/${job_name}-create.json"
  local update_job_file="${TMP_DIR}/${job_name}-update.json"

  cat > "$extra_args_file" <<JSON
{
  "--extra-py-files": "s3://${ARTIFACTS_BUCKET}/glue/escale_pipeline_src.zip",
  "--additional-python-modules": "dbfread==2.0.7,python-slugify==8.0.4,pandas==2.2.3,openpyxl==3.1.5",
  "--enable-continuous-cloudwatch-log": "true",
  "--job-language": "python"
}
JSON

  cat > "$update_job_file" <<JSON
{
  "Role": "${GLUE_ROLE_ARN}",
  "Command": {
    "Name": "glueetl",
    "ScriptLocation": "s3://${ARTIFACTS_BUCKET}/glue/${script_name}",
    "PythonVersion": "3"
  },
  "DefaultArguments": $(cat "$extra_args_file"),
  "GlueVersion": "4.0",
  "WorkerType": "G.1X",
  "NumberOfWorkers": 2,
  "Timeout": 120
}
JSON

  cat > "$create_job_file" <<JSON
{
  "Name": "${job_name}",
  "Role": "${GLUE_ROLE_ARN}",
  "Command": {
    "Name": "glueetl",
    "ScriptLocation": "s3://${ARTIFACTS_BUCKET}/glue/${script_name}",
    "PythonVersion": "3"
  },
  "DefaultArguments": $(cat "$extra_args_file"),
  "GlueVersion": "4.0",
  "WorkerType": "G.1X",
  "NumberOfWorkers": 2,
  "Timeout": 120
}
JSON

  if aws glue get-job --job-name "$job_name" --region "$REGION" --profile "$PROFILE" >/dev/null 2>&1; then
    echo "Updating Glue job: ${job_name}"
    aws glue update-job \
      --job-name "$job_name" \
      --job-update "file://${update_job_file}" \
      --region "$REGION" \
      --profile "$PROFILE" >/dev/null
  else
    echo "Creating Glue job: ${job_name}"
    aws glue create-job \
      --cli-input-json "file://${create_job_file}" \
      --region "$REGION" \
      --profile "$PROFILE" >/dev/null
  fi
}

upsert_job "escale_bronze_to_silver" "bronze_to_silver.py"
upsert_job "escale_silver_to_gold" "silver_to_gold.py"

echo "Glue job defaults for smoke runs:"
echo "  BRONZE_BUCKET=${BRONZE_BUCKET}"
echo "  SILVER_BUCKET=${SILVER_BUCKET}"
echo "  GOLD_BUCKET=${GOLD_BUCKET}"
echo "  RUN_ID=${RUN_ID}"
echo "  YEARS=${YEARS}"
echo "  DATASETS=${DATASETS}"
