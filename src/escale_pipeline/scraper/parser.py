"""HTML parsers for the ESCALE Liferay document library."""

from __future__ import annotations

import html
import re
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

from bs4 import BeautifulSoup, Tag

from escale_pipeline.scraper.models import DocumentListing, FolderLink

FOLDER_RE = re.compile(r"/document_library_display/GMv7/view/(\d+)(?:[;/?#]|$)")
DOCUMENT_RE = re.compile(r"/document_library_display/GMv7/view/(\d+)/(\d+)(?:[;/?#]|$)")
DOWNLOAD_RE = re.compile(r"/documents/10156/")
SESSION_RE = re.compile(r";jsessionid=[^/?#;]+")


def normalize_url(url: str, base_url: str | None = None, *, keep_query: bool = True) -> str:
    raw = html.unescape(url.strip())
    absolute = urljoin(base_url or "", raw)
    parts = urlsplit(absolute)
    path = SESSION_RE.sub("", parts.path)
    query = parts.query if keep_query else ""
    if keep_query and query:
        pairs = [
            (key, value)
            for key, value in parse_qsl(query, keep_blank_values=True)
            if not key.endswith("_redirect")
        ]
        query = urlencode(pairs)
    return urlunsplit((parts.scheme, parts.netloc, path, query, ""))


def extract_folder_id(url: str) -> str | None:
    match = FOLDER_RE.search(normalize_url(url))
    return match.group(1) if match else None


def extract_file_id(url: str) -> str | None:
    match = DOCUMENT_RE.search(normalize_url(url))
    return match.group(2) if match else None


def _soup(html_text: str) -> BeautifulSoup:
    return BeautifulSoup(html_text, "lxml")


def _anchor_text(anchor: Tag) -> str:
    taglib_text = anchor.select_one(".taglib-text")
    if taglib_text:
        return taglib_text.get_text(" ", strip=True)
    strong = anchor.find("strong")
    if isinstance(strong, Tag):
        return strong.get_text(" ", strip=True)
    return anchor.get_text(" ", strip=True)


def _has_folder_icon(anchor: Tag) -> bool:
    image = anchor.find("img")
    if not isinstance(image, Tag):
        return False
    src = str(image.get("src", ""))
    return "folder" in src


def parse_folder_links(
    html_text: str,
    base_url: str,
    *,
    parent_folder_id: str | None = None,
    path: tuple[str, ...] = (),
) -> list[FolderLink]:
    found: dict[str, FolderLink] = {}
    for anchor in _soup(html_text).find_all("a", href=True):
        if not isinstance(anchor, Tag) or not _has_folder_icon(anchor):
            continue
        href = str(anchor["href"])
        if DOCUMENT_RE.search(html.unescape(href)):
            continue
        url = normalize_url(href, base_url, keep_query=False)
        folder_id = extract_folder_id(url)
        title = _anchor_text(anchor)
        if not folder_id or not title or folder_id == parent_folder_id:
            continue
        found[folder_id] = FolderLink(
            title=title,
            url=url,
            folder_id=folder_id,
            parent_folder_id=parent_folder_id,
            path=(*path, title),
        )
    return list(found.values())


def parse_year_folders(html_text: str, base_url: str, years: set[int]) -> list[FolderLink]:
    folders = parse_folder_links(html_text, base_url)
    result: list[FolderLink] = []
    for folder in folders:
        title = folder.title.strip()
        if title.isdigit() and int(title) in years:
            result.append(
                FolderLink(
                    title=title,
                    url=folder.url,
                    folder_id=folder.folder_id,
                    parent_folder_id=folder.parent_folder_id,
                    path=(title,),
                )
            )
    return sorted(result, key=lambda item: int(item.title))


def parse_document_links(html_text: str, base_url: str) -> list[DocumentListing]:
    found: dict[tuple[str, str], DocumentListing] = {}
    for anchor in _soup(html_text).find_all("a", href=True):
        if not isinstance(anchor, Tag):
            continue
        href = normalize_url(str(anchor["href"]), base_url, keep_query=False)
        match = DOCUMENT_RE.search(href)
        if not match:
            continue
        title = _anchor_text(anchor)
        if not title:
            continue
        folder_id, file_id = match.groups()
        found[(folder_id, file_id)] = DocumentListing(
            title=title,
            detail_url=href,
            folder_id=folder_id,
            file_id=file_id,
        )
    return list(found.values())


def parse_pagination_links(html_text: str, base_url: str) -> list[str]:
    links: set[str] = set()
    for anchor in _soup(html_text).select("a.next, a.last, .page-links a[href]"):
        if not isinstance(anchor, Tag):
            continue
        href = str(anchor.get("href", ""))
        if "cur2=" not in href:
            continue
        links.add(normalize_url(href, base_url))
    return sorted(links)


def parse_download_url(html_text: str, base_url: str) -> str | None:
    candidates: list[str] = []
    soup = _soup(html_text)
    for tag in soup.find_all(["a", "input"]):
        if not isinstance(tag, Tag):
            continue
        values = [tag.get("href"), tag.get("value")]
        for value in values:
            if not isinstance(value, str) or not DOWNLOAD_RE.search(html.unescape(value)):
                continue
            url = normalize_url(value, base_url, keep_query=False)
            if re.search(r"\.(zip|pdf|csv|xls|xlsx|dbf|rar)$", url, flags=re.IGNORECASE):
                candidates.append(url)
    return candidates[0] if candidates else None


def file_name_from_download_url(download_url: str) -> str:
    path = urlsplit(download_url).path
    return html.unescape(path.rsplit("/", maxsplit=1)[-1])
