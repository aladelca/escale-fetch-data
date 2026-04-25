from __future__ import annotations

import pandas as pd

from escale_pipeline.transforms.normalize import add_technical_columns, normalize_columns


def test_normalize_columns_to_snake_case_and_deduplicate() -> None:
    frame = pd.DataFrame({"Nombre Local": ["A"], "Nombre-Local": ["B"]})

    normalized = normalize_columns(frame)

    assert list(normalized.columns) == ["nombre_local", "nombre_local_2"]


def test_add_technical_columns_and_stable_row_hash() -> None:
    frame = pd.DataFrame({"Codigo": ["001"], "Valor": [10]})

    first = add_technical_columns(
        frame,
        source_file="Padron.dbf",
        source_zip="00_Padron.zip",
        source_year=2025,
        dataset="padron",
        ingestion_run_id="run1",
        ingested_at="2026-04-25T00:00:00Z",
    )
    second = add_technical_columns(
        frame,
        source_file="Padron.dbf",
        source_zip="00_Padron.zip",
        source_year=2025,
        dataset="padron",
        ingestion_run_id="run1",
        ingested_at="2026-04-25T00:00:00Z",
    )

    assert "row_hash" in first.columns
    assert first.loc[0, "source_year"] == 2025
    assert first.loc[0, "row_hash"] == second.loc[0, "row_hash"]
