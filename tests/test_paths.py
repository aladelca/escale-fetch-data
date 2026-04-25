from __future__ import annotations

from escale_pipeline.paths import (
    bronze_file_key,
    bronze_html_key,
    bronze_manifest_key,
    gold_mart_prefix,
    silver_dataset_prefix,
)


def test_bronze_paths_include_year_run_and_folder_when_available() -> None:
    assert (
        bronze_file_key(2025, "20260425", "00_Padron.zip", folder_id="10632985")
        == "source=escale/domain=censo_educativo/year=2025/run_id=20260425/files/"
        "folder_id=10632985/00_Padron.zip"
    )
    assert (
        bronze_manifest_key(2025, "20260425")
        == "source=escale/domain=censo_educativo/year=2025/run_id=20260425/manifest/documents.jsonl"
    )


def test_html_silver_and_gold_paths() -> None:
    assert bronze_html_key(2025, "run1", "Detail 10632985/73261").endswith(
        "/html/detail-10632985-73261.html"
    )
    assert silver_dataset_prefix("padron", 2025) == (
        "domain=censo_educativo/dataset=padron/year=2025/"
    )
    assert gold_mart_prefix("calidad_datos") == "mart=calidad_datos/"
    assert gold_mart_prefix("region_ugel_nivel", 2025) == "mart=region_ugel_nivel/year=2025/"
