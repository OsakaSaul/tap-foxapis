"""REST client shared by the FoxAPIs streams."""

from __future__ import annotations

import typing as t

from singer_sdk.authenticators import BearerTokenAuthenticator
from singer_sdk.pagination import BaseAPIPaginator
from singer_sdk.streams import RESTStream

if t.TYPE_CHECKING:
    import requests

DEFAULT_URL_BASE = "https://api.foxapis.com"


class CursorPaginator(BaseAPIPaginator[t.Optional[str]]):
    """Follow `next_cursor` while the answer says `has_more`."""

    def __init__(self) -> None:
        super().__init__(None)

    def get_next(self, response: requests.Response) -> str | None:
        body = response.json()
        if body.get("has_more") and body.get("next_cursor"):
            return str(body["next_cursor"])
        return None


class PagePaginator(BaseAPIPaginator[int]):
    """Page through a list that answers `page_size` records per page until a short page comes back."""

    def __init__(self, page_size: int) -> None:
        super().__init__(1)
        self.page_size = page_size

    def has_more(self, response: requests.Response) -> bool:
        records = response.json().get("records") or []
        return len(records) >= self.page_size

    def get_next(self, response: requests.Response) -> int | None:
        return self.current_value + 1


class FoxAPIsStream(RESTStream):
    """Base stream: Bearer key, fixed address, nothing but the records leaves the tap."""

    @property
    def url_base(self) -> str:
        return str(self.config.get("base_url") or DEFAULT_URL_BASE).rstrip("/")

    @property
    def authenticator(self) -> BearerTokenAuthenticator:
        return BearerTokenAuthenticator.create_for_stream(self, token=self.config["api_key"])

    @property
    def http_headers(self) -> dict:
        headers = super().http_headers
        headers["User-Agent"] = "tap-foxapis/0.1.0"
        return headers
