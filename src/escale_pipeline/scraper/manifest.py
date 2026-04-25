"""Manifest JSONL serialization."""

from __future__ import annotations

import json

from escale_pipeline.scraper.models import ManifestRecord


def records_to_jsonl(records: list[ManifestRecord]) -> str:
    return "".join(
        json.dumps(record.to_dict(), ensure_ascii=False, sort_keys=True) + "\n"
        for record in records
    )
