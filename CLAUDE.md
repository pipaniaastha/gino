# GINO

Phone web app that counts a child's breaths from a 60-second video and flags fast breathing using WHO/SAANS cut-offs. Built for WeMakeDevs x AWS Winter Hacks 2026 (deadline Sun 20 Dec 2026, 9 PM IST).

## Fast-breathing cut-offs

| Age | FAST when breaths/min is |
| --- | --- |
| Under 2 months | >= 60 |
| 2 months to under 12 months | >= 50 |
| 12 to 59 months | >= 40 |

## Safety rules

- Never diagnose. The only results are `FAST`, `NOT FAST` and `INCONCLUSIVE`.
- Never guess on a weak signal. Return `INCONCLUSIVE` with a reason.
- All user-facing text is in both Hindi and English.

## Evaluation rules

Evaluate ONLY on the AIR dataset (no own recordings), split by subject (baby), never by video. Splits are in `eval/splits.csv`.

- `tune` (S01, S02): may be used for tuning.
- `check` (S03): look at results, never tune on it.
- `final` (all subjects downloaded later): run once, at the very end. Subjects missing from `splits.csv` count as `final`.

## Structure

- `core/analyze.py`: pure function `analyze(video_path, age_months) -> dict`. No web or AWS code inside `core/`.
- `eval/`: ground truth and evaluation scripts. The dataset lives in `./data` and is never committed.
- `infra/`: AWS SAM template and thin Lambda handlers that call `core`.
- `web/`: plain HTML/CSS/JS phone web app. No framework, no build step.
- `scripts/`: helper scripts.
- `data/`: local dataset; own recordings go in `data/own/`. Git-ignored.

## Conventions

- AWS region is `ap-south-1`.
- Write small, tested functions. Tests run with `pytest`.
- Python dependencies are in `requirements.txt`; the virtual environment is `.venv`.
