from unittest.mock import MagicMock

import analyze_handler as worker
import pytest
from botocore.exceptions import ClientError

FAMILY = "Home-ABCDEFGH23"
EVENT = {"Records": [{"s3": {"bucket": {"name": "clips"}, "object": {"key": "uploads/abc"}}}]}


@pytest.fixture
def aws(monkeypatch):
    """Fake AWS clients. Call it to set up one upload."""
    fake = MagicMock()
    for name in ("s3", "sns", "table"):
        monkeypatch.setattr(worker, name, getattr(fake, name))

    def setup(classification="FAST", mode="ghar", family=FAMILY):
        fake.s3.head_object.return_value = {"ContentLength": 10, "Metadata": {
            "checkid": "abc", "age_months": "6", "mode": mode,
            "village": "%E0%A4%B0%E0%A4%BE%E0%A4%AE", **({"family": family} if family else {})}}
        monkeypatch.setattr(worker, "analyze", lambda path, age: {
            "bpm": 55.5, "classification": classification, "reason_code": "ok"})
        return fake
    return setup


@pytest.mark.parametrize("classification, mode, alerts", [
    ("FAST", "ghar", 1), ("FAST", "asha", 0), ("NOT_FAST", "ghar", 0),
    ("BORDERLINE", "ghar", 0), ("INCONCLUSIVE", "ghar", 0)])
def test_saves_deletes_and_alerts(aws, classification, mode, alerts):
    fake = aws(classification, mode)
    worker.handler(EVENT, None)
    item = fake.table.put_item.call_args.kwargs["Item"]
    assert (item["checkId"], item["village"], item["age_months"]) == ("abc", "राम", 6)
    assert fake.sns.publish.call_count == alerts
    fake.s3.delete_object.assert_called_once_with(Bucket="clips", Key="uploads/abc")


def test_alert_has_both_languages_and_no_diagnosis(aws):
    fake = aws()
    worker.handler(EVENT, None)
    message = fake.sns.publish.call_args.kwargs["Message"]
    assert "not a diagnosis" in message and "साँस" in message and "55.5" in message


def test_alert_is_addressed_to_the_family_but_never_shows_the_code(aws):
    fake = aws()
    worker.handler(EVENT, None)
    sent = fake.sns.publish.call_args.kwargs
    assert sent["MessageAttributes"] == {"family": {"DataType": "String", "StringValue": FAMILY}}
    assert FAMILY not in sent["Message"] + sent["Subject"]
    assert fake.table.put_item.call_args.kwargs["Item"]["family"] == FAMILY


def test_no_alert_without_a_family(aws):
    fake = aws(family=None)
    worker.handler(EVENT, None)
    fake.sns.publish.assert_not_called()
    fake.table.put_item.assert_called_once()


def test_family_code_is_not_logged(aws, capsys):
    aws()
    worker.handler(EVENT, None)
    assert FAMILY not in capsys.readouterr().out


def test_bad_clip_gives_inconclusive(aws, monkeypatch):
    fake = aws()
    monkeypatch.setattr(worker, "analyze", MagicMock(side_effect=ValueError("cannot read")))
    worker.handler(EVENT, None)
    item = fake.table.put_item.call_args.kwargs["Item"]
    assert (item["classification"], item["bpm"]) == ("INCONCLUSIVE", None)
    fake.sns.publish.assert_not_called()


def test_clip_is_deleted_even_if_alert_fails(aws):
    fake = aws()
    fake.sns.publish.side_effect = RuntimeError
    with pytest.raises(RuntimeError):
        worker.handler(EVENT, None)
    fake.s3.delete_object.assert_called_once()


def test_repeated_event_is_ignored(aws):
    fake = aws()
    fake.s3.head_object.side_effect = ClientError({"Error": {"Code": "403"}}, "HeadObject")
    worker.handler(EVENT, None)
    fake.table.put_item.assert_not_called()
