import os
import sys
from pathlib import Path

INFRA = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(INFRA.parent), str(INFRA / "analyze"), str(INFRA / "api")]

# Fake values, so that no test can ever reach a real AWS account.
os.environ.update(
    AWS_REGION="ap-south-1", AWS_DEFAULT_REGION="ap-south-1", AWS_ACCESS_KEY_ID="test",
    AWS_SECRET_ACCESS_KEY="test", AWS_SESSION_TOKEN="test",
    BUCKET_NAME="clips", TABLE_NAME="checks",
    PUSH_TABLE_NAME="push", VAPID_KEY_NAME="/gino/vapid-private-key",
    VAPID_SUBJECT="https://github.com/pipaniaastha/gino", VAPID_PUBLIC_KEY="public",
    TOPIC_ARN="arn:aws:sns:ap-south-1:123456789012:alerts")
