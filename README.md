



# GINO 🫁 — Every Breath Matters.

**Live app: <https://live.da74xyc9de2mi.amplifyapp.com>**

**A smartphone-based respiratory screening assistant that counts a child's breaths from a 60-second video and flags potentially fast breathing using WHO/SAANS age-specific thresholds.**

Built for parents at home (*Ghar*) and ASHA workers, in Hindi and English.

> **Important:** GINO is an experimental prototype, not a medical device. It does not diagnose pneumonia or rule out illness. It can miss children with fast breathing. A NOT FAST result must never be interpreted as confirmation that a child is healthy.

## The problem

Pneumonia killed approximately 740,000 children under five in 2019, accounting for 14% of deaths in this age group ([WHO](https://www.who.int/en/news-room/fact-sheets/detail/pneumonia)).

In India, pneumonia accounts for approximately 16.3% of under-five deaths, according to the [SAANS 2025 Guidance Note](https://ncdc.mohfw.gov.in/uploads/pdf/SAANS%202025%20Guidance%20Note.pdf).

One early warning sign is unusually fast breathing. However, manually counting a child's breaths for a full minute can be difficult, especially for inexperienced caregivers and community health workers.

**GINO aims to make this process simpler using an ordinary smartphone camera.**

### WHO/SAANS respiratory-rate thresholds

| Child's age | Fast breathing threshold |
| --- | --- |
| Under 2 months | 60 or more breaths/min |
| 2–11 months | 50 or more breaths/min |
| 12–59 months | 40 or more breaths/min |

References: [WHO IMCI Chart Booklet](https://www.who.int/publications/m/item/integrated-management-of-childhood-illness---chart-booklet-%28march-2014%29) and India's [F-IMNCI Chart Booklet](https://nhm.gov.in/images/pdf/programmes/child-health/guidelines/Revised-F-IMNCI-Modules-2023/FIMNCI-Chart-Booklet-2023.pdf).

## How it works

GINO transforms an ordinary smartphone video into an estimated respiratory-rate measurement.

```mermaid
flowchart TD
    A["📱 Phone Web App"] --> B["Enter Child's Age"]
    B --> C["Record 60-Second Video"]
    C --> D["Upload Video to AWS S3"]
    D --> E["AWS Lambda + OpenCV"]
    E --> F["Optical Flow Analysis"]
    F --> G["Respiratory Rate Estimation"]
    G --> H["Compare WHO/SAANS Thresholds"]
    H --> I["FAST / NOT FAST / BORDERLINE / INCONCLUSIVE"]
    I --> J["Save Result in DynamoDB"]
    J --> K["Family Dashboard & Alerts"]
```

1. **Record:** The user enters the child's age and records a 60-second video with the chest and abdomen inside the guide box.
2. **Detect:** Optical flow measures subtle movements between consecutive video frames.
3. **Analyse:** Camera movement and large unrelated movements are filtered. Breathing is estimated using two chest regions and three counting methods.
4. **Validate:** Multiple estimates are compared. If they disagree, GINO avoids producing an unreliable result.
5. **Respond:** The estimated rate is compared with the child's age-specific threshold.

### Four possible outcomes

- **FAST:** Estimated breathing rate meets or exceeds the age-specific threshold.
- **NOT FAST:** Estimated rate is below the threshold. This does not establish that the child is healthy.
- **BORDERLINE:** Within two breaths per minute of the threshold; repeat counting is recommended.
- **INCONCLUSIVE:** Video quality or disagreement between estimates prevents a reliable result.

The breath counter uses conventional signal processing rather than a trained machine-learning model. Its calculations can therefore be inspected and reproduced.

## AWS architecture

GINO uses a serverless AWS architecture for video processing, result storage and family notifications.

| AWS Service | Purpose |
| --- | --- |
| AWS Lambda Container | Runs the OpenCV-based respiratory analysis |
| Lambda Function URL | Provides the backend API |
| Amazon S3 | Temporarily stores uploaded videos |
| Amazon DynamoDB | Stores screening results and family information |
| Amazon SNS | Sends email alerts |
| AWS SAM / CloudFormation | Infrastructure deployment |
| Amazon CloudWatch | Monitoring and application logs |

**Deployment region:** `ap-south-1` (Mumbai).

Videos are deleted after processing, with a one-day lifecycle rule for leftover uploads. Family notifications are available through email, web push and the in-app Family screen. Web push has passed its tests but has not yet been verified on a real phone with the deployed backend.

## Safety by design

GINO is designed to avoid presenting uncertain measurements as reliable medical conclusions.

- **No diagnosis:** GINO estimates respiratory rate; it does not diagnose pneumonia.
- **No false reassurance:** NOT FAST never means that a child is healthy.
- **Danger signs:** Difficulty drinking, extreme sleepiness, convulsions or chest indrawing require urgent medical attention regardless of the measured rate.
- **Inconclusive when uncertain:** The system does not force an answer when the signal is unreliable.
- **Transparent results:** Each detected breath is marked on the chart, allowing an ASHA worker to review and correct the count.
- **Privacy-conscious:** Video clips are deleted after counting, while names remain on the phone.

## Results and evaluation

We evaluated GINO using publicly available respiratory-video datasets, including AIR-400 and a Bangladesh clinical dataset.

We tested two versions of the counting pipeline and conducted additional synthetic stress tests.

### 1. Initial evaluation — Version 2

Full report: [eval/summary_final.md](eval/summary_final.md).

| Dataset | Average error (breaths/min) | No answer | Fast breathing flagged |
| --- | --- | --- | --- |
| AIR-400, 40 videos | 0.27 | 7.5% | No fast-breathing cases |
| Bangladesh clinics, 332 children, 84 fast | 6.15 | 34.3% | 26 of 84; 20 incorrectly called NOT FAST |

Version 2 performed well on calm infants recorded under controlled conditions but struggled with real clinical videos. It sometimes detected slower unrelated movements instead of breathing.

### 2. Improved counter — Version 3

Version 3 focuses on chest-region movement and produces a result only when multiple counting estimates agree.

It was developed using two Bangladesh facilities and evaluated on the held-out ICMH hospital dataset.

Full report: [eval/summary_v3.md](eval/summary_v3.md).

| ICMH hospital evaluation | Version 2 | Version 3 |
| --- | --- | --- |
| Fast-breathing children called NOT FAST | 10 of 42 | **3 of 42** |
| Sensitivity, answered videos | 41.2% | **84.2%** |
| Sensitivity, all videos | 16.7% | **38.1%** |
| Specificity, answered videos | 98.4% | 97.2% |
| Not-fast children called FAST | 0 | 0 |
| No answer | 42.3% | 34.3% |
| Average error | 8.45 | 3.81 |

**Understanding the results:**

- Version 3 reduced the number of fast-breathing children incorrectly labelled NOT FAST from 10 to 3.
- It still missed 3 of 42 fast-breathing children and produced no answer for 23.
- Sensitivity across all videos was 38.1%, making clear that the system is not yet reliable enough for medical use.
- The evaluation involved only 137 children at the held-out facility, so the results have considerable uncertainty.

### 3. Synthetic stress testing

On 120 synthetic stress clips, confident misses decreased from 27 to 6 out of 54 fast-breathing clips, while inconclusive results increased from 4% to 33%.

- Phone movement and unrelated moving objects caused most of the difficulties.
- With camera sway, Version 3 returned no answer for 60% of clips.
- Flickering, clocks and partially covered chest regions did not independently cause errors in this test.

These are synthetic clips, not real children, and should not be interpreted as clinical accuracy results.

Full report: [eval/summary_stress.md](eval/summary_stress.md).

### 4. Comparison with an existing trained model

SIRGLab has published a trained model for the same Bangladesh respiratory-video dataset.

[Explore SIRGLab's implementation](https://github.com/SIRGLab/paediatric-respiratory-video-analysis).

| Metric (all children; no answer counts as wrong) | GINO v3 | SIRGLab |
| --- | --- | --- |
| Children | 137 | 332 |
| Sensitivity | 38.1% | 88.1% |
| Specificity | 72.6% | 96.8% |

SIRGLab's trained model performs substantially better on the reported metrics. However, the datasets and evaluation conditions differ, so this is not a direct head-to-head comparison.

On answered videos alone, GINO v3 achieved 84.2% sensitivity and 97.2% specificity. These figures exclude 47 inconclusive videos and must not be confused with overall performance.

![GINO next to SIRGLab](docs/img/benchmark.png)

### Evaluation charts

**Fast-breathing detection across facilities**

![What GINO said about fast-breathing children, by facility](docs/img/bangladesh_flagged.png)

**Additional evaluation visualisations:**

- [Error for each AIR-400 infant](docs/img/air_error.png)
- [Inconclusive results across Bangladesh facilities](docs/img/bangladesh_inconclusive.png)

## Limitations and future work

GINO is an early-stage prototype and has not been validated for medical use.

Current limitations:

- Bangladesh videos were recorded by trained healthcare staff. GINO has not been validated on recordings made by parents or in Indian communities.
- Approximately one-third of videos at the held-out hospital produced no answer.
- Some fast-breathing children are still missed.
- The backend is a demonstration and currently has no authentication.

### What's next?

- Improve reliability under different lighting and camera conditions.
- Automatically detect the child's chest instead of relying on a manually positioned guide box.
- Conduct supervised field testing with ASHA workers and parents, subject to ethical approval.
- Improve handling of camera movement and inconclusive recordings.
- Introduce secure authentication and stronger backend protections.

See [docs/OPEN_ISSUES.md](docs/OPEN_ISSUES.md) for known issues.

## Run it locally

### Requirements

- Python 3.12
- Git
- A modern web browser

No AWS account is required for local development.

### Installation

```bash
# Clone the repository
git clone <YOUR_REPOSITORY_URL>

# Navigate into the project
cd GINO

# Create a virtual environment
python -m venv .venv

# Activate on Windows
.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start the application
python scripts/dev_server.py
```

Open `http://localhost:8000` in your browser.

### Run tests

```bash
pytest
```

### Generate demo clips

Demo clips can be generated without recording a real child:

```bash
pip install imageio-ffmpeg
python scripts/make_demo_clips.py
```

See [docs/demo_clips.md](docs/demo_clips.md).

### Deploy to AWS

See [infra/README.md](infra/README.md).

## Project structure

| Folder | Contents |
| --- | --- |
| `core/` | Respiratory-rate analysis engine |
| `web/` | Mobile-friendly web application |
| `infra/` | AWS SAM templates and Lambda handlers |
| `eval/` | Ground truth, evaluation scripts and reports |
| `scripts/` | Development, deployment and demonstration scripts |
| `docs/` | Documentation, slides and project notes |

## Datasets and acknowledgements

No original video datasets are included in this repository or redistributed by GINO.

- **AIR-400:** Manne et al., [Automatic Infant Respiration Estimation from Video](https://arxiv.org/abs/2307.13110), 2023. Also see [Overcoming Small Data Limitations in Video-Based Infant Respiration Estimation](https://arxiv.org/abs/2512.06888), 2025. [Dataset repository](https://github.com/michaelwwan/air-400).
- **Bangladesh Respiratory Rate Dataset:** Khan et al., Mendeley Data, Version 2, 2025. [DOI 10.17632/72dd3rkttf.2](https://doi.org/10.17632/72dd3rkttf.2), CC BY 4.0.

`eval/bd_ground_truth.csv` is derived from the Bangladesh dataset, with selected columns and additional fast and borderline flags.

We sincerely thank the families, researchers and healthcare workers who made these datasets and research possible.

## AI tools used

Claude Code (Claude Opus 5.5) in VS Code assisted with writing code, tests and documentation. Project ideas and decisions are by Astha.

## Team

**Astha Pipania** — @wildflower

## Built for Winter Hacks 2026 ❄️

**GINO — Every Breath Matters.**

## Licence

[MIT License](LICENSE) for the project code. Third-party datasets retain their respective licences.
