#!/usr/bin/env bash
set -euo pipefail

PROFILE="${PROFILE:-default}"
REGION="${REGION:-us-east-1}"
ACCOUNT_ID="${ACCOUNT_ID:-571600852509}"

BUCKETS=(
  "escale-bronze-${ACCOUNT_ID}"
  "escale-silver-${ACCOUNT_ID}"
  "escale-gold-${ACCOUNT_ID}"
  "escale-artifacts-${ACCOUNT_ID}"
)

aws sts get-caller-identity --profile "$PROFILE" >/dev/null

for bucket in "${BUCKETS[@]}"; do
  if aws s3api head-bucket --bucket "$bucket" --profile "$PROFILE" >/dev/null 2>&1; then
    echo "Bucket exists: s3://${bucket}"
  else
    echo "Creating bucket: s3://${bucket}"
    aws s3 mb "s3://${bucket}" --region "$REGION" --profile "$PROFILE"
  fi

  aws s3api put-public-access-block \
    --bucket "$bucket" \
    --public-access-block-configuration \
      BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true \
    --profile "$PROFILE" >/dev/null
done
