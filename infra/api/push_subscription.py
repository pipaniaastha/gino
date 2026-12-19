"""Checks a browser's push subscription. Shared with scripts/dev_server.py."""
import base64
import hashlib
import re
from urllib.parse import urlsplit

# The server later sends requests to this address, so only real push services are accepted.
PUSH_HOSTS = re.compile(
    r"(fcm\.googleapis\.com|jmt17\.google\.com|([a-z0-9-]+\.)*push\.services\.mozilla\.com"
    r"|([a-z0-9-]+\.)*push\.apple\.com|([a-z0-9-]+\.)*notify\.windows\.com)")
MAX_ENDPOINT = 1000


def _decode(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", value):
        raise ValueError("bad key")
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def clean_subscription(value):
    """Return {"id", "endpoint", "p256dh", "auth"}, or raise ValueError."""
    if not isinstance(value, dict) or not isinstance(value.get("keys"), dict):
        raise ValueError("not a subscription")
    endpoint = value.get("endpoint")
    if not isinstance(endpoint, str) or len(endpoint) > MAX_ENDPOINT \
            or not re.fullmatch(r"https://[a-z0-9.-]+/[!-\[\]-~]*", endpoint) \
            or not PUSH_HOSTS.fullmatch(urlsplit(endpoint).netloc):
        raise ValueError("bad endpoint")
    p256dh, auth = value["keys"].get("p256dh"), value["keys"].get("auth")
    point = _decode(p256dh)
    if len(point) != 65 or point[0] != 4 or len(_decode(auth)) != 16:
        raise ValueError("bad key")
    return {"id": hashlib.sha256(endpoint.encode()).hexdigest(), "endpoint": endpoint,
            "p256dh": p256dh, "auth": auth}
