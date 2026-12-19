"""v2 and v3 once on the synthetic stress set (docs/stress_set.md), as an extra unseen test.

Usage:
    python eval/stress_test.py --yes-run-once   refuses a second run and uncommitted changes
    python eval/stress_test.py --report         print the tables again
"""
import argparse
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import cv2
import pandas as pd

from common import EVAL, ROOT
from core.analyze import (BORDERLINE, FAST, INCONCLUSIVE, NOT_FAST, analyze, analyze_whole_picture, fast_cutoff,
                          is_fast)
from final_test import fraction, markdown, number, percent

CLIPS, OUT = ROOT / "data" / "stress", EVAL / "results_stress.csv"
CHALLENGES = ("none", "distractor", "sway", "flicker", "occlusion", "clock")


def run_clip(row):
    cv2.setNumThreads(1)
    out = {k: row[k] for k in ("filename", "rate", "age_months", "challenges", "chest_in_guide",
                               "distractor_kind", "distractor_rate")}
    out["truly_fast"] = is_fast(row["rate"], row["age_months"])
    for version, count in (("v2", analyze_whole_picture), ("v3", analyze)):
        try:
            result = count(CLIPS / row["filename"], row["age_months"])
        except Exception as error:  # reported, not hidden
            result = {"bpm": None, "bpm_peaks": None, "classification": INCONCLUSIVE,
                      "reason_code": f"error: {type(error).__name__}"}
        out |= {f"{version}_{k}": result[k] for k in ("bpm", "bpm_peaks", "classification", "reason_code")}
    return out


def line(name, version, t):
    label, fast = t[f"{version}_classification"], t["truly_fast"]
    error = (t[f"{version}_bpm"].astype(float) - t["rate"]).abs()
    given = label != INCONCLUSIVE
    flagged = label.isin([FAST, BORDERLINE])
    return {"Clips": f"{name} ({len(t)})", "Version": version,
            "Fast called NOT_FAST": f"{(fast & (label == NOT_FAST)).sum()} of {fast.sum()}",
            "Fast flagged": fraction((fast & flagged).sum(), fast.sum()),
            "Not fast called FAST": f"{(~fast & (label == FAST)).sum()} of {(~fast).sum()}",
            "No answer": percent((~given).sum(), len(t)), "Average error": number(error.mean()),
            "Within 2, of answered": fraction((error <= 2).sum(), given.sum()),
            "More than 5 off": int((error > 5).sum())}


def report(t):
    kinds = t["challenges"].str.split(r"[^a-z]+", regex=True)
    has = {c: kinds.map(lambda k, c=c: c in k) for c in CHALLENGES}
    alone = {c: has[c] & (kinds.map(len) == 1) for c in CHALLENGES[1:]}
    table = lambda rows: markdown([line(name, v, t[r]) for name, r in rows if r.any() for v in ("v2", "v3")])
    print("## Everything, and by position of the chest\n\n" + table([
        ("All", has["none"] | True), ("Chest inside the guide box", t["chest_in_guide"] == 1),
        ("Chest crossing its edge", t["chest_in_guide"] == 0)]))
    print("\n## Per challenge\n\nA clip with several challenges counts in each of them.\n\n" + table(list(has.items())))
    print("\n## Clips with one challenge only\n\n" + table(list(alone.items())))
    print("\n## Kinds of distractor\n\n" + table(
        [(k, t["distractor_kind"] == k) for k in sorted(t["distractor_kind"].dropna().unique())]))
    near = (t["rate"] - t["age_months"].map(fast_cutoff)).abs() <= 2
    print(f"\n{near.sum()} clips are within 2 of the cut-off.\n")
    for version in ("v2", "v3"):
        print(markdown([{"Version": version, "Truth": "fast" if f else "not fast", **{
            c: int(((t["truly_fast"] == f) & (t[f"{version}_classification"] == c)).sum())
            for c in (FAST, BORDERLINE, NOT_FAST, INCONCLUSIVE)}} for f in (True, False)]) + "\n")
        print(markdown([t[f"{version}_reason_code"].value_counts().to_dict()]) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--yes-run-once", action="store_true")
    mode.add_argument("--report", action="store_true")
    if parser.parse_args().yes_run_once:
        if OUT.exists():
            sys.exit(f"{OUT.name} exists: the stress test has already been run.")
        changed = subprocess.run(["git", "status", "--porcelain", "--", "core", "eval/stress_test.py"], cwd=ROOT,
                                 capture_output=True, text=True, check=True).stdout.strip()
        if changed:
            sys.exit("Commit core/ and eval/stress_test.py first.")
        rows = pd.read_csv(EVAL / "stress_labels.csv", keep_default_na=False,
                           na_values={"distractor_kind": "", "distractor_rate": ""}).to_dict("records")
        with ProcessPoolExecutor(8) as pool:
            pd.DataFrame(pool.map(run_clip, rows)).to_csv(OUT, index=False, lineterminator="\n")
    report(pd.read_csv(OUT))


if __name__ == "__main__":
    main()
