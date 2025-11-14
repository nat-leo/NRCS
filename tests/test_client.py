from __future__ import annotations

import pytest

from nrcs_wss.client import SoilDataQuery, WebSoilServiceClient
from nrcs_wss.exceptions import HTTPStatusError
from nrcs_wss.models import BoundingBox, MapUnitQuery


class DummyResponse:
    def __init__(self, *, status_code: int = 200, json_data=None, text: str = "") -> None:
        self.status_code = status_code
        self._json_data = json_data
        self.text = text or ""

    def json(self):
        if self._json_data is None:
            raise ValueError("No json data")
        return self._json_data


class DummySession:
    def __init__(self) -> None:
        self.post_calls = []
        self.get_calls = []
        self._post_responses = []
        self._get_responses = []

    def queue_post(self, response: DummyResponse) -> None:
        self._post_responses.append(response)

    def queue_get(self, response: DummyResponse) -> None:
        self._get_responses.append(response)

    def post(self, url, json=None, timeout=None):
        self.post_calls.append({"url": url, "json": json, "timeout": timeout})
        if not self._post_responses:
            raise AssertionError("No queued POST responses")
        return self._post_responses.pop(0)

    def get(self, url, params=None, timeout=None):
        self.get_calls.append({"url": url, "params": params, "timeout": timeout})
        if not self._get_responses:
            raise AssertionError("No queued GET responses")
        return self._get_responses.pop(0)

    def close(self) -> None:
        pass


def test_soil_data_query_normalizes_whitespace() -> None:
    query = SoilDataQuery("  select * from mapunit  ", format="json")
    assert query.sql == "select * from mapunit"
    assert query.format == "JSON"
    assert query.to_payload() == {"format": "JSON", "query": "select * from mapunit"}


def test_tabular_query_returns_table_section() -> None:
    session = DummySession()
    session.queue_post(DummyResponse(json_data={"Table": [{"mukey": "1"}]}))
    client = WebSoilServiceClient(session=session)

    rows = client.run_tabular_query("select * from mapunit")

    assert rows == [{"mukey": "1"}]
    assert session.post_calls[0]["json"]["query"] == "select * from mapunit"


def test_tabular_query_returns_rows_without_column_names() -> None:
    session = DummySession()
    session.queue_post(DummyResponse(json_data={"Table": [["1", "Sample MU"]]}))
    client = WebSoilServiceClient(session=session)

    rows = client.run_tabular_query("select mukey, muname from mapunit")

    assert rows == [["1", "Sample MU"]]


def test_tabular_query_raises_on_http_error() -> None:
    session = DummySession()
    session.queue_post(DummyResponse(status_code=500, text="bad"))
    client = WebSoilServiceClient(session=session)

    with pytest.raises(HTTPStatusError):
        client.run_tabular_query("select 1")


def test_spatial_query_uses_bbox_and_params() -> None:
    bbox = BoundingBox(0, 0, 1, 1)
    session = DummySession()
    session.queue_get(DummyResponse(text="<xml />"))
    client = WebSoilServiceClient(session=session)

    xml = client.spatial_query(bbox, typename="mapunitpoly")

    assert xml == "<xml />"
    params = session.get_calls[0]["params"]
    assert params["BBOX"].startswith("0")
    assert params["TYPENAME"] == "mapunitpoly"


def test_mapunit_query_builds_sql() -> None:
    query = MapUnitQuery.from_iterable(["1", "2"])
    assert query.select_columns()
    in_clause = query.format_in_clause()
    assert "'1'" in in_clause and "'2'" in in_clause
