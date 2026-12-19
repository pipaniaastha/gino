"""S3 upload -> count breaths -> save the result, delete the clip, alert if needed."""
import json
import os
import tempfile
from datetime import datetime, timezone
from decimal import Decimal
from urllib.parse import unquote, unquote_plus

import boto3
import push
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from core.analyze import analyze

s3 = boto3.client("s3")
sns = boto3.client("sns")
ssm = boto3.client("ssm")
table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
push_table = boto3.resource("dynamodb").Table(os.environ["PUSH_TABLE_NAME"])

MAX_CLIP_BYTES = 100 * 1024 * 1024  # a 60 s recording made in the app is about 19 MB

UNREADABLE = {
    "bpm": None, "confidence": 0.0, "classification": "INCONCLUSIVE",
    "reason_code": "unreadable_video",
    "reason": {"en": "The video could not be read. Record again.",
               "hi": "वीडियो पढ़ा नहीं जा सका। फिर से रिकॉर्ड करें।"},
}


def count_breaths(bucket, key, size, age_months):
    """Return the result of analyze(), or an INCONCLUSIVE result if the clip is unusable."""
    if size > MAX_CLIP_BYTES:
        print(f"clip too large: {size} bytes")
        return UNREADABLE
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "clip.mp4")
        s3.download_file(bucket, key, path)
        try:
            return analyze(path, age_months)
        except Exception as error:  # a bad clip must still give the parent an answer
            print(f"analysis failed: {error!r}")
            return UNREADABLE


def build_record(metadata, result):
    record = {
        "checkId": metadata["checkid"],
        "createdAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "status": "DONE",
        "age_months": int(metadata["age_months"]),
        "mode": metadata["mode"],
        **result,
    }
    village = unquote(metadata.get("village", ""))
    if village:  # an index key cannot be empty
        record["village"] = village
    if metadata.get("family"):
        record["family"] = metadata["family"]
    return record


def needs_alert(record):
    return (record["classification"] == "FAST" and record["mode"] == "ghar"
            and "family" in record)


def alert_text(record):
    """Return the email body: the count only, never a diagnosis or the family code."""
    age, bpm, check_id = record["age_months"], record["bpm"], record["checkId"]
    village = record.get("village")
    return "\n".join([
        "GINO: FAST breathing",
        f"A child aged {age} months was counted at {bpm} breaths per minute, "
        "which is fast for this age.",
        *([f"Village: {village}"] if village else []),
        "This is not a diagnosis. Please have a health worker check the child today.",
        "",
        "GINO: तेज़ साँस",
        f"{age} महीने के बच्चे की साँस की गिनती {bpm} प्रति मिनट आई, जो इस उम्र के लिए तेज़ है।",
        *([f"गाँव: {village}"] if village else []),
        "यह बीमारी की पहचान नहीं है। कृपया आज ही स्वास्थ्य कार्यकर्ता से बच्चे की जाँच करवाएँ।",
        "",
        f"ID: {check_id}",
    ])


def send_email(record):
    sns.publish(TopicArn=os.environ["TOPIC_ARN"], Subject="GINO alert: FAST breathing",
                Message=alert_text(record),
                # Matched by each subscription's filter; not shown in the email.
                MessageAttributes={"family": {"DataType": "String",
                                              "StringValue": record["family"]}})


def send_push(family):
    """Push to the phones of this family only, and forget the ones that unsubscribed."""
    try:
        phones = push_table.query(IndexName="family",
                                  KeyConditionExpression=Key("family").eq(family))["Items"]
        if phones:
            key = ssm.get_parameter(Name=os.environ["VAPID_KEY_NAME"], WithDecryption=True)
            results = push.send_all(phones, key["Parameter"]["Value"], os.environ["VAPID_SUBJECT"],
                                    lambda phone: push_table.delete_item(Key={"id": phone["id"]}))
            print(f"push: {results.count('sent')} sent, {results.count('gone')} expired, "
                  f"{results.count('failed')} failed")
    except Exception as error:  # the result is already saved and the email is on its way
        print(f"push failed: {type(error).__name__}")


def process(bucket, key):
    try:
        clip = s3.head_object(Bucket=bucket, Key=key)
    except ClientError as error:
        # S3 can send the same event twice; the clip is gone after the first one.
        # Without list permission S3 answers 403, not 404, for a missing object.
        if error.response["Error"]["Code"] in ("403", "404"):
            print(f"clip is gone, skipping: {key}")
            return
        raise
    metadata = clip["Metadata"]
    result = count_breaths(bucket, key, clip["ContentLength"], int(metadata["age_months"]))
    record = build_record(metadata, result)
    # DynamoDB does not accept floats.
    table.put_item(Item=json.loads(json.dumps(record), parse_float=Decimal))
    try:
        if needs_alert(record):
            try:
                send_email(record)
            finally:
                send_push(record["family"])
    finally:  # the video never outlives the result, even if the alert fails
        s3.delete_object(Bucket=bucket, Key=key)
    print(json.dumps({"checkId": record["checkId"], "classification": record["classification"],
                      "reason_code": record["reason_code"]}))


def handler(event, context):
    for item in event["Records"]:
        process(item["s3"]["bucket"]["name"], unquote_plus(item["s3"]["object"]["key"]))
