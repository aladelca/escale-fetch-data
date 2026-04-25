# Implement ESCALE medallion pipeline on AWS

## Goal

- Implement a Python-based ingestion and transformation project that downloads all available Censo Educativo files from ESCALE for years 2004-2025, stores raw files in S3 Bronze, transforms supported raw data into Parquet in S3 Silver with AWS Glue, and builds executive aggregate Parquet marts plus validation reports in S3 Gold with AWS Glue.

## Request Snapshot

- User request: "ahora en base a la documentacion, crea un plan para implementar este feature. considera que el perfil para usar de aws es default."
- Follow-up implementation decisions confirmed by user:
  - Confirm AWS identity through CLI and use AWS profile `default`.
  - Execute real AWS setup and smoke validation, not only local code/scripts.
  - Include all available ESCALE content recursively, including annual subfolders such as PDF census forms.
  - Use Glue PySpark jobs for Bronze-to-Silver and Silver-to-Gold processing.
  - Keep the Glue IAM role parameterized as `GLUE_ROLE_ARN`.
  - Build Gold marts with best-effort field harmonization and document historical mapping gaps as they are discovered.
  - Keep the implementation surface in S3; do not add SQL query-layer artifacts, result buckets, Glue crawlers, or Glue catalog databases.
- Owner or issue: `None`
- Beads issue: `escale-fetch-data-gxg`
- Plan file: `plans/20260424-2006-escale-medallion-aws.md`

## Current State

- The repository is effectively a planning scaffold. There is no application code, no `pyproject.toml`, no tests, no package layout, and no AWS infrastructure scripts yet.
- Existing documentation lives in `escale-medallion-aws-plan.md` and defines the intended medallion architecture, S3 zones, Glue jobs, query-layer ideas, and KPIs. This implementation plan supersedes query-layer work: S3 is the output boundary.
- Earlier local research notes used a different AWS profile name; this implementation plan supersedes that for code and commands: use AWS profile `default`.
- `aws sts get-caller-identity --profile default` confirmed account `571600852509` and ARN `arn:aws:iam::571600852509:root`.
- Existing agent guidance files are `AGENTS.md` and `CLAUDE.md`; both mention `bd` for task tracking. `bd ready` returned no open issues.
- `.gitignore` currently ignores only Beads/Dolt files and local DB artifacts. It does not yet ignore Python caches, virtualenvs, local downloads, or generated output.
- `AWSCLIV2.pkg` is present as an untracked local file and should remain untouched unless the user explicitly asks to manage AWS CLI installation artifacts.

## Findings

- ESCALE source: `https://escale.minedu.gob.pe/uee/-/document_library_display/GMv7/view/10481`.
- The Censo Educativo source exposes folders by year, including 2004-2025.
- The scraper must recurse into nested folders, because annual folders can expose subfolders such as `Cedulas censales en PDF`.
- Document pages expose direct download URLs with the shape `https://escale.minedu.gob.pe/documents/10156/{folder_id}/{file_name}`.
- A verified 2025 example, `00_Padron.zip`, contains `Padron.dbf`, so DBF ingestion is a first-class requirement.
- Bronze should preserve raw source files and manifests. Silver and Gold should be Parquet.
- The implementation needs to bootstrap Python tooling because no Ruff, mypy, pytest, or dependency configuration exists yet.
- Real recursive discovery for 2025 produced 98 unique assets across folder paths `2025` and `2025/Cedulas censales en PDF`.
- The scraper originally saw duplicate document/download links in ESCALE HTML; implementation deduplicates by normalized detail URL and direct download URL before downloading.
- Real S3 Bronze run `20260425` wrote 98 files, 98 downloaded manifest records, and 249,288,948 bytes under `s3://escale-bronze-571600852509/source=escale/domain=censo_educativo/year=2025/run_id=20260425/`.

## Scope

### In scope

- Bootstrap a Python project structure with package code under `src/`.
- Add project configuration for dependencies, Ruff, mypy, and pytest.
- Build a scraper that discovers ESCALE Censo Educativo year folders, paginated document listings, document detail pages, and direct download links.
- Download all available raw ZIP/PDF/documents for 2004-2025 into S3 Bronze.
- Store ingestion manifests as JSONL with source URLs, file metadata, checksums, S3 keys, run id, and status.
- Add AWS CLI scripts that use profile `default` for S3 bucket setup and Glue job definitions.
- Implement Glue PySpark job source files for `bronze_to_silver` and `silver_to_gold`.
- Convert supported raw tabular files, especially DBF inside ZIP files, into Parquet Silver.
- Build Gold marts for executive dashboard use cases: national annual summary, region/UGEL/level summary, annual evolution, territorial gaps, and data quality.
- Add S3 validation outputs for Bronze, Silver, and Gold using manifests, processing reports, and Parquet marts.
- Add focused tests for URL parsing, manifest generation, S3 key construction, dataset classification, DBF conversion helpers, and Gold aggregation logic where feasible locally.
- Document operational commands using AWS profile `default`.

### Out of scope

- Building a custom web UI dashboard in this repo.
- Creating dashboards or query-layer integrations in the first implementation pass.
- Adding SQL query-layer artifacts or result buckets.
- Adding Glue crawlers or Glue catalog databases; S3 paths are the contract.
- Solving every historical schema mismatch manually before Bronze ingestion works.
- Manual correction of source data from ESCALE.
- Replacing AWS Glue with local Spark, dbt, Airflow, or Step Functions.
- Creating the Glue IAM role automatically in the first pass; deployment scripts will require `GLUE_ROLE_ARN`.
- Committing or managing the local `AWSCLIV2.pkg` installer.

## File Plan

| Path | Action | Details |
| --- | --- | --- |
| `.gitignore` | modify | Ignore Python caches, virtualenvs, local `.env`, local downloads, generated manifests, coverage, mypy cache, Ruff cache, and local data output. Keep existing Beads/Dolt ignores. |
| `pyproject.toml` | create | Define package metadata, Python version, runtime dependencies (`boto3`, `requests`, `beautifulsoup4`, `tenacity`, `tqdm`, `python-slugify`, `dbfread`, `pandas`, `pyarrow`), dev dependencies (`pytest`, `responses`, `moto`, `ruff`, `mypy`, `types-requests`), and tool config for Ruff, mypy, pytest. |
| `README.md` | create | Document setup, AWS profile `default`, bucket naming, ingestion command, Glue deployment commands, validation commands, and project layout. |
| `.env.example` | create | Provide optional local variables such as `AWS_PROFILE=default`, `AWS_REGION=us-east-1`, bucket names, source URL, and default year range. |
| `src/escale_pipeline/__init__.py` | create | Mark the package and expose package version if useful. |
| `src/escale_pipeline/config.py` | create | Define typed config objects for source URL, years, region, bucket names, run id, and AWS profile defaulting to `default`. |
| `src/escale_pipeline/paths.py` | create | Centralize S3 key construction for Bronze files, Bronze HTML, Bronze manifests, Silver datasets, Gold marts, and Glue artifacts. |
| `src/escale_pipeline/hashing.py` | create | Implement streaming SHA-256 helpers used during downloads and tests. |
| `src/escale_pipeline/http.py` | create | Wrap `requests.Session` with retries, timeout defaults, user-agent, and response validation. |
| `src/escale_pipeline/scraper/models.py` | create | Define dataclasses for `YearFolder`, `DocumentListing`, `DownloadAsset`, and `ManifestRecord`. |
| `src/escale_pipeline/scraper/parser.py` | create | Parse year folder links, pagination links, document detail links, direct download URLs, filenames, file ids, and folder ids from ESCALE HTML. |
| `src/escale_pipeline/scraper/discover.py` | create | Implement discovery workflow for all year folders and all document entries across pagination. |
| `src/escale_pipeline/scraper/download.py` | create | Implement download workflow, local temp file handling, checksum calculation, S3 upload, and manifest emission. Provide CLI entry point. |
| `src/escale_pipeline/scraper/manifest.py` | create | Serialize JSONL manifests and normalize success/error records. |
| `src/escale_pipeline/aws.py` | create | Create boto3 sessions using profile `default` unless explicitly overridden, S3 clients, upload helpers, and head-object checks. |
| `src/escale_pipeline/datasets.py` | create | Classify source files into canonical datasets such as `padron`, `padlocal`, `matricula`, `docentes`, `secciones`, `infraestructura`, `materiales`, `auxiliar_educacion`, `no_docente`, and `unknown`. |
| `src/escale_pipeline/transforms/dbf.py` | create | Implement DBF reading helpers with encoding fallbacks (`utf-8`, `latin1`, `cp1252`) and conversion to pandas/Arrow-compatible records. |
| `src/escale_pipeline/transforms/normalize.py` | create | Normalize column names to `snake_case`, add technical metadata columns, coerce basic types safely, and compute row hashes. |
| `src/escale_pipeline/gold/aggregations.py` | create | Implement reusable aggregation functions for Gold marts using pandas locally and Spark-compatible logic where practical. |
| `glue/bronze_to_silver.py` | create | Glue PySpark job that reads Bronze manifest/files, extracts supported ZIP contents, converts DBF/CSV/XLS where supported, writes partitioned Parquet to Silver, and writes processing reports. |
| `glue/silver_to_gold.py` | create | Glue PySpark job that reads Silver datasets from Glue Catalog/S3, harmonizes available fields, builds Gold marts, and writes Parquet outputs. |
| `infra/aws/create_buckets.sh` | create | AWS CLI script using `--profile default` to create Bronze, Silver, Gold, and artifacts buckets if absent. |
| `infra/aws/create_glue_role.md` | create | Document the IAM role/policies required for Glue to read/write project buckets and use CloudWatch Logs. |
| `infra/aws/deploy_glue_jobs.sh` | create | Upload Glue scripts to artifacts bucket and create/update Glue jobs using `--profile default`. |
| `infra/aws/start_glue_jobs.sh` | create | Start Bronze-to-Silver and Silver-to-Gold Glue jobs with explicit S3 bucket, run id, year, and dataset arguments. |
| `docs/data_dictionary_notes.md` | create | Document observed source files, dataset classification rules, schema differences, and unresolved historical mapping notes. |
| `docs/dashboard_kpis.md` | create | Define S3 Gold marts, filters, metrics, and downstream consumption notes. |
| `tests/fixtures/escale_year_listing.html` | create | Minimal fixture with year folder links. |
| `tests/fixtures/escale_document_listing.html` | create | Minimal fixture with document links and pagination. |
| `tests/fixtures/escale_document_detail.html` | create | Minimal fixture with direct download URL. |
| `tests/test_parser.py` | create | Cover parsing of year folders, document links, pagination, folder ids, file ids, and direct download links. |
| `tests/test_paths.py` | create | Cover Bronze/Silver/Gold S3 key construction and run id behavior. |
| `tests/test_manifest.py` | create | Cover JSONL serialization, success/error records, and required fields. |
| `tests/test_datasets.py` | create | Cover dataset classification from filenames. |
| `tests/test_normalize.py` | create | Cover `snake_case` column normalization, metadata columns, and row hash stability. |
| `tests/test_gold_aggregations.py` | create | Cover Gold aggregation functions with small synthetic dataframes. |

## Data and Contract Changes

- CLI command for Bronze ingestion:

```bash
python -m escale_pipeline.scraper.download \
  --aws-profile default \
  --region us-east-1 \
  --bronze-bucket escale-bronze-571600852509 \
  --source-url "https://escale.minedu.gob.pe/uee/-/document_library_display/GMv7/view/10481" \
  --years 2004-2025
```

- Bronze discovery must recurse through nested ESCALE folders and emit folder metadata in manifests so parent/child relationships are auditable.

- AWS CLI scripts must default to `PROFILE=default` and allow override only through an explicit environment variable:

```bash
PROFILE="${PROFILE:-default}"
aws sts get-caller-identity --profile "$PROFILE"
```

- Glue deployment scripts must require `GLUE_ROLE_ARN` and fail fast when it is missing:

```bash
: "${GLUE_ROLE_ARN:?Set GLUE_ROLE_ARN to an IAM role ARN usable by AWS Glue}"
```

- Bronze manifest JSONL contract:

```json
{
  "source": "escale",
  "domain": "censo_educativo",
  "year": 2025,
  "folder_id": "10632985",
  "file_id": "73701",
  "file_name": "00_Padron.zip",
  "detail_url": "https://escale.minedu.gob.pe/uee/-/document_library_display/GMv7/view/10632985/73701",
  "download_url": "https://escale.minedu.gob.pe/documents/10156/10632985/00_Padron.zip",
  "content_type": "application/zip",
  "content_length": 11238339,
  "sha256": "...",
  "s3_bucket": "escale-bronze-571600852509",
  "s3_key": "source=escale/domain=censo_educativo/year=2025/run_id=20260424/files/00_Padron.zip",
  "status": "downloaded",
  "error": null,
  "captured_at": "2026-04-25T00:00:00Z",
  "run_id": "20260424"
}
```

- S3 Bronze path contract:

```text
s3://escale-bronze-571600852509/source=escale/domain=censo_educativo/year=<year>/run_id=<run_id>/files/<file_name>
s3://escale-bronze-571600852509/source=escale/domain=censo_educativo/year=<year>/run_id=<run_id>/files/folder_id=<folder_id>/<file_name>
s3://escale-bronze-571600852509/source=escale/domain=censo_educativo/year=<year>/run_id=<run_id>/html/<page_name>.html
s3://escale-bronze-571600852509/source=escale/domain=censo_educativo/year=<year>/run_id=<run_id>/manifest/documents.jsonl
```

The `files/folder_id=<folder_id>/` variant is used for implementation to avoid
name collisions when recursive folder discovery downloads nested documents.

- S3 Silver path contract:

```text
s3://escale-silver-571600852509/domain=censo_educativo/dataset=<dataset>/year=<year>/
```

- S3 Gold path contract:

```text
s3://escale-gold-571600852509/mart=<mart_name>/
s3://escale-gold-571600852509/mart=<mart_name>/year=<year>/
```

- Silver technical columns:
  - `source_file`
  - `source_zip`
  - `source_year`
  - `dataset`
  - `ingestion_run_id`
  - `ingested_at`
  - `row_hash`

- Gold marts:
  - `resumen_nacional_anual`
  - `region_ugel_nivel`
  - `evolucion_anual`
  - `brechas_territoriales`
  - `calidad_datos`

## Implementation Steps

1. Bootstrap Python tooling.
   - Create `pyproject.toml` with dependencies, dev dependencies, Ruff config, mypy config, and pytest config.
   - Update `.gitignore` for Python, local data, and generated artifacts.
   - Add `README.md` and `.env.example` with profile `default`.

2. Build shared config and AWS helpers.
   - Implement `src/escale_pipeline/config.py` with typed settings and default AWS profile `default`.
   - Implement `src/escale_pipeline/aws.py` so boto3 uses `Session(profile_name="default")` by default.
   - Implement `src/escale_pipeline/paths.py` and `src/escale_pipeline/hashing.py`.

3. Build ESCALE HTML parsing.
   - Add parser fixtures for year listings, document listings, and document detail pages.
   - Implement `src/escale_pipeline/scraper/parser.py` using BeautifulSoup.
   - Cover extraction of year folder URLs, pagination links, detail URLs, direct download URLs, folder ids, file ids, and filenames.

4. Build discovery workflow.
   - Implement `src/escale_pipeline/scraper/discover.py`.
   - Ensure discovery supports years 2004-2025 and can be restricted during testing.
   - Recurse into nested ESCALE folders and preserve folder ancestry in discovered assets.
   - Deduplicate URLs by normalized detail URL and direct download URL.

5. Build Bronze downloader.
   - Implement `src/escale_pipeline/http.py` with retry and timeout behavior.
   - Implement `src/escale_pipeline/scraper/download.py` as the CLI entry point.
   - Stream downloads to local temp files, compute SHA-256, upload to S3 Bronze, and emit JSONL manifest records.
   - Continue on per-file errors and record `status="failed"` with error details.

6. Add dataset classification and normalization.
   - Implement filename-based dataset classification in `src/escale_pipeline/datasets.py`.
   - Implement `src/escale_pipeline/transforms/normalize.py` for column names, metadata, and row hashes.
   - Implement `src/escale_pipeline/transforms/dbf.py` with encoding fallback.

7. Implement Glue Bronze to Silver.
   - Write `glue/bronze_to_silver.py` as a Glue PySpark job to read manifests and raw files from Bronze.
   - Extract ZIP entries in job temp storage or Spark-compatible streams.
   - Convert DBF to dataframe, normalize columns, add metadata, write Parquet to Silver.
   - Write processing report records for skipped/failed files.
   - Parameterize `--BRONZE_BUCKET`, `--SILVER_BUCKET`, `--RUN_ID`, `--YEARS`, `--DATASETS`, and `--AWS_REGION`.

8. Implement Gold aggregations.
   - Implement local aggregation logic in `src/escale_pipeline/gold/aggregations.py` with synthetic test data.
   - Implement `glue/silver_to_gold.py` as a Glue PySpark job to build Gold marts from Silver.
   - Guard missing historical columns by filling `null` and documenting skipped metrics in data quality output.

9. Add AWS infrastructure scripts.
   - Create bucket setup script with profile `default`.
   - Create Glue job deployment script that uploads scripts to `s3://escale-artifacts-571600852509/glue/` and requires `GLUE_ROLE_ARN`.
   - Create Glue job start script that passes S3 bucket paths, run id, years, datasets, and region as job arguments.
   - Keep IAM role creation as documented manual/CLI steps in `infra/aws/create_glue_role.md` unless the project later standardizes on IaC.

10. Add S3 validation and dashboard documentation.
    - Rely on Bronze JSONL manifests, Silver processing reports, and Gold `calidad_datos` Parquet for completeness checks.
    - Do not create SQL query-layer artifacts or result buckets.
    - Document S3 Gold marts and metric definitions in `docs/dashboard_kpis.md`.

11. Run local quality gates.
    - Execute Ruff format check, Ruff lint, mypy, and pytest from repo root.
    - Fix any issues in project code, tests, and scripts.

12. Run controlled integration validation.
    - First run discovery/download for one year, preferably 2025, with profile `default`.
    - Confirm raw objects and manifest are present in Bronze.
    - Run Glue `bronze_to_silver` for `padron` and `padlocal`.
    - Validate expected S3 objects: Bronze manifest/files, Silver Parquet/report outputs, and Gold Parquet marts.
    - Expand to all years after the single-year path is stable.

## Tests

- Unit: `tests/test_parser.py` covers ESCALE HTML parsing for year folders, document listings, pagination, and direct download URLs.
- Unit: `tests/test_paths.py` validates S3 key contracts for Bronze, Silver, Gold, HTML, and manifests.
- Unit: `tests/test_manifest.py` validates JSONL manifest schema, success records, failed records, and required fields.
- Unit: `tests/test_datasets.py` validates filename-to-dataset classification for known file families.
- Unit: `tests/test_normalize.py` validates column normalization, metadata columns, and deterministic row hashes.
- Unit: `tests/test_gold_aggregations.py` validates Gold KPI aggregations over synthetic input data.
- Integration: add a mocked HTTP/S3 test using `responses` and `moto` for one fixture-based download flow if dependency setup allows it.
- Regression: ensure a failed download creates a failed manifest record and does not abort the rest of the run.

## Validation

- Format:

```bash
uv run ruff format --check src glue tests
```

- Lint:

```bash
uv run ruff check src glue tests
```

- Types:

```bash
uv run mypy src glue
```

- Tests:

```bash
uv run pytest
```

- AWS identity check with default profile:

```bash
aws sts get-caller-identity --profile default
```

Expected account: `571600852509`.

- Bucket listing smoke check:

```bash
aws s3 ls --profile default
```

- Real AWS smoke setup and validation:

```bash
infra/aws/create_buckets.sh
python -m escale_pipeline.scraper.download --aws-profile default --region us-east-1 --bronze-bucket escale-bronze-571600852509 --source-url "https://escale.minedu.gob.pe/uee/-/document_library_display/GMv7/view/10481" --years 2025 --recursive
GLUE_ROLE_ARN=<role-arn> infra/aws/deploy_glue_jobs.sh
```

## Risks and Mitigations

- ESCALE HTML structure changes -> Keep parser fixture-based tests, store Bronze HTML snapshots, and parse using robust link patterns rather than brittle table positions.
- Historical DBF encodings vary -> Implement explicit encoding fallback and capture failed file diagnostics in processing reports.
- File schemas vary between years -> Write Silver per dataset/year, add metadata columns, and make Gold aggregations tolerant of missing optional columns.
- Glue dependency packaging fails for DBF/parquet libraries -> Start with pure-Python `dbfread`; only add heavier native dependencies after validating Glue compatibility.
- Large downloads fail mid-run -> Stream files, retry requests, write per-file status, and make runs resumable by checking existing S3 object/hash.
- Costs grow during development -> Run first against one year, use on-demand Glue jobs, keep partitioning, and avoid repeated full-history transformations until mappings are stable.
- Downstream BI/query tooling is unavailable -> Keep S3 Parquet/JSON outputs self-contained and add optional query integrations only in a later request.

## Open Questions

- None for local implementation and Bronze AWS setup.
- Glue job deployment and execution require `GLUE_ROLE_ARN` to be supplied at runtime.

## Execution Notes

- AWS identity was confirmed through CLI with profile `default`: account `571600852509`.
- S3 buckets created or verified: `escale-bronze-571600852509`, `escale-silver-571600852509`, `escale-gold-571600852509`, and `escale-artifacts-571600852509`.
- No query-layer result bucket, query-layer SQL, Glue crawler, or Glue catalog database is part of the implementation. Two empty Glue databases created during the initial pass were deleted after the S3-only decision was clarified.
- Bronze smoke run `20260425-smoke` validated real uploads for the first 3 assets.
- Bronze full-year run `20260425` for 2025 completed with 98 unique assets, 98 `downloaded` manifest records, 0 `skipped`, and 0 `failed`.

## Acceptance Criteria

- `README.md` documents end-to-end setup and all commands use profile `default`.
- `pyproject.toml` defines runtime/dev dependencies and Ruff, mypy, and pytest configuration.
- Bronze scraper can discover and download ESCALE Censo Educativo files for 2004-2025.
- Bronze scraper recursively includes nested ESCALE folders and documents.
- Bronze files are uploaded to the agreed S3 path layout and accompanied by JSONL manifest records.
- Failed files are captured as manifest errors without stopping the whole run.
- Glue PySpark `bronze_to_silver.py` converts supported ZIP-contained DBF/CSV/XLS data to partitioned Parquet in Silver.
- Glue PySpark `silver_to_gold.py` writes the five planned Gold marts in Parquet using best-effort field harmonization.
- Glue jobs write all Silver/Gold outputs directly to S3 paths without catalog or crawler dependencies.
- S3 validation outputs exist for checking Bronze/Silver/Gold completeness.
- Local tests cover parser, paths, manifests, dataset classification, normalization, and Gold aggregation behavior.
- Ruff format check, Ruff lint, mypy, and pytest commands are documented and pass.

## Definition of Done

- Project scaffolding, scraper, Glue jobs, infra scripts, S3 validation outputs, tests, and docs are implemented.
- AWS commands and code default to AWS profile `default`.
- AWS identity has been verified through CLI against account `571600852509`.
- A one-year smoke run, preferably 2025, successfully writes Bronze manifest/files and at least one Silver Parquet dataset.
- Gold marts are generated for the validated subset as Parquet in S3.
- Full-history execution path for 2004-2025 is documented and resumable.
- The plan is updated if implementation discovers source schema or AWS constraints that change scope.
