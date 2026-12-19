import json
from decimal import Decimal
from unittest.mock import MagicMock
from urllib.parse import parse_qs, urlparse

import api_handler as api
import pytest


def call(method, path, body=None, query=None):
    response = api.handler({"requestContext": {"http": {"method": method}}, "rawPath": path,
                            "body": None if body is None else json.dumps(body),
                            "queryStringParameters": query}, None)
    return response["statusCode"], json.loads(response["body"])


def test_upload_url_signs_the_metadata():
    status, data = call("POST", "/upload-url",
                        {"age_months": 6, "mode": "asha", "village": " राम  पुर "})
    assert status == 200
    url = urlparse(data["uploadUrl"])
    assert url.netloc == "clips.s3.ap-south-1.amazonaws.com"
    assert url.path == f"/uploads/{data['checkId']}"
    signed = parse_qs(url.query)["X-Amz-SignedHeaders"][0].split(";")
    assert set(signed) == {"host", *data["headers"]}
    assert data["headers"]["x-amz-meta-village"].isascii()


@pytest.mark.parametrize("body, code", [
    ({}, "bad_age"), ({"age_months": 60}, "bad_age"), ({"age_months": True}, "bad_age"),
    ({"age_months": 6, "mode": "x"}, "bad_mode"),
    ({"age_months": 6, "village": "a" * 101}, "bad_village"),
    ([], "bad_json"),
])
def test_upload_url_rejects_bad_input(body, code):
    status, data = call("POST", "/upload-url", body)
    assert (status, data["error_code"]) == (400, code)
    assert data["error"]["en"] and data["error"]["hi"]


def test_result_is_pending_until_saved(monkeypatch):
    table = MagicMock()
    monkeypatch.setattr(api, "table", table)
    check_id = "12345678-1234-4234-8234-123456789012"
    table.get_item.return_value = {}
    assert call("GET", "/result", query={"id": check_id})[1]["status"] == "PENDING"
    table.get_item.return_value = {"Item": {"status": "DONE", "bpm": Decimal("41.5")}}
    assert call("GET", "/result", query={"id": check_id})[1]["bpm"] == 41.5
    assert call("GET", "/result", query={"id": "nope"})[0] == 400


def test_cases_needs_a_village(monkeypatch):
    table = MagicMock()
    table.query.return_value = {"Items": [{"checkId": "a"}]}
    monkeypatch.setattr(api, "table", table)
    assert call("GET", "/cases")[0] == 400
    assert call("GET", "/cases", query={"village": "Rampur"})[1]["cases"] == [{"checkId": "a"}]


def test_subscribe(monkeypatch):
    sns = MagicMock()
    monkeypatch.setattr(api, "sns", sns)
    assert call("POST", "/subscribe", {"email": "nope"})[0] == 400
    sns.subscribe.assert_not_called()
    assert call("POST", "/subscribe", {"email": "a@example.com"})[0] == 200
    sns.subscribe.assert_called_once()


def test_unknown_route_and_crash(monkeypatch):
    assert call("GET", "/nope")[0] == 404
    table = MagicMock()
    table.get_item.side_effect = RuntimeError
    monkeypatch.setattr(api, "table", table)
    check_id = "12345678-1234-4234-8234-123456789012"
    assert call("GET", "/result", query={"id": check_id})[0] == 500
