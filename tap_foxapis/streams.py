"""Streams: Form D raises, layoff records and executive changes."""

from __future__ import annotations

import typing as t

from singer_sdk import typing as th

from tap_foxapis.client import CursorPaginator, FoxAPIsStream, PagePaginator

if t.TYPE_CHECKING:
    from singer_sdk.helpers.types import Context


class _ListStream(FoxAPIsStream):
    """The two list calls: a `rows` array, filters in the query string, a cursor for the next page."""

    http_method = "GET"
    records_jsonpath = "$.rows[*]"
    start_param = "date_from"

    def get_new_paginator(self) -> CursorPaginator:
        return CursorPaginator()

    def get_url_params(self, context: Context | None, next_page_token: str | None) -> dict[str, t.Any]:
        params: dict[str, t.Any] = {"limit": int(self.config.get("page_size", 100))}
        start = self.get_starting_replication_key_value(context)
        if start:
            params[self.start_param] = str(start)[:10]
        if next_page_token:
            params["cursor"] = next_page_token
        for key in self.extra_filters:
            if self.config.get(key) not in (None, ""):
                params[key] = self.config[key]
        return params

    extra_filters: t.ClassVar[tuple[str, ...]] = ()


class FormDRaisesStream(_ListStream):
    """Private raises filed on Form D, newest first. Each row returned is charged."""

    name = "form_d_raises"
    path = "/v1/raises/form-d/list"
    primary_keys = ("accession",)
    replication_key = "filed"
    extra_filters = ("state", "industry")

    schema = th.PropertiesList(
        th.Property("accession", th.StringType, description="Filing number."),
        th.Property("filed", th.DateType, description="Filing date."),
        th.Property("signed", th.DateType),
        th.Property("issuer", th.StringType),
        th.Property("sec_cik", th.StringType),
        th.Property("city", th.StringType),
        th.Property("state", th.StringType),
        th.Property("industry", th.StringType),
        th.Property("entity_type", th.StringType),
        th.Property("year_formed", th.StringType),
        th.Property("amendment", th.BooleanType),
        th.Property("sold_usd", th.NumberType, description="Amount sold, US dollars."),
        th.Property("offering_usd", th.NumberType, description="Offering amount, US dollars."),
        th.Property("offering_as_filed", th.StringType),
        th.Property("first_form_d_in_our_records", th.BooleanType),
        th.Property("source_url", th.StringType, description="Link to the filing."),
    ).to_dict()


class LayoffsStream(_ListStream):
    """Layoff records, newest first. Each row returned is charged."""

    name = "layoffs"
    path = "/v1/layoffs/list"
    primary_keys = ("source_url", "company", "date", "city")
    replication_key = "date"
    extra_filters = ("state", "company", "min_employees")

    schema = th.PropertiesList(
        th.Property("date", th.DateType, description="Notice date."),
        th.Property("company", th.StringType),
        th.Property("city", th.StringType),
        th.Property("county", th.StringType),
        th.Property("state", th.StringType),
        th.Property("employees", th.IntegerType, description="Affected employees."),
        th.Property("kind", th.StringType),
        th.Property("type", th.StringType),
        th.Property("permanence", th.StringType),
        th.Property("effective_date", th.DateType),
        th.Property("date_precision", th.StringType),
        th.Property("industry_as_filed", th.StringType),
        th.Property("warn_notice_id", th.IntegerType),
        th.Property("source_url", th.StringType, description="Link to the notice."),
    ).to_dict()


class ExecutiveChangesStream(FoxAPIsStream):
    """Executive appointments and departures, one record per filing, newest first. Each filing returned is charged."""

    name = "executive_changes"
    path = "/v1/executive_changes"
    http_method = "POST"
    records_jsonpath = "$.records[*]"
    primary_keys = ("accession",)
    replication_key = "filed"

    schema = th.PropertiesList(
        th.Property("accession", th.StringType, description="Filing number."),
        th.Property("form", th.StringType),
        th.Property("filed", th.DateType, description="Filing date."),
        th.Property("company", th.StringType),
        th.Property("sec_cik", th.StringType),
        th.Property("tickers", th.StringType),
        th.Property(
            "changes",
            th.ArrayType(
                th.ObjectType(
                    th.Property("role", th.StringType),
                    th.Property("person", th.StringType),
                    th.Property("change_type", th.StringType),
                    th.Property("effective_date", th.DateType),
                    th.Property("sentence", th.StringType),
                ),
            ),
        ),
        th.Property("filing_url", th.StringType),
        th.Property("document_url", th.StringType),
    ).to_dict()

    def get_new_paginator(self) -> PagePaginator:
        return PagePaginator(int(self.config.get("page_size", 10)))

    def prepare_request_payload(self, context: Context | None, next_page_token: int | None) -> dict | None:
        payload: dict[str, t.Any] = {"page": next_page_token or 1, "page_size": int(self.config.get("page_size", 10))}
        start = self.get_starting_replication_key_value(context)
        if start:
            payload["filed_from"] = str(start)[:10]
        for key in ("company", "cik"):
            if self.config.get(key) not in (None, ""):
                payload[key] = self.config[key]
        return payload
