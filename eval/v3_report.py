"""Tables for eval/summary_v3.md: v2 next to v3, from saved results only.

Usage: python eval/v3_report.py      prints Markdown
"""
import pandas as pd

from common import EVAL
from core.analyze import BORDERLINE, FAST, INCONCLUSIVE, NOT_FAST
from final_test import fraction, markdown, number, percent, rates, wilson
from v3_test import HELD_OUT

MISSED_V2, SPECIFICITY_V2 = 10, (61, 62)  # ICMH, from summary_final.md


def load():
    """(v2, v3) Bangladesh results with the same 332 videos in the same order."""
    v2 = pd.read_csv(EVAL / "results_final.csv")
    v3 = pd.concat([pd.read_csv(EVAL / f"results_v3_{part}.csv") for part in ("dev", "icmh")])
    v2, v3 = (t[t["dataset"] == "Bangladesh"].set_index("video", drop=False).sort_index() for t in (v2, v3))
    assert list(v2.index) == list(v3.index)
    for t in (v2, v3):
        t["abs_error"] = (t["bpm"].astype(float) - t["ref_bpm"]).abs()
    return v2, v3


def groups(t):
    return [("**ICMH (held out)**", t["group"] == HELD_OUT),
            ("Community Clinic (development)", t["group"] == "Community Clinic"),
            ("Upazila Health Complex (development)", t["group"] == "Upazila Health Complex"),
            ("All 332 (mixed, not a fair test of v3)", t["group"] != "")]


def detection(name, version, t):
    fast = t[t["truly_fast"]]
    tp, n_fast, tn, n_slow = rates(t, True, True)
    tp_all, fast_all, tn_all, slow_all = rates(t, True, False)
    return {"Videos": name, "Version": version,
            "Fast called NOT_FAST": f"{(fast['classification'] == NOT_FAST).sum()} of {len(fast)}",
            "Sensitivity, answered": fraction(tp, n_fast), "Sensitivity, all": fraction(tp_all, fast_all),
            "Specificity, answered": fraction(tn, n_slow), "Specificity, all": fraction(tn_all, slow_all),
            "Not fast called FAST": int((~t["truly_fast"] & (t["classification"] == FAST)).sum())}


def accuracy(name, version, t):
    given = t[t["classification"] != INCONCLUSIVE]
    return {"Videos": name, "Version": version, "Answered": f"{len(given)} of {len(t)}",
            "Inconclusive": percent(len(t) - len(given), len(t)), "Average error": number(given["abs_error"].mean()),
            "Median error": number(given["abs_error"].median()),
            "Within 2": percent((given["abs_error"] <= 2).sum(), len(given)),
            "Within 5": percent((given["abs_error"] <= 5).sum(), len(given))}


def counts(version, t):
    return [{"Version": version, "Reference": "fast" if fast else "not fast",
             **{c: int(((t["truly_fast"] == fast) & (t["classification"] == c)).sum())
                for c in (FAST, BORDERLINE, NOT_FAST, INCONCLUSIVE)}} for fast in (True, False)]


def main():
    v2, v3 = load()
    pairs = [(name, version, t[rows]) for name, rows in groups(v2) for version, t in (("v2", v2), ("v3", v3))]
    held = v3[v3["group"] == HELD_OUT]
    print("### Fast-breathing detection\n\n" + markdown([detection(*p) for p in pairs]))
    print("\n### Counting accuracy (answered videos)\n\n" + markdown([accuracy(*p) for p in pairs]))
    print("\n### ICMH, every result\n\n" + markdown(counts("v2", v2[v2["group"] == HELD_OUT]) + counts("v3", held)))
    rows = []
    for version, t in (("v2", v2[v2["group"] == HELD_OUT]), ("v3", held)):
        for flagged in (True, False):
            for answered in (True, False):
                tp, fast, tn, slow = rates(t, flagged, answered)
                rows.append({"Version": version, "BORDERLINE": "flagged" if flagged else "not flagged",
                             "Videos": "answered" if answered else "all", "Sensitivity": fraction(tp, fast),
                             "95% CI": wilson(tp, fast), "Specificity": fraction(tn, slow), "95% CI ": wilson(tn, slow)})
    print("\n### ICMH, every way of counting\n\n" + markdown(rows))

    missed = int((held["truly_fast"] & (held["classification"] == NOT_FAST)).sum())
    _, _, tn, slow = rates(held, True, True)
    fewer, not_worse = missed < MISSED_V2, tn / slow >= SPECIFICITY_V2[0] / SPECIFICITY_V2[1]
    print(f"\nRule 1, fewer misses: {missed} < {MISSED_V2}: {fewer}")
    print(f"Rule 2, specificity: {fraction(tn, slow)} >= {fraction(*SPECIFICITY_V2)}: {not_worse}")
    print(f"Adopt by the pre-set rule: {fewer and not_worse}. Overruled, see summary_v3.md")


if __name__ == "__main__":
    main()
