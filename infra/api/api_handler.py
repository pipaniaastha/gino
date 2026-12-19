"""Phone-facing JSON API behind a Lambda Function URL."""
import base64
import json
import os
import re
import uuid
from decimal import Decimal
from urllib.parse import quote

import boto3
from boto3.dynamodb.conditions import Key
from botocore.config import Config

REGION = os.environ["AWS_REGION"]
# The regional endpoint matters: the global one redirects, and browsers refuse
# redirected cross-origin uploads.
s3 = boto3.client("s3", region_name=REGION, endpoint_url=f"https://s3.{REGION}.amazonaws.com",
                  config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}))
sns = boto3.client("sns")
table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])

UPLOAD_EXPIRES_S = 600
MAX_CASES = 100

ERRORS = {
    "bad_json": ("The request is not valid JSON.", "अनुरोध सही JSON नहीं है।"),
    "bad_age": ("Age must be a whole number from 0 to 59 months.",
                "उम्र 0 से 59 महीने के बीच पूरी संख्या होनी चाहिए।"),
    "bad_mode": ("Mode must be ghar or asha.", "मोड ghar या asha होना चाहिए।"),
    "bad_village": ("Enter a village name of up to 100 letters.",
                    "गाँव का नाम लिखें, अधिकतम 100 अक्षर।"),
    "bad_id": ("This check ID is not valid.", "यह जाँच ID सही नहीं है।"),
    "bad_email": ("Enter a valid email address.", "सही ईमेल पता लिखें।"),
    "not_found": ("Not found.", "नहीं मिला।"),
    "server": ("Something went wrong. Try again.", "कुछ गड़बड़ हुई। फिर से कोशिश करें।"),
}


class BadRequest(Exception):
    pass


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
    if len(village) > 100:
        raise BadRequest("bad_village")
    return village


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
    url = s3.generate_presigned_url("put_object", ExpiresIn=UPLOAD_EXPIRES_S, Params={
        "Bucket": os.environ["BUCKET_NAME"], "Key": f"uploads/{check_id}", "Metadata": metadata})
    # The metadata is part of the signature: the browser must send exactly these headers.
    headers = {f"x-amz-meta-{name}": value for name, value in metadata.items()}
    return {"checkId": check_id, "uploadUrl": url, "headers": headers,
            "expiresIn": UPLOAD_EXPIRES_S}


def get_result(query):
    try:
        check_id = str(uuid.UUID(query.get("id", "")))
    except ValueError:
        raise BadRequest("bad_id") from None
    item = table.get_item(Key={"checkId": check_id}).get("Item")
    return item or {"checkId": check_id, "status": "PENDING"}


def list_cases(query):
    village = clean_village(query.get("village", ""))
    if not village:
        raise BadRequest("bad_village")
    page = table.query(IndexName="village-createdAt", ScanIndexForward=False, Limit=MAX_CASES,
                       KeyConditionExpression=Key("village").eq(village))
    return {"village": village, "cases": page["Items"]}


def subscribe(data):
    email = data.get("email")
    if not isinstance(email, str) or len(email) > 254 \
            or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise BadRequest("bad_email")
    sns.subscribe(TopicArn=os.environ["TOPIC_ARN"], Protocol="email", Endpoint=email)
    return {"message": {"en": "Open the email from AWS and confirm to receive alerts.",
                        "hi": "अलर्ट पाने के लिए AWS से आया ईमेल खोलें और पुष्टि करें।"}}


ROUTES = {
    ("POST", "/upload-url"): lambda event: create_upload(read_body(event)),
    ("GET", "/result"): lambda event: get_result(event.get("queryStringParameters") or {}),
    ("GET", "/cases"): lambda event: list_cases(event.get("queryStringParameters") or {}),
    ("POST", "/subscribe"): lambda event: subscribe(read_body(event)),
}


def handler(event, context):
    route = ROUTES.get((event["requestContext"]["http"]["method"], event["rawPath"].rstrip("/")))
    if route is None:
        return respond_error(404, "not_found")
    try:
        return respond(200, route(event))
    except BadRequest as error:
        return respond_error(400, str(error))
    except Exception as error:
        print(f"unhandled error: {error!r}")
        return respond_error(500, "server")
