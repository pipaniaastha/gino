"""Breathing rates in every downloaded label file, including subjects without videos.

Reads labels only, so it does not spend the one allowed run on the "final" split.

Usage: python eval/label_scan.py
"""
import pandas as pd

from ground_truth import breath_times, breaths_per_minute, load_label
from list_videos import DATA, ROOT, load_splits, split_for

FAST_FROM = 40  # lowest cut-off in CLAUDE.md


def main():
    splits = load_splits()
    rows = []
    for path in sorted(DATA.glob("S*/out/*.hdf5")):
        label = load_label(path)
        subject = path.parts[-3]
        rows.append({"subject": subject, "split": split_for(subject, splits), "video": path.stem,
                     "bpm": breaths_per_minute(len(breath_times(label)), len(label))})
    groups = pd.DataFrame(rows).groupby(["subject", "split"])["bpm"]
    table = groups.agg(labels="count", min="min", median="median", max="max")
    table[f"n_at_least_{FAST_FROM}"] = groups.agg(lambda b: int((b >= FAST_FROM).sum()))
    table = table.round(1).reset_index()
    table.to_csv(ROOT / "eval" / "label_scan.csv", index=False, lineterminator="\n")
    print(table.to_string(index=False))


if __name__ == "__main__":
    main()
