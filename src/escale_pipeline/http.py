"""HTTP client with retry and timeout defaults."""

from __future__ import annotations

from dataclasses import dataclass, field

import requests
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential


@dataclass
class HTTPClient:
    timeout_seconds: int = 60
    session: requests.Session = field(default_factory=requests.Session)

    def __post_init__(self) -> None:
        self.session.headers.update(
            {
                "User-Agent": (
                    "Mozilla/5.0 (compatible; escale-fetch-data/0.1; "
                    "+https://github.com/aladelca/escale-fetch-data)"
                )
            }
        )

    @retry(
        retry=retry_if_exception_type((requests.RequestException,)),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        stop=stop_after_attempt(4),
        reraise=True,
    )
    def get(self, url: str, *, stream: bool = False) -> requests.Response:
        response = self.session.get(url, timeout=self.timeout_seconds, stream=stream)
        response.raise_for_status()
        return response

    def get_text(self, url: str) -> str:
        response = self.get(url)
        response.encoding = response.encoding or "utf-8"
        return response.text
