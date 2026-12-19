"""Web Push: tell the phones of one family that fast breathing was counted. No AWS code here."""
import base64
import json
from concurrent.futures import ThreadPoolExecutor

from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from py_vapid import Vapid
from pywebpush import WebPushException, webpush

TTL_S = 24 * 3600  # a phone that is off gets the alert later; same limit as the family screen
TIMEOUT_S = 10
GONE = (404, 410)  # the phone unsubscribed or the app was removed
MESSAGE = {
    "title": "GINO: तेज़ साँस / Fast breathing",
    "body": "GINO: तेज़ साँस गिनी गई — कृपया आज ही स्वास्थ्य कार्यकर्ता से बच्चे की जाँच करवाएँ\n"
            "GINO: fast breathing counted — please have a health worker check the child today",
}


def public_key(private_pem):
    """The key the browser needs to subscribe: base64url, without padding."""
    point = Vapid.from_pem(private_pem.encode()).public_key.public_bytes(
        Encoding.X962, PublicFormat.UncompressedPoint)
    return base64.urlsafe_b64encode(point).rstrip(b"=").decode()


def signer(private_pem):
    """py_vapid's own check refuses web addresses with a path as the contact; the standard allows them."""
    vapid = Vapid.from_pem(private_pem.encode())
    vapid.conf = {"no-strict": True}
    return vapid


def send(subscription, private_pem, subject):
    """Return "sent", "gone" or "failed". Never raises, so one phone cannot block another."""
    try:
        webpush({"endpoint": subscription["endpoint"],
                 "keys": {"p256dh": subscription["p256dh"], "auth": subscription["auth"]}},
                json.dumps(MESSAGE, ensure_ascii=False),
                vapid_private_key=signer(private_pem),
                vapid_claims={"sub": subject}, ttl=TTL_S, timeout=TIMEOUT_S,
                headers={"Urgency": "high"})
        return "sent"
    except WebPushException as error:
        status = getattr(error.response, "status_code", None)
        if status in GONE:
            return "gone"
        print(f"push refused: status {status}")
    except Exception as error:  # the message could contain the private endpoint: log the type only
        print(f"push failed: {type(error).__name__}")
    return "failed"


def send_all(subscriptions, private_pem, subject, delete):
    """Send to every subscription and call delete(subscription) for the expired ones."""
    if not subscriptions:
        return []
    with ThreadPoolExecutor(10) as pool:
        results = list(pool.map(lambda s: send(s, private_pem, subject), subscriptions))
    for subscription, result in zip(subscriptions, results):
        if result == "gone":
            delete(subscription)
    return results
