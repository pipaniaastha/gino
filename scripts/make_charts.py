"""Draw the result charts for the README and the video. Reads only saved results.

Usage: python scripts/make_charts.py        writes docs/img/*.png
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
EVAL, OUT = ROOT / "eval", ROOT / "docs" / "img"
BLUE, ORANGE, GREY = "#257de0", "#f47230", "#b9bec5"
INK, SOFT, GRID = "#191919", "#666666", "#e6e6e6"
ICMH = "Institute of Child & Mother Health"
FACILITIES = {ICMH: "ICMH hospital\n(held out)", "Community Clinic": "Community Clinic\n(development)",
              "Upazila Health Complex": "Upazila HC\n(development)"}
SIRGLAB = {"Sensitivity": 88.1, "Specificity": 96.8, "MAE": 2.57}  # published, as given to us


def new_chart(title, subtitle, columns=1):
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 17,
                         "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": INK})
    figure, axes = plt.subplots(1, columns, figsize=(16, 9), dpi=120,
                                gridspec_kw={"width_ratios": [2, 1][:columns]})
    figure.subplots_adjust(left=0.2, right=0.95, top=0.74, bottom=0.14, wspace=0.35)
    figure.text(0.04, 0.925, title, fontsize=30, fontweight="bold", va="center")
    figure.text(0.04, 0.855, subtitle, fontsize=18, color=SOFT, va="center")
    for ax in figure.axes:
        ax.spines[["top", "right", "bottom", "left"]].set_visible(False)
        ax.grid(axis="x", color=GRID, linewidth=1)
        ax.set_axisbelow(True)
        ax.tick_params(length=0)
    return figure, axes


def save(figure, name, note):
    figure.text(0.04, 0.035, note, fontsize=14, color=SOFT, va="center")
    OUT.mkdir(parents=True, exist_ok=True)
    figure.savefig(OUT / name, facecolor="white")
    plt.close(figure)


def label_bar(ax, x, y, text, **style):
    ax.annotate(text, (x, y), xytext=(8, 0), textcoords="offset points", va="center", fontweight="bold", **style)


def air_error(final):
    tuned = pd.read_csv(EVAL / "summary_tune_by_subject.csv").set_index("subject")
    rows = [(s, tuned.loc[s, "MAE"], tuned.loc[s, "inconclusive_%"], BLUE) for s in sorted(tuned.index) if s[0] == "S"]
    for subject, t in final[final["dataset"] == "AIR"].groupby("group"):
        rows.append((subject, t["abs_error"].mean(), 100 * t["bpm"].isna().mean(), ORANGE))
    figure, ax = new_chart("Sleeping infants: usually within about one breath",
                           "First version (v2). Average error in breaths per minute for each AIR-400 baby, answered videos only")
    for y, (_, error, _, colour) in enumerate(rows):
        ax.barh(y, error, 0.6, color=colour)
        label_bar(ax, error, y, f"{error:.1f}")
    ax.set_yticks(range(len(rows)), [f"{s}  ({100 - skipped:.0f}% answered)" for s, _, skipped, _ in rows])
    ax.invert_yaxis()
    ax.set_xlabel("Average error (breaths per minute)")
    ax.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in (BLUE, ORANGE)],
              ["Used for tuning (S01–S08)", "Held out (S09–S10)"], frameon=False, ncols=2,
              loc="lower left", bbox_to_anchor=(0, 1.0))
    save(figure, "air_error.png", "S03 answered only 2 of 10 videos. These babies sleep under a fixed camera "
         "and none breathe fast.")


def facility_rows(v2, v3):
    """(label, version, rows) for v2 and v3 at each facility, the held-out one first."""
    return [(name, version, t[t["group"] == facility]) for facility, name in FACILITIES.items()
            for version, t in (("v2", v2), ("v3", v3))]


def facility_axis(ax, rows):
    places = [y + 0.5 * (y // 2) for y in range(len(rows))]
    ax.set_yticks(places, [version for _, version, _ in rows])
    for i in range(0, len(rows), 2):
        ax.text(-0.05, (places[i] + places[i + 1]) / 2, rows[i][0], transform=ax.get_yaxis_transform(),
                ha="right", va="center")
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    return places


def flagged(v2, v3):
    rows = facility_rows(v2, v3)
    figure, ax = new_chart("Counting only the chest misses far fewer fast breathers",
                           "What GINO said about children who really were breathing fast. v3 is the current version.")
    kinds = [("Flagged (FAST or count again)", ("FAST", "BORDERLINE"), BLUE, "white"),
             ("No answer (INCONCLUSIVE)", ("INCONCLUSIVE",), GREY, INK),
             ("Missed (NOT FAST)", ("NOT_FAST",), ORANGE, INK)]
    for y, (_, _, t) in zip(facility_axis(ax, rows), rows):
        fast, left = t[t["truly_fast"]], 0
        for _, names, colour, ink in kinds:
            n = int(fast["classification"].isin(names).sum())
            share = 100 * n / len(fast)
            ax.barh(y, share, 0.7, left=left, color=colour, edgecolor="white", linewidth=2)
            if n:
                ax.text(left + share / 2, y, str(n), ha="center", va="center", color=ink, fontweight="bold")
            left += share
    ax.set_xlabel("Share of fast-breathing children (%). Numbers are children.")
    ax.legend([plt.Rectangle((0, 0), 1, 1, color=k[2]) for k in kinds], [k[0] for k in kinds],
              frameon=False, ncols=3, loc="lower left", bbox_to_anchor=(-0.1, 1.0))
    save(figure, "bangladesh_flagged.png", "Bangladesh, 84 fast-breathing children. Only the held-out hospital is a fair "
         "test of v3. NOT FAST is never shown as reassurance.")


def inconclusive(v2, v3):
    rows = facility_rows(v2, v3)
    figure, ax = new_chart("Fewer videos go unanswered, but still one in three at the hospital",
                           "Share of videos that came back INCONCLUSIVE. v3 is the current version.")
    for y, (_, version, t) in zip(facility_axis(ax, rows), rows):
        share = 100 * (t["classification"] == "INCONCLUSIVE").mean()
        ax.barh(y, share, 0.7, color=BLUE if version == "v3" else GREY)
        label_bar(ax, share, y, f"{share:.0f}%")
    ax.set_xlabel("Videos with no answer (%)")
    save(figure, "bangladesh_inconclusive.png", "Bangladesh, 332 videos. Filmed for another study, "
         "without GINO's on-screen guide.")


def scores(t):
    given = t[t["classification"] != "INCONCLUSIVE"]
    flag = given["classification"].isin(["FAST", "BORDERLINE"])
    error = (given["bpm"].astype(float) - given["ref_bpm"]).abs().mean()
    return {"Sensitivity": 100 * flag[given["truly_fast"]].mean(),
            "Specificity": 100 * (~flag)[~given["truly_fast"]].mean(), "MAE": error}


def benchmark(v2, v3):
    versions = [("GINO v2", scores(v2[v2["group"] == ICMH]), ORANGE),
                ("GINO v3 (current)", scores(v3[v3["group"] == ICMH]), BLUE),
                ("SIRGLab, published", SIRGLAB, GREY)]
    figure, (left, right) = new_chart("Closer to a model that was trained on this data",
                                      "GINO: the 137 videos of the held-out hospital, answered ones only. SIRGLab: its published figures.", 2)
    for ax, names in ((left, ("Sensitivity", "Specificity")), (right, ("MAE",))):
        for y, name in enumerate(names):
            for shift, (_, values, colour) in zip((-0.27, 0, 0.27), versions):
                ax.barh(y + shift, values[name], 0.24, color=colour)
                label_bar(ax, values[name], y + shift, f"{values[name]:.1f}" + ("" if name == "MAE" else "%"))
        ax.set_yticks(range(len(names)), ["Average\nerror"] if names == ("MAE",) else names)
        ax.invert_yaxis()
    left.set_xlim(0, 115)
    left.set_xticks(range(0, 101, 25))
    left.set_xlabel("% of children, higher is better")
    right.set_xlim(0, 11)
    right.set_xlabel("Breaths per minute, lower is better")
    left.legend([plt.Rectangle((0, 0), 1, 1, color=v[2]) for v in versions], [v[0] for v in versions],
                frameon=False, ncols=3, loc="lower left", bbox_to_anchor=(-0.2, 1.0))
    save(figure, "benchmark.png", "Different videos, so a guide only. Counting unanswered videos too, GINO's sensitivity "
         "there is 17% (v2) and 38% (v3).")


def main():
    final = pd.read_csv(EVAL / "results_final.csv")
    v3 = pd.concat([pd.read_csv(EVAL / f"results_v3_{part}.csv") for part in ("dev", "icmh")])
    v2, v3 = (t[t["dataset"] == "Bangladesh"] for t in (final, v3))
    air_error(final)
    for draw in (flagged, inconclusive, benchmark):
        draw(v2, v3)
    print(f"Saved 4 charts to {OUT}")


if __name__ == "__main__":
    main()
