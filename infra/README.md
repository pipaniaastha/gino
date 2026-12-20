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
  │                                                         └─> web push to the family's phones (gino-push)
  └── GET /result?id= ──> gino-api ──> DynamoDB
```

Clips are deleted right after analysis. A lifecycle rule removes any leftover after 1 day. Logs are kept for 3 days.

## Endpoints

The base address is the stack output `ApiUrl`. Errors are `{"error_code", "error": {"en", "hi"}}`.

| Request | Response |
| --- | --- |
| `POST /upload-url` `{"age_months": 6, "mode": "asha", "village": "Rampur"}` or `{"age_months": 6, "mode": "ghar", "family": "Home-XXXXXXXXXX"}` | `{checkId, uploadUrl, headers, expiresIn}` |
| `GET /result?id=<checkId>` | The record, or `{checkId, "status": "PENDING"}` until it is ready |
| `GET /cases?village=Rampur` | `{village, cases}`, newest first, up to 100. Each case has `corrected`: true or false |
| `GET /cases?family=Home-XXXXXXXXXX` | `{cases}` for one family, same shape |
| `POST /correction` `{"checkId": "...", "breath_times": [1.2, 3.4]}` | The updated record, with `corrected`, `corrected_bpm` and `auto_bpm`. ASHA checks only |
| `POST /subscribe` `{"email": "...", "family": "Home-XXXXXXXXXX"}` | AWS sends an email that must be confirmed |
| `GET /push-key` | `{publicKey}`, which the browser needs to subscribe |
| `POST /push-subscribe` `{"subscription": {...}, "family": "Home-XXXXXXXXXX"}` | `{"saved": true}`. One phone follows one family; asking again moves it |

- `mode` defaults to `ghar`. `village` is optional and must match exactly in `/cases`.
- `family` is required in `ghar` mode: `Home-` and 10 capital letters or digits, made by the web app. It is a secret between family members, so no response and no email contains it.
- Each email subscription has an SNS filter policy on `family`, and each alert carries a `family` message attribute, so a parent only gets alerts for their own child. One email address can follow one family; a second one gets `409 email_in_use`.
- `/correction` recomputes the rate itself. An `INCONCLUSIVE` check stays `INCONCLUSIVE`.
- `PUT` the clip to `uploadUrl` with exactly the returned `headers`. They carry the age, mode, village and family, and they are signed. The URL works for 10 minutes.
- An unknown `checkId` also reads as `PENDING`, so the app should stop polling after about 3 minutes.
- An unreadable clip, or one over 100 MB, gives `INCONCLUSIVE` with `reason_code: unreadable_video`.

## Web push

Standard Web Push with VAPID. On `FAST` in `ghar` mode, the analyze function sends the same fixed Hindi and English text to the phones saved for that family in `gino-push`. The message has no name, rate or family code. A 404 or 410 answer means the phone unsubscribed, so it is deleted.

- **Keys:** `scripts/vapid_keys.py` makes them once; `deploy.ps1` runs it. The private key is the SecureString `/gino/vapid-private-key`. Replacing it ends every subscription. Local development uses the git-ignored `data/dev_server/vapid.pem`.
- **Contact:** push services want a contact in each request. The `PushContact` parameter is the GitHub page of this project; a `mailto:` address works too.
- **Android, local test:** Chrome refuses service workers behind the self-signed certificate of `dev_server.py`. Connect the phone by USB, open `chrome://inspect/#devices` on the laptop, forward port 8000 to `localhost:8000`, then open `http://localhost:8000` on the phone.
- **iPhone:** needs iOS 16.4 or newer. Open the family link in Safari, then Share, "Add to Home Screen", open GINO from there and tap the button. Not yet tested on a real iPhone.

## Deploy

Needs Docker Desktop (running), AWS CLI and SAM CLI. From the repo root in PowerShell:

```powershell
aws login
.\scripts\deploy.ps1            # build only
.\scripts\deploy.ps1 -Deploy    # build and deploy
python scripts\smoke_test.py    # send one clip through it
python scripts\deploy_web.py    # publish web/ on Amplify Hosting
```

Use the script rather than plain `sam build`: it copies the current `core/` into `infra/analyze/core/` (git-ignored) so the image contains it. It also gives SAM the temporary `aws login` credentials, which SAM cannot read by itself.

The web app is on Amplify Hosting (app `gino`, branch `live`, no build pipeline). `web/config.js` holds the API address, and `AllowedOrigin` in `samconfig.toml` the address of the web app.

Settings are in `samconfig.toml`. Tests: `pytest infra/tests`.

## Delete

```powershell
aws configure export-credentials --format powershell | Out-String | Invoke-Expression
cd infra
sam delete
```

The full list, with the web app, keys and budget, is in [docs/STATUS.md](../docs/STATUS.md). This deletes all saved results. If the clips bucket is not empty, empty it first. The shared stack `aws-sam-cli-managed-default` stays and can be deleted in the CloudFormation console.

## Cost

Expect about zero for a demo. One check was measured at 28.5 s and 2048 MB: 57 GB-seconds, or $0.001. DynamoDB, S3, SNS email and logs are negligible at this scale. The container image in ECR is 332 MB, about $0.03 per month; only the latest one is kept.

There is no reserved concurrency: AWS refuses it while the account limit is 10 functions at once. That limit is what caps abuse.

## Known limits (hackathon demo)

- The API has no login. Anyone with the address can upload, read a village's cases, correct a check whose ID they know, and request a subscription email.
- SNS allows 200 filter policies per topic by default, so about 200 subscribed parents.
- Before real use: add sign-in.
