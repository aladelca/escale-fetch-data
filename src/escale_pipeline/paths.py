"""S3 path construction helpers."""

from __future__ import annotations

from pathlib import PurePosixPath

from slugify import slugify

SOURCE = "escale"
DOMAIN = "censo_educativo"


def _clean_file_name(file_name: str) -> str:
    return PurePosixPath(file_name.replace("\\", "/")).name


def bronze_prefix(year: int, run_id: str) -> str:
    return f"source={SOURCE}/domain={DOMAIN}/year={year}/run_id={run_id}"


def bronze_file_key(year: int, run_id: str, file_name: str, folder_id: str | None = None) -> str:
    name = _clean_file_name(file_name)
    if folder_id:
        return f"{bronze_prefix(year, run_id)}/files/folder_id={folder_id}/{name}"
    return f"{bronze_prefix(year, run_id)}/files/{name}"


def bronze_html_key(year: int, run_id: str, page_name: str) -> str:
    safe = slugify(page_name, lowercase=True, separator="-") or "page"
    return f"{bronze_prefix(year, run_id)}/html/{safe}.html"


def bronze_manifest_key(year: int, run_id: str) -> str:
    return f"{bronze_prefix(year, run_id)}/manifest/documents.jsonl"


def silver_dataset_prefix(dataset: str, year: int) -> str:
    return f"domain={DOMAIN}/dataset={dataset}/year={year}/"


def gold_mart_prefix(mart_name: str, year: int | None = None) -> str:
    if year is None:
        return f"mart={mart_name}/"
    return f"mart={mart_name}/year={year}/"


def glue_artifact_key(file_name: str) -> str:
    return f"glue/{_clean_file_name(file_name)}"
