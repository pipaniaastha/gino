# GINO backend

AWS SAM stack `gino` in `ap-south-1`.

```
phone ── POST /upload-url ──> gino-api (Lambda + Function URL)
  │                              returns checkId + presigned PUT URL
  ├── PUT clip ──> S3 gino-clips-<account>-<region>/uploads/<checkId>
  │                  └─ ObjectCreated ──> gino-analyze (container Lambda, core.analyze)
  │                                          ├─ result ──> DynamoDB gino-checks
  │                                          ├─ deletes the clip
  │                                          └─ FAST + ghar ──> SNS gino-alerts (email)
  └── GET /result?id= ──> gino-api ──> DynamoDB
```

Clips are deleted right after analysis. A lifecycle rule removes any leftover after 1 day. Logs are kept for 7 days.

## Endpoints

The base address is the stack output `ApiUrl`. Errors are `{"error_code", "error": {"en", "hi"}}`.

| Request | Response |
| --- | --- |
| `POST /upload-url` `{"age_months": 6, "mode": "ghar" or "asha", "village": "Rampur"}` | `{checkId, uploadUrl, headers, expiresIn}` |
| `GET /result?id=<checkId>` | The record, or `{checkId, "status": "PENDING"}` until it is ready |
| `GET /cases?village=Rampur` | `{village, cases}`, newest first, up to 100 |
| `POST /subscribe` `{"email": "..."}` | AWS sends an email that must be confirmed |

- `mode` defaults to `ghar`. `village` is optional and must match exactly in `/cases`.
- `PUT` the clip to `uploadUrl` with exactly the returned `headers`. They carry the age, mode and village, and they are signed. The URL works for 10 minutes.
- An unknown `checkId` also reads as `PENDING`, so the app should stop polling after about 3 minutes.
- An unreadable clip, or one over 450 MB, gives `INCONCLUSIVE` with `reason_code: unreadable_video`.

## Deploy

Needs Docker Desktop (running), AWS CLI and SAM CLI. From the repo root in PowerShell:

```powershell
aws login
.\scripts\deploy.ps1            # build only
.\scripts\deploy.ps1 -Deploy    # build and deploy
python scripts\smoke_test.py    # send one clip through it
```

Use the script rather than plain `sam build`: it copies the current `core/` into `infra/analyze/core/` (git-ignored) so the image contains it. It also gives SAM the temporary `aws login` credentials, which SAM cannot read by itself.

Settings are in `samconfig.toml`. Tests: `pytest infra/tests`.

## Delete

```powershell
aws configure export-credentials --format powershell | Out-String | Invoke-Expression
cd infra
sam delete
```

This deletes all saved results. If the clips bucket is not empty, empty it first. The shared stack `aws-sam-cli-managed-default` stays and can be deleted in the CloudFormation console.

## Cost

Expect about zero for a demo. One check uses roughly 3 GB of memory for the length of the analysis, so a 20-second run is about 60 GB-seconds, or $0.001. DynamoDB, S3, SNS email and logs are negligible at this scale. The container image in ECR (about 1 GB) costs about $0.10 per month once past the free allowance. On a new account, credits cover all of this.

## Known limits (hackathon demo)

- The API has no login. Anyone with the address can upload, read a village's cases and request a subscription email.
- All subscribers get every `ghar` alert, from every family.
- Before real use: add sign-in, limit alerts to each family, and set `AllowedOrigin` to the web app's address.
