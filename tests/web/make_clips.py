"""Generate the clips for the web tests: a moving texture, never a real child.

Usage: python tests/web/make_clips.py <output folder>
"""
import sys
from pathlib import Path

import cv2
import numpy as np

WIDTH, HEIGHT = 640, 360


def scene(bpm, seconds, fps, jerk_at=None, light=1.0):
    """Yield grey frames of a still texture whose centre moves up and down like a chest.

    jerk_at: second at which the centre also makes a big, short movement.
    """
    rng = np.random.default_rng(0)
    noise = cv2.GaussianBlur(rng.integers(40, 200, (HEIGHT, WIDTH)).astype(np.float32), (0, 0), 6)
    base = cv2.normalize(noise, None, 40, 200, cv2.NORM_MINMAX)
    ys, xs = np.mgrid[0:HEIGHT, 0:WIDTH].astype(np.float32)
    bump = np.exp(-(((xs - WIDTH / 2) / 100) ** 2 + ((ys - HEIGHT / 2) / 70) ** 2))
    grain = rng.normal(0, 1, (20, *base.shape)).astype(np.float32)  # reused: drawing it is slow
    for i in range(int(seconds * fps)):
        t = i / fps
        shift = 2 * np.sin(2 * np.pi * bpm / 60 * t)
        if jerk_at and jerk_at <= t < jerk_at + 1.5:
            shift += 25 * np.sin(2 * np.pi * (t - jerk_at) / 1.5)
        frame = cv2.remap(base, xs, (ys + shift * bump).astype(np.float32), cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_REPLICATE) + grain[rng.integers(20)]
        yield np.clip(frame * light, 0, 255).astype(np.uint8)


def write_mp4(path, frames, fps=10):
    video = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (WIDTH, HEIGHT))
    if not video.isOpened():
        raise RuntimeError(f"cannot write {path}")
    for frame in frames:
        video.write(cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR))
    video.release()


def main(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    write_mp4(folder / "fast.mp4", scene(66, 60, 10))
    write_mp4(folder / "slow.mp4", scene(30, 60, 10))
    write_mp4(folder / "limit.mp4", scene(40, 60, 10))  # the cut-off at 12-59 months
    write_mp4(folder / "moved.mp4", scene(30, 60, 10, jerk_at=30))
    write_mp4(folder / "dark.mp4", scene(30, 60, 10, light=0.08))
    # Chrome plays this file in a loop as its camera: 20 s holds a whole number of breaths.
    with open(folder / "camera.mjpeg", "wb") as out:
        for frame in scene(30, 20, 30):
            out.write(cv2.imencode(".jpg", cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR))[1].tobytes())


if __name__ == "__main__":
    main(sys.argv[1])
