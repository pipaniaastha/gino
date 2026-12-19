"""Make the key pair that signs web push alerts, once. An existing key is always kept,
because a new one would silently end every phone's subscription.

Usage: python scripts/vapid_keys.py --aws    (scripts/deploy.ps1 does this)
The private key goes to SSM Parameter Store as a SecureString and is never printed.
Local development uses data/dev_server/vapid.pem instead (git-ignored).
"""
import argparse
import sys
from pathlib import Path

from py_vapid import Vapid

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "infra" / "analyze"))

from push import public_key  # noqa: E402

REGION = "ap-south-1"
PRIVATE_NAME, PUBLIC_NAME = "/gino/vapid-private-key", "/gino/vapid-public-key"


def new_key():
    vapid = Vapid()
    vapid.generate_keys()
    return vapid.private_pem().decode()


def local_key(path):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(new_key())
    return path.read_text()


def aws_key(ssm):
    """Create the parameters if they are missing. Return True if a new key was made."""
    try:
        private = ssm.get_parameter(Name=PRIVATE_NAME, WithDecryption=True)["Parameter"]["Value"]
        made = False
    except ssm.exceptions.ParameterNotFound:
        private, made = new_key(), True
        ssm.put_parameter(Name=PRIVATE_NAME, Value=private, Type="SecureString",
                          Description="GINO web push signing key")
    ssm.put_parameter(Name=PUBLIC_NAME, Value=public_key(private), Type="String", Overwrite=True)
    return made


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aws", action="store_true", required=True)
    parser.parse_args()
    import boto3
    made = aws_key(boto3.client("ssm", region_name=REGION))
    print(f"Web push key: {'created' if made else 'already there, kept'} ({PRIVATE_NAME})")


if __name__ == "__main__":
    main()
