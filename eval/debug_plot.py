"""Debug plot for one video: waveform, breaths, flagged segments and chosen cells.

Plots show frames of real babies, so they are saved under data/ and never committed.
"""
import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from common import ROOT

PLOTS = ROOT / "data" / "debug_plots"
BLUE, ORANGE, INK, MUTED, SURFACE = "#2a78d6", "#eb6834", "#0b0b0b", "#52514e", "#fcfcfb"


def first_frame(video_path):
    cap = cv2.VideoCapture(str(ROOT / video_path))
    ok, frame = cap.read()
    cap.release()
    if not ok:
        raise ValueError(f"cannot read {video_path}")
    return cv2.cvtColor(cv2.resize(frame, (640, 360)), cv2.COLOR_BGR2RGB)


def save_debug_plot(video_path, result, debug, labelled, ref_bpm):
    subject, name = video_path.split("/")[-2:]
    fig, (ax, pic) = plt.subplots(1, 2, figsize=(16, 4), width_ratios=[3, 1.1], facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    if debug:
        ax.plot(debug["times"], debug["wave"], color=BLUE, lw=2, label="Breathing waveform")
    for i, (a, b) in enumerate(result["flagged_segments"]):
        ax.axvspan(a, b, color="#c9c8c2", alpha=0.6, lw=0, label="Flagged: big motion" if i == 0 else None)
    found = result["breath_times"]
    ax.plot(found, [3.6] * len(found), "v", color=ORANGE, ms=8, label="Detected breath")
    ax.plot(labelled, [-3.6] * len(labelled), "|", color=INK, ms=12, mew=2, label="Labelled breath")
    ax.set_ylim(-4.4, 4.4)
    ax.set_xlim(-0.5, 60.5)
    ax.set_xlabel("Time (s)", color=MUTED)
    ax.tick_params(colors=MUTED)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title(f"{subject}/{name[:-4]}: counted {result['bpm_peaks']}, FFT {result['bpm_fft']}, "
                 f"labelled {ref_bpm} bpm, {result['classification']} ({result['reason_code']}), "
                 f"confidence {result['confidence']}", loc="left", color=INK, fontsize=11, pad=24)
    ax.legend(frameon=False, ncols=4, loc="lower left", bbox_to_anchor=(-0.01, 0.98), fontsize=9)

    pic.imshow(first_frame(video_path))
    pic.axis("off")
    pic.set_title("Cells used", loc="left", color=INK, fontsize=11)
    for row, col in debug["cells"] if debug else []:
        w, h = 640 / debug["grid"], 360 / debug["grid"]
        pic.add_patch(plt.Rectangle((col * w, row * h), w, h, fill=False, ec=ORANGE, lw=2))
    PLOTS.mkdir(parents=True, exist_ok=True)
    fig.savefig(PLOTS / f"{subject}_{name[:-4]}.png", dpi=90, bbox_inches="tight")
    plt.close(fig)
