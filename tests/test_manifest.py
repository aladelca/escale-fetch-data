from __future__ import annotations

import json

from escale_pipeline.scraper.manifest import records_to_jsonl
from escale_pipeline.scraper.models import DownloadAsset, ManifestRecord


def make_asset() -> DownloadAsset:
    return DownloadAsset(
        year=2025,
        folder_id="10632985",
        file_id="73261",
        file_name="00_Padlocal.zip",
        detail_url="https://example.test/detail",
        download_url="https://example.test/download.zip",
        folder_title="2025",
        folder_path=("2025",),
    )


def test_manifest_success_record_serializes_required_fields() -> None:
    record = ManifestRecord.from_asset(
        make_asset(),
        bucket="escale-bronze-571600852509",
        key="source=escale/file.zip",
        run_id="20260425",
        status="downloaded",
        content_type="application/zip",
        content_length=10,
        sha256="abc",
    )

    payload = json.loads(records_to_jsonl([record]))

    assert payload["source"] == "escale"
    assert payload["domain"] == "censo_educativo"
    assert payload["status"] == "downloaded"
    assert payload["error"] is None
    assert payload["folder_path"] == ["2025"]


def test_manifest_failed_record_keeps_error() -> None:
    record = ManifestRecord.from_asset(
        make_asset(),
        bucket="bucket",
        key=None,
        run_id="run",
        status="failed",
        error="boom",
    )

    payload = json.loads(records_to_jsonl([record]))

    assert payload["status"] == "failed"
    assert payload["error"] == "boom"
