from __future__ import annotations

from dataclasses import dataclass

from escale_pipeline.scraper.discover import DiscoveryClient


@dataclass
class FakeHTTP:
    pages: dict[str, str]

    def get_text(self, url: str) -> str:
        return self.pages[url]


def test_discovery_deduplicates_repeated_document_and_download_urls() -> None:
    root_url = "https://example.test/root"
    folder_url = "https://example.test/uee/-/document_library_display/GMv7/view/2025"
    detail_url = "https://example.test/uee/-/document_library_display/GMv7/view/2025/1"
    download_url = "https://example.test/documents/10156/2025/00_Padron.zip"
    folder_html = f"""
      <a href="{detail_url}"><span class="taglib-text">00_Padron.zip</span></a>
      <a href="{detail_url}"><span class="taglib-text">00_Padron.zip</span></a>
    """
    http = FakeHTTP(
        {
            root_url: f"""
              <a href="{folder_url}">
                <img src="/images/common/folder.png" />
                <strong>2025</strong>
              </a>
            """,
            folder_url: folder_html,
            detail_url: f'<a href="{download_url}">Descargar</a>',
        }
    )

    result = DiscoveryClient(http=http).discover(root_url, [2025], recursive=True)  # type: ignore[arg-type]

    assert len(result.assets) == 1
    assert result.assets[0].download_url == download_url
