"""Choose settings using the "tune" split only. Never reads "final".

Usage: python eval/tune.py
"""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import partial
from itertools import product

import numpy as np
import pandas as pd
from scipy.ndimage import gaussian_filter

from common import (AIR_AGE_MONTHS, EVAL, GRIDS, load_motion, load_motions, load_truth, score, summarise,
                    summarise_by_subject)
from core.analyze import Settings, analyze_motion
from core.motion import Motion

MAX_INCONCLUSIVE = 25  # % of tune videos
MAX_NOISE_ANSWERED = 5  # % of pure-noise clips that may get an answer
START = Settings(grid=16, top_cells=0.10, band_scale=1.0, max_disagreement=3.0, min_quality=0.0,
                 band_low=0.15)
OPEN = replace(START, max_disagreement=1000.0)
FINALISTS = 6


def score_with(motion, ref, breaths, settings):
    """One row, with the clip's quality added so that gates can be applied afterwards."""
    result, debug = analyze_motion(motion, AIR_AGE_MONTHS, settings=settings)
    return {**score(result, ref, breaths), "quality": debug["quality"] if debug else 0}


def score_video(item, settings_list):
    path, ref, breaths = item
    motion = load_motion(path)
    return [{"video_path": path, **score_with(motion, ref, breaths, s)} for s in settings_list]


def run_all(pool, truth, settings_list):
    """Rows for every video, per settings."""
    per_video = pool.map(partial(score_video, settings_list=settings_list), truth)
    return [list(rows) for rows in zip(*per_video)]


def apply_gates(rows, max_disagreement, min_quality):
    """Same rule as analyze_motion, applied to rows scored with the gates open."""
    out = []
    for row in rows:
        ok = (row["classification"] != "INCONCLUSIVE" and row["quality"] >= min_quality
              and abs(row["bpm_peaks"] - row["bpm_fft"]) <= max_disagreement)
        out.append(row if ok else {**row, "classification": "INCONCLUSIVE"})
    return out


def noise_motions(n, usable, seed=0):
    """Clips with no breathing at all: random motion, half of it smooth across cells."""
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        noise = rng.standard_t(3, (599, 24, 24, 2)) * 0.01
        if i % 2:
            noise = gaussian_filter(noise, (0, 0.7, 0.7, 0))
        out.append(Motion({g: noise[:, :g, :g] for g in GRIDS}, usable, 10.0, 600, 100.0))
    return out


def main():
    truth = load_truth("tune")
    load_motions([path for path, _, _ in truth])  # fill the cache
    with ProcessPoolExecutor(8) as pool:
        tune(pool, truth)


def tune(pool, truth):
    # Step 1: signal settings, by error on every video (no credit for skipping hard ones).
    # Narrower bands are not tried: these slow breathers cannot show the harm that would
    # do to very fast ones.
    options = [replace(OPEN, grid=grid, top_cells=top, band_scale=band)
               for grid, top, band in product((8, 16, 24), (0.01, 0.02, 0.05, 0.10), (1.0, 1.15))
               if top == 0.01 or max(3, round(top * grid * grid)) > 3]  # skip duplicates
    signal = [{"grid": s.grid, "top_cells": s.top_cells, "band_scale": s.band_scale,
               "MAE_all": summarise(rows)["MAE_all"], "rows": rows, "settings": s}
              for s, rows in zip(options, run_all(pool, truth, options))]
    signal.sort(key=lambda r: r["MAE_all"])
    table = pd.DataFrame(signal).drop(columns=["rows", "settings"])
    table.to_csv(EVAL / "tuning_signal.csv", index=False, lineterminator="\n")
    print("Step 1, signal settings on tune:\n" + table.to_string(index=False))

    # Step 2: for the leading candidates, when to say INCONCLUSIVE. Lowest error on
    # answered videos, within the limits on inconclusive videos and answered noise.
    noise = noise_motions(100, load_motion(truth[0][0]).usable)
    gates = []
    for candidate in signal[:FINALISTS]:
        noise_rows = [score_with(m, 0, [], candidate["settings"]) for m in noise]
        for gap, quality in product((2.0, 3.0, 4.0, 5.0), (0.0, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55)):
            gates.append({
                **{k: candidate[k] for k in ("grid", "top_cells", "band_scale")},
                "max_disagreement": gap, "min_quality": quality,
                "noise_answered_%": 100 - summarise(apply_gates(noise_rows, gap, quality))["inconclusive_%"],
                **summarise(apply_gates(candidate["rows"], gap, quality))})
    gates = pd.DataFrame(gates)
    gates.to_csv(EVAL / "tuning_gates.csv", index=False, lineterminator="\n")
    allowed = gates[(gates["inconclusive_%"] <= MAX_INCONCLUSIVE)
                    & (gates["noise_answered_%"] <= MAX_NOISE_ANSWERED)]
    if allowed.empty:
        raise SystemExit("No gate meets both limits.")
    allowed = allowed.sort_values(["MAE", "inconclusive_%"], kind="stable")
    print("\nStep 2, best gates within the limits:\n" + allowed.head(10).to_string(index=False))
    best = allowed.iloc[0]
    chosen = Settings(**{k: (int if k == "grid" else float)(best[k]) for k in
                         ("grid", "top_cells", "band_scale", "max_disagreement", "min_quality")},
                      band_low=START.band_low)

    before, after = (pd.DataFrame(rows) for rows in run_all(pool, truth, [START, chosen]))
    table = pd.concat([summarise_by_subject(rows).assign(settings=name)
                       for name, rows in (("before", before), ("after", after))])
    table = table[["settings", *table.columns.drop("settings")]]
    table.to_csv(EVAL / "tuning_before_after.csv", index=False, lineterminator="\n")
    print("\nTune split, before and after:\n" + table.to_string(index=False))
    print(f"\nChosen: {chosen}")
    if chosen != Settings():
        print("Copy these values into the Settings defaults in core/analyze.py.")


if __name__ == "__main__":
    main()
