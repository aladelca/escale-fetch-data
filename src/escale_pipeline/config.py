"""Runtime configuration for the ESCALE pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Final

DEFAULT_SOURCE_URL: Final[str] = (
    "https://escale.minedu.gob.pe/uee/-/document_library_display/GMv7/view/10481"
)
DEFAULT_AWS_PROFILE: Final[str] = "default"
DEFAULT_AWS_REGION: Final[str] = "us-east-1"
DEFAULT_ACCOUNT_ID: Final[str] = "571600852509"
DEFAULT_YEARS: Final[tuple[int, int]] = (2004, 2025)


def default_run_id() -> str:
    return datetime.now(tz=timezone.utc).strftime("%Y%m%d")


def parse_years(value: str) -> list[int]:
    """Parse year specs like '2025', '2023,2025', or '2004-2025'."""
    years: set[int] = set()
    for chunk in value.split(","):
        item = chunk.strip()
        if not item:
            continue
        if "-" in item:
            start_raw, end_raw = item.split("-", maxsplit=1)
            start = int(start_raw)
            end = int(end_raw)
            if end < start:
                raise ValueError(f"Invalid year range: {item}")
            years.update(range(start, end + 1))
        else:
            years.add(int(item))
    if not years:
        raise ValueError("At least one year is required")
    return sorted(years)


@dataclass(frozen=True)
class PipelineConfig:
    aws_profile: str = DEFAULT_AWS_PROFILE
    aws_region: str = DEFAULT_AWS_REGION
    source_url: str = DEFAULT_SOURCE_URL
    years: list[int] = field(default_factory=lambda: list(range(2004, 2026)))
    run_id: str = field(default_factory=default_run_id)
    bronze_bucket: str = f"escale-bronze-{DEFAULT_ACCOUNT_ID}"
    silver_bucket: str = f"escale-silver-{DEFAULT_ACCOUNT_ID}"
    gold_bucket: str = f"escale-gold-{DEFAULT_ACCOUNT_ID}"
    artifacts_bucket: str = f"escale-artifacts-{DEFAULT_ACCOUNT_ID}"
    recursive: bool = True
