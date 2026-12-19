"""The single final test: AIR S09-S10 and the Bangladesh dataset (BD_RR).

Runs the locked counter once. It refuses to start if core/ differs from the locked
commit or if results already exist. The report can be rebuilt from the saved results.

Usage:
    python eval/final_test.py --yes-run-once     run, save results, write the report
    python eval/final_test.py --report           rebuild the report only
    python eval/final_test.py --rehearse DIR     a few TUNE clips, written to DIR
"""
import argparse
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from common import AIR_AGE_MONTHS, CLOCK_MASK, EVAL, ROOT, load_truth, match_breaths, outside
from core.analyze import BORDERLINE, FAST, INCONCLUSIVE, NOT_FAST, is_fast
from core.analyze import analyze_whole_picture as analyze  # this test is about v2

LOCKED = "6d21548"
WORKERS = 8
BD_VIDEOS = ROOT / "data" / "BD_RR"
BENCHMARK = {"MAE": 2.57, "sensitivity": 88.1, "specificity": 96.8}  # SIRGLab


def age_band(months):
    return "<2" if months < 2 else "2-11" if months < 12 else "12-59"


def air_jobs(split):
    return [{"dataset": "AIR", "video": path.split("AIR_400/")[1], "path": str(ROOT / path),
             "group": path.split("/")[-2], "age_months": AIR_AGE_MONTHS, "ref_bpm": float(ref),
             "ref_borderline": False, "mask": CLOCK_MASK, "labelled": breaths}
            for path, ref, breaths in load_truth(split)]


def bangladesh_jobs():
    files = {p.name.lower(): str(p) for p in BD_VIDEOS.rglob("*") if p.suffix.lower() == ".mp4"}
    table = pd.read_csv(EVAL / "bd_ground_truth.csv")
    return [{"dataset": "Bangladesh", "video": r.filename, "path": files[r.filename.lower()],
             "group": r.facility, "age_months": int(r.age_months), "ref_bpm": float(r.vep_rr),
             "ref_borderline": bool(r.borderline), "mask": None, "labelled": None}
            for r in table.itertuples()]


def run_job(job):
    cv2.setNumThreads(1)
    row = {k: job[k] for k in ("dataset", "video", "group", "age_months", "ref_bpm", "ref_borderline")}
    row["age_band"] = age_band(job["age_months"])
    row["truly_fast"] = is_fast(job["ref_bpm"], job["age_months"])
    try:
        result = analyze(job["path"], job["age_months"], mask=job["mask"])
    except Exception as error:  # an unreadable video is reported, not hidden, and cannot stop the run
        return {**row, "classification": INCONCLUSIVE, "reason_code": f"error: {type(error).__name__}"}
    for key in ("bpm", "bpm_peaks", "bpm_fft", "classification", "reason_code", "confidence", "clean_seconds"):
        row[key] = result[key]
    if job["labelled"] is not None:
        labelled = outside(job["labelled"], result["flagged_segments"])
        row.update(n_detected=len(result["breath_times"]), n_labelled=len(labelled),
                   n_matched=match_breaths(result["breath_times"], labelled))
    return row


def run(jobs, out):
    start, rows = time.time(), []
    with ProcessPoolExecutor(WORKERS) as pool:
        for i, row in enumerate(pool.map(run_job, jobs), 1):
            rows.append(row)
            if i % 20 == 0 or i == len(jobs):
                print(f"{i}/{len(jobs)} videos, {(time.time() - start) / 60:.1f} min", flush=True)
    table = pd.DataFrame(rows)
    table["abs_error"] = (table["bpm"].astype(float) - table["ref_bpm"]).abs()
    table["abs_error_all"] = (table["bpm_peaks"].astype(float) - table["ref_bpm"]).abs()
    table.to_csv(out, index=False, lineterminator="\n")


# ---- report ----

def percent(part, whole):
    return f"{100 * part / whole:.1f}%" if whole else "n/a"


def fraction(part, whole):
    return f"{percent(part, whole)} ({part}/{whole})" if whole else "n/a"


def wilson(part, whole, z=1.96):
    """95% confidence interval for a proportion, as text."""
    if not whole:
        return "n/a"
    p, d = part / whole, 1 + z * z / whole
    middle = (p + z * z / (2 * whole)) / d
    half = z * np.sqrt(p * (1 - p) / whole + z * z / (4 * whole * whole)) / d
    return f"{100 * (middle - half):.1f}-{100 * (middle + half):.1f}%"


def rates(table, borderline_flagged, answered_only):
    """(true positives, fast clips, true negatives, not-fast clips).

    Counting inconclusive clips, an INCONCLUSIVE is neither flagged nor cleared, so it
    lowers both sensitivity and specificity.
    """
    flagged = [FAST, BORDERLINE] if borderline_flagged else [FAST]
    cleared = [NOT_FAST] if borderline_flagged else [NOT_FAST, BORDERLINE]
    t = table[table["classification"] != INCONCLUSIVE] if answered_only else table
    fast, slow = t[t["truly_fast"]], t[~t["truly_fast"]]
    return (int(fast["classification"].isin(flagged).sum()), len(fast),
            int(slow["classification"].isin(cleared).sum()), len(slow))


def markdown(rows):
    head = list(rows[0])
    lines = ["| " + " | ".join(head) + " |", "|" + " --- |" * len(head)]
    return "\n".join(lines + ["| " + " | ".join(str(r[h]) for h in head) + " |" for r in rows])


def number(value):
    return "n/a" if pd.isna(value) else f"{value:.2f}"


def accuracy_row(name, t):
    given = t[t["classification"] != INCONCLUSIVE]
    n = len(given)
    return {"Group": name, "Videos": len(t), "Answered": n, "MAE (bpm)": number(given["abs_error"].mean()),
            "Within 2": percent((given["abs_error"] <= 2).sum(), n),
            "Within 5": percent((given["abs_error"] <= 5).sum(), n),
            "Inconclusive": percent(len(t) - n, len(t))}


def detection_row(name, t):
    count = lambda fast, label: int(((t["truly_fast"] == fast) & (t["classification"] == label)).sum())
    tp, fast, tn, slow = rates(t, True, True)
    tp_all, fast_all, tn_all, slow_all = rates(t, True, False)
    return {"Group": name, "Truly fast": fast_all, "Sensitivity, answered": fraction(tp, fast),
            "Sensitivity, all": fraction(tp_all, fast_all), "Specificity, answered": fraction(tn, slow),
            "Specificity, all": fraction(tn_all, slow_all),
            "Fast called NOT_FAST": count(True, NOT_FAST), "Not fast called FAST": count(False, FAST)}


def groups(table):
    air, bd = table[table["dataset"] == "AIR"], table[table["dataset"] == "Bangladesh"]
    out = [("AIR", air)] + [(f"AIR {k}", g) for k, g in air.groupby("group")]
    out += [("Bangladesh", bd), ("Bangladesh without borderline children", bd[~bd["ref_borderline"]]),
            ("Bangladesh borderline children only", bd[bd["ref_borderline"]])]
    out += [(k, g) for k, g in bd.groupby("group")]
    out += [(f"Age {b} months", bd[bd["age_band"] == b]) for b in ("<2", "2-11", "12-59")]
    return [(name, g) for name, g in out if len(g)], bd


def build_report(table):
    named, bd = groups(table)
    parts = ["## Counting accuracy\n\nMAE and \"within\" cover answered videos only.\n",
             markdown([accuracy_row(n, g) for n, g in named]),
             "\n## Fast-breathing detection\n\nBORDERLINE counts as flagged (the app asks for a recount). "
             "\"All\" also counts inconclusive videos, which are neither flagged nor cleared.\n",
             markdown([detection_row(n, g) for n, g in named])]
    for title, t in (("Bangladesh", bd), ("Bangladesh without borderline children", bd[~bd["ref_borderline"]])):
        rows = []
        for flagged in (True, False):
            for answered in (True, False):
                tp, fast, tn, slow = rates(t, flagged, answered)
                rows.append({"BORDERLINE counted as": "flagged" if flagged else "not flagged",
                             "Videos counted": "answered only" if answered else "all, with inconclusive",
                             "Sensitivity": fraction(tp, fast), "95% CI": wilson(tp, fast),
                             "Specificity": fraction(tn, slow), "95% CI ": wilson(tn, slow)})
        parts += [f"\n## {title}: every way of counting\n", markdown(rows)]
        counts = [{"Reference": "fast" if f else "not fast",
                   **{c: int(((t["truly_fast"] == f) & (t["classification"] == c)).sum())
                      for c in (FAST, BORDERLINE, NOT_FAST, INCONCLUSIVE)}} for f in (True, False)]
        parts += ["", markdown(counts)]
    reasons = pd.crosstab(table["dataset"], table["reason_code"]).reset_index()
    parts += ["\n## Why videos were inconclusive\n\n`ok` and `borderline` are answered videos.\n",
              markdown(reasons.to_dict("records"))]
    tp, fast, tn, slow = rates(bd, True, True)
    tp_all, fast_all, tn_all, slow_all = rates(bd, True, False)
    given = bd[bd["classification"] != INCONCLUSIVE]
    parts += ["\n## Next to the SIRGLab benchmark (Bangladesh)\n", markdown([
        {"Measure": "MAE (bpm)", "SIRGLab": BENCHMARK["MAE"], "GINO, answered": number(given["abs_error"].mean()),
         "GINO, all videos": number(bd["abs_error_all"].mean()) + " (raw estimates)"},
        {"Measure": "Sensitivity", "SIRGLab": f"{BENCHMARK['sensitivity']}%", "GINO, answered": percent(tp, fast),
         "GINO, all videos": percent(tp_all, fast_all)},
        {"Measure": "Specificity", "SIRGLab": f"{BENCHMARK['specificity']}%", "GINO, answered": percent(tn, slow),
         "GINO, all videos": percent(tn_all, slow_all)},
        {"Measure": "Videos answered", "SIRGLab": "not stated here", "GINO, answered": fraction(len(given), len(bd)),
         "GINO, all videos": "100%"},
        {"Measure": "Trained on this data", "SIRGLab": "yes", "GINO, answered": "no", "GINO, all videos": "no"}])]
    return "\n".join(parts) + "\n"


def core_is_locked():
    same = subprocess.run(["git", "diff", "--quiet", LOCKED, "--", "core"], cwd=ROOT).returncode == 0
    extra = subprocess.run(["git", "ls-files", "--others", "--exclude-standard", "core"],
                           cwd=ROOT, capture_output=True, text=True).stdout.strip()
    return same and not extra


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--yes-run-once", action="store_true")
    mode.add_argument("--report", action="store_true")
    mode.add_argument("--rehearse", metavar="DIR")
    args = parser.parse_args()
    folder = Path(args.rehearse) if args.rehearse else EVAL
    results, tables = folder / "results_final.csv", folder / "summary_final_tables.md"

    if not args.report:
        if not core_is_locked():
            sys.exit(f"core/ differs from {LOCKED}; the final test must use the locked counter.")
        if args.yes_run_once and results.exists():
            sys.exit("results_final.csv exists: the final test has already been run.")
        jobs = air_jobs("tune")[::15] if args.rehearse else air_jobs("final") + bangladesh_jobs()
        run(jobs, results)
    tables.write_text(build_report(pd.read_csv(results)), encoding="utf-8", newline="\n")
    print(f"Saved {results} and {tables}")


if __name__ == "__main__":
    main()
