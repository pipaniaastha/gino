"""Adjust only the band limits, on the "tune" split, using the sped-up clips.

Run after tune.py when FAST sensitivity on sped-up (synthetic) clips is below 90% or
normal-speed clips give false alarms. Every other setting stays as locked.

Rule, fixed in advance: keep within tune.py's limits on inconclusive videos and answered
noise; then fewest false alarms at normal speed, highest sensitivity, lowest MAE.

Uses the plain cut-off, without the BORDERLINE zone that was added afterwards.

Usage: python eval/tune_band.py
"""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import partial
from itertools import product

import pandas as pd

from common import AIR_AGE_MONTHS, EVAL, load_motion, load_truth, score, summarise
from core.analyze import INCONCLUSIVE, Settings, analyze_motion, is_fast
from speedup_test import AGES, MIN_CLEAN_SECONDS, SPEEDS
from tune import MAX_INCONCLUSIVE, MAX_NOISE_ANSWERED, noise_motions

OPTIONS = [replace(Settings(), band_low=low, band_scale=scale)
           for low, scale in product((0.15, 0.20, 0.25), (1.0, 1.15, 1.3))]


def score_video(item):
    path, ref, breaths = item
    rows = []
    for speed in SPEEDS:
        motion = load_motion(path, speed)
        for (i, s), age in product(enumerate(OPTIONS), AGES):
            result, _ = analyze_motion(motion, age, MIN_CLEAN_SECONDS / speed, s)
            rows.append({"option": i, "speed": speed, "age": age,
                         "truly_fast": is_fast(ref * speed, age),
                         "called_fast": result["bpm"] is not None and is_fast(result["bpm"], age),
                         **score(result, ref * speed, [t / speed for t in breaths])})
    return rows


def noise_answered(settings, noise):
    return sum(analyze_motion(m, AIR_AGE_MONTHS, settings=settings)[0]["bpm"] is not None
               for m in noise) / len(noise) * 100


def main():
    truth = load_truth("tune")
    noise = noise_motions(100, load_motion(truth[0][0]).usable)
    with ProcessPoolExecutor(8) as pool:
        rows = pd.DataFrame([r for video in pool.map(score_video, truth) for r in video])
        answered = list(pool.map(partial(noise_answered, noise=noise), OPTIONS))
    out = []
    for i, s in enumerate(OPTIONS):
        r = rows[rows["option"] == i]
        normal, sped = r[r["speed"] == 1], r[r["speed"] > 1]
        fast = sped[sped["truly_fast"] & (sped["classification"] != INCONCLUSIVE)]
        found = int(fast["called_fast"].sum())
        stats = summarise(normal[normal["age"] == AIR_AGE_MONTHS])
        out.append({
            "band_low": s.band_low, "band_scale": s.band_scale,
            "fast_found": found, "fast_answered": len(fast),
            "fast_total": int(sped["truly_fast"].sum()),
            "sensitivity_%": round(100 * found / len(fast), 1),
            "false_fast_1x": int((~normal["truly_fast"] & normal["called_fast"]).sum()),
            "false_fast_sped": int((~sped["truly_fast"] & sped["called_fast"]).sum()),
            "MAE": stats["MAE"], "inconclusive_%": stats["inconclusive_%"],
            "noise_answered_%": answered[i]})
    table = pd.DataFrame(out)
    table.to_csv(EVAL / "tuning_band.csv", index=False, lineterminator="\n")
    print(table.to_string(index=False))
    allowed = table[(table["inconclusive_%"] <= MAX_INCONCLUSIVE)
                    & (table["noise_answered_%"] <= MAX_NOISE_ANSWERED)]
    best = allowed.sort_values(["false_fast_1x", "sensitivity_%", "MAE"],
                               ascending=[True, False, True], kind="stable").iloc[0]
    print("\nChosen:\n" + best.to_string())


if __name__ == "__main__":
    main()
