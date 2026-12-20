"""Local stand-in for the AWS backend, which also serves the web app.

Usage: python scripts/dev_server.py [--port 8000] [--https-port 8443]

Same routes and JSON shapes as infra/api. Checks are kept in memory and clips are deleted once counted. Phones only allow the
camera over HTTPS, so a self-signed certificate is made in data/dev_server (git-ignored).
For development on a trusted network only: there is no login.
"""
import argparse
import json
import re
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "infra" / "analyze"), str(ROOT / "infra" / "api"),
                str(ROOT / "scripts")]

import push  # noqa: E402
from core.analyze import REASONS, analyze, classify  # noqa: E402
from push_subscription import clean_subscription  # noqa: E402
from vapid_keys import local_key  # noqa: E402

CERT_DIR = ROOT / "data" / "dev_server"
VAPID_FILE = CERT_DIR / "vapid.pem"
VAPID_SUBJECT = "mailto:alerts@example.com"
UPLOAD_EXPIRES_S = 600
MAX_CLIP_BYTES = 100 * 1024 * 1024
MAX_JSON_BYTES = 100_000
MAX_CASES = 100
CASE_FIELDS = ("checkId", "village", "createdAt", "age_months", "mode", "bpm", "confidence",
               "classification", "reason_code", "reason")

ERRORS = {
    "bad_json": ("The request is not valid JSON.", "अनुरोध सही JSON नहीं है।"),
    "bad_age": ("Age must be a whole number from 0 to 59 months.",
                "उम्र 0 से 59 महीने के बीच पूरी संख्या होनी चाहिए।"),
    "bad_mode": ("Mode must be ghar or asha.", "मोड ghar या asha होना चाहिए।"),
    "bad_village": ("Enter a village name of up to 100 letters.",
                    "गाँव का नाम लिखें, अधिकतम 100 अक्षर।"),
    "bad_id": ("This check ID is not valid.", "यह जाँच ID सही नहीं है।"),
    "bad_email": ("Enter a valid email address.", "सही ईमेल पता लिखें।"),
    "bad_family": ("The family code is missing or not valid.", "परिवार कोड नहीं है या सही नहीं है।"),
    "email_in_use": ("This email already gets alerts for another family. Use another email, or "
                     "first unsubscribe with the link in a GINO alert email.",
                     "इस ईमेल पर पहले से किसी दूसरे परिवार के अलर्ट जाते हैं। दूसरा ईमेल लिखें, या "
                     "पहले GINO अलर्ट ईमेल में दिए लिंक से उसे बंद करें।"),
    "bad_push": ("This phone's alert subscription is not valid.",
                 "इस फ़ोन का अलर्ट पंजीकरण सही नहीं है।"),
    "bad_breaths": ("The corrected breaths are not valid.", "सुधारी गई साँसें सही नहीं हैं।"),
    "not_found": ("Not found.", "नहीं मिला।"),
    "server": ("Something went wrong. Try again.", "कुछ गड़बड़ हुई। फिर से कोशिश करें।"),
}
UNREADABLE = {
    "bpm": None, "confidence": 0.0, "classification": "INCONCLUSIVE",
    "reason_code": "unreadable_video",
    "reason": {"en": "The video could not be read. Record again.",
               "hi": "वीडियो पढ़ा नहीं जा सका। फिर से रिकॉर्ड करें।"},
}

FAMILY_CODE = re.compile(r"Home-[A-Z0-9]{10}")

lock = threading.Lock()  # guards the four collections below
uploads = {}  # checkId -> {"headers", "metadata", "expires"}
checks = {}  # checkId -> finished record
subscribers = {}  # email -> family code
phones = {}  # push subscription id -> subscription with its family code
one_at_a_time = threading.Semaphore(1)  # counting is CPU-heavy


class ApiError(Exception):
    def __init__(self, code, status=400):
        super().__init__(code)
        self.code, self.status = code, status


def clean_village(value):
    if not isinstance(value, str) or len(village := " ".join(value.split())) > 100 \
            or FAMILY_CODE.fullmatch(village):
        raise ApiError("bad_village")
    return village


def clean_family(value):
    if not isinstance(value, str) or not FAMILY_CODE.fullmatch(value):
        raise ApiError("bad_family")
    return value


def without_family(record):
    return {name: value for name, value in record.items() if name != "family"}


def check_id_from(value):
    try:
        return str(uuid.UUID(value))
    except (ValueError, TypeError, AttributeError):
        raise ApiError("bad_id") from None


def create_upload(data, base_url):
    age, mode = data.get("age_months"), data.get("mode", "ghar")
    if type(age) is not int or not 0 <= age < 60:
        raise ApiError("bad_age")
    if mode not in ("ghar", "asha"):
        raise ApiError("bad_mode")
    village = clean_village(data.get("village") or "")
    check_id = str(uuid.uuid4())
    metadata = {"checkid": check_id, "age_months": str(age), "mode": mode}
    if village:
        metadata["village"] = quote(village)
    if mode == "ghar":
        metadata["family"] = clean_family(data.get("family"))
    headers = {f"x-amz-meta-{name}": value for name, value in metadata.items()}
    with lock:
        uploads[check_id] = {"headers": headers, "metadata": metadata,
                             "expires": time.monotonic() + UPLOAD_EXPIRES_S}
    return {"checkId": check_id, "uploadUrl": f"{base_url}/uploads/{check_id}",
            "headers": headers, "expiresIn": UPLOAD_EXPIRES_S}


def count_breaths(path, metadata):
    """Background thread: analyze the clip, store the record, always delete the clip."""
    age = int(metadata["age_months"])
    try:
        with one_at_a_time:
            result = analyze(path, age)
    except Exception as error:  # a bad clip must still give the parent an answer
        print(f"analysis failed: {error!r}", flush=True)
        result = UNREADABLE
    finally:
        Path(path).unlink(missing_ok=True)
    record = {"checkId": metadata["checkid"],
              "createdAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "status": "DONE", "age_months": age, "mode": metadata["mode"], **result}
    if village := unquote(metadata.get("village", "")):
        record["village"] = village
    if "family" in metadata:
        record["family"] = metadata["family"]
    with lock:
        checks[record["checkId"]] = record
        emails = list(subscribers.values()).count(record.get("family"))
    print(f"{record['checkId']}: {record['classification']} bpm={record['bpm']} "
          f"({record['reason_code']})", flush=True)
    if record["classification"] == "FAST" and record["mode"] == "ghar":
        print(f"  AWS would now email {emails} subscriber(s) of this family", flush=True)
        send_push(record["family"])


def send_push(family):
    """Really sends: the browser's push service does not care that this server is local."""
    with lock:
        own = [phone for phone in phones.values() if phone["family"] == family]

    def forget(phone):
        with lock:
            phones.pop(phone["id"], None)
    results = push.send_all(own, local_key(VAPID_FILE), VAPID_SUBJECT, forget)
    print(f"  push: {results.count('sent')} sent, {results.count('gone')} expired, "
          f"{results.count('failed')} failed", flush=True)


def push_subscribe(data):
    family = clean_family(data.get("family"))
    try:
        subscription = clean_subscription(data.get("subscription"))
    except ValueError:
        raise ApiError("bad_push") from None
    with lock:
        phones[subscription["id"]] = {**subscription, "family": family}
    print("push-subscribe: one phone saved", flush=True)
    return {"saved": True}


def get_result(query):
    check_id = check_id_from(query.get("id"))
    with lock:
        return without_family(checks.get(check_id) or {"checkId": check_id, "status": "PENDING"})


def find_cases(field, value):
    with lock:
        found = [r for r in reversed(checks.values()) if r.get(field) == value]
    found.sort(key=lambda r: r["createdAt"], reverse=True)
    return [{**{k: r[k] for k in CASE_FIELDS if k in r}, "corrected": r.get("corrected", False)}
            for r in found[:MAX_CASES]]


def list_cases(query):
    if "family" in query:
        return {"cases": find_cases("family", clean_family(query["family"]))}
    village = clean_village(query.get("village", ""))
    if not village:
        raise ApiError("bad_village")
    return {"village": village, "cases": find_cases("village", village)}


def subscribe(data):
    email = data.get("email")
    if not isinstance(email, str) or len(email) > 254 \
            or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ApiError("bad_email")
    family = clean_family(data.get("family"))
    with lock:
        if subscribers.setdefault(email, family) != family:
            raise ApiError("email_in_use", 409)
    print(f"subscribe: {email} (local server, no email is sent)", flush=True)
    return {"message": {"en": "Open the email from AWS and confirm to receive alerts.",
                        "hi": "अलर्ट पाने के लिए AWS से आया ईमेल खोलें और पुष्टि करें।"}}


def correct(data):
    """Save an ASHA worker's breath marks. The rate is recomputed here, not trusted.

    An INCONCLUSIVE check stays INCONCLUSIVE: marks on a weak signal would be a guess.
    """
    check_id, times = check_id_from(data.get("checkId")), data.get("breath_times")
    with lock:
        record = checks.get(check_id)
        if record is None:
            raise ApiError("not_found", 404)
        seconds = record.get("clean_seconds")
        if record["mode"] != "asha" or not seconds:
            raise ApiError("bad_breaths")
        if not isinstance(times, list) or len(times) > 300 \
                or not all(type(t) in (int, float) and 0 <= t <= 61 for t in times):
            raise ApiError("bad_breaths")
        bpm = len(times) / seconds * 60
        updated = {**record, "breath_times": sorted(times), "corrected": True,
                   "corrected_bpm": round(bpm, 1), "auto_bpm": record.get("auto_bpm", record["bpm"])}
        if record["classification"] != "INCONCLUSIVE":
            kind = classify(bpm, record["age_months"])
            reason = "borderline" if kind == "BORDERLINE" else "ok"
            en, hi = REASONS["not_fast" if kind == "NOT_FAST" else reason]
            updated.update(bpm=round(bpm, 1), classification=kind, reason_code=reason,
                           reason={"en": en, "hi": hi})
        checks[check_id] = updated
    print(f"{check_id}: corrected to {bpm:.1f} bpm", flush=True)
    return updated


class Handler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    scheme = "http"
    timeout = 60
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map,
                      ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
                      ".html": "text/html; charset=utf-8", ".svg": "image/svg+xml",
                      ".webmanifest": "application/manifest+json"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / "web"), **kwargs)

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_request(self, code="-", size="-"):
        if not str(getattr(code, "value", code)).startswith(("2", "3")):
            super().log_request(code, size)

    def send_json(self, status, body):
        payload = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_JSON_BYTES:
            self.close_connection = True
            raise ApiError("bad_json")
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            raise ApiError("bad_json") from None
        if not isinstance(data, dict):
            raise ApiError("bad_json")
        return data

    def answer(self, action):
        try:
            self.send_json(200, action())
        except ApiError as error:
            en, hi = ERRORS[error.code]
            self.send_json(error.status, {"error_code": error.code, "error": {"en": en, "hi": hi}})

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT")
        self.send_header("Access-Control-Allow-Headers",
                         self.headers.get("Access-Control-Request-Headers", "content-type"))
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        url = urlsplit(self.path)
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        if url.path == "/result":
            self.answer(lambda: get_result(query))
        elif url.path == "/cases":
            self.answer(lambda: list_cases(query))
        elif url.path == "/push-key":
            self.answer(lambda: {"publicKey": push.public_key(local_key(VAPID_FILE))})
        else:
            super().do_GET()

    def list_directory(self, path):
        self.send_error(404)

    def do_POST(self):
        base_url = f"{self.scheme}://{self.headers.get('Host', 'localhost')}"
        routes = {"/upload-url": lambda data: create_upload(data, base_url),
                  "/subscribe": subscribe, "/push-subscribe": push_subscribe,
                  "/correction": correct}
        action = routes.get(urlsplit(self.path).path.rstrip("/"))

        def run():
            data = self.read_json()
            if action is None:
                raise ApiError("not_found", 404)
            return action(data)
        self.answer(run)

    def do_PUT(self):
        """Like an S3 presigned URL: one use, expires, and the signed headers must match."""
        check_id = urlsplit(self.path).path.removeprefix("/uploads/")
        length = int(self.headers.get("Content-Length") or 0)
        with lock:
            upload = uploads.get(check_id)
            allowed = (upload and time.monotonic() < upload["expires"]
                       and 0 < length <= MAX_CLIP_BYTES
                       and all(self.headers.get(k) == v for k, v in upload["headers"].items()))
        if not allowed:
            self.close_connection = True
            self.send_json(403, {"error": "upload refused"})
            return
        with tempfile.NamedTemporaryFile(prefix="gino_", suffix=".mp4", delete=False) as clip:
            left = length
            try:
                while left and (chunk := self.rfile.read(min(left, 1 << 20))):
                    clip.write(chunk)
                    left -= len(chunk)
            except OSError:
                pass  # the phone went away: handled as an incomplete upload
        with lock:
            claimed = uploads.pop(check_id, None) if not left else None
        if not claimed:
            Path(clip.name).unlink(missing_ok=True)
            self.close_connection = True
            return
        threading.Thread(target=count_breaths, args=(clip.name, upload["metadata"]),
                         daemon=True).start()
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()


class SecureHandler(Handler):
    scheme = "https"


def lan_ip():
    """Address of this computer on the Wi-Fi. Connecting a UDP socket sends nothing."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 9))
            return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"


def certificate(ip):
    """Return (cert, key) paths for this address, or None when openssl is missing."""
    git_openssl = Path("C:/Program Files/Git/usr/bin/openssl.exe")
    openssl = shutil.which("openssl") or (str(git_openssl) if git_openssl.exists() else None)
    cert, key = CERT_DIR / f"{ip}.crt", CERT_DIR / f"{ip}.key"
    if not (cert.exists() and key.exists()):
        if not openssl:
            return None
        CERT_DIR.mkdir(parents=True, exist_ok=True)
        config = CERT_DIR / "openssl.cnf"
        config.write_text(
            "[req]\nprompt=no\ndistinguished_name=dn\nx509_extensions=ext\n"
            "[dn]\nCN=GINO local test\n[ext]\nbasicConstraints=critical,CA:FALSE\n"
            f"extendedKeyUsage=serverAuth\nsubjectAltName=IP:{ip},IP:127.0.0.1,DNS:localhost\n")
        subprocess.run([openssl, "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-sha256",
                        "-days", "365", "-config", str(config), "-keyout", str(key),
                        "-out", str(cert)], check=True, capture_output=True)
    return cert, key


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--https-port", type=int, default=8443)
    args = parser.parse_args()
    ip = lan_ip()
    servers = [ThreadingHTTPServer(("0.0.0.0", args.port), Handler)]
    if files := certificate(ip):
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(*files)
        secure = ThreadingHTTPServer(("0.0.0.0", args.https_port), SecureHandler)
        # Handshake in the request's own thread, so one slow phone cannot block the others.
        secure.socket = context.wrap_socket(secure.socket, server_side=True,
                                            do_handshake_on_connect=False)
        servers.append(secure)
    for server in servers:
        threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"This laptop:  http://localhost:{args.port}")
    if files:
        print(f"Phone:        https://{ip}:{args.https_port}  (accept the certificate warning)")
    else:
        print(f"Phone:        http://{ip}:{args.port}  (openssl not found: no live camera)")
    print("Ctrl+C to stop", flush=True)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
