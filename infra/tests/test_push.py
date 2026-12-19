"""Web push: each family only gets its own alerts, and expired phones are forgotten."""
import base64
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import MagicMock

import analyze_handler as worker
import api_handler as api
import http_ece
import push
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from push_subscription import clean_subscription
from py_vapid import Vapid

from scripts import dev_server, vapid_keys

FAMILY_A, FAMILY_B = "Home-AAAAAAAA22", "Home-BBBBBBBB33"
PEM = vapid_keys.new_key()
SUBJECT = "https://github.com/pipaniaastha/gino"  # same as PushContact in template.yaml


def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


class Phone:
    """A browser's side of a subscription, able to decrypt what it receives."""
    auth = b"0123456789abcdef"

    def __init__(self, endpoint):
        self.endpoint, self.key = endpoint, ec.generate_private_key(ec.SECP256R1())
        point = self.key.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
        self.keys = {"p256dh": b64(point), "auth": b64(self.auth)}

    def to_json(self):
        return {"endpoint": self.endpoint, "expirationTime": None, "keys": self.keys}

    def saved(self, family):
        return {"id": self.endpoint, "endpoint": self.endpoint, "family": family, **self.keys}

    def read(self, body):
        return json.loads(http_ece.decrypt(body, private_key=self.key, auth_secret=self.auth))


@pytest.fixture
def service():
    """A local push service. Paths starting with /gone answer 410, /missing 404, /broken 500."""
    received = {}

    class Service(BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            received.setdefault(self.path, []).append((self.headers, body))
            kind = self.path.split("-")[0]
            self.send_response({"/gone": 410, "/missing": 404, "/broken": 500}.get(kind, 201))
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *args):
            pass
    server = HTTPServer(("127.0.0.1", 0), Service)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    server.url, server.received = f"http://127.0.0.1:{server.server_port}", received
    yield server
    server.shutdown()
    server.server_close()


@pytest.fixture
def cloud(monkeypatch):
    """Fake AWS with a working push table. Call it to run one check through the worker."""
    fake, saved = MagicMock(), {}
    for name in ("s3", "sns", "table", "ssm", "push_table"):
        monkeypatch.setattr(worker, name, getattr(fake, name))
    fake.ssm.get_parameter.return_value = {"Parameter": {"Value": PEM}}

    def query(IndexName, KeyConditionExpression):
        field, family = KeyConditionExpression._values
        assert (IndexName, field.name) == ("family", "family")
        return {"Items": [item for item in saved.values() if item["family"] == family]}
    fake.push_table.query.side_effect = query
    fake.push_table.delete_item.side_effect = lambda Key: saved.pop(Key["id"])

    def check(family, classification="FAST", mode="ghar"):
        fake.s3.head_object.return_value = {"ContentLength": 10, "Metadata": {
            "checkid": "abc", "age_months": "6", "mode": mode, "village": "Rampur",
            "family": family}}
        monkeypatch.setattr(worker, "analyze", lambda path, age: {
            "bpm": 55.5, "classification": classification, "reason_code": "ok"})
        worker.handler({"Records": [{"s3": {"bucket": {"name": "clips"},
                                            "object": {"key": "uploads/abc"}}}]}, None)
    check.aws, check.saved = fake, saved
    return check


def add(cloud, service, path, family):
    phone = Phone(service.url + path)
    cloud.saved[phone.endpoint] = phone.saved(family)
    return phone


def test_only_the_childs_family_is_alerted(cloud, service):
    mother = add(cloud, service, "/a1", FAMILY_A)
    add(cloud, service, "/a2", FAMILY_A)
    add(cloud, service, "/b1", FAMILY_B)
    cloud(FAMILY_A)
    assert {path: len(sent) for path, sent in service.received.items()} == {"/a1": 1, "/a2": 1}
    headers, body = service.received["/a1"][0]
    assert mother.read(body) == push.MESSAGE
    assert headers["TTL"] == str(push.TTL_S) and headers["Urgency"] == "high"
    cloud(FAMILY_B)
    assert {path: len(sent) for path, sent in service.received.items()} == {
        "/a1": 1, "/a2": 1, "/b1": 1}


def test_push_is_signed_with_our_key(cloud, service):
    add(cloud, service, "/a1", FAMILY_A)
    cloud(FAMILY_A)
    headers = service.received["/a1"][0][0]
    assert headers["Authorization"].startswith("vapid t=")
    assert headers["Authorization"].endswith("k=" + push.public_key(PEM))
    token = headers["Authorization"].split("t=")[1].split(",")[0]
    assert Vapid.verify(headers["Authorization"])
    claims = token.split(".")[1]
    assert json.loads(base64.urlsafe_b64decode(claims + "=" * (-len(claims) % 4)))["sub"] == SUBJECT


@pytest.mark.parametrize("classification, mode", [
    ("NOT_FAST", "ghar"), ("BORDERLINE", "ghar"), ("INCONCLUSIVE", "ghar"), ("FAST", "asha")])
def test_no_push_for_other_results(cloud, service, classification, mode):
    add(cloud, service, "/a1", FAMILY_A)
    cloud(FAMILY_A, classification, mode)
    assert service.received == {}


def test_expired_phones_are_deleted_and_the_rest_still_alerted(cloud, service, capsys):
    for path in ("/gone-1", "/missing-1", "/broken-1", "/a1"):
        add(cloud, service, path, FAMILY_A)
    add(cloud, service, "/gone-b", FAMILY_B)
    cloud(FAMILY_A)
    left = {endpoint.removeprefix(service.url) for endpoint in cloud.saved}
    assert left == {"/broken-1", "/a1", "/gone-b"}
    assert len(service.received["/a1"]) == 1
    log = capsys.readouterr().out
    assert "1 sent, 2 expired, 1 failed" in log
    assert service.url not in log and FAMILY_A not in log


def test_email_and_push_do_not_block_each_other(cloud, service):
    add(cloud, service, "/a1", FAMILY_A)
    cloud.aws.ssm.get_parameter.side_effect = RuntimeError
    cloud(FAMILY_A)  # no key: the email still goes out
    cloud.aws.sns.publish.assert_called_once()
    cloud.aws.ssm.get_parameter.side_effect = None
    cloud.aws.sns.publish.side_effect = RuntimeError
    with pytest.raises(RuntimeError):
        cloud(FAMILY_A)
    assert len(service.received["/a1"]) == 1
    assert cloud.aws.s3.delete_object.call_count == 2


def test_message_is_bilingual_without_diagnosis_or_details():
    text = push.MESSAGE["title"] + push.MESSAGE["body"]
    assert ("GINO: fast breathing counted — please have a health worker check the child today"
            in push.MESSAGE["body"])
    assert "तेज़ साँस" in text and "आज ही" in text
    assert not any(word in text.lower() for word in ("pneumonia", "निमोनिया", "{", "home-"))


# ---------- Saving a subscription ----------
def post(body):
    reply = api.handler({"requestContext": {"http": {"method": "POST"}},
                         "rawPath": "/push-subscribe", "body": json.dumps(body)}, None)
    return reply["statusCode"], json.loads(reply["body"])


def test_subscription_is_saved_under_its_family(monkeypatch):
    table = MagicMock()
    monkeypatch.setattr(api, "push_table", table)
    phone = Phone("https://fcm.googleapis.com/fcm/send/abc:DEF_1-2")
    ids = set()
    for family in (FAMILY_A, FAMILY_B):  # the second request moves the phone
        assert post({"subscription": phone.to_json(), "family": family}) == (200, {"saved": True})
        item = table.put_item.call_args.kwargs["Item"]
        assert (item["family"], item["endpoint"]) == (family, phone.endpoint)
        ids.add(item["id"])
    assert len(ids) == 1


@pytest.mark.parametrize("endpoint", [
    "http://fcm.googleapis.com/x", "https://evil.example/x", "https://169.254.169.254/latest",
    "https://fcm.googleapis.com.evil.example/x", "https://fcm.googleapis.com@evil.example/x",
    "https://evil.example/fcm.googleapis.com/x", "https://fcm.googleapis.com:8080/x",
    "https://evilpush.apple.com/x", "https://fcm.googleapis.com\\@evil.example/x",
    "https://fcm.googleapis.com/x\n", "https://fcm.googleapis.com/" + "x" * 1000, None, 5])
def test_only_real_push_services_are_accepted(endpoint):
    phone = Phone("https://fcm.googleapis.com/x").to_json()
    assert clean_subscription(phone)
    with pytest.raises(ValueError):
        clean_subscription({**phone, "endpoint": endpoint})


@pytest.mark.parametrize("host", [
    "web.push.apple.com", "updates.push.services.mozilla.com", "wns2-pn1p.notify.windows.com"])
def test_other_browsers_are_accepted(host):
    assert clean_subscription(Phone(f"https://{host}/x").to_json())


def test_bad_subscriptions_are_refused(monkeypatch):
    table = MagicMock()
    monkeypatch.setattr(api, "push_table", table)
    phone = Phone("https://fcm.googleapis.com/x").to_json()
    assert post({"subscription": phone})[1]["error_code"] == "bad_family"
    for bad in (None, {}, {**phone, "keys": None}, {**phone, "keys": {}},
                {**phone, "keys": {**phone["keys"], "auth": "x"}},
                {**phone, "keys": {**phone["keys"], "p256dh": b64(b"1" * 65)}}):
        assert post({"subscription": bad, "family": FAMILY_A})[1]["error_code"] == "bad_push"
    table.put_item.assert_not_called()


# ---------- Local server and keys ----------
def test_dev_server_pushes_to_one_family_and_forgets_expired(monkeypatch, service, tmp_path):
    monkeypatch.setattr(dev_server, "VAPID_FILE", tmp_path / "vapid.pem")
    saved = [Phone(service.url + path).saved(family) for path, family in
             (("/a1", FAMILY_A), ("/gone-a", FAMILY_A), ("/b1", FAMILY_B))]
    monkeypatch.setattr(dev_server, "phones", {phone["id"]: phone for phone in saved})
    dev_server.send_push(FAMILY_A)
    assert set(service.received) == {"/a1", "/gone-a"}
    assert set(dev_server.phones) == {service.url + "/a1", service.url + "/b1"}


def test_keys_are_made_once_and_the_private_one_is_encrypted(tmp_path, capsys):
    path = tmp_path / "vapid.pem"
    assert vapid_keys.local_key(path) == vapid_keys.local_key(path)

    class Missing(Exception):
        pass
    ssm = MagicMock()
    ssm.exceptions.ParameterNotFound = Missing
    ssm.get_parameter.side_effect = Missing
    assert vapid_keys.aws_key(ssm) is True
    private, public = (c.kwargs for c in ssm.put_parameter.call_args_list)
    assert (private["Name"], private["Type"]) == (vapid_keys.PRIVATE_NAME, "SecureString")
    assert "Overwrite" not in private
    assert public["Value"] == push.public_key(private["Value"])

    ssm.reset_mock(side_effect=True)
    ssm.get_parameter.side_effect = None
    ssm.get_parameter.return_value = {"Parameter": {"Value": PEM}}
    assert vapid_keys.aws_key(ssm) is False
    assert [c.kwargs["Name"] for c in ssm.put_parameter.call_args_list] == [vapid_keys.PUBLIC_NAME]
    assert "PRIVATE" not in capsys.readouterr().out
