"""SYNTHETIC fast-breathing test: real clips played back 1.5x and 2x faster.

Speeded-up clips are not recordings of children who breathe fast. Keeping every 2nd frame (or 2
of every 3) and still calling it 10 fps multiplies the labelled rate by the speed.

The clips are shorter than 60 s, so the 40 s clean-signal minimum is scaled to 20 s at
2x and 26.7 s at 1.5x. This is for this test only; analyze() keeps 40 s by default.

Clips at normal speed (1x, real) are included to count false alarms. Tune split only.

Usage: python eval/speedup_test.py
"""
import pandas as pd

from common import EVAL, load_motions, load_truth, score, summarise
from core.analyze import (BORDERLINE, FAST, INCONCLUSIVE, NOT_FAST, Settings, analyze_motion,
                          is_fast)

SPEEDS = (1.0, 1.5, 2.0)
AGES = (6, 18)  # cut-offs 50 and 40
MIN_CLEAN_SECONDS = 40


def run(split, speed):
    truth = load_truth(split)
    motions = load_motions([path for path, _, _ in truth], speed)
    rows = []
    for motion, (path, ref, breaths) in zip(motions, truth):
        for age in AGES:
            result, _ = analyze_motion(motion, age, MIN_CLEAN_SECONDS / speed, Settings())
            rows.append({"synthetic": speed != 1, "split": split, "video_path": path, "speed": speed,
                         "age_months": age, "truly_fast": is_fast(ref * speed, age),
                         **score(result, ref * speed, [t / speed for t in breaths])})
    return rows


def summarise_classes(group):
    """BORDERLINE asks for a recount, so a fast breather who gets it is not missed."""
    stats = summarise(group)
    fast, slow = group[group["truly_fast"]], group[~group["truly_fast"]]
    count = lambda g, name: int((g["classification"] == name).sum())
    found, recount, missed = count(fast, FAST), count(fast, BORDERLINE), count(fast, NOT_FAST)
    answered = found + recount + missed
    percent = lambda part, whole: round(100 * part / whole, 1) if whole else None
    return {
        "clips": len(group), "MAE": stats["MAE"], "inconclusive": count(group, INCONCLUSIVE),
        "borderline": count(group, BORDERLINE), "truly_fast": len(fast), "fast_found": found,
        "fast_recount": recount, "fast_missed": missed, "fast_inconclusive": count(fast, INCONCLUSIVE),
        "sensitivity_%": percent(found + recount, answered),
        "flagged_of_all_fast_%": percent(found + recount, len(fast)),
        "false_fast": count(slow, FAST), "slow_recount": count(slow, BORDERLINE)}


def main():
    rows = pd.DataFrame([r for s in SPEEDS for r in run("tune", s)])
    rows.to_csv(EVAL / "results_speedup_synthetic.csv", index=False, lineterminator="\n")
    keys = ["split", "speed", "age_months"]
    summary = pd.DataFrame([{**dict(zip(keys, k)), **summarise_classes(g)}
                            for k, g in rows.groupby(keys, sort=False)]
                           + [{"split": "tune", "speed": "1.5+2", "age_months": "both",
                               **summarise_classes(rows[rows["speed"] > 1])}])
    summary.to_csv(EVAL / "summary_speedup_synthetic.csv", index=False, lineterminator="\n")
    by_subject = pd.DataFrame([{**dict(zip(["speed", "age_months", "subject"], k)), **summarise_classes(g)}
                               for k, g in rows.groupby(
                                   ["speed", "age_months", rows["video_path"].str.split("/").str[-2]])])
    by_subject.to_csv(EVAL / "summary_speedup_synthetic_by_subject.csv", index=False, lineterminator="\n")
    print("SYNTHETIC speed-up test (1x rows are real clips)\n" + summary.to_string(index=False))


if __name__ == "__main__":
    main()
