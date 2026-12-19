"""Evaluate the breath counter against the AIR labels, by split.

Usage:
    python eval/evaluate.py                                   tune
    python eval/evaluate.py --split final --yes-run-final    once, at the very end
"""
import argparse

import pandas as pd

from common import (AIR_AGE_MONTHS, EVAL, load_motions, load_truth, odd_labels, score, summarise,
                    summarise_by_subject)
from core.analyze import Settings, analyze_motion
from debug_plot import save_debug_plot


def evaluate(split, plots=True):
    truth = load_truth(split)
    if not truth:
        raise SystemExit(f"No labelled videos in split '{split}'. Run eval/ground_truth.py first.")
    motions = load_motions([path for path, _, _ in truth])
    odd = odd_labels()
    rows = []
    for motion, (path, ref, breaths) in zip(motions, truth):
        result, debug = analyze_motion(motion, AIR_AGE_MONTHS, settings=Settings())
        rows.append({"video_path": path, "odd_label": path in odd,
                     **score(result, ref, breaths),
                     "quality": round(debug["quality"], 3) if debug else None})
        if plots:
            save_debug_plot(path, result, debug, breaths, ref)
    return pd.DataFrame(rows)


def summary_rows(split, table):
    odd = table[table["odd_label"]]
    parts = [("all", table), ("without odd labels", table[~table["odd_label"]]), ("odd labels only", odd)]
    return [{"split": split, "subset": name, **summarise(part)} for name, part in parts if len(part)]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--split", choices=["tune", "final"], default="tune")
    parser.add_argument("--yes-run-final", action="store_true")
    parser.add_argument("--no-plots", action="store_true")
    args = parser.parse_args()
    if args.split == "final" and not args.yes_run_final:
        parser.error("the final split may be run only once; add --yes-run-final to confirm")

    for split in [args.split]:
        table = evaluate(split, plots=not args.no_plots)
        table.to_csv(EVAL / f"results_{split}.csv", index=False, lineterminator="\n")
        summary = pd.DataFrame(summary_rows(split, table))
        summary.to_csv(EVAL / f"summary_{split}.csv", index=False, lineterminator="\n")
        subjects = summarise_by_subject(table)
        subjects.to_csv(EVAL / f"summary_{split}_by_subject.csv", index=False, lineterminator="\n")
        print(subjects.to_string(index=False), "\n")
        print(summary.to_string(index=False))
        print("\nOdd-label videos:")
        columns = ["video_path", "ref_bpm", "bpm_peaks", "bpm_fft", "classification", "reason_code"]
        print(table.loc[table["odd_label"], columns].to_string(index=False), "\n")


if __name__ == "__main__":
    main()
