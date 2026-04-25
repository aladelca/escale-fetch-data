"""Tabular normalization helpers."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pandas as pd
from pandas.util import hash_pandas_object
from slugify import slugify


def normalize_column_name(name: object) -> str:
    normalized = slugify(str(name), lowercase=True, separator="_")
    normalized = normalized.strip("_")
    return normalized or "unnamed"


def normalize_columns(dataframe: pd.DataFrame) -> pd.DataFrame:
    result = dataframe.copy()
    counts: dict[str, int] = {}
    columns: list[str] = []
    for column in result.columns:
        base = normalize_column_name(column)
        count = counts.get(base, 0)
        counts[base] = count + 1
        columns.append(base if count == 0 else f"{base}_{count + 1}")
    result.columns = columns
    return result


def add_technical_columns(
    dataframe: pd.DataFrame,
    *,
    source_file: str,
    source_zip: str | None,
    source_year: int,
    dataset: str,
    ingestion_run_id: str,
    ingested_at: str | None = None,
) -> pd.DataFrame:
    result = normalize_columns(dataframe)
    timestamp = ingested_at or datetime.now(tz=timezone.utc).isoformat().replace("+00:00", "Z")
    result["source_file"] = source_file
    result["source_zip"] = source_zip
    result["source_year"] = source_year
    result["dataset"] = dataset
    result["ingestion_run_id"] = ingestion_run_id
    result["ingested_at"] = timestamp
    result["row_hash"] = compute_row_hash(result.drop(columns=["row_hash"], errors="ignore"))
    return result


def compute_row_hash(dataframe: pd.DataFrame) -> pd.Series:
    normalized = dataframe.fillna("").astype(str)
    return hash_pandas_object(normalized, index=False).astype("uint64").astype(str)


def coerce_basic_types(value: Any) -> Any:
    if isinstance(value, str):
        stripped = value.strip()
        return stripped if stripped else None
    return value
