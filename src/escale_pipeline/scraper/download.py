"""Download ESCALE raw assets to S3 Bronze."""

from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

from tqdm import tqdm

from escale_pipeline.aws import object_exists, s3_client, upload_bytes, upload_file
from escale_pipeline.config import (
    DEFAULT_AWS_PROFILE,
    DEFAULT_AWS_REGION,
    DEFAULT_SOURCE_URL,
    parse_years,
)
from escale_pipeline.hashing import sha256_file
from escale_pipeline.http import HTTPClient
from escale_pipeline.paths import bronze_file_key, bronze_html_key, bronze_manifest_key
from escale_pipeline.scraper.discover import DiscoveryClient
from escale_pipeline.scraper.manifest import records_to_jsonl
from escale_pipeline.scraper.models import DownloadAsset, ManifestRecord


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Download ESCALE files into S3 Bronze.")
    parser.add_argument("--aws-profile", default=DEFAULT_AWS_PROFILE)
    parser.add_argument("--region", default=DEFAULT_AWS_REGION)
    parser.add_argument("--bronze-bucket", required=True)
    parser.add_argument("--source-url", default=DEFAULT_SOURCE_URL)
    parser.add_argument("--years", default="2004-2025")
    parser.add_argument("--run-id")
    parser.add_argument("--recursive", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--skip-existing", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--max-assets", type=int)
    return parser


def download_asset_to_temp(http: HTTPClient, asset: DownloadAsset) -> tuple[Path, str | None, int]:
    response = http.get(asset.download_url, stream=True)
    suffix = Path(asset.file_name).suffix
    content_type = response.headers.get("Content-Type")
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as handle:
        for chunk in response.iter_content(chunk_size=1024 * 1024):
            if chunk:
                handle.write(chunk)
        path = Path(handle.name)
    return path, content_type, path.stat().st_size


def run(args: argparse.Namespace) -> int:
    years = parse_years(args.years)
    run_id = args.run_id
    if run_id is None:
        from escale_pipeline.config import default_run_id

        run_id = default_run_id()

    http = HTTPClient()
    discovery = DiscoveryClient(http=http).discover(
        args.source_url,
        years,
        recursive=args.recursive,
        max_assets=args.max_assets,
    )
    client = s3_client(args.aws_profile, args.region)

    for page in discovery.pages:
        if page.year == 0:
            continue
        key = bronze_html_key(page.year, run_id, page.page_name)
        upload_bytes(
            client,
            args.bronze_bucket,
            key,
            page.html.encode("utf-8"),
            content_type="text/html; charset=utf-8",
        )

    records_by_year: dict[int, list[ManifestRecord]] = {year: [] for year in years}

    for asset in tqdm(discovery.assets, desc="Downloading ESCALE assets", unit="file"):
        key = bronze_file_key(asset.year, run_id, asset.file_name, folder_id=asset.folder_id)
        try:
            if args.skip_existing and object_exists(client, args.bronze_bucket, key):
                records_by_year.setdefault(asset.year, []).append(
                    ManifestRecord.from_asset(
                        asset,
                        bucket=args.bronze_bucket,
                        key=key,
                        run_id=run_id,
                        status="skipped",
                    )
                )
                continue
            temp_path, content_type, content_length = download_asset_to_temp(http, asset)
            try:
                checksum = sha256_file(temp_path)
                upload_file(client, args.bronze_bucket, key, temp_path)
            finally:
                temp_path.unlink(missing_ok=True)
            records_by_year.setdefault(asset.year, []).append(
                ManifestRecord.from_asset(
                    asset,
                    bucket=args.bronze_bucket,
                    key=key,
                    run_id=run_id,
                    status="downloaded",
                    content_type=content_type,
                    content_length=content_length,
                    sha256=checksum,
                )
            )
        except Exception as exc:
            records_by_year.setdefault(asset.year, []).append(
                ManifestRecord.from_asset(
                    asset,
                    bucket=args.bronze_bucket,
                    key=key,
                    run_id=run_id,
                    status="failed",
                    error=f"{type(exc).__name__}: {exc}",
                )
            )

    for year, records in records_by_year.items():
        if not records:
            continue
        manifest_key = bronze_manifest_key(year, run_id)
        upload_bytes(
            client,
            args.bronze_bucket,
            manifest_key,
            records_to_jsonl(records).encode("utf-8"),
            content_type="application/x-ndjson; charset=utf-8",
        )

    print(
        f"Discovered {len(discovery.assets)} assets and uploaded manifests for "
        f"{sum(1 for records in records_by_year.values() if records)} years."
    )
    return 0


def main() -> None:
    raise SystemExit(run(build_parser().parse_args()))


if __name__ == "__main__":
    main()
