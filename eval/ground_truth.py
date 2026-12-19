"""Reference breath counts and breath times from the AIR-400 labels.

Each label is a train of breath events (one per breath, 10 Hz) blurred with a
unit-area Gaussian of sigma = 2 samples. Undoing the blur recovers the exact
events, including ones at the clip edges or too close together to show as
separate peaks.

Writes ground_truth.csv, ground_truth_breaths.json, odd_labels.csv and plots/ in eval/.

Usage: python eval/ground_truth.py
"""
import json

import h5py
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.ndimage import gaussian_filter1d

from list_videos import ROOT, list_videos

LABEL_HZ = 10
BLUR_SIGMA = 2  # samples
SUSPICIOUS_BPM = (15, 90)  # flag anything outside this range
MIN_GAP_S = 0.5  # closer events are probably a double mark
MAX_GAP_S = 8.0  # longer gaps are a pause, or an unmarked stretch
OUT = ROOT / "eval"
PLOT_VIDEOS = [("S01", "1"), ("S02", "14"), ("S03", "2")]
COLUMNS = ["video_path", "subject", "split", "duration_s", "fps", "n_breaths", "ref_bpm"]


def load_label(path):
    with h5py.File(path) as f:
        return f["respiration"][()]


def breath_times(label):
    """Return breath times in seconds; raise if the label is not a blurred event train."""
    blur = gaussian_filter1d(np.eye(len(label)), BLUR_SIGMA, axis=0)
    events = np.round(np.linalg.solve(blur, label))
    if events.min() < 0 or not np.allclose(blur @ events, label, atol=1e-6):
        raise ValueError("label is not a blurred breath-event signal")
    samples = np.repeat(np.arange(len(label)), events.astype(int))
    return [round(int(s) / LABEL_HZ, 1) for s in samples]


def breaths_per_minute(n_breaths, n_samples):
    return n_breaths / (n_samples / LABEL_HZ / 60)


def warnings_for(times, bpm):
    notes = []
    if not SUSPICIOUS_BPM[0] <= bpm <= SUSPICIOUS_BPM[1]:
        notes.append(f"SUSPICIOUS rate {bpm:.1f} bpm")
    for a, b in zip(times, times[1:]):
        if b - a < MIN_GAP_S:
            notes.append(f"possible double mark at {a} s and {b} s")
        elif b - a > MAX_GAP_S:
            notes.append(f"no breath marked from {a} s to {b} s")
    return notes


def plot_label(label, times, title, path):
    ink, muted = "#0b0b0b", "#52514e"
    seconds = np.arange(len(label)) / LABEL_HZ
    fig, ax = plt.subplots(figsize=(12, 3.2), facecolor="#fcfcfb")
    ax.set_facecolor("#fcfcfb")
    ax.plot(seconds, label, color="#2a78d6", lw=2, label="Label signal")
    ax.plot(times, np.full(len(times), -0.03), "|", color=ink, ms=11, mew=2,
            label="Detected breath")
    ax.set_xlim(-1, len(label) / LABEL_HZ + 1)
    ax.set_xlabel("Time (s)", color=muted)
    ax.set_ylabel("Label value", color=muted)
    ax.set_title(title, loc="left", color=ink, pad=12)
    ax.tick_params(colors=muted)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#e5e4e0", lw=0.8)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, ncols=2, loc="lower right", bbox_to_anchor=(1, 1))
    fig.savefig(path, dpi=130, bbox_inches="tight")
    plt.close(fig)


def main():
    rows, breaths, notes = [], {}, []
    (OUT / "plots").mkdir(exist_ok=True)
    for video in list_videos():
        name = video["video_path"]
        if video["label_path"] is None:
            notes.append((name, "no label file, skipped"))
            continue
        label = load_label(ROOT / video["label_path"])
        times = breath_times(label)
        bpm = breaths_per_minute(len(times), len(label))
        rows.append({**video, "n_breaths": len(times), "ref_bpm": round(bpm, 2)})
        breaths[name] = times
        notes += [(name, note) for note in warnings_for(times, bpm)]

        subject, stem = video["subject"], name.rsplit("/", 1)[1].removesuffix(".mp4")
        if (subject, stem) in PLOT_VIDEOS:
            plot_label(label, times, f"{subject} video {stem}: {len(times)} breaths in 60 s",
                       OUT / "plots" / f"{subject}_{stem}.png")

    table = pd.DataFrame(rows)[COLUMNS]
    table.to_csv(OUT / "ground_truth.csv", index=False, lineterminator="\n")
    pd.DataFrame(notes, columns=["video_path", "note"]).to_csv(
        OUT / "odd_labels.csv", index=False, lineterminator="\n")
    lines = ",\n".join(f"  {json.dumps(k)}: {json.dumps(v)}" for k, v in breaths.items())
    (OUT / "ground_truth_breaths.json").write_text(f"{{\n{lines}\n}}\n", newline="\n")

    print(table.groupby(["subject", "split"])["ref_bpm"]
          .agg(videos="count", min="min", median="median", max="max").to_string())
    print("\nWarnings:" if notes else "\nNo warnings.")
    for name, note in notes:
        print(f"  {name}: {note}")


if __name__ == "__main__":
    main()
