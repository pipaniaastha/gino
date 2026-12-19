"""Publish web/ to AWS Amplify Hosting (manual deploy, no build pipeline).

Usage: python scripts/deploy_web.py
Run "aws login" first. The app "gino" and its branch "live" must already exist.
"""
import io
import json
import subprocess
import time
import zipfile
from pathlib import Path

import requests

WEB = Path(__file__).resolve().parent.parent / "web"
BRANCH = "live"


def amplify(*args):
    command = ["aws", "amplify", *args, "--region", "ap-south-1", "--output", "json"]
    return json.loads(subprocess.run(command, check=True, capture_output=True, text=True).stdout)


def zip_folder(folder):
    """Zip with index.html at the top level, as Amplify expects."""
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(folder.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(folder).as_posix())
    return data.getvalue()


def main():
    app = next(a for a in amplify("list-apps")["apps"] if a["name"] == "gino")
    target = ["--app-id", app["appId"], "--branch-name", BRANCH]
    job = amplify("create-deployment", *target)
    requests.put(job["zipUploadUrl"], data=zip_folder(WEB), timeout=120).raise_for_status()
    amplify("start-deployment", *target, "--job-id", job["jobId"])
    while True:
        status = amplify("get-job", *target, "--job-id", job["jobId"])["job"]["summary"]["status"]
        if status in ("SUCCEED", "FAILED", "CANCELLED"):
            break
        time.sleep(3)
    print(f"{status}: https://{BRANCH}.{app['defaultDomain']}")
    if status != "SUCCEED":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
