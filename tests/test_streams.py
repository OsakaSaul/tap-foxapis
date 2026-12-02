"""Tests for tap-foxapis: no key, no network (HTTP answers are replaced)."""

from __future__ import annotations

import json

import pytest
import responses

from tap_foxapis.tap import TapFoxAPIs

BASE = "https://api.foxapis.com"
KEY = "fxp_live_DEMO00000000000000000000000"  # the public demo key printed in the FoxAPIs docs

FORM_D_ROW = {
    "city": "SHERIDAN",
    "filed": "2026-12-01",
    "state": "WY",
    "issuer": "Example Capital Partners Fund LLC",
    "signed": "2026-12-01",
    "sec_cik": "2167917",
    "industry": "Other",
    "sold_usd": 0,
    "accession": "0002167917-26-000001",
    "amendment": False,
    "source_url": "https://example.com/filing",
    "entity_type": "Limited Liability Company",
    "year_formed": "2026",
    "offering_usd": 2000000,
    "offering_as_filed": "2000000",
    "first_form_d_in_our_records": True,
}
LAYOFF_ROW = {
    "city": "Goshen, IN",
    "date": "2026-12-01",
    "kind": "warn_notice",
    "type": "layoff",
    "state": "OR",
    "company": "Example RV Company",
    "employees": 353,
    "source_url": "https://example.com/notice",
    "date_precision": "day",
    "warn_notice_id": 65538,
}
EXEC_RECORD = {
    "form": "8-K",
    "filed": "2026-10-23",
    "changes": [{"role": "Chief Executive Officer", "person": "Jane Example", "change_type": "departed", "effective_date": "2026-10-23", "sentence": "..."}],
    "company": "EXAMPLE CORP",
    "sec_cik": "1065696",
    "tickers": "EXM",
    "accession": "0001065696-26-000047",
    "filing_url": "https://example.com/index",
    "document_url": "https://example.com/doc",
}


def run_tap(capsys, config=None, state=None):
    cfg = {"api_key": KEY, "page_size": 2, **(config or {})}
    tap = TapFoxAPIs(config=cfg, state=state, parse_env_config=False)
    tap.sync_all()
    out = capsys.readouterr().out
    messages = [json.loads(line) for line in out.splitlines() if line.startswith("{")]
    return tap, messages


def records(messages, stream):
    return [m["record"] for m in messages if m["type"] == "RECORD" and m["stream"] == stream]


@pytest.fixture(autouse=True)
def only_mocked_calls():
    with responses.RequestsMock(assert_all_requests_are_fired=False) as rsps:
        rsps.add(responses.GET, f"{BASE}/v1/layoffs/list", json={"rows": [], "has_more": False, "next_cursor": None})
        rsps.add(responses.POST, f"{BASE}/v1/executive_changes", json={"records": [], "page": 1, "page_size": 2})
        yield rsps


def test_discovers_three_streams():
    tap = TapFoxAPIs(config={"api_key": KEY}, parse_env_config=False)
    assert sorted(s.name for s in tap.discover_streams()) == ["executive_changes", "form_d_raises", "layoffs"]


def test_form_d_follows_the_cursor_and_sends_the_bearer_key(capsys, only_mocked_calls):
    only_mocked_calls.add(
        responses.GET,
        f"{BASE}/v1/raises/form-d/list",
        json={"rows": [FORM_D_ROW], "has_more": True, "next_cursor": "abc"},
        match=[responses.matchers.query_param_matcher({"limit": "2"})],
    )
    only_mocked_calls.add(
        responses.GET,
        f"{BASE}/v1/raises/form-d/list",
        json={"rows": [{**FORM_D_ROW, "accession": "0002167917-26-000002"}], "has_more": False, "next_cursor": None},
        match=[responses.matchers.query_param_matcher({"limit": "2", "cursor": "abc"})],
    )
    _, messages = run_tap(capsys)
    rows = records(messages, "form_d_raises")
    assert [r["accession"] for r in rows] == ["0002167917-26-000001", "0002167917-26-000002"]
    first = [c for c in only_mocked_calls.calls if "form-d" in c.request.url][0]
    assert first.request.headers["Authorization"] == f"Bearer {KEY}"
    assert first.request.headers["User-Agent"] == "tap-foxapis/0.1.0"


def test_start_date_and_state_filter_reach_the_request(capsys, only_mocked_calls):
    only_mocked_calls.add(
        responses.GET,
        f"{BASE}/v1/raises/form-d/list",
        json={"rows": [], "has_more": False, "next_cursor": None},
    )
    run_tap(capsys, {"start_date": "2026-11-01", "state": "CA"})
    url = [c.request.url for c in only_mocked_calls.calls if "form-d" in c.request.url][0]
    assert "date_from=2026-11-01" in url and "state=CA" in url and "limit=2" in url


def test_layoffs_read_rows_and_save_the_newest_date(capsys, only_mocked_calls):
    only_mocked_calls.replace(
        responses.GET,
        f"{BASE}/v1/layoffs/list",
        json={"rows": [LAYOFF_ROW], "has_more": False, "next_cursor": None},
    )
    only_mocked_calls.add(responses.GET, f"{BASE}/v1/raises/form-d/list", json={"rows": [], "has_more": False})
    tap, messages = run_tap(capsys)
    assert records(messages, "layoffs")[0]["company"] == "Example RV Company"
    state = [m["value"] for m in messages if m["type"] == "STATE"][-1]
    assert state["bookmarks"]["layoffs"]["replication_key_value"] == "2026-12-01"


def test_executive_changes_page_until_a_short_page(capsys, only_mocked_calls):
    second = {**EXEC_RECORD, "accession": "0001065696-26-000048"}
    only_mocked_calls.replace(
        responses.POST,
        f"{BASE}/v1/executive_changes",
        json={"records": [EXEC_RECORD, second], "page": 1, "page_size": 2},
        match=[responses.matchers.json_params_matcher({"page": 1, "page_size": 2})],
    )
    only_mocked_calls.add(
        responses.POST,
        f"{BASE}/v1/executive_changes",
        json={"records": [{**EXEC_RECORD, "accession": "0001065696-26-000049"}], "page": 2, "page_size": 2},
        match=[responses.matchers.json_params_matcher({"page": 2, "page_size": 2})],
    )
    only_mocked_calls.add(responses.GET, f"{BASE}/v1/raises/form-d/list", json={"rows": [], "has_more": False})
    _, messages = run_tap(capsys)
    got = records(messages, "executive_changes")
    assert [r["accession"] for r in got] == ["0001065696-26-000047", "0001065696-26-000048", "0001065696-26-000049"]
    assert got[0]["changes"][0]["person"] == "Jane Example"


def test_an_http_error_stops_the_run_and_names_the_status(capsys, only_mocked_calls):
    only_mocked_calls.add(responses.GET, f"{BASE}/v1/raises/form-d/list", status=401, json={"detail": "bad key"})
    with pytest.raises(Exception) as err:
        run_tap(capsys)
    assert "401" in str(err.value)
