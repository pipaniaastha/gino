"""Shared helpers for evaluation: cached motion, breath matching and metrics."""
import hashlib
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core import motion as motion_module  # noqa: E402
from core.motion import Motion, extract_motion, read_frames  # noqa: E402

EVAL = ROOT / "eval"
CACHE = ROOT / "data" / "cache"
GRIDS = (8, 16, 24)
# AIR videos carry a date and clock in the top-left corner (x, y, w, h as fractions).
CLOCK_MASK = [(0.0, 0.03, 0.28, 0.07)]
AIR_AGE_MONTHS = 6  # AIR gives no ages; all subjects are infants
TOLERANCE_S = 0.5


def load_truth(split=None):
    table = pd.read_csv(EVAL / "ground_truth.csv")
    breaths = json.loads((EVAL / "ground_truth_breaths.json").read_text())
    if split:
        table = table[table["split"] == split]
    return [(row.video_path, row.n_breaths, breaths[row.video_path]) for row in table.itertuples()]


def odd_labels():
    """Videos whose labels have long gaps or double marks, found by ground_truth.py."""
    return set(pd.read_csv(EVAL / "odd_labels.csv")["video_path"])


def speed_up_index(n_frames, speed):
    """Frames to keep so that playback at the original fps is `speed` times faster."""
    return np.floor(np.arange(0, n_frames, speed) + 1e-9).astype(int)


def load_motion(video_path, speed=1.0):
    """Extract motion, or load it from the cache if code, mask and grids are unchanged."""
    source = Path(motion_module.__file__).read_bytes() + repr((CLOCK_MASK, GRIDS)).encode()
    version = hashlib.sha1(source).hexdigest()[:8]
    path = Path(video_path)
    cached = CACHE / f"{path.parent.name}_{path.stem}_x{speed:g}_{version}.npz"
    if cached.exists():
        with np.load(cached) as z:
            return Motion({g: z[f"c{g}"] for g in GRIDS}, {g: z[f"u{g}"] for g in GRIDS},
                          float(z["fps"]), int(z["n_frames"]), float(z["brightness"]))
    cv2.setNumThreads(1)
    frames, fps = read_frames(ROOT / video_path)
    m = extract_motion(frames[speed_up_index(len(frames), speed)], fps, GRIDS, CLOCK_MASK)
    CACHE.mkdir(parents=True, exist_ok=True)
    part = cached.with_suffix(f".{os.getpid()}.part.npz")
    np.savez(part, fps=m.fps, n_frames=m.n_frames, brightness=m.brightness,
             **{f"c{g}": m.cells[g] for g in GRIDS}, **{f"u{g}": m.usable[g] for g in GRIDS})
    part.replace(cached)
    return m


def load_motions(video_paths, speed=1.0):
    with ProcessPoolExecutor(8) as pool:
        return list(pool.map(load_motion, video_paths, [speed] * len(video_paths)))


def match_breaths(detected, labelled, tolerance=TOLERANCE_S):
    """Number of one-to-one matches within the tolerance (both lists sorted)."""
    i = j = hits = 0
    while i < len(detected) and j < len(labelled):
        gap = detected[i] - labelled[j]
        if abs(gap) <= tolerance + 1e-9:
            hits, i, j = hits + 1, i + 1, j + 1
        elif gap < 0:
            i += 1
        else:
            j += 1
    return hits


def outside(times, segments):
    return [t for t in times if not any(a <= t <= b for a, b in segments)]


def score(result, ref_bpm, labelled):
    """One evaluation row. Labelled breaths inside flagged segments are not scored."""
    labelled = outside(labelled, result["flagged_segments"])
    detected = result["breath_times"]
    estimate = result["bpm_peaks"]  # kept even when the answer is INCONCLUSIVE
    return {
        "ref_bpm": ref_bpm, "bpm": result["bpm"], "bpm_peaks": estimate,
        "bpm_fft": result["bpm_fft"],
        "abs_error": np.nan if estimate is None else abs(estimate - ref_bpm),
        "confidence": result["confidence"], "clean_seconds": result["clean_seconds"],
        "classification": result["classification"], "reason_code": result["reason_code"],
        "n_detected": len(detected), "n_labelled": len(labelled),
        "n_matched": match_breaths(detected, labelled),
    }


def summarise(rows):
    """Error metrics cover conclusive videos; MAE_all also covers the inconclusive ones."""
    t = pd.DataFrame(rows)
    given = t[t["classification"] != "INCONCLUSIVE"]
    matched = given["n_matched"].sum()
    ratio = lambda total: round(matched / total, 2) if total else np.nan
    share = lambda limit: round(100 * (given["abs_error"] <= limit).mean(), 1)
    return {
        "videos": len(t),
        "MAE": round(given["abs_error"].mean(), 2),
        "within2_%": share(2), "within5_%": share(5),
        "inconclusive_%": round(100 * (1 - len(given) / len(t)), 1),
        "MAE_all": round(t["abs_error"].mean(), 2),
        "breath_precision": ratio(given["n_detected"].sum()),
        "breath_recall": ratio(given["n_labelled"].sum()),
    }


def summarise_by_subject(table):
    """One row per subject, then "overall" (pooled) and the plain average over subjects,
    so that one subject with many videos cannot dominate."""
    subjects = table["video_path"].str.split("/").str[-2]
    rows = [{"subject": name, **summarise(group)} for name, group in table.groupby(subjects)]
    average = pd.DataFrame(rows).drop(columns=["subject", "videos"]).mean().round(2)
    return pd.DataFrame([*rows, {"subject": "overall", **summarise(table)},
                         {"subject": "average of subjects", "videos": len(table), **average}])
