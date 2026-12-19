"""Send one clip through the deployed backend and print the result.

Usage: python scripts/smoke_test.py [--url FUNCTION_URL] [--clip PATH] [--age 6]
Without --url, the address is read from the "gino" CloudFormation stack.
"""
import argparse
import subprocess
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent


def stack_url():
    return subprocess.run(
        ["aws", "cloudformation", "describe-stacks", "--stack-name", "gino",
         "--region", "ap-south-1", "--output", "text",
         "--query", "Stacks[0].Outputs[?OutputKey=='ApiUrl'].OutputValue"],
        check=True, capture_output=True, text=True).stdout.strip()


def call(method, url, **kwargs):
    response = requests.request(method, url, timeout=30, **kwargs)
    if not response.ok:
        raise SystemExit(f"{method} {url.split('?')[0]} -> {response.status_code}: {response.text}")
    return response


def wait_for_result(url, check_id, timeout_s):
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        record = call("GET", f"{url}/result", params={"id": check_id}).json()
        if record["status"] == "DONE":
            return record
        time.sleep(2)
    raise SystemExit(f"no result after {timeout_s} s for {check_id}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url")
    parser.add_argument("--clip", type=Path, default=ROOT / "data/AIR_400/S01/1.mp4")
    parser.add_argument("--age", type=int, default=6)
    parser.add_argument("--mode", choices=["ghar", "asha"], default="asha")
    parser.add_argument("--village", default="Smoke Test")
    parser.add_argument("--timeout", type=int, default=180)
    args = parser.parse_args()
    url = (args.url or stack_url()).rstrip("/")

    start = time.monotonic()
    upload = call("POST", f"{url}/upload-url", json={
        "age_months": args.age, "mode": args.mode,
        **({"family": "Home-SMOKETEST0"} if args.mode == "ghar" else {"village": args.village}),
    }).json()
    call("PUT", upload["uploadUrl"], data=args.clip.read_bytes(), headers=upload["headers"])
    uploaded = time.monotonic()
    record = wait_for_result(url, upload["checkId"], args.timeout)
    done = time.monotonic()

    print(f"checkId:        {record['checkId']}")
    print(f"bpm:            {record['bpm']}")
    print(f"classification: {record['classification']}")
    print(f"reason:         {record['reason_code']} - {record['reason']['en']}")
    print(f"total time:     {done - start:.1f} s (upload {uploaded - start:.1f} s, "
          f"result {done - uploaded:.1f} s)")


if __name__ == "__main__":
    main()
