# Status, 19 December 2026, evening

Deadline: Sunday 20 December, 9 PM IST.

## Done

| Task | Result |
| --- | --- |
| Counter | v3 (chest box) is in `core/`, commit 422d36b. Report: `eval/summary_v3.md` |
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

1. **Finish deploying.** The AWS session is working on it. Then run `python scripts/smoke_test.py` and check the counting time in the `gino-analyze` log. The limit is 120 seconds. v3 has been timed only on a laptop: 16 to 20 seconds for a 65-second clip.
2. **Add the live address** to the top of the README, `docs/WRITEUP.md` and `docs/DEMO_SCRIPT.md`.
3. **Check the Hindi** in `docs/HINDI_REVIEW.md`, before filming.
4. **Try it on a phone**, in Hindi and English, with a web push alert on a second phone.
5. **Record the video** from `docs/DEMO_SCRIPT.md`.
6. **Submit.**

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
