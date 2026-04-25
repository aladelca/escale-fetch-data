"""Discovery workflow for ESCALE Censo Educativo documents."""

from __future__ import annotations

from dataclasses import dataclass, field
from urllib.parse import urlsplit

from slugify import slugify

from escale_pipeline.http import HTTPClient
from escale_pipeline.scraper.models import (
    DiscoveredPage,
    DiscoveryResult,
    DownloadAsset,
    FolderLink,
)
from escale_pipeline.scraper.parser import (
    file_name_from_download_url,
    parse_document_links,
    parse_download_url,
    parse_folder_links,
    parse_pagination_links,
    parse_year_folders,
)


@dataclass
class DiscoveryClient:
    http: HTTPClient = field(default_factory=HTTPClient)

    def discover(
        self,
        source_url: str,
        years: list[int],
        *,
        recursive: bool = True,
        max_assets: int | None = None,
    ) -> DiscoveryResult:
        root_html = self.http.get_text(source_url)
        pages = [
            DiscoveredPage(year=0, page_name="root-censo-educativo", url=source_url, html=root_html)
        ]
        assets: list[DownloadAsset] = []
        year_folders = parse_year_folders(root_html, source_url, set(years))

        for folder in year_folders:
            year = int(folder.title)
            result = self._crawl_folder(year, folder, recursive=recursive, max_assets=max_assets)
            pages.extend(result.pages)
            assets.extend(result.assets)
            if max_assets is not None and len(assets) >= max_assets:
                assets = assets[:max_assets]
                break

        return DiscoveryResult(assets=assets, pages=pages)

    def _crawl_folder(
        self,
        year: int,
        folder: FolderLink,
        *,
        recursive: bool,
        max_assets: int | None,
    ) -> DiscoveryResult:
        pages: list[DiscoveredPage] = []
        assets: list[DownloadAsset] = []
        seen_pages: set[str] = set()
        pending_pages = [folder.url]
        seen_folders = {folder.folder_id}
        pending_folders: list[FolderLink] = [folder]
        seen_detail_urls: set[str] = set()
        seen_download_urls: set[str] = set()

        while pending_folders:
            current_folder = pending_folders.pop(0)
            pending_pages = [current_folder.url]
            while pending_pages:
                page_url = pending_pages.pop(0)
                if page_url in seen_pages:
                    continue
                seen_pages.add(page_url)
                html_text = self.http.get_text(page_url)
                page_name = self._page_name(year, current_folder, page_url, len(seen_pages))
                pages.append(
                    DiscoveredPage(year=year, page_name=page_name, url=page_url, html=html_text)
                )

                for listing in parse_document_links(html_text, page_url):
                    if listing.detail_url in seen_detail_urls:
                        continue
                    seen_detail_urls.add(listing.detail_url)
                    detail_html = self.http.get_text(listing.detail_url)
                    pages.append(
                        DiscoveredPage(
                            year=year,
                            page_name=f"detail-{listing.folder_id}-{listing.file_id}",
                            url=listing.detail_url,
                            html=detail_html,
                        )
                    )
                    download_url = parse_download_url(detail_html, listing.detail_url)
                    if not download_url:
                        continue
                    if download_url in seen_download_urls:
                        continue
                    seen_download_urls.add(download_url)
                    assets.append(
                        DownloadAsset(
                            year=year,
                            folder_id=listing.folder_id,
                            file_id=listing.file_id,
                            file_name=file_name_from_download_url(download_url),
                            detail_url=listing.detail_url,
                            download_url=download_url,
                            folder_title=current_folder.title,
                            folder_path=current_folder.path,
                        )
                    )
                    if max_assets is not None and len(assets) >= max_assets:
                        return DiscoveryResult(assets=assets, pages=pages)

                for next_url in parse_pagination_links(html_text, page_url):
                    if next_url not in seen_pages:
                        pending_pages.append(next_url)

                if recursive:
                    for child in parse_folder_links(
                        html_text,
                        page_url,
                        parent_folder_id=current_folder.folder_id,
                        path=current_folder.path,
                    ):
                        if child.folder_id in seen_folders:
                            continue
                        seen_folders.add(child.folder_id)
                        pending_folders.append(child)

        return DiscoveryResult(assets=assets, pages=pages)

    @staticmethod
    def _page_name(year: int, folder: FolderLink, page_url: str, index: int) -> str:
        query = urlsplit(page_url).query
        page_slug = slugify(query or f"page-{index}", lowercase=True, separator="-")[:80]
        return f"{year}-{folder.folder_id}-{page_slug or index}"
