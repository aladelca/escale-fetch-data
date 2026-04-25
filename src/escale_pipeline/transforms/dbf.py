"""DBF reading helpers."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
from dbfread import DBF

DEFAULT_ENCODINGS = ("utf-8", "latin1", "cp1252")


def read_dbf_records(
    path: str | Path,
    *,
    encodings: tuple[str, ...] = DEFAULT_ENCODINGS,
) -> tuple[list[dict[str, Any]], str]:
    last_error: Exception | None = None
    for encoding in encodings:
        try:
            table = DBF(str(path), encoding=encoding, char_decode_errors="strict")
            return [dict(record) for record in table], encoding
        except Exception as exc:
            last_error = exc
    if last_error is not None:
        raise last_error
    raise ValueError("No DBF encodings provided")


def dbf_to_dataframe(path: str | Path) -> tuple[pd.DataFrame, str]:
    records, encoding = read_dbf_records(path)
    return pd.DataFrame.from_records(records), encoding
