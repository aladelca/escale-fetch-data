# mypy: ignore-errors
"""AWS Glue PySpark job: Bronze raw files to Silver Parquet."""

from __future__ import annotations

import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any

import boto3
import pandas as pd
from awsglue.context import GlueContext
from awsglue.job import Job
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext

from escale_pipeline.datasets import classify_dataset
from escale_pipeline.paths import DOMAIN
from escale_pipeline.transforms.dbf import dbf_to_dataframe
from escale_pipeline.transforms.normalize import add_technical_columns

SUPPORTED_EXTENSIONS = {".dbf", ".csv", ".xls", ".xlsx"}


def optional_arg(name: str, default: str = "") -> str:
    flag = f"--{name}"
    if flag not in sys.argv:
        return default
    index = sys.argv.index(flag)
    if index + 1 >= len(sys.argv):
        return default
    return sys.argv[index + 1]


def split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def read_supported_file(path: Path) -> pd.DataFrame:
    suffix = path.suffix.lower()
    if suffix == ".dbf":
        dataframe, _encoding = dbf_to_dataframe(path)
        return dataframe
    if suffix == ".csv":
        return pd.read_csv(path, sep=None, engine="python", encoding_errors="replace")
    if suffix in {".xls", ".xlsx"}:
        return pd.read_excel(path)
    raise ValueError(f"Unsupported file extension: {suffix}")


def extract_tables(raw_path: Path) -> list[tuple[str, pd.DataFrame]]:
    suffix = raw_path.suffix.lower()
    if suffix == ".zip":
        tables: list[tuple[str, pd.DataFrame]] = []
        with zipfile.ZipFile(raw_path) as archive:
            for member in archive.namelist():
                member_suffix = Path(member).suffix.lower()
                if member_suffix not in SUPPORTED_EXTENSIONS:
                    continue
                with tempfile.TemporaryDirectory() as temp_dir:
                    extracted_path = Path(temp_dir) / Path(member).name
                    extracted_path.write_bytes(archive.read(member))
                    tables.append((member, read_supported_file(extracted_path)))
        return tables
    if suffix in SUPPORTED_EXTENSIONS:
        return [(raw_path.name, read_supported_file(raw_path))]
    return []


def download_s3_object(s3_client: Any, bucket: str, key: str, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    s3_client.download_file(bucket, key, str(target))


def process_record(
    spark: Any,
    s3_client: Any,
    record: dict[str, Any],
    *,
    bronze_bucket: str,
    silver_bucket: str,
    run_id: str,
    allowed_datasets: set[str],
) -> list[dict[str, Any]]:
    file_name = str(record.get("file_name") or "")
    s3_key = str(record.get("s3_key") or "")
    year = int(record.get("year"))
    dataset = classify_dataset(file_name)
    if allowed_datasets and dataset not in allowed_datasets:
        return []
    report_base = {
        "year": year,
        "dataset": dataset,
        "source_file": file_name,
        "source_s3_key": s3_key,
        "run_id": run_id,
    }
    if dataset == "unknown":
        return [{**report_base, "status": "skipped", "error": "unknown dataset"}]

    reports: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory() as temp_dir:
        raw_path = Path(temp_dir) / Path(file_name).name
        try:
            download_s3_object(s3_client, bronze_bucket, s3_key, raw_path)
            tables = extract_tables(raw_path)
            if not tables:
                return [{**report_base, "status": "skipped", "error": "no supported tables"}]
            for source_file, dataframe in tables:
                normalized = add_technical_columns(
                    dataframe,
                    source_file=source_file,
                    source_zip=file_name if raw_path.suffix.lower() == ".zip" else None,
                    source_year=year,
                    dataset=dataset,
                    ingestion_run_id=run_id,
                )
                spark_frame = spark.createDataFrame(normalized.astype(str))
                output_path = f"s3://{silver_bucket}/domain={DOMAIN}/dataset={dataset}/year={year}/"
                spark_frame.write.mode("append").parquet(output_path)
                reports.append({**report_base, "status": "processed", "rows": len(normalized)})
        except Exception as exc:
            reports.append(
                {**report_base, "status": "failed", "error": f"{type(exc).__name__}: {exc}"}
            )
    return reports


def main() -> None:
    args = getResolvedOptions(
        sys.argv,
        ["JOB_NAME", "BRONZE_BUCKET", "SILVER_BUCKET", "RUN_ID", "YEARS", "AWS_REGION"],
    )
    datasets_arg = optional_arg("DATASETS")
    allowed_datasets = set(split_csv(datasets_arg))
    years = split_csv(args["YEARS"])

    sc = SparkContext.getOrCreate()
    glue_context = GlueContext(sc)
    spark = glue_context.spark_session
    job = Job(glue_context)
    job.init(args["JOB_NAME"], args)

    manifest_paths = [
        (
            f"s3://{args['BRONZE_BUCKET']}/source=escale/domain={DOMAIN}/"
            f"year={year}/run_id={args['RUN_ID']}/manifest/documents.jsonl"
        )
        for year in years
    ]
    manifest = spark.read.json(manifest_paths)
    records = [
        row.asDict(recursive=True)
        for row in manifest.filter(manifest.status == "downloaded").collect()
    ]
    s3 = boto3.client("s3", region_name=args["AWS_REGION"])
    reports: list[dict[str, Any]] = []
    for record in records:
        reports.extend(
            process_record(
                spark,
                s3,
                record,
                bronze_bucket=args["BRONZE_BUCKET"],
                silver_bucket=args["SILVER_BUCKET"],
                run_id=args["RUN_ID"],
                allowed_datasets=allowed_datasets,
            )
        )

    if reports:
        report_frame = spark.createDataFrame(pd.DataFrame(reports).astype(str))
        report_path = (
            f"s3://{args['SILVER_BUCKET']}/domain={DOMAIN}/_reports/run_id={args['RUN_ID']}/"
        )
        report_frame.write.mode("overwrite").json(report_path)

    job.commit()


if __name__ == "__main__":
    main()
