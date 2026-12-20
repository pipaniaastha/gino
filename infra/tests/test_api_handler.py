import json
from decimal import Decimal
from unittest.mock import MagicMock
from urllib.parse import parse_qs, urlparse

import api_handler as api
import pytest
from botocore.exceptions import ClientError

from core import analyze as core
from scripts import dev_server

FAMILY = "Home-ABCDEFGH23"
CHECK_ID = "12345678-1234-4234-8234-123456789012"


@pytest.fixture
def table(monkeypatch):
    fake = MagicMock()
    fake.name = "checks"
    fake.meta.client.batch_get_item.return_value = {"Responses": {"checks": []}}
    monkeypatch.setattr(api, "table", fake)
    return fake


@pytest.fixture
def sns(monkeypatch):
    fake = MagicMock()
    monkeypatch.setattr(api, "sns", fake)
    return fake


def asha_check(**values):
    return {"checkId": CHECK_ID, "mode": "asha", "age_months": 6, "clean_seconds": 60.0,
            "classification": "NOT_FAST", "bpm": 30.0, "reason_code": "ok", **values}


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
    ({"age_months": 6, "village": FAMILY}, "bad_village"),
    ({"age_months": 6}, "bad_family"), ({"age_months": 6, "family": "Rampur"}, "bad_family"),
    ({"age_months": 6, "family": FAMILY + "\n"}, "bad_family"),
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


def test_cases_needs_a_village(table):
    table.query.return_value = {"Items": [{"checkId": "a"}]}
    assert call("GET", "/cases")[0] == 400
    assert call("GET", "/cases", query={"village": "Rampur"})[1]["cases"] == [{"checkId": "a"}]


@pytest.mark.parametrize("query", [{"village": "Rampur"}, {"family": FAMILY}])
def test_cases_say_whether_they_were_corrected(table, query):
    table.query.return_value = {"Items": [{"checkId": i, "family": FAMILY} for i in "abc"]}
    lookup = table.meta.client.batch_get_item
    rest = {"checks": {"Keys": [{"checkId": "b"}]}}
    lookup.side_effect = [  # in any order, and "b" only when asked again
        {"Responses": {"checks": [{"checkId": "c"}, {"checkId": "a", "corrected": True}]},
         "UnprocessedKeys": rest},
        {"Responses": {"checks": [{"checkId": "b"}]}, "UnprocessedKeys": {}}]
    status, data = call("GET", "/cases", query=query)
    assert status == 200 and FAMILY not in json.dumps(data)
    assert data["cases"] == [{"checkId": "a", "corrected": True}, {"checkId": "b", "corrected": False},
                             {"checkId": "c", "corrected": False}]
    assert "family" not in lookup.call_args_list[0].kwargs["RequestItems"]["checks"]["ProjectionExpression"]
    assert lookup.call_args_list[1].kwargs["RequestItems"] == rest


def test_cases_still_listed_when_the_lookup_fails(table):
    table.query.return_value = {"Items": [{"checkId": "a", "bpm": 55}]}
    table.meta.client.batch_get_item.side_effect = ClientError(
        {"Error": {"Code": "ThrottlingException", "Message": ""}}, "BatchGetItem")
    assert call("GET", "/cases", query={"village": "Rampur"}) == (
        200, {"village": "Rampur", "cases": [{"checkId": "a", "bpm": 55}]})  # unknown, so not False


def test_no_lookup_for_an_empty_village(table):
    table.query.return_value = {"Items": []}
    assert call("GET", "/cases", query={"village": "Rampur"})[1]["cases"] == []
    table.meta.client.batch_get_item.assert_not_called()


def test_dev_server_lists_corrected_too(monkeypatch):
    checks = {i: asha_check(checkId=i, village="Rampur", createdAt=i, **extra)
              for i, extra in [("a", {}), ("b", {"corrected": True})]}
    monkeypatch.setattr(dev_server, "checks", checks)
    cases = dev_server.list_cases({"village": "Rampur"})["cases"]
    assert {case["checkId"]: case["corrected"] for case in cases} == {"a": False, "b": True}


def test_family_is_signed_for_home_checks_only():
    home = call("POST", "/upload-url", {"age_months": 6, "mode": "ghar", "family": FAMILY})[1]
    assert home["headers"]["x-amz-meta-family"] == FAMILY
    assert "x-amz-meta-family" in parse_qs(
        urlparse(home["uploadUrl"]).query)["X-Amz-SignedHeaders"][0]
    asha = call("POST", "/upload-url", {"age_months": 6, "mode": "asha", "family": FAMILY})[1]
    assert FAMILY not in json.dumps(asha)


def test_family_code_never_leaves_the_server(table):
    table.query.return_value = {"Items": [{"checkId": "a", "bpm": Decimal(55), "family": FAMILY}]}
    table.get_item.return_value = {"Item": {"checkId": "a", "status": "DONE", "family": FAMILY}}
    for path, query in [("/cases", {"family": FAMILY}), ("/cases", {"village": "Rampur"}),
                        ("/result", {"id": CHECK_ID})]:
        status, data = call("GET", path, query=query)
        assert status == 200 and FAMILY not in json.dumps(data) and "family" not in data
    assert call("GET", "/cases", query={"family": FAMILY})[1] == {
        "cases": [{"checkId": "a", "bpm": 55}]}
    assert table.query.call_args.kwargs["IndexName"] == "family-createdAt"
    assert call("GET", "/cases", query={"family": "Home-x"})[1]["error_code"] == "bad_family"
    assert call("GET", "/cases", query={"village": FAMILY})[1]["error_code"] == "bad_village"


def test_subscription_only_matches_its_own_family(sns):
    assert call("POST", "/subscribe", {"email": "a@example.com", "family": FAMILY})[0] == 200
    sent = sns.subscribe.call_args.kwargs
    assert json.loads(sent["Attributes"]["FilterPolicy"]) == {"family": [FAMILY]}
    assert (sent["Protocol"], sent["Endpoint"]) == ("email", "a@example.com")


@pytest.mark.parametrize("body, code", [
    ({"email": "nope", "family": FAMILY}, "bad_email"), ({"email": "a@example.com"}, "bad_family"),
    ({"email": "a@example.com", "family": ["x"]}, "bad_family")])
def test_subscribe_rejects_bad_input(sns, body, code):
    assert call("POST", "/subscribe", body)[1]["error_code"] == code
    sns.subscribe.assert_not_called()  # so no subscription can exist without a filter


def test_email_of_another_family_is_refused_not_moved(sns):
    sns.subscribe.side_effect = ClientError({"Error": {
        "Code": "InvalidParameter", "Message": "Invalid parameter: Attributes Reason: "
        "Subscription already exists with different attributes"}}, "Subscribe")
    status, data = call("POST", "/subscribe", {"email": "a@example.com", "family": FAMILY})
    assert (status, data["error_code"]) == (409, "email_in_use")
    sns.set_subscription_attributes.assert_not_called()


def test_correction_saves_the_recomputed_rate(table):
    table.get_item.return_value = {"Item": asha_check(clean_seconds=Decimal("48"))}
    table.update_item.return_value = {"Attributes": {"bpm": Decimal("50"), "family": FAMILY}}
    times = [i + 0.25 for i in range(40)]
    status, data = call("POST", "/correction", {"checkId": CHECK_ID, "breath_times": times[::-1],
                                                "bpm": 10})
    assert (status, data) == (200, {"bpm": 50})
    sent = table.update_item.call_args.kwargs
    values = sent["ExpressionAttributeValues"]
    assert sent["Key"] == {"checkId": CHECK_ID}
    assert values[":breath_times"] == [Decimal(str(t)) for t in times]
    assert (values[":bpm"], values[":classification"]) == (50, "BORDERLINE")
    assert "auto_bpm = if_not_exists(auto_bpm, bpm)" in sent["UpdateExpression"]


def test_correction_keeps_inconclusive():
    fields = api.corrected_fields(asha_check(classification="INCONCLUSIVE", bpm=None), [1, 2])
    assert fields == {"breath_times": [1, 2], "corrected": True, "corrected_bpm": 2.0}


BAD_MARKS = [None, "1", [61.1], [-1], [True], ["1"], [float("nan")], [1] * 301]


@pytest.mark.parametrize("record, times", [
    *((asha_check(), times) for times in BAD_MARKS),
    (asha_check(mode="ghar"), [1]), (asha_check(clean_seconds=0), [1])])
def test_correction_rejects_bad_input(table, record, times):
    table.get_item.return_value = {"Item": record}
    status, data = call("POST", "/correction", {"checkId": CHECK_ID, "breath_times": times})
    assert (status, data["error_code"]) == (400, "bad_breaths")
    table.update_item.assert_not_called()


def test_correction_of_unknown_check(table):
    table.get_item.return_value = {}
    body = {"checkId": CHECK_ID, "breath_times": [1]}
    assert call("POST", "/correction", body)[0] == 404
    assert call("POST", "/correction", {**body, "checkId": 5})[1]["error_code"] == "bad_id"


def test_same_rule_and_wording_as_core():
    for age in range(60):
        for tenths in range(0, 1000):
            assert api.classify(tenths / 10, age) == core.classify(tenths / 10, age)
    assert api.COUNTED == {name: core.REASONS[name] for name in api.COUNTED}


@pytest.mark.parametrize("marks", [0, 20, 48, 50, 53])
@pytest.mark.parametrize("kind", ["NOT_FAST", "INCONCLUSIVE"])
def test_dev_server_corrects_the_same_way(monkeypatch, marks, kind):
    record = asha_check(classification=kind)
    monkeypatch.setattr(dev_server, "checks", {CHECK_ID: record})
    times = [float(i) for i in range(marks)]
    local = dev_server.correct({"checkId": CHECK_ID, "breath_times": times})
    assert local == {**record, **api.corrected_fields(record, times), "auto_bpm": 30.0}


def test_dev_server_has_the_same_errors():
    assert dev_server.ERRORS == api.ERRORS
    assert dev_server.CASE_FIELDS == api.CASE_FIELDS


def test_unknown_route_and_crash(monkeypatch):
    assert call("GET", "/nope")[0] == 404
    table = MagicMock()
    table.get_item.side_effect = RuntimeError
    monkeypatch.setattr(api, "table", table)
    check_id = "12345678-1234-4234-8234-123456789012"
    assert call("GET", "/result", query={"id": check_id})[0] == 500
