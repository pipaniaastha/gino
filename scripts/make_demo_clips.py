"""Make synthetic demo clips: a drawn teddy bear "breathing" at a known rate.

No child appears in these clips. Everything in them is drawn by this script.

Usage (needs: pip install imageio-ffmpeg): python scripts/make_demo_clips.py

Writes data/demo/teddy_<rate>.mp4 (git-ignored), runs GINO on each clip at 6 and 24
months, and writes the results to docs/demo_clips.md.
"""
import subprocess
import sys
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.analyze import FAST, NOT_FAST, analyze, is_fast  # noqa: E402

RATES = (30, 45, 60)  # breaths per minute
AGES = (6, 24)  # months
WIDTH, HEIGHT, FPS, SECONDS = 720, 960, 30, 65  # 3:4, like the app's camera view
BELLY = (360, 560)  # centre of the belly, inside the app's guide box
OUT = ROOT / "data" / "demo"
REPORT = ROOT / "docs" / "demo_clips.md"


def fur(rng, colour, grain, strength):
    """A flat colour with soft random texture, so that motion can be seen."""
    noise = cv2.GaussianBlur(rng.standard_normal((HEIGHT, WIDTH)), (0, 0), grain)
    fine = cv2.GaussianBlur(rng.standard_normal((HEIGHT, WIDTH)), (0, 0), 1.5)
    texture = noise / noise.std() + 0.6 * fine / fine.std()
    return np.clip(np.array(colour, float) + strength * texture[..., None], 0, 255)


def draw_teddy(seed=0):
    """A teddy bear lying on a checked blanket, as a float BGR picture."""
    rng = np.random.default_rng(seed)
    picture = fur(rng, (196, 176, 150), 9, 5)
    rows, cols = np.mgrid[0:HEIGHT, 0:WIDTH]
    picture[((rows // 80) + (cols // 80)) % 2 == 0] *= 0.86

    brown, light = fur(rng, (74, 112, 158), 5, 11), fur(rng, (140, 180, 214), 5, 10)
    x, y = BELLY

    def blob(centre, axes, angle, cloth):
        mask = np.zeros((HEIGHT, WIDTH), np.uint8)
        cv2.ellipse(mask, centre, axes, angle, 0, 360, 255, -1, cv2.LINE_AA)
        alpha = mask[..., None] / 255
        shadow = cv2.GaussianBlur(mask, (0, 0), 14)[..., None] / 255
        picture[:] = picture * (1 - 0.35 * shadow)
        distance = np.hypot((cols - centre[0]) / axes[0], (rows - centre[1]) / axes[1])
        shade = np.clip(1.12 - 0.35 * distance ** 2, 0.6, 1.2)[..., None]
        picture[:] = picture * (1 - alpha) + cloth * shade * alpha

    for side in (-1, 1):
        blob((x + side * 130, y + 250), (70, 105), side * -18, brown)  # legs
        blob((x + side * 205, y - 60), (52, 120), side * -35, brown)  # arms
        blob((x + side * 105, y - 400), (52, 52), 0, brown)  # ears
        blob((x + side * 105, y - 400), (28, 28), 0, light)
    blob((x, y - 300), (150, 130), 0, brown)  # head
    blob((x, y), (195, 235), 0, brown)  # body
    blob((x, y + 10), (135, 165), 0, light)  # belly
    blob((x, y - 265), (62, 48), 0, light)  # muzzle
    for side in (-1, 1):
        cv2.circle(picture, (x + side * 55, y - 325), 12, (25, 25, 25), -1, cv2.LINE_AA)
    cv2.ellipse(picture, (x, y - 285), (18, 12), 0, 0, 360, (30, 30, 40), -1, cv2.LINE_AA)
    return picture.astype(np.float32)


def breath_starts(rate, rng):
    """Start time of every breath. Lengths vary by about 10%, as in real breathing.

    The first minute holds exactly `rate` breaths. A perfectly regular 60 per minute
    would look like an on-screen clock, which GINO ignores on purpose.
    """
    lengths = 1 + 0.1 * rng.standard_normal(2 * rate).clip(-2, 2)
    return np.concatenate([[0], np.cumsum(lengths)]) * 60 / lengths[:rate].sum()


def breath(t, starts):
    """Chest height from 0 to 1. Breathing in is a little quicker than breathing out."""
    phase = np.interp(t, starts, np.arange(len(starts))) % 1
    return 0.5 - 0.5 * np.cos(np.pi * (phase / 0.4 if phase < 0.4 else 1 + (phase - 0.4) / 0.6))


def encoder(path):
    """ffmpeg writing H.264, which phones and browsers can play."""
    return subprocess.Popen(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo",
         "-pix_fmt", "bgr24", "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "veryfast", "-b:v", "2500k", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", str(path)], stdin=subprocess.PIPE)


def make_clip(path, rate, seed=0):
    """The belly rises and falls; the phone sways slightly and the picture has noise."""
    rng = np.random.default_rng(seed)
    still = np.clip(draw_teddy(), 0, 255).astype(np.uint8)
    rows, cols = np.mgrid[0:HEIGHT, 0:WIDTH].astype(np.float32)
    dx, dy = cols - BELLY[0], rows - BELLY[1]
    swell = np.exp(-(dx / 150) ** 2 - (dy / 180) ** 2)
    rise_x, rise_y = -0.035 * dx * swell, (3 - 0.035 * dy) * swell
    starts = breath_starts(rate, rng)
    noise = rng.normal(0, 3, (16, HEIGHT, WIDTH, 3)).astype(np.int16)

    with encoder(path) as video:
        for i in range(FPS * SECONDS):
            t = i / FPS
            height = np.float32(breath(t, starts))
            sway_x = 1.6 * np.sin(2 * np.pi * 0.11 * t) + 0.5 * np.sin(2 * np.pi * 0.37 * t + 1)
            sway_y = 1.3 * np.sin(2 * np.pi * 0.08 * t + 2)
            frame = cv2.remap(still, cols + height * rise_x + np.float32(sway_x),
                              rows + height * rise_y + np.float32(sway_y),
                              cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            frame = cv2.add(frame, noise[rng.integers(len(noise))], dtype=cv2.CV_8U)
            video.stdin.write(frame.tobytes())
    if video.returncode:
        raise RuntimeError(f"ffmpeg failed on {path.name}")


def report(rows):
    lines = ["# Demo clips", "",
             "Synthetic clips of a drawn teddy bear, made by `scripts/make_demo_clips.py`. "
             "No child appears in them.", "",
             "They show how the app behaves. They are **not** evidence of accuracy: "
             "see `eval/summary_v3.md` for results on real children.", "",
             "The length of each breath varies by about 10%. A perfectly regular 60 per minute is "
             "INCONCLUSIVE, because GINO takes a steady one-second beat for an on-screen clock.", "",
             "The phone sways, partly at 22 times a minute, like a hand or an adult's breathing. The "
             "earlier counter (v2) took that sway for breathing in the 60 per minute clip at 24 months "
             "and said 23, NOT_FAST. The current counter (v3) looks only inside the chest box.", "",
             "| Clip | True rate | Age (months) | GINO count | Result | Expected |",
             "| --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        count = "none" if r["bpm"] is None else r["bpm"]
        lines.append(f"| `{r['clip']}` | {r['rate']} | {r['age']} | {count} | "
                     f"{r['result']} | {r['expected']} |")
    return "\n".join(lines) + "\n"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    REPORT.parent.mkdir(exist_ok=True)
    rows = []
    for rate in RATES:
        path = OUT / f"teddy_{rate}.mp4"
        make_clip(path, rate)
        for age in AGES:
            result = analyze(path, age)
            rows.append({"clip": path.name, "rate": rate, "age": age, "bpm": result["bpm"],
                         "result": result["classification"],
                         "expected": FAST if is_fast(rate, age) else NOT_FAST})
            print(rows[-1], flush=True)
    REPORT.write_text(report(rows), encoding="utf-8", newline="\n")
    wrong = [r for r in rows if r["result"] != r["expected"]]
    if wrong:
        sys.exit(f"{len(wrong)} results differ from what was expected")


if __name__ == "__main__":
    main()
