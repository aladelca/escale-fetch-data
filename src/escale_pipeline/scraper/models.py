"""Scraper domain models."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Literal


@dataclass(frozen=True)
class FolderLink:
    title: str
    url: str
    folder_id: str
    parent_folder_id: str | None = None
    path: tuple[str, ...] = ()


@dataclass(frozen=True)
class DocumentListing:
    title: str
    detail_url: str
    folder_id: str
    file_id: str


@dataclass(frozen=True)
class DownloadAsset:
    year: int
    folder_id: str
    file_id: str
    file_name: str
    detail_url: str
    download_url: str
    folder_title: str
    folder_path: tuple[str, ...]


@dataclass(frozen=True)
class DiscoveredPage:
    year: int
    page_name: str
    url: str
    html: str


@dataclass(frozen=True)
class DiscoveryResult:
    assets: list[DownloadAsset]
    pages: list[DiscoveredPage]


@dataclass(frozen=True)
class ManifestRecord:
    source: str
    domain: str
    year: int
    folder_id: str | None
    file_id: str | None
    file_name: str | None
    detail_url: str | None
    download_url: str | None
    content_type: str | None
    content_length: int | None
    sha256: str | None
    s3_bucket: str
    s3_key: str | None
    status: Literal["downloaded", "failed", "skipped"]
    error: str | None
    captured_at: str
    run_id: str
    folder_path: list[str]

    @classmethod
    def from_asset(
        cls,
        asset: DownloadAsset,
        *,
        bucket: str,
        key: str | None,
        run_id: str,
        status: Literal["downloaded", "failed", "skipped"],
        content_type: str | None = None,
        content_length: int | None = None,
        sha256: str | None = None,
        error: str | None = None,
    ) -> ManifestRecord:
        return cls(
            source="escale",
            domain="censo_educativo",
            year=asset.year,
            folder_id=asset.folder_id,
            file_id=asset.file_id,
            file_name=asset.file_name,
            detail_url=asset.detail_url,
            download_url=asset.download_url,
            content_type=content_type,
            content_length=content_length,
            sha256=sha256,
            s3_bucket=bucket,
            s3_key=key,
            status=status,
            error=error,
            captured_at=datetime.now(tz=timezone.utc).isoformat().replace("+00:00", "Z"),
            run_id=run_id,
            folder_path=list(asset.folder_path),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
