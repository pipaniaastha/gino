"""v3 on the Bangladesh clinics and AIR S01-S08, next to the saved v2 results.

Usage:
    python eval/v3_test.py --dev               development data (may be repeated)
    python eval/v3_test.py --yes-run-icmh-once the held-out hospital. Refuses a second run,
                                               and refuses unless v3 and eval/v3_choice.md
                                               are committed.
"""
import argparse
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import cv2
import pandas as pd

from common import EVAL, ROOT
from core.analyze import INCONCLUSIVE, is_fast
from final_test import air_jobs, bangladesh_jobs
from v3_counter import analyze_v3

HELD_OUT = "Institute of Child & Mother Health"
FROZEN = ("core", "eval/v3_counter.py", "eval/v3_choice.md", "eval/v3_test.py")


def run_job(job):
    cv2.setNumThreads(1)
    row = {k: job[k] for k in ("dataset", "video", "group", "age_months", "ref_bpm", "ref_borderline")}
    row["truly_fast"] = is_fast(job["ref_bpm"], job["age_months"])
    try:
        result = analyze_v3(job["path"], job["age_months"], mask=job["mask"])
    except Exception as error:  # reported, not hidden
        return {**row, "classification": INCONCLUSIVE, "reason_code": f"error: {type(error).__name__}"}
    keys = ("bpm", "bpm_peaks", "bpm_fft", "classification", "reason_code", "confidence", "clean_seconds")
    return {**row, **{k: result[k] for k in keys}}


def run(jobs, out):
    rows = []
    with ProcessPoolExecutor(8) as pool:
        for i, row in enumerate(pool.map(run_job, jobs), 1):
            rows.append(row)
            if i % 20 == 0 or i == len(jobs):
                print(f"{i}/{len(jobs)}", flush=True)
    pd.DataFrame(rows).to_csv(out, index=False, lineterminator="\n")
    print(f"Saved {out}")


def is_committed():
    changed = subprocess.run(["git", "status", "--porcelain", "--", *FROZEN], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout.strip()
    tracked = subprocess.run(["git", "ls-files", "--error-unmatch", *FROZEN[1:]], cwd=ROOT, capture_output=True)
    return not changed and tracked.returncode == 0


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dev", action="store_true")
    mode.add_argument("--yes-run-icmh-once", action="store_true")
    args = parser.parse_args()
    if args.dev:
        clinics = [j for j in bangladesh_jobs() if j["group"] != HELD_OUT]
        run(clinics + air_jobs("tune"), EVAL / "results_v3_dev.csv")
        return
    out = EVAL / "results_v3_icmh.csv"
    if out.exists():
        sys.exit(f"{out.name} exists: the held-out run has already been done.")
    if not is_committed():
        sys.exit("Commit v3 and eval/v3_choice.md first.")
    run([j for j in bangladesh_jobs() if j["group"] == HELD_OUT], out)


if __name__ == "__main__":
    main()
