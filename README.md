# GINO

**Live app: <https://live.da74xyc9de2mi.amplifyapp.com>**

**A phone web app that counts a child's breaths from a 60-second video and flags fast breathing, using WHO/SAANS cut-offs.**

In Hindi and English, for parents at home (*Ghar*) and for ASHA workers. Built 17–20 December 2026.

> GINO is a prototype. It is not a medical device and it does not diagnose. It misses some children who breathe fast, so "fast breathing was not detected" never means that a child is well.

## The problem

Pneumonia killed about 740,000 children under five in 2019, 14% of all deaths at that age ([WHO](https://www.who.int/en/news-room/fact-sheets/detail/pneumonia)). In India it causes about one in six under-five deaths: 16.3% in the [SAANS 2025 guidance note](https://ncdc.mohfw.gov.in/uploads/pdf/SAANS%202025%20Guidance%20Note.pdf). SAANS is the Health Ministry's childhood pneumonia campaign, and it relies on ASHA workers finding sick children early on home visits.

One early sign needs no equipment: breathing too fast. But someone has to count small, quick movements for a full minute without losing track, and know the limit for the child's age.

| Age | Fast breathing, breaths per minute |
| --- | --- |
| Under 2 months | 60 or more |
| 2 to 11 months | 50 or more |
| 12 to 59 months | 40 or more |

Cut-offs: [WHO IMCI chart booklet](https://www.who.int/publications/m/item/integrated-management-of-childhood-illness---chart-booklet-%28march-2014%29) and India's [F-IMNCI chart booklet](https://nhm.gov.in/images/pdf/programmes/child-health/guidelines/Revised-F-IMNCI-Modules-2023/FIMNCI-Chart-Booklet-2023.pdf).

## How it works

```mermaid
flowchart LR
    phone["📱 Phone web app"]
    api["Lambda Function URL<br/>gino-api"]
    s3[("S3<br/>clip, deleted after counting")]
    count["Lambda container<br/>gino-analyze (OpenCV)"]
    db[("DynamoDB<br/>results")]
    sns["SNS<br/>email alert"]
    family["📱 Family phone"]

    phone -- "1 · asks for an upload link" --> api
    phone -- "2 · uploads the clip" --> s3
    s3 -- "3 · starts counting" --> count
    count -- "4 · saves the result" --> db
    count -- "5 · only if FAST at home" --> sns
    count -- "5 · web push" --> family
    sns --> family
    phone -- "6 · reads the result" --> api
    api --> db
    family -. "Family screen checks for alerts" .-> api
```

1. The user enters the child's age, keeps the chest and belly inside the guide box and records 60 seconds.
2. Optical flow measures tiny movements between frames. Camera movement is removed and big movements are left out.
3. The breaths are counted in two chest boxes, in three ways each. The counts must agree, otherwise there is no answer.
4. The result is one of four: **FAST**, **NOT FAST**, **BORDERLINE** (within 2 of the cut-off: count again) or **INCONCLUSIVE**, with the reason.

The counter is ordinary signal processing with no trained model, so every step can be checked. See [core/](core/).

## AWS services, and why

| Service | Used for | Why |
| --- | --- | --- |
| Lambda container image | Counting | OpenCV and SciPy are too big for a zip package. Costs nothing when idle. |
| Lambda Function URL | The API | One small API needs no API Gateway. |
| S3 | Clip upload, with presigned links | Large videos go straight to storage. Clips are deleted after counting, and a 1-day rule removes leftovers. |
| DynamoDB | Results by check, village and family; phones that asked for web push | No server to run, pay per request. |
| SNS | Email alerts | A filter sends each alert only to that child's family. |
| SAM / CloudFormation | The whole stack as code | One command to deploy or delete. |
| CloudWatch Logs | Logs | Kept for 7 days. |

Region: `ap-south-1` (Mumbai). Alerts reach the family by web push, email and the in-app Family screen. Web push has passed its tests but has not been tried on a real phone with the deployed backend yet.

## Safety by design

- **No diagnosis.** GINO reports a count and whether it is fast for the age. It never says "pneumonia".
- **NOT FAST is not reassurance.** The screen is neutral grey, never green, and says: "This does not mean the child is well."
- **Danger signs every time.** Cannot drink, very sleepy, fits, chest sucking in: go now, whatever the count.
- **No forced answers.** When the counts disagree or the signal is weak, the result is INCONCLUSIVE with a reason.
- **Every breath is shown.** Each counted breath is marked on the chart, and an ASHA worker can correct it.
- **Clips are deleted** right after counting. Names stay on the phone.

## Results

We tested on real children's videos that were not used for tuning, and changed the counter once after the first test. Both results are here, with a synthetic stress test.

### 1. Final test of the first locked version (v2)

Run once. Full report: [eval/summary_final.md](eval/summary_final.md).

| Data | Average error (breaths/min) | No answer | Fast breathing flagged |
| --- | --- | --- | --- |
| AIR-400, 2 held-out sleeping infants, 40 videos | 0.27 | 7.5% | none breathe fast |
| Bangladesh clinics, 332 children, 84 fast | 6.15 | 34.3% | 26 of 84. **20 wrongly called NOT FAST** |

v2 counted accurately on calm babies under a fixed camera, but not in real clinics. It often counted a slower movement, such as phone sway or perhaps the adult holding the child.

### 2. The current counter (v3), on a held-out hospital

v3 counts only inside the chest box and answers only when several counts agree. It was built on two of the three Bangladesh facilities, then run once on the third (ICMH, 137 children, 42 fast). Full report: [eval/summary_v3.md](eval/summary_v3.md).

| ICMH hospital | v2 | v3 |
| --- | --- | --- |
| Fast-breathing children called NOT FAST | 10 of 42 | **3 of 42** |
| Sensitivity, answered videos | 41.2% (7/17) | **84.2% (16/19)** |
| Sensitivity, all videos | 16.7% (7/42) | **38.1% (16/42)** |
| Specificity, answered videos | 98.4% (61/62) | 97.2% (69/71) |
| Not-fast children called FAST | 0 | 0 |
| No answer | 42.3% | 34.3% |
| Average error | 8.45 | 3.81 |

"Flagged" means FAST or BORDERLINE.

**Read this with care:**

- v3 still missed 3 of the 42 fast-breathing children and gave no answer for 23. **NOT FAST is never reassurance.**
- We had set a rule for adopting v3, and it failed one part: specificity fell by one child, who was told "count again" close to the limit. We adopted it anyway, after seeing the result, because missed fast breathing is the worse error.
- 42 children is a small number. The 95% range for v3's sensitivity on answered videos is 62% to 95%.

### 3. Stress test on synthetic clips

**On 120 synthetic stress clips, confident misses fell from 27 to 6 (of 54 fast clips), but no-answer rose from 4% to 33%.** These are drawn clips, not children, so they say nothing about accuracy on children.

- v3 did not find more fast breathing: both versions flagged 25 of the 54.
- Phone sway and other moving objects cause nearly all the trouble. With sway, v3 gave no answer for 60% of the clips.
- Flicker, a clock or a partly covered chest, each on its own, caused no errors.

Full report: [eval/summary_stress.md](eval/summary_stress.md).

### 4. Next to a trained model

SIRGLab has published [a trained model for the same Bangladesh videos](https://github.com/SIRGLab/paediatric-respiratory-video-analysis). It was trained on this dataset. GINO has no trained model.

| All children, no answer counts as wrong | GINO v3 | SIRGLab |
| --- | --- | --- |
| Children | 137, held-out hospital | 332, three facilities |
| Sensitivity | 38.1% (16/42) | **88.1% (74/84)** |
| Specificity | 72.6% (69/95) | **96.8% (240/248)** |

**SIRGLab's model is clearly better.** Most of GINO's gap is videos it did not answer: 23 of the 42 fast-breathing children and 24 of the other 95.

Shown separately, because it leaves out the 47 children GINO gave no answer for:

| Answered videos only | GINO v3 |
| --- | --- |
| Sensitivity | 84.2% (16/19) |
| Specificity | 97.2% (69/71) |
| Average error | 3.81 |

SIRGLab reports an average error of 2.57, measured on facilities held out from training. Its sensitivity and specificity are not labelled as held out. The two sets of children differ, so this is still a guide and not a head-to-head test.

![GINO next to SIRGLab](docs/img/benchmark.png)

### Charts

![What GINO said about fast-breathing children, by facility](docs/img/bangladesh_flagged.png)

More charts: [error for each AIR baby](docs/img/air_error.png), [videos with no answer](docs/img/bangladesh_inconclusive.png).

## Limitations and next steps

- **Not validated for medical use.** Bangladesh videos were filmed by trained staff. GINO has not been tested on parents' own recordings or in India.
- **Many videos get no answer**, about a third at the held-out hospital. The app then asks for a new recording.
- **Some fast breathing is still missed**, when something slower moves in the picture.
- **The backend is a demo.** The API has no login. See [infra/README.md](infra/README.md).

Next: a proper test with ASHA workers and parents, with ethical approval; finding the chest automatically instead of relying on the box; and sign-in. Known problems are in [docs/OPEN_ISSUES.md](docs/OPEN_ISSUES.md).

## Run it locally

Needs Python 3.12. No AWS account needed.

```bash
python -m venv .venv
.venv/Scripts/activate            # Windows. On macOS or Linux: source .venv/bin/activate
pip install -r requirements.txt
python scripts/dev_server.py      # the app and a local backend on http://localhost:8000
pytest
```

- **Demo clips without a child:** `pip install imageio-ffmpeg`, then `python scripts/make_demo_clips.py`. See [docs/demo_clips.md](docs/demo_clips.md).
- **Deploy to AWS:** see [infra/README.md](infra/README.md).

| Folder | Contents |
| --- | --- |
| `core/` | The breath counter. No web or AWS code. |
| `web/` | Phone web app: plain HTML, CSS and JavaScript |
| `infra/` | AWS SAM template and Lambda handlers |
| `eval/` | Ground truth, evaluation scripts and results |
| `scripts/` | Local server, deploy, demo clips, charts, video slides |
| `docs/` | Write-up, demo script, slides, Hindi review list, open issues |

## Datasets and credits

No videos are included in this repository, and we do not redistribute any.

- **AIR-400**, sleeping infants. Manne et al., [Automatic Infant Respiration Estimation from Video](https://arxiv.org/abs/2307.13110), 2023. Song et al., [Overcoming Small Data Limitations in Video-Based Infant Respiration Estimation](https://arxiv.org/abs/2512.06888), 2025. [Dataset](https://github.com/michaelwwan/air-400).
- **Video Dataset for Respiratory Rate Counting in Children**, Bangladesh. Khan et al., Mendeley Data, version 2, 2025. [DOI 10.17632/72dd3rkttf.2](https://doi.org/10.17632/72dd3rkttf.2), CC BY 4.0. `eval/bd_ground_truth.csv` is derived from its data file: columns were selected, and fast and borderline flags added.

Thank you to the families and health workers who made these datasets possible.

## AI tools used

Claude Code (Claude Opus 5.5) in VS Code wrote code, tests and documents. Ideas and decisions are by Astha.

## Team

Astha Pipania (wildflower)

## Licence

[MIT](LICENSE) for the code. The datasets keep their own licences.
