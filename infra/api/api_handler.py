"""Phone-facing JSON API behind a Lambda Function URL."""
import base64
import json
import os
import re
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from urllib.parse import quote

import boto3
from boto3.dynamodb.conditions import Key
from botocore.config import Config
from botocore.exceptions import ClientError
from push_subscription import clean_subscription

REGION = os.environ["AWS_REGION"]
# The regional endpoint matters: the global one redirects, and browsers refuse
# redirected cross-origin uploads.
s3 = boto3.client("s3", region_name=REGION, endpoint_url=f"https://s3.{REGION}.amazonaws.com",
                  config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}))
sns = boto3.client("sns")
table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
push_table = boto3.resource("dynamodb").Table(os.environ["PUSH_TABLE_NAME"])

UPLOAD_EXPIRES_S = 600
MAX_CASES = 100
MAX_BREATHS = 300
# A private code made by the web app. It decides who gets alerts, so it is never sent back.
FAMILY_CODE = re.compile(r"Home-[A-Z0-9]{10}")
CASE_FIELDS = ("checkId", "village", "createdAt", "age_months", "mode", "bpm", "confidence",
               "classification", "reason_code", "reason")
# Same wording as core/analyze.py, which needs SciPy and so cannot be imported here.
COUNTED = {
    "ok": ("Breathing signal is clear.", "साँस का संकेत साफ़ है।"),
    "not_fast": ("Fast breathing was not detected. This does not mean the child is well. "
                 "If you are worried, see a health worker.",
                 "तेज़ साँस नहीं मिली। इसका मतलब यह नहीं कि बच्चा ठीक है। "
                 "चिंता हो तो स्वास्थ्य कार्यकर्ता को दिखाएँ।"),
    "borderline": ("Close to the fast-breathing limit — count again",
                   "तेज़ साँस की सीमा के पास — फिर से गिनें"),
}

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


class BadRequest(Exception):
    def __init__(self, code, status=400):
        super().__init__(code)
        self.status = status


def respond(status, body):
    return {"statusCode": status,
            "headers": {"content-type": "application/json; charset=utf-8",
                        "cache-control": "no-store"},
            "body": json.dumps(body, ensure_ascii=False, default=to_number)}


def respond_error(status, code):
    en, hi = ERRORS[code]
    return respond(status, {"error_code": code, "error": {"en": en, "hi": hi}})


def to_number(value):
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    raise TypeError(type(value))


def read_body(event):
    body = event.get("body") or "{}"
    try:
        if event.get("isBase64Encoded"):
            body = base64.b64decode(body).decode()
        data = json.loads(body)
    except ValueError:
        raise BadRequest("bad_json") from None
    if not isinstance(data, dict):
        raise BadRequest("bad_json")
    return data


def clean_village(value):
    """Trim and collapse spaces, so that typing differences do not split a village."""
    if not isinstance(value, str):
        raise BadRequest("bad_village")
    village = " ".join(value.split())
    if len(village) > 100 or FAMILY_CODE.fullmatch(village):  # villages are shown, codes never
        raise BadRequest("bad_village")
    return village


def clean_family(value):
    if not isinstance(value, str) or not FAMILY_CODE.fullmatch(value):
        raise BadRequest("bad_family")
    return value


def clean_check_id(value):
    try:
        return str(uuid.UUID(value))
    except (ValueError, TypeError, AttributeError):
        raise BadRequest("bad_id") from None


def without_family(record):
    return {name: value for name, value in record.items() if name != "family"}


def classify(bpm, age_months):
    """Same rule as core.analyze.classify; a test keeps the two equal."""
    over = bpm - (60 if age_months < 2 else 50 if age_months < 12 else 40)
    return "BORDERLINE" if abs(over) <= 2 else "FAST" if over > 0 else "NOT_FAST"


def create_upload(data):
    age, mode = data.get("age_months"), data.get("mode", "ghar")
    if type(age) is not int or not 0 <= age < 60:
        raise BadRequest("bad_age")
    if mode not in ("ghar", "asha"):
        raise BadRequest("bad_mode")
    village = clean_village(data.get("village") or "")
    check_id = str(uuid.uuid4())
    metadata = {"checkid": check_id, "age_months": str(age), "mode": mode}
    if village:
        metadata["village"] = quote(village)  # S3 metadata is ASCII only
    if mode == "ghar":  # required: without it nobody could be alerted
        metadata["family"] = clean_family(data.get("family"))
    url = s3.generate_presigned_url("put_object", ExpiresIn=UPLOAD_EXPIRES_S, Params={
        "Bucket": os.environ["BUCKET_NAME"], "Key": f"uploads/{check_id}", "Metadata": metadata})
    # The metadata is part of the signature: the browser must send exactly these headers.
    headers = {f"x-amz-meta-{name}": value for name, value in metadata.items()}
    return {"checkId": check_id, "uploadUrl": url, "headers": headers,
            "expiresIn": UPLOAD_EXPIRES_S}


def get_result(query):
    check_id = clean_check_id(query.get("id"))
    item = table.get_item(Key={"checkId": check_id}).get("Item")
    return without_family(item) if item else {"checkId": check_id, "status": "PENDING"}


def find_corrected(check_ids):
    """{checkId: True or False}. The indexes do not hold "corrected", so ask the table itself.

    A check that could not be looked up is left out: False would be a guess.
    """
    found, asked = {}, {table.name: {"Keys": [{"checkId": i} for i in check_ids],
                                     "ProjectionExpression": "checkId, corrected"}}
    for _ in range(3):  # DynamoDB may answer only a part at a time
        if not check_ids or not asked:
            break
        try:
            answer = table.meta.client.batch_get_item(RequestItems=asked)
        except ClientError as error:  # the family screen needs the list even without this field
            print(f"corrected lookup failed: {error.response['Error']['Code']}")
            break
        for item in answer["Responses"].get(table.name, []):
            found[item["checkId"]] = item.get("corrected", False)
        asked = answer.get("UnprocessedKeys")
    return found


def find_cases(field, value):
    """Newest first. Only the listed fields leave the server, so never the family code."""
    page = table.query(IndexName=f"{field}-createdAt", ScanIndexForward=False, Limit=MAX_CASES,
                       KeyConditionExpression=Key(field).eq(value))
    cases = [{name: item[name] for name in CASE_FIELDS if name in item} for item in page["Items"]]
    corrected = find_corrected([case["checkId"] for case in cases])
    return [{**case, "corrected": corrected[case["checkId"]]} if case["checkId"] in corrected else case
            for case in cases]


def list_cases(query):
    if "family" in query:
        return {"cases": find_cases("family", clean_family(query["family"]))}
    village = clean_village(query.get("village", ""))
    if not village:
        raise BadRequest("bad_village")
    return {"village": village, "cases": find_cases("village", village)}


def corrected_fields(record, times):
    """What changes when an ASHA worker edits the breath marks.

    The rate is recomputed here, not trusted. An INCONCLUSIVE check stays INCONCLUSIVE:
    marks on a weak signal would be a guess.
    """
    seconds = float(record.get("clean_seconds") or 0)
    if record["mode"] != "asha" or not seconds:
        raise BadRequest("bad_breaths")
    if not isinstance(times, list) or len(times) > MAX_BREATHS \
            or not all(type(t) in (int, float) and 0 <= t <= 61 for t in times):
        raise BadRequest("bad_breaths")
    bpm = len(times) / seconds * 60
    fields = {"breath_times": sorted(times), "corrected": True, "corrected_bpm": round(bpm, 1)}
    if record["classification"] != "INCONCLUSIVE":
        kind = classify(bpm, record["age_months"])
        reason = "borderline" if kind == "BORDERLINE" else "ok"
        en, hi = COUNTED["not_fast" if kind == "NOT_FAST" else reason]
        fields.update(bpm=round(bpm, 1), classification=kind, reason_code=reason,
                      reason={"en": en, "hi": hi})
    return fields


def correct(data):
    key = {"checkId": clean_check_id(data.get("checkId"))}
    record = table.get_item(Key=key).get("Item")
    if record is None:
        raise BadRequest("not_found", 404)
    fields = corrected_fields(record, data.get("breath_times"))
    # auto_bpm keeps GINO's own count from before the first correction. DynamoDB reads the
    # right-hand side before it changes anything, so "bpm" there is still the old value.
    changes = ["auto_bpm = if_not_exists(auto_bpm, bpm)", *(f"#{n} = :{n}" for n in fields)]
    values = {f":{name}": value for name, value in fields.items()}
    saved = table.update_item(
        Key=key, UpdateExpression="SET " + ", ".join(changes),
        ConditionExpression="attribute_exists(checkId)", ReturnValues="ALL_NEW",
        ExpressionAttributeNames={f"#{name}": name for name in fields},
        # DynamoDB does not accept floats.
        ExpressionAttributeValues=json.loads(json.dumps(values), parse_float=Decimal))
    return without_family(saved["Attributes"])


def subscribe(data):
    email = data.get("email")
    if not isinstance(email, str) or len(email) > 254 \
            or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise BadRequest("bad_email")
    family = clean_family(data.get("family"))
    try:
        sns.subscribe(TopicArn=os.environ["TOPIC_ARN"], Protocol="email", Endpoint=email,
                      Attributes={"FilterPolicy": json.dumps({"family": [family]})})
    except ClientError as error:
        # SNS keeps one filter per email and topic. Do not replace it: without a login, that
        # would let anyone switch off another family's alerts.
        details = error.response["Error"]
        if details["Code"] == "InvalidParameter" and "already exists" in details.get("Message", ""):
            raise BadRequest("email_in_use", 409) from None
        raise
    return {"message": {"en": "Open the email from AWS and confirm to receive alerts.",
                        "hi": "अलर्ट पाने के लिए AWS से आया ईमेल खोलें और पुष्टि करें।"}}


def push_subscribe(data):
    """Tie this phone to one family. Its endpoint is the key, so asking again moves the phone:
    unlike an email address, only the phone itself knows its endpoint."""
    family = clean_family(data.get("family"))
    try:
        subscription = clean_subscription(data.get("subscription"))
    except ValueError:
        raise BadRequest("bad_push") from None
    push_table.put_item(Item={**subscription, "family": family, "createdAt":
                              datetime.now(timezone.utc).isoformat(timespec="seconds")})
    return {"saved": True}


ROUTES = {
    ("POST", "/upload-url"): lambda event: create_upload(read_body(event)),
    ("GET", "/result"): lambda event: get_result(event.get("queryStringParameters") or {}),
    ("GET", "/cases"): lambda event: list_cases(event.get("queryStringParameters") or {}),
    ("POST", "/correction"): lambda event: correct(read_body(event)),
    ("POST", "/subscribe"): lambda event: subscribe(read_body(event)),
    ("GET", "/push-key"): lambda event: {"publicKey": os.environ["VAPID_PUBLIC_KEY"]},
    ("POST", "/push-subscribe"): lambda event: push_subscribe(read_body(event)),
}


def handler(event, context):
    route = ROUTES.get((event["requestContext"]["http"]["method"], event["rawPath"].rstrip("/")))
    if route is None:
        return respond_error(404, "not_found")
    try:
        return respond(200, route(event))
    except BadRequest as error:
        return respond_error(error.status, str(error))
    except Exception as error:
        print(f"unhandled error: {error!r}")
        return respond_error(500, "server")
