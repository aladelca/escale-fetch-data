# ESCALE Medallion Pipeline

Python and AWS Glue pipeline for ESCALE Censo Educativo data.

The project uses AWS profile `default`, confirmed for account `571600852509`, and
targets `us-east-1` by default.

## Setup

```bash
uv sync --dev
aws sts get-caller-identity --profile default
```

## Bronze Ingestion

Run a small smoke ingestion first:

```bash
uv run python -m escale_pipeline.scraper.download \
  --aws-profile default \
  --region us-east-1 \
  --bronze-bucket escale-bronze-571600852509 \
  --source-url "https://escale.minedu.gob.pe/uee/-/document_library_display/GMv7/view/10481" \
  --years 2025 \
  --recursive
```

Full historical ingestion:

```bash
uv run python -m escale_pipeline.scraper.download \
  --aws-profile default \
  --region us-east-1 \
  --bronze-bucket escale-bronze-571600852509 \
  --source-url "https://escale.minedu.gob.pe/uee/-/document_library_display/GMv7/view/10481" \
  --years 2004-2025 \
  --recursive
```

Bronze stores raw files, HTML snapshots, and JSONL manifests under:

```text
s3://escale-bronze-571600852509/source=escale/domain=censo_educativo/year=<year>/run_id=<run_id>/
```

## AWS Infrastructure

```bash
infra/aws/create_buckets.sh
```

Glue jobs require an IAM role:

```bash
GLUE_ROLE_ARN=arn:aws:iam::571600852509:role/<role-name> infra/aws/deploy_glue_jobs.sh
RUN_ID=20260425-smoke YEARS=2025 DATASETS=padlocal infra/aws/start_glue_jobs.sh
```

## Validation

```bash
uv run ruff format --check src glue tests
uv run ruff check src glue tests
uv run mypy src glue
uv run pytest
```

## Layout

```text
src/escale_pipeline/        Local scraper, shared helpers, and local transform logic
glue/                       AWS Glue PySpark jobs
infra/aws/                  AWS CLI deployment scripts
docs/                       Data dictionary and dashboard notes
tests/                      Unit tests and HTML fixtures
```
