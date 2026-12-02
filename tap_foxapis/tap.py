"""FoxAPIs tap class."""

from __future__ import annotations

from singer_sdk import Tap
from singer_sdk import typing as th

from tap_foxapis import streams


class TapFoxAPIs(Tap):
    """Singer tap for FoxAPIs: sourced company and people records (https://foxapis.com/docs)."""

    name = "tap-foxapis"

    config_jsonschema = th.PropertiesList(
        th.Property(
            "api_key",
            th.StringType,
            required=True,
            secret=True,
            title="API key",
            description="Your FoxAPIs key. Free starting credits: https://foxapis.com/trial",
        ),
        th.Property(
            "start_date",
            th.DateType,
            title="Start date",
            description="Earliest filing or notice date to read on the first run (YYYY-MM-DD). Later runs continue from the saved state.",
        ),
        th.Property(
            "page_size",
            th.IntegerType,
            default=100,
            title="Page size",
            description="Records per request. Each record returned is charged, so a small first run is cheap.",
        ),
        th.Property("state", th.StringType, title="State", description="Two-letter US state code (Form D raises and layoffs)."),
        th.Property("industry", th.StringType, title="Industry", description="Industry group text (Form D raises)."),
        th.Property("company", th.StringType, title="Company", description="Company name words (layoffs and executive changes)."),
        th.Property("min_employees", th.IntegerType, title="Minimum employees", description="Smallest headcount (layoffs)."),
        th.Property("cik", th.IntegerType, title="CIK", description="Company registry number (executive changes)."),
        th.Property(
            "base_url",
            th.StringType,
            default="https://api.foxapis.com",
            title="Base URL",
            description="The FoxAPIs address. Leave the default.",
        ),
    ).to_dict()

    def discover_streams(self) -> list[streams.FoxAPIsStream]:
        return [
            streams.FormDRaisesStream(self),
            streams.LayoffsStream(self),
            streams.ExecutiveChangesStream(self),
        ]


if __name__ == "__main__":
    TapFoxAPIs.cli()
