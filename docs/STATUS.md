# Status, 19 December 2026, evening

Deadline: Sunday 20 December, 9 PM IST.

## Done

| Task | Result |
| --- | --- |
| 1. Better accuracy | v3 (chest box) adopted in `core/`, commit 422d36b. Report: `eval/summary_v3.md` |
| 2. Demo clips | `scripts/make_demo_clips.py`, 6 of 6 results as expected: `docs/demo_clips.md` |
| 3. Charts | 4 images in `docs/img/` |
| 4. README | Done |
| 5. Write-up | `docs/WRITEUP.md`, 300 words |
| 6. Demo script | `docs/DEMO_SCRIPT.md`, 2:40 |
| 7. Clean-up | MIT licence, history scan (below). A fresh clone passed every Python test at 462e3e8. After web push was added, its backend and chest box tests were run again and passed |
| Extra | Stress test, v2 against v3: `eval/summary_stress.md`. Web push alerts were added by the other session (eb2c0c7) |

All tests pass on the combined code: 165 Python tests and 87 web browser checks.

## v2 or v3

**v3 is in the app.** On the held-out hospital (ICMH) it called 3 of 42 fast-breathing children NOT_FAST, where v2 called 10.

It failed one half of the adoption rule set beforehand, by one child who was told "count again" (48 and 49.5 per minute, limit 50). Astha adopted it after seeing that result. The deviation is written down in `eval/summary_v3.md`.

v3 still missed 3 children and gave no answer for 23 of the 42, so NOT_FAST is never reassurance.

On the 120 synthetic stress clips, v3 called 6 of 54 fast clips NOT_FAST, where v2 called 27. It did not flag more of them (both 25), and gave no answer for a third of all clips.

The v2 results in `eval/summary_final.md` are unchanged.

## Left to do

1. **Deploy.** The backend is not deployed. After `.\scripts\deploy.ps1 -Deploy`, run `python scripts/smoke_test.py`, and check the counting time in the `gino-analyze` log. The limit is 120 seconds. v3 has been timed only on a laptop: 16 to 20 seconds for a 65-second clip.
2. **Try it on a phone**, with the deployed app, once in Hindi and once in English. Include a web push alert: it has only been tested on this laptop. See "Web push" in `infra/README.md`.
3. **Record the video** from `docs/DEMO_SCRIPT.md`. The AWS console shot needs the deployed backend.
4. **Submit.**

## What the git history scan found

All 16 commits up to eb2c0c7 were scanned. History was not rewritten.

| Looked for | Found |
| --- | --- |
| Keys, tokens, passwords | None |
| AWS account numbers | Only the made-up 123456789012 and 000000000000 |
| Email addresses | Only `example.com` test addresses. Commits use GitHub's private no-reply address |
| Videos or pictures of children | None |
| Images | The app icons in `web/`, the charts, and three plots in `eval/plots/` |
| Child IDs | No `child_id` column in any version |

Two things to know:

- `eval/plots/` (3 files) shows breathing label curves of three AIR babies. There is no picture of a child, but they are plots of real children's data. See question 2.
- `eval/bd_ground_truth.csv` and the result files contain the dataset's video file names, such as `100-1234.mp4`. The number is not the `child_id` column, but the videos show it on screen as an ID. It is public in the original dataset.

## Questions for Astha

1. **Stress set:** before being told not to, I had seen the header and first 4 rows of its labels, and part of its generator script. Nothing in v3 uses it. Is this note enough?
2. **Label plots:** should the three plots in `eval/plots/` be removed? The rule is "no plots of real children in the repo". They would stay in the history.
3. **File names:** should the Bangladesh file names be replaced by row numbers? This would change the saved v2 results file, so it was left alone.
4. **SIRGLab numbers** (2.57, 88.1%, 96.8%) were given to us and not checked against the publication. Do you have the source to cite in the README?
