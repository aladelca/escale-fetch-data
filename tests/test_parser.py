from __future__ import annotations

from pathlib import Path

from escale_pipeline.scraper.parser import (
    extract_file_id,
    extract_folder_id,
    file_name_from_download_url,
    normalize_url,
    parse_document_links,
    parse_download_url,
    parse_folder_links,
    parse_pagination_links,
    parse_year_folders,
)

FIXTURES = Path(__file__).parent / "fixtures"
BASE_URL = "https://escale.minedu.gob.pe/uee/-/document_library_display/GMv7/view/10481"


def read_fixture(name: str) -> str:
    return (FIXTURES / name).read_text()


def test_parse_year_folders_filters_requested_years() -> None:
    folders = parse_year_folders(read_fixture("escale_year_listing.html"), BASE_URL, {2025})

    assert [folder.title for folder in folders] == ["2025"]
    assert folders[0].folder_id == "10632985"
    assert folders[0].url.endswith("/view/10632985")


def test_parse_document_listing_links_and_pagination() -> None:
    html = read_fixture("escale_document_listing.html")

    folders = parse_folder_links(html, BASE_URL, parent_folder_id="10632985", path=("2025",))
    documents = parse_document_links(html, BASE_URL)
    pages = parse_pagination_links(html, BASE_URL)

    assert folders[0].title == "Cedulas censales en PDF"
    assert folders[0].path == ("2025", "Cedulas censales en PDF")
    assert documents[0].file_id == "73261"
    assert documents[0].folder_id == "10632985"
    assert documents[0].title == "00_Padlocal.zip"
    assert pages == [
        "https://escale.minedu.gob.pe/uee/-/document_library_display/GMv7/view/10632985?cur2=2"
    ]


def test_parse_detail_download_url_prefers_real_file_url() -> None:
    download_url = parse_download_url(read_fixture("escale_document_detail.html"), BASE_URL)

    assert download_url == "https://escale.minedu.gob.pe/documents/10156/10632985/00_Padlocal.zip"
    assert file_name_from_download_url(download_url) == "00_Padlocal.zip"


def test_extract_ids_and_normalize_liferay_urls() -> None:
    url = "https://escale.minedu.gob.pe/uee/-/document_library_display/GMv7/view/10632985/73261;jsessionid=abc?_110_INSTANCE_GMv7_redirect=x"

    assert normalize_url(url, keep_query=False).endswith("/view/10632985/73261")
    assert extract_folder_id(url) == "10632985"
    assert extract_file_id(url) == "73261"
