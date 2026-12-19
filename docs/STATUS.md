# Status, 19 December 2026, evening

Deadline: Sunday 20 December, 9 PM IST.

**Live app: https://live.da74xyc9de2mi.amplifyapp.com**

## Done

| Task | Result |
| --- | --- |
| AWS deployment | Live since 19 December, `core/` commit a564cc3. Details below |
| Counter | v3 (chest box) is in `core/`, commit 422d36b (wording fixed in a564cc3). Report: `eval/summary_v3.md` |
| Fair benchmark | README, write-up and `docs/img/benchmark.png` now compare all children with all children. Answered-only is separate |
| Stress test | Summary in the README, report in `eval/summary_stress.md` |
| Video slides | 5 slides in `docs/video/`, drawn by `scripts/make_slides.py` |
| Demo script | `docs/DEMO_SCRIPT.md`, 2:42, with a recording checklist |
| Hindi review list | `docs/HINDI_REVIEW.md`, 185 texts. **Waiting for Astha's check** |
| Label plots | Removed from the repository. They remain in the git history |
| README, write-up, MIT licence, demo clips, charts | Done |

**Checks on 19 December:** all 165 Python tests pass (78 for the counter, 87 for the backend, including the AWS session's changes that were not committed yet). No placeholders are left in the README or docs. Every link works; one dead WHO link was replaced. The 87 web browser checks passed earlier and `web/` has not changed since.

## v2 or v3

**v3 is in the app.** On the held-out hospital (ICMH) it called 3 of 42 fast-breathing children NOT_FAST, where v2 called 10.

It failed one half of the adoption rule set beforehand, by one child who was told "count again" (48 and 49.5 per minute, limit 50). Astha adopted it after seeing that result. The deviation is written down in `eval/summary_v3.md`.

v3 still missed 3 children and gave no answer for 23 of the 42, so NOT_FAST is never reassurance.

On the 120 synthetic stress clips, v3 called 6 of 54 fast clips NOT_FAST, where v2 called 27. It did not flag more of them (both 25), and gave no answer for a third of all clips.

The v2 results in `eval/summary_final.md` are unchanged.

## Left to do

1. **Delete everything on AWS right after judging.** Steps below.
2. **Add the live address** to the top of the README, `docs/WRITEUP.md` and `docs/DEMO_SCRIPT.md`.
3. **Check the Hindi** in `docs/HINDI_REVIEW.md`, before filming.
4. **Try it on a phone**, in Hindi and English, with a web push alert on a second phone.
5. **Record the video** from `docs/DEMO_SCRIPT.md`.
6. **Submit.**

## AWS deployment

| Check | Result |
| --- | --- |
| `teddy_60.mp4`, age 24 | FAST, 60.1 per minute |
| `teddy_30.mp4`, age 24 | NOT_FAST, 30.1 per minute |
| Counting time at 2048 MB, first run after a pause | 28.5 and 29.8 s billed. The limit is 120 s. 430 MB of memory used |
| Live site in Chrome on the laptop | Upload, result, "Show every breath", family screen and a real web push alert all passed |
| Cost of one check | About $0.001 (57 GB-seconds), before any free allowance |
| Image | 332 MB in ECR, about $0.03 per month |

Safety limits: clips up to 100 MB, clips deleted after counting (after 1 day at the latest), logs kept 3 days, one image kept, and a $5 monthly budget without emails. **The budget does not stop spending.**

`gino-analyze` could not be reserved to one video at a time: AWS refuses this while the account limit is 10 functions at once. That limit of 10 is the cap instead. Constant abuse could cost about $29 a day, so delete everything after judging.

## Delete everything after judging

In PowerShell, from the repo root. This cannot be undone, and deletes all saved results. The steps have not been run yet.

```powershell
# 1. Sign in to the account that runs GINO, and check the last digits of its number
aws login
aws sts get-caller-identity
$env:AWS_DEFAULT_REGION = "ap-south-1"
$account = aws sts get-caller-identity --query Account --output text

# 2. The web app
$app = aws amplify list-apps --query "apps[?name=='gino'].appId" --output text
aws amplify delete-app --app-id $app

# 3. The backend stack, with its database, logs, image repository (ECR) and helper stack
aws s3 rm "s3://gino-clips-$account-ap-south-1" --recursive
aws configure export-credentials --format powershell | Out-String | Invoke-Expression
cd infra
sam delete --stack-name gino --region ap-south-1 --no-prompts
cd ..

# 4. The web push keys
aws ssm delete-parameters --names /gino/vapid-private-key /gino/vapid-public-key

# 5. The budget
aws budgets delete-budget --region us-east-1 --account-id $account --budget-name gino-monthly
```

6. SAM's own storage bucket keeps old versions of files, so use the console: S3, select `aws-sam-cli-managed-default-samclisourcebucket-...`, **Empty**, then run `aws cloudformation delete-stack --stack-name aws-sam-cli-managed-default`.

7. Check that nothing is left. Each command should print nothing or an empty list:

```powershell
aws cloudformation list-stacks --query "StackSummaries[?StackStatus!='DELETE_COMPLETE'].[StackName,StackStatus]" --output text
aws ecr describe-repositories --query "repositories[].repositoryName" --output text
aws amplify list-apps --query "apps[].name" --output text
aws ssm describe-parameters --query "Parameters[].Name" --output text
aws logs describe-log-groups --query "logGroups[].logGroupName" --output text
aws s3 ls
```

If an image repository is left: `aws ecr delete-repository --force --repository-name NAME`.

8. Sign out with `aws logout`, and close that PowerShell window: it holds temporary credentials.

## What the git history scan found

All 16 commits up to eb2c0c7 were scanned. History was not rewritten.

| Looked for | Found |
| --- | --- |
| Keys, tokens, passwords | None |
| AWS account numbers | Only the made-up 123456789012 and 000000000000 |
| Email addresses | Only `example.com` test addresses. Commits use GitHub's private no-reply address |
| Videos or pictures of children | None |
| Images | The app icons in `web/`, the charts, and three label plots, now removed from the repository but still in the history |
| Child IDs | No `child_id` column in any version |

`eval/bd_ground_truth.csv` and the result files contain the dataset's video file names, such as `100-1234.mp4`. The number is not the `child_id` column, but the videos show it on screen as an ID. It is public in the original dataset.

## Decided by Astha

- **Label plots:** removed, and `eval/plots/` is git-ignored.
- **Bangladesh file names:** stay as they are.
- **SIRGLab figures:** taken from [their repository](https://github.com/SIRGLab/paediatric-respiratory-video-analysis). It labels the average error (2.57) as facility-held-out, but not the sensitivity and specificity.
- **Stress set note:** fine as written.

There are no open questions.
