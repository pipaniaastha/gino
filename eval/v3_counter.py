"""Candidate v3: count inside the chest box, and answer only if several counts agree.

v2 counts anywhere in the picture, so it can lock on to something slower than the child,
such as phone sway or the adult holding the child. v3 looks only where the app asks the
user to put the chest. It uses that guide box and a wider one, and counts each in three
ways. All six counts must agree. If the guide box shows no clear rhythm, the chest is not
in it, and the three counts of the wider box must agree instead. Settings are those of v2.
"""
from dataclasses import dataclass

import cv2
import numpy as np
from scipy.ndimage import uniform_filter

from core.analyze import (MIN_CELLS, WAVEFORM_HZ, Settings, _result, breathing_band, choose_cells, clock_like,
                          combine, dominant_frequency, fast_cutoff, find_breaths, is_too_shaky, moving_frames,
                          near_stronger_clock, periodicity, signal_quality, to_segments, upper_band_hz)
from core.motion import TARGET_FPS, WIDTH, extract_motion

GUIDE = (0.12, 0.24, 0.88, 0.80)  # left, top, right, bottom: .guide in web/styles.css
VIEW_SHAPE = 3 / 4  # the app's camera view, width / height
AGREEMENT_BPM = 5.0  # the counts must all lie within this range
LOCAL_CELLS = 5  # "local" motion is measured against this many neighbouring cells


@dataclass
class Count:
    bpm: float
    quality: float
    clean: np.ndarray
    wave: np.ndarray
    peaks: np.ndarray


def chest_boxes(width, height):
    """Two boxes (left, top, right, bottom), as fractions of the frame.

    The first is the app's guide box, drawn on the central 3:4 part of the picture.
    The second has the same shape measured on the whole picture. If the picture is
    itself about 3:4 these are the same, so the second is a larger guide box instead.
    """
    across = min(1, VIEW_SHAPE * height / width)
    down = min(1, width / VIEW_SHAPE / height)

    def in_view(margin):
        left, top, right, bottom = GUIDE
        return (0.5 + (left - margin - 0.5) * across, 0.5 + (top - margin - 0.5) * down,
                0.5 + (right + margin - 0.5) * across, 0.5 + (bottom + margin - 0.5) * down)

    return in_view(0), GUIDE if across < 0.8 else in_view(0.12)


def crop(gray, box):
    """The box, shrunk to about the number of pixels v2 uses for a whole picture."""
    height, width = gray.shape
    left, top, right, bottom = box
    part = gray[round(top * height):round(bottom * height), round(left * width):round(right * width)]
    new_width = WIDTH if part.shape[1] > 1.3 * part.shape[0] else WIDTH * 3 // 4
    size = (new_width, round(part.shape[0] * new_width / part.shape[1]))
    return cv2.resize(part, size, interpolation=cv2.INTER_AREA if part.shape[1] >= new_width
                      else cv2.INTER_LINEAR)


def mask_in_box(mask, box):
    """Mask rectangles (x, y, w, h as fractions of the frame), as fractions of the box."""
    left, top, right, bottom = box
    out = []
    for x, y, w, h in mask or []:
        x0, x1 = (np.clip((v - left) / (right - left), 0, 1) for v in (x, x + w))
        y0, y1 = (np.clip((v - top) / (bottom - top), 0, 1) for v in (y, y + h))
        if x1 > x0 and y1 > y0:
            out.append((x0, y0, x1 - x0, y1 - y0))
    return out


def box_motions(video_path, max_seconds=60, mask=None, grid=16):
    """Optical flow inside each chest box. The video is read once."""
    cap = cv2.VideoCapture(str(video_path))
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        if not cap.isOpened() or not fps > 0:
            raise ValueError(f"cannot read video: {video_path}")
        step, frames, boxes = max(1, round(fps / TARGET_FPS)), ([], []), None
        for i in range(int(round(max_seconds * fps))):
            if not cap.grab():
                break
            if i % step:
                continue
            ok, frame = cap.retrieve()
            if not ok:
                break
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            boxes = boxes or chest_boxes(gray.shape[1], gray.shape[0])
            for kept, box in zip(frames, boxes):
                kept.append(crop(gray, box))
    finally:
        cap.release()
    if not boxes:
        raise ValueError(f"video has no frames: {video_path}")
    return [extract_motion(np.stack(f), fps / step, (grid,), mask_in_box(mask, box))
            for f, box in zip(frames, boxes)]


def motion_kinds(v):
    """Three views of the same motion (time, rows, columns, axes).

    all: as it is. local: relative to the neighbouring cells, which removes rocking.
    spread: how much the skin stretches or shrinks, as a chest does when it fills.
    """
    nearby = np.stack([uniform_filter(v[..., i], (0, LOCAL_CELLS, LOCAL_CELLS), mode="nearest")
                       for i in range(2)], axis=-1)
    spread = np.gradient(v[..., 0], axis=2) + np.gradient(v[..., 1], axis=1)
    return {"all": v, "local": v - nearby, "spread": spread[..., None]}


def count_kind(v, signal, usable, fps, low, high, s):
    """Count breaths in one kind of motion. Same steps as v2. None if nothing to count."""
    limit = np.percentile(np.abs(signal), 90, axis=0) + 1e-6
    clipped = np.clip(signal, -limit, limit)
    axes, grid = signal.shape[-1], v.shape[1]
    if axes == 1:
        usable = usable.all(axis=-1, keepdims=True)
    n_cells = max(3, round(s.top_cells * grid * grid))
    clean = np.ones(len(v), bool)
    for final in (False, True):
        x = breathing_band(clipped * clean[:, None, None, None], fps, low, high, s.leak)
        _, score = periodicity(x, clean, fps, low, high, s.window_s)
        cells = choose_cells(score, usable, n_cells, s.smooth_cells)
        if len(cells) < MIN_CELLS:
            return None
        if not final:
            clean = ~moving_frames(v, cells // axes * 2, fps)
    wave, coherence = combine(x, cells)
    freq = dominant_frequency(wave * clean, fps, low, high)
    quality = signal_quality(wave, coherence, clean, freq, fps, low, high, s.window_s)
    peaks = find_breaths(wave, fps, freq)
    peaks = peaks[clean[peaks]]
    seconds = clean.mean() * len(v) / fps
    return Count(len(peaks) / seconds * 60 if seconds else 0.0, quality, clean, wave, peaks)


def count_box(motion, age_months, s):
    """The three counts for one box (None where nothing could be counted).

    An empty list means that the picture moved too much.
    """
    fps, v = motion.fps, motion.cells[s.grid].astype(float)
    camera = np.median(v, axis=(1, 2))
    if is_too_shaky(camera, fps):
        return []
    v = v - camera[:, None, None, :]
    v -= np.median(v, axis=0)
    clock, ticking = clock_like(v, fps)
    usable = motion.usable[s.grid][..., None] & ~clock & ~near_stronger_clock(v, ticking)[..., None]
    low, high = s.band_low, upper_band_hz(age_months) * s.band_scale
    return [count_kind(v, signal, usable, fps, low, high, s) for signal in motion_kinds(v).values()]


def box_quality(counts):
    return float(np.median([c.quality if c else 0.0 for c in counts])) if counts else 0.0


def analyze_boxes(motions, age_months, min_clean_seconds=40, settings=Settings()):
    """Result dictionary, as from core.analyze.analyze()."""
    fast_cutoff(age_months)  # validates the age
    fps, duration = motions[0].fps, motions[0].n_frames / motions[0].fps
    if min(m.brightness for m in motions) < 20:
        return _result("too_dark", age_months)
    if duration < min_clean_seconds or duration < 10:
        return _result("too_little_clean", age_months, clean_seconds=round(duration, 1))
    guide, wide = (count_box(m, age_months, settings) for m in motions)
    if not guide and not wide:
        return _result("too_shaky", age_months)
    counts = guide + wide if box_quality(guide) >= settings.min_quality else wide
    if None in counts or not wide:
        return _result("weak_signal", age_months)

    rates = np.array([c.bpm for c in counts])
    quality = box_quality(counts)
    middle, spread = np.median(rates), np.ptp(rates)
    # Show the breaths of the count nearest the middle; of equals, the clearest.
    shown = min(counts, key=lambda c: (round(abs(c.bpm - middle), 1), -c.quality))
    clean_seconds = shown.clean.mean() * len(shown.wave) / fps
    if clean_seconds < min_clean_seconds:
        reason = "too_little_clean"
    elif quality < settings.min_quality:
        reason = "weak_signal"
    elif spread > AGREEMENT_BPM:
        reason = "methods_disagree"
    else:
        reason = "ok"
    times = (np.arange(len(shown.wave)) + 0.5) / fps  # flow sits between two frames
    sampled = np.arange(0, times[-1], 1 / WAVEFORM_HZ)
    low, high = settings.band_low, upper_band_hz(age_months) * settings.band_scale
    return _result(
        reason, age_months, bpm=shown.bpm if reason == "ok" else None, bpm_peaks=round(shown.bpm, 1),
        bpm_fft=round(dominant_frequency(shown.wave * shown.clean, fps, low, high) * 60, 1),
        confidence=round(quality * max(0.0, 1 - spread / 10), 2), clean_seconds=round(float(clean_seconds), 1),
        breath_times=[round(float(t), 2) for t in times[shown.peaks]],
        waveform={"hz": WAVEFORM_HZ,
                  "values": [round(float(w), 2) for w in np.interp(sampled, times, shown.wave)]},
        flagged_segments=to_segments(~shown.clean, fps))


def analyze_v3(video_path, age_months, max_seconds=60, mask=None, min_clean_seconds=40, settings=Settings()):
    """Same arguments and result as core.analyze.analyze()."""
    fast_cutoff(age_months)
    motions = box_motions(video_path, max_seconds, mask, settings.grid)
    return analyze_boxes(motions, age_months, min_clean_seconds, settings)
