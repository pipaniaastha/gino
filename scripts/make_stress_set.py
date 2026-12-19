"""Generate the synthetic stress-test set and the demo clips. See docs/stress_set.md.

Every picture is drawn by this script: there is no real footage and no person in it.

Usage (needs: pip install imageio-ffmpeg):
  python scripts/make_stress_set.py            # clips in data/stress/, labels in eval/stress_labels.csv
  python scripts/make_stress_set.py --labels   # labels only
  python scripts/make_stress_set.py --demo     # 3 clean clips in data/demo/
"""
import argparse
import csv
import os
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
STRESS_DIR, DEMO_DIR = ROOT / "data" / "stress", ROOT / "data" / "demo"
LABELS = ROOT / "eval" / "stress_labels.csv"

SEED = 20261219
N_CLIPS, N_PLAIN = 120, 12
SECONDS = 65
WIDTH, HEIGHT = 720, 960  # the app's 3:4 view
BITRATE = "2500k"  # as in web/camera.js
GUIDE = (0.12 * WIDTH, 0.24 * HEIGHT, 0.88 * WIDTH, 0.80 * HEIGHT)  # .guide in web/styles.css
CHALLENGES = {"distractor": 60, "sway": 36, "flicker": 30, "occlusion": 30, "clock": 24}
FIELDS = ("filename", "rate", "age_months", "challenges", "fps", "chest_in_guide", "chest_width_px",
          "chest_motion_px", "distractor_kind", "distractor_rate", "distractor_strength")


# ---------- What is in each clip ----------
def clear_of(x, y, rx, ry, other, margin=1.15):
    """True when two ellipses, each (x, y, rx, ry), do not touch."""
    ox, oy, orx, ory = other
    return ((x - ox) / (margin * (rx + orx))) ** 2 + ((y - oy) / (margin * (ry + ory))) ** 2 > 1


def place_chest(rng, inside):
    """A chest ellipse (x, y, rx, ry), wholly inside the guide box or crossing its edge."""
    x0, y0, x1, y1 = GUIDE
    while True:
        rx = rng.uniform(85, 190)
        ry = rx * rng.uniform(0.7, 1.0)
        x, y = rng.uniform(60, WIDTH - 60), rng.uniform(200, HEIGHT - 150)
        fits = x - rx >= x0 and x + rx <= x1 and y - ry >= y0 and y + ry <= y1
        if fits == inside:
            return x, y, rx, ry


def place_distractor(rng, chest):
    while True:
        rx, ry = rng.uniform(60, 170), rng.uniform(60, 150)
        x, y = rng.uniform(0, WIDTH), rng.uniform(0, HEIGHT)
        if clear_of(x, y, rx, ry, chest):
            return x, y, rx, ry


def place_clock(rng, others):
    for attempt in range(1000):
        x, y = rng.uniform(95, WIDTH - 95), rng.uniform(70, HEIGHT - 70)
        # In a crowded picture the clock may cover the distractor, but never the chest.
        if all(clear_of(x, y, 85, 60, other) for other in others[:1 if attempt > 500 else 2]):
            return x, y
    raise RuntimeError("no room for a clock")


def clip_spec(i, rate, age_months, challenges):
    """Everything random about clip i, except its pixels."""
    rng = np.random.default_rng([SEED, i])
    chest = place_chest(rng, inside=rng.random() < 0.85)
    spec = {
        "seed": i, "filename": f"stress_{i:03d}.mp4", "rate": int(rate), "age_months": int(age_months),
        "challenges": challenges, "fps": int(rng.choice([25, 30])), "chest": chest,
        "motion": chest[3] * rng.uniform(0.035, 0.06), "teddy": bool(rng.random() < 0.5),
    }
    if "distractor" in challenges:
        rates = [r for r in range(15, 31) if abs(r - rate) >= 4]
        spec["distractor"] = {
            "place": place_distractor(rng, chest), "kind": str(rng.choice(["rocking", "breathing"])),
            "rate": int(rng.choice(rates)), "strength": float(np.exp(rng.uniform(np.log(0.5), np.log(3))))}
    if "clock" in challenges:
        others = [chest] + ([spec["distractor"]["place"]] if "distractor" in spec else [])
        spec["clock"] = {"place": place_clock(rng, others), "kind": str(rng.choice(["digital", "hand"]))}
    return spec


def stress_specs():
    rng = np.random.default_rng(SEED)
    half = N_CLIPS // 2
    rates = np.concatenate([np.linspace(45, 80, half), np.linspace(20, 44, half)]).round().astype(int)
    ages = np.concatenate([rng.integers(*band, N_CLIPS // 3) for band in ((0, 2), (2, 12), (12, 60))])
    ages = rng.permutation(ages)
    # Give each challenge to as many fast as slow clips, and leave a few clips with none.
    chosen = [set() for _ in range(N_CLIPS)]
    for start in (0, half):
        hard = start + rng.permutation(half)[N_PLAIN // 2:]
        for name, count in CHALLENGES.items():
            for i in rng.choice(hard, count // 2, replace=False):
                chosen[i].add(name)
        for i in hard:
            if not chosen[i]:
                chosen[i].add(str(rng.choice(list(CHALLENGES))))
    order = rng.permutation(N_CLIPS)  # so that the file number says nothing about the rate
    return [clip_spec(n + 1, rates[i], ages[i], [c for c in CHALLENGES if c in chosen[i]])
            for n, i in enumerate(order)]


def demo_specs():
    colours = {"blanket": [(214, 200, 178), (190, 168, 140)], "bear": (92, 132, 178)}  # blue, brown
    return [{"colours": colours, "seed": 1000 + rate, "filename": f"demo_{rate}.mp4", "rate": rate, "age_months": None,
             "challenges": [], "fps": 30, "chest": (WIDTH / 2, 560, 150, 130), "motion": 7.0, "teddy": True}
            for rate in (30, 45, 60)]


def label_row(spec):
    x, y, rx, ry = spec["chest"]
    x0, y0, x1, y1 = GUIDE
    other = spec.get("distractor")
    return {
        "filename": spec["filename"], "rate": spec["rate"], "age_months": spec["age_months"],
        "challenges": "+".join(spec["challenges"]) or "none", "fps": spec["fps"],
        "chest_in_guide": int(x - rx >= x0 and x + rx <= x1 and y - ry >= y0 and y + ry <= y1),
        "chest_width_px": round(2 * rx), "chest_motion_px": round(spec["motion"], 1),
        "distractor_kind": other["kind"] if other else "", "distractor_rate": other["rate"] if other else "",
        "distractor_strength": round(other["strength"], 2) if other else ""}


# ---------- Movement over time ----------
def breathing(t, rate, rng, wobble=0.03):
    """Chest height from 0 to 1 at times t, with exactly `rate` breaths in the first 60 s.

    The rate drifts and no two breaths are equally deep, but the drift cancels out over 60 s.
    """
    cycles = rate * t / 60 + rng.random()
    for k in (2, 3, 5):
        start = rng.uniform(0, 2 * np.pi)
        cycles += wobble * rate / (2 * np.pi * k) * (np.sin(2 * np.pi * k * t / 60 + start) - np.sin(start))
    phase = cycles % 1
    rise, fall = rng.uniform(0.36, 0.44), rng.uniform(0.44, 0.52)  # the rest is a short pause
    height = np.where(phase < rise, 0.5 - 0.5 * np.cos(np.pi * phase / rise),
                      0.5 + 0.5 * np.cos(np.pi * np.clip((phase - rise) / fall, 0, 1)))
    depth = rng.uniform(0.85, 1.15, int(cycles.max()) + 2)
    return height * depth[cycles.astype(int)]


def slow_sway(t, rng, size):
    """A hand-held drift: a few slow sines."""
    return sum(size * rng.uniform(0.3, 0.6) * np.sin(2 * np.pi * rng.uniform(0.05, 0.5) * t + rng.uniform(0, 6.28))
               for _ in range(3))


def lamp(t, rng):
    """Brightness over time: a regular flicker, or the camera changing its exposure in steps."""
    if rng.random() < 0.5:
        return 1 + rng.uniform(0.02, 0.06) * np.sin(2 * np.pi * rng.uniform(0.3, 3) * t)
    levels = 1 + rng.uniform(-0.1, 0.1, 30)
    times = np.cumsum(rng.uniform(2, 8, 30))
    knots = np.stack([times, times + 0.3], 1).ravel()  # each step takes 0.3 s
    return np.interp(t, knots, np.repeat(levels, 2)[np.r_[0, 0:59]])


# ---------- Drawing ----------
def colour(rng, low=70, high=215):
    return rng.uniform(low, high, 3)


def cloth(rng, shape, colours=None):
    """A woven cloth with stripes, checks or dots, in two BGR colours."""
    h, w = shape
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    angle, size = rng.uniform(0, np.pi), rng.uniform(26, 60)
    u, v = xs * np.cos(angle) + ys * np.sin(angle), ys * np.cos(angle) - xs * np.sin(angle)
    a, b = np.sin(2 * np.pi * u / size), np.sin(2 * np.pi * v / size)
    pattern = [a, np.maximum(a, b), a * b][rng.integers(3)]
    mix = np.clip(pattern * 3 + 0.5, 0, 1)[..., None] * rng.uniform(0.25, 0.8)
    one, two = colours or (colour(rng), colour(rng))
    picture = np.array(one) * (1 - mix) + np.array(two) * mix
    for blur, strength in ((1.0, 14), (6, 60)):  # threads, then folds
        picture = picture + strength * cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), blur)[..., None]
    return picture.astype(np.float32)


def ellipse_mask(place, soft=2.0, scale=1.0):
    ys, xs = np.mgrid[0:HEIGHT, 0:WIDTH].astype(np.float32)
    x, y, rx, ry = place
    r = np.sqrt(((xs - x) / (rx * scale)) ** 2 + ((ys - y) / (ry * scale)) ** 2)
    return np.clip((1 - r) * min(rx, ry) / soft + 0.5, 0, 1)[..., None], r


def add_cushion(picture, rng, place, texture=None):
    """Draw a rounded, shaded shape with a soft shadow."""
    x, y, rx, ry = place
    shadow, _ = ellipse_mask((x + 6, y + 10, rx, ry), soft=25, scale=1.05)
    mask, r = ellipse_mask(place)
    light = (1.1 - 0.35 * np.clip(r, 0, 1) ** 2)[..., None]
    texture = cloth(rng, (HEIGHT, WIDTH)) if texture is None else texture
    return (picture * (1 - 0.35 * shadow)) * (1 - mask) + texture * light * mask


def draw_scene(spec, rng):
    """The still picture before anything moves."""
    look = spec.get("colours", {})
    picture = cloth(rng, (HEIGHT, WIDTH), look.get("blanket"))
    if "distractor" in spec:
        picture = add_cushion(picture, rng, spec["distractor"]["place"])
    x, y, rx, ry = spec["chest"]
    fur = None
    if spec["teddy"]:  # a toy bear without a face: round head, two ears, round belly
        fur = np.array(look["bear"] if look else colour(rng, 90, 200)) + 88 * cv2.GaussianBlur(
            rng.normal(0, 1, (HEIGHT, WIDTH)).astype(np.float32), (0, 0), 2.5)[..., None]
        head = 0.55 * rx
        for dx, dy, size in ((-0.8, -0.75, 0.4), (0.8, -0.75, 0.4), (0, 0, 1)):
            picture = add_cushion(picture, rng, (x + dx * head, y - ry - 0.7 * head + dy * head,
                                                 size * head, size * head), fur)
    return np.clip(add_cushion(picture, rng, spec["chest"], fur), 0, 255).astype(np.uint8)


class Mover:
    """Moves one ellipse of the picture smoothly, leaving its surroundings still."""

    def __init__(self, place, kind):
        x, y, rx, ry = place
        reach = 1.35
        self.x0, self.y0 = max(0, int(x - reach * rx)), max(0, int(y - reach * ry))
        self.x1, self.y1 = min(WIDTH, int(x + reach * rx)), min(HEIGHT, int(y + reach * ry))
        self.ys, self.xs = np.mgrid[self.y0:self.y1, self.x0:self.x1].astype(np.float32)
        u, v = (self.xs - x) / rx, (self.ys - y) / ry
        weight = np.clip(1 - (u * u + v * v) / reach ** 2, 0, 1) ** 2
        if kind == "rocking":
            self.dx, self.dy = weight, 0.25 * weight
        else:  # swells outwards and lifts
            self.dx, self.dy = 1.2 * u * weight, (1.2 * v - 0.8) * weight
        scale = np.hypot(self.dx, self.dy).max()  # so that the size given is the largest movement
        self.dx, self.dy = (self.dx / scale).astype(np.float32), (self.dy / scale).astype(np.float32)

    def move(self, source, target, pixels):
        pixels = float(pixels)  # a NumPy float64 would turn the maps into float64
        target[self.y0:self.y1, self.x0:self.x1] = cv2.remap(
            source, self.xs - pixels * self.dx, self.ys - pixels * self.dy, cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_REFLECT)


class Cover:
    """A strip of cloth over 20-40% of the chest, all the time or sliding in for a while."""

    def __init__(self, spec, rng, t):
        x, y, rx, ry = spec["chest"]
        self.picture = np.clip(cloth(rng, (HEIGHT, WIDTH)), 0, 255).astype(np.uint8)
        covered = rng.uniform(0.2, 0.4) * 2 * rx
        self.left = rng.random() < 0.5
        edge = x - rx + covered if self.left else x + rx - covered
        away = -20 if self.left else WIDTH + 20
        if rng.random() < 0.5:
            self.edge = np.full(len(t), edge)
        else:
            start, stay = rng.uniform(10, 35), rng.uniform(8, 20)
            self.edge = np.interp(t, [start, start + 1, start + 1 + stay, start + 2 + stay], [away, edge, edge, away])

    def draw(self, frame, i):
        e = int(np.clip(round(self.edge[i]), 0, WIDTH))
        part = np.s_[:, :e] if self.left else np.s_[:, e:]
        frame[part] = self.picture[part]


def draw_clock(frame, clock, t):
    x, y = (int(v) for v in clock["place"])
    if clock["kind"] == "digital":
        cv2.rectangle(frame, (x - 85, y - 28), (x + 85, y + 28), (25, 25, 25), -1)
        cv2.putText(frame, f"10:24:{int(t) % 60:02d}", (x - 72, y + 11), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (235, 235, 235), 2, cv2.LINE_AA)
        return
    cv2.circle(frame, (x, y), 55, (235, 235, 235), -1, cv2.LINE_AA)
    cv2.circle(frame, (x, y), 55, (40, 40, 40), 4, cv2.LINE_AA)
    for turn, length, width, shade in ((10.4 / 12, 28, 5, (30, 30, 30)), (24 / 60, 40, 4, (30, 30, 30)), (int(t) % 60 / 60, 46, 2, (40, 40, 200))):
        end = (int(x + length * np.sin(2 * np.pi * turn)), int(y - length * np.cos(2 * np.pi * turn)))
        cv2.line(frame, (x, y), end, shade, width, cv2.LINE_AA)


def frames(spec):
    rng = np.random.default_rng([SEED, spec["seed"], 1])
    t = np.arange(SECONDS * spec["fps"]) / spec["fps"]
    scene = draw_scene(spec, rng)
    chest, chest_move = Mover(spec["chest"], "breathing"), spec["motion"] * breathing(t, spec["rate"], rng)
    other = spec.get("distractor")
    if other:
        mover, size = Mover(other["place"], other["kind"]), spec["motion"] * other["strength"]
        path = breathing(t, other["rate"], rng) if other["kind"] == "breathing" else \
            0.5 * np.sin(2 * np.pi * other["rate"] / 60 * t + rng.uniform(0, 6.28))
    cover = Cover(spec, rng, t) if "occlusion" in spec["challenges"] else None
    if "sway" in spec["challenges"]:
        size_px = rng.uniform(3, 10)
        sway_x, sway_y, tilt = slow_sway(t, rng, size_px), slow_sway(t, rng, size_px), slow_sway(t, rng, 0.4)
    light = lamp(t, rng) if "flicker" in spec["challenges"] else None
    grain = rng.normal(0, rng.uniform(1.5, 4), (HEIGHT + 64, WIDTH + 64, 3)).round().astype(np.int16)

    for i in range(len(t)):
        frame = scene.copy()
        if other:
            mover.move(scene, frame, size * path[i])
            base = frame.copy()  # the two areas may touch at their faded edges
        else:
            base = scene
        chest.move(base, frame, chest_move[i])
        if cover:
            cover.draw(frame, i)
        if "clock" in spec:
            draw_clock(frame, spec["clock"], t[i])
        if "sway" in spec["challenges"]:
            turn = cv2.getRotationMatrix2D((WIDTH / 2, HEIGHT / 2), tilt[i], 1.0)
            turn[:, 2] += sway_x[i], sway_y[i]
            frame = cv2.warpAffine(frame, turn, (WIDTH, HEIGHT), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        if light is not None:
            frame = cv2.convertScaleAbs(frame, alpha=light[i])
        gy, gx = rng.integers(0, 65, 2)  # the same grain, shifted at random, is new noise
        yield cv2.add(frame, grain[gy:gy + HEIGHT, gx:gx + WIDTH], dtype=cv2.CV_8U)


def render(spec, folder):
    """Draw one clip and save it as H.264, as a phone would."""
    import imageio_ffmpeg
    cv2.setNumThreads(1)  # one process per clip already uses every core
    path = Path(folder) / spec["filename"]
    part = path.with_suffix(".part.mp4")
    command = [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
               "-s", f"{WIDTH}x{HEIGHT}", "-r", str(spec["fps"]), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
               "-threads", "1", "-b:v", BITRATE, "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(part)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for frame in frames(spec):
            encoder.stdin.write(frame.tobytes())
        encoder.stdin.close()
    if encoder.returncode:
        raise RuntimeError(f"ffmpeg failed on {path.name}")
    os.replace(part, path)
    return path.name


def write_labels(specs):
    with open(LABELS, "w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(label_row(spec) for spec in specs)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--labels", action="store_true", help="write the labels, no videos")
    parser.add_argument("--demo", action="store_true", help="make the demo clips instead")
    parser.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    args = parser.parse_args()
    specs, folder = (demo_specs(), DEMO_DIR) if args.demo else (stress_specs(), STRESS_DIR)
    if not args.demo:
        write_labels(specs)
    if args.labels:
        return
    folder.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(args.workers) as pool:
        for n, name in enumerate(pool.map(render, specs, [folder] * len(specs)), 1):
            print(f"{n}/{len(specs)} {name}", flush=True)


if __name__ == "__main__":
    main()
