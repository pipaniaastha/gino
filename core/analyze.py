"""Count a child's breaths from a video and compare the rate with WHO/SAANS cut-offs.

This is a screening aid. It never diagnoses, and says INCONCLUSIVE rather than guess.

analyze() is v3. It counts only where the app asks the user to put the chest. Counting
anywhere in the picture (v2) can lock on to something slower than the child, such as phone
sway or the adult holding the child. v3 uses the guide box and a wider one, and counts each
in three ways. All six counts must agree. If the guide box shows no clear rhythm, the chest
is not in it, and the three counts of the wider box must agree instead.
"""
from dataclasses import dataclass

import numpy as np
from scipy.ndimage import (binary_dilation, gaussian_filter, label, maximum_filter, maximum_filter1d,
                           uniform_filter)
from scipy.signal import butter, find_peaks, sosfiltfilt

from core.boxes import box_motions
from core.motion import extract_motion, read_frames

FAST, NOT_FAST, BORDERLINE, INCONCLUSIVE = "FAST", "NOT_FAST", "BORDERLINE", "INCONCLUSIVE"
BORDERLINE_BPM = 2  # this close to the cut-off, one miscounted breath could change the answer
WAVEFORM_HZ = 5
MIN_CELLS = 3  # fewer cannot confirm each other
AGREEMENT_BPM = 5.0  # the counts must all lie within this range
LOCAL_CELLS = 5  # "local" motion is measured against this many neighbouring cells

REASONS = {
    "ok": ("Breathing signal is clear.", "साँस का संकेत साफ़ है।"),
    # Never reassure: GINO misses some children who breathe fast (eval/summary_final.md).
    "not_fast": ("Fast breathing was not detected. This does not mean the child is well. "
                 "If you are worried, see a health worker.",
                 "तेज़ साँस नहीं मिली। इसका मतलब यह नहीं कि बच्चा ठीक है। "
                 "चिंता हो तो स्वास्थ्य कार्यकर्ता को दिखाएँ।"),
    "borderline": ("Close to the fast-breathing limit — count again",
                   "तेज़ साँस की सीमा के पास — फिर से गिनें"),
    "too_dark": ("The video is too dark. Record again in better light.",
                 "वीडियो बहुत अंधेरा है। बेहतर रोशनी में फिर से रिकॉर्ड करें।"),
    "too_shaky": ("The camera moved too much. Keep the phone still and record again.",
                  "कैमरा बहुत हिला। फ़ोन को स्थिर रखकर फिर से रिकॉर्ड करें।"),
    "too_little_clean": ("Not enough still video. Record again when the child is calm.",
                         "स्थिर वीडियो काफ़ी नहीं है। बच्चा शांत हो तब फिर से रिकॉर्ड करें।"),
    "weak_signal": ("Breathing could not be seen clearly. Show the chest and belly and record again.",
                    "साँस साफ़ नहीं दिखी। छाती और पेट दिखाते हुए फिर से रिकॉर्ड करें।"),
    "methods_disagree": ("Two ways of counting gave different results. Record again.",
                         "गिनती के दो तरीकों के नतीजे अलग आए। फिर से रिकॉर्ड करें।"),
}


@dataclass
class Count:
    """One way of counting the breaths in one box."""
    bpm: float
    quality: float
    clean: np.ndarray
    wave: np.ndarray
    peaks: np.ndarray


@dataclass(frozen=True)
class Settings:
    # Tuned on the "tune" split only (eval/tune.py, then eval/tune_band.py).
    grid: int = 16
    top_cells: float = 0.02  # share of cells averaged into the waveform
    band_scale: float = 1.3  # multiplies the age-based upper band limit
    max_disagreement: float = 2.0  # bpm, between peak counting and FFT
    min_quality: float = 0.45  # 0-1, see signal_quality()
    band_low: float = 0.25  # Hz, so the slowest rate considered is 15 per minute
    # Fixed by design.
    window_s: float = 15  # breathing must persist across windows of this length
    leak: float = 1.0  # integration time constant, seconds
    smooth_cells: float = 0.7  # neighbouring cells should agree on the rate


def upper_band_hz(age_months):
    """Highest breathing rate considered, before band_scale: 90, 84 or 72 per minute."""
    return 1.5 if age_months < 2 else 1.4 if age_months < 12 else 1.2


def fast_cutoff(age_months):
    if not 0 <= age_months < 60:
        raise ValueError("age_months must be from 0 to 59")
    return 60 if age_months < 2 else 50 if age_months < 12 else 40


def is_fast(bpm, age_months):
    """The plain WHO/SAANS cut-off, with no borderline zone."""
    return bpm >= fast_cutoff(age_months)


def classify(bpm, age_months):
    """Classification for a counted rate."""
    if abs(bpm - fast_cutoff(age_months)) <= BORDERLINE_BPM:
        return BORDERLINE
    return FAST if is_fast(bpm, age_months) else NOT_FAST


def clock_like(v, fps):
    """Find cells driven by on-screen clocks, text or video-compression pulses.

    Returns (clock_like, ticking), where ticking marks the cells that follow a 1 s beat.

    Any of: nearly all change comes in sudden steps; the change keeps falling at the
    same moments of every second; or the signal keeps one phase at exactly 1.0 Hz for
    the whole clip. Real breathing drifts, so even at 60 per minute it does none of these.
    """
    block = int(round(5 * fps))
    n = len(v) // block
    if n == 0:
        return np.zeros(v.shape[1:], bool), np.zeros(v.shape[1:], bool)
    blocks = v[:n * block].reshape(n, block, *v.shape[1:])
    energy = np.sort(blocks ** 2, axis=1)
    steps = energy[:, -max(1, block // 10):].sum(1) / (energy.sum(1) + 1e-12)
    stepped = np.median(steps, axis=0) > 0.97

    # Share of each second's energy in each tenth of a second, averaged over the clip.
    tenths = np.floor(np.arange(len(v)) / fps * 10 + 1e-6).astype(int)
    tenths = tenths[:np.searchsorted(tenths, tenths[-1] // 10 * 10)]  # whole seconds only
    by_second = np.zeros((tenths[-1] // 10 + 1, 10, *v.shape[1:]))
    np.add.at(by_second, (tenths // 10, tenths % 10), v[:len(tenths)] ** 2)
    by_second /= by_second.sum(1, keepdims=True) + 1e-12
    ticking = np.sort(by_second.mean(0), axis=0)[-2:].sum(0) > 0.6

    t = np.arange(n * block).reshape(n, block) / fps
    phasor = np.einsum("nb...,nb->n...", blocks, np.exp(-2j * np.pi * t))
    in_phase = np.abs(phasor.sum(0)) / (np.abs(phasor).sum(0) + 1e-12) > 0.9
    power = np.abs(phasor) ** 2 / (block / 2) / (energy.sum(1) + 1e-12)
    ticking |= in_phase & (np.median(power, axis=0) > 0.3)
    return stepped | ticking, ticking


def near_stronger_clock(v, ticking):
    """Cells close to a ticking cell that moves more than they do.

    Optical flow smears a clock's motion into its neighbours, and the rest of the text
    line gives false signals too, so the zone is wide: 2 cells up and down and, on a
    16-cell grid, 6 cells sideways. Ticking cells that are
    weaker than their neighbours (compression pulses on a still sheet) are harmless.
    """
    energy = (v ** 2).mean(0).sum(-1)
    source = np.where(ticking.any(-1), energy, 0)
    sideways = 2 * max(2, round(v.shape[2] * 6 / 16)) + 1
    return maximum_filter(source, size=(5, sideways)) > energy


def breathing_band(v, fps, low, high, leak_s):
    """Leaky integration (flow is a speed; breathing is a displacement), then bandpass."""
    x = np.empty_like(v)
    state = np.zeros(v.shape[1:])
    keep = 1 - 1 / (leak_s * fps)
    for i, row in enumerate(v):
        state = state * keep + row
        x[i] = state
    sos = butter(2, [low, high], "band", fs=fps, output="sos")
    return sosfiltfilt(sos, x - x.mean(0), axis=0)


def periodicity(x, clean, fps, low, high, window_s, half_width=None):
    """Share of band power near each frequency, averaged over overlapping windows.

    Averaging windows rewards rhythms that last for the whole clip over short bursts.
    Returns (freqs, array (freqs, *cells)).
    """
    size = min(len(x), int(window_s * fps))
    starts = [s for s in range(0, len(x) - size + 1, size // 2) if clean[s:s + size].mean() >= 0.7]
    starts = starts or [0]
    nfft = max(1024, size)
    freqs = np.fft.rfftfreq(nfft, 1 / fps)
    band = (freqs >= low) & (freqs <= high)
    freqs = freqs[band]
    half = max(1, round((half_width or 0.6 / window_s) / (freqs[1] - freqs[0])))
    i = np.arange(len(freqs))
    taper = np.hanning(size).reshape(-1, *[1] * (x.ndim - 1))
    total = 0
    for s in starts:
        power = np.abs(np.fft.rfft(x[s:s + size] * taper, nfft, axis=0))[band] ** 2
        power /= power.sum(0) + 1e-12
        cum = np.concatenate([np.zeros_like(power[:1]), np.cumsum(power, axis=0)])
        total = total + cum[np.minimum(i + half + 1, len(i))] - cum[np.maximum(i - half, 0)]
    return freqs, total / len(starts)


def choose_cells(score, usable, n_cells, smooth):
    """Pick the frequency its best cells agree on most, then those cells.

    Returns indices into the flattened cell axes, strongest first.
    """
    score = score * usable
    agreed = gaussian_filter(score, (0, smooth, smooth, 0)) if smooth else score
    agreed = agreed * usable  # smoothing must not bring excluded cells back
    flat = agreed.reshape(len(agreed), -1)
    strength = np.sort(flat, axis=1)[:, -n_cells:].mean(1)
    best = int(strength.argmax())
    cells = np.argsort(-flat[best])[:n_cells]
    cells = cells[flat[best][cells] > 0]
    return cells


def combine(x, cells):
    """Average the chosen cells after flipping them to match the strongest one.

    Returns (waveform, coherence), where coherence is the mean correlation between
    the cells: near 1 for breathing seen by all of them, near 0 for noise.

    Motion alone cannot tell breathing in from breathing out, so the sign is chosen
    to make peaks sharper than troughs (breaths are short, pauses are long).
    """
    z = x.reshape(len(x), -1)[:, cells]
    z = z / (z.std(0) + 1e-9)
    z = z * np.sign(z.T @ z[:, 0])
    n = z.shape[1]
    coherence = float(((z.sum(1) ** 2).mean() / n - 1) / (n - 1)) if n > 1 else 0.0
    wave = z.mean(1)
    wave = wave / (wave.std() + 1e-9)
    return (wave if (wave ** 3).mean() >= 0 else -wave), max(0.0, coherence)


def signal_quality(wave, coherence, clean, freq, fps, low, high, window_s):
    """0-1: do the cells move together, and does their average keep a steady rhythm?

    The rhythm may drift by 10% of its rate, so fast breathing is not penalised.
    """
    freqs, share = periodicity(wave[:, None], clean, fps, low, high, window_s,
                               half_width=max(0.6 / window_s, 0.1 * freq))
    steady = share[np.abs(freqs - freq).argmin(), 0]
    return float(np.sqrt(coherence * steady))


def moving_frames(v, cells, fps):
    """Flag frames where the area around the chosen cells moves far more than breathing."""
    grid = v.shape[1]
    area = np.zeros(grid * grid, bool)
    area[cells // 2] = True
    area = binary_dilation(area.reshape(grid, grid))
    speed = np.hypot(v[..., 0], v[..., 1])[:, area].mean(1)
    typical = np.median(maximum_filter1d(speed, int(2 * fps)))
    flagged = speed > max(0.15, 4 * typical)
    return binary_dilation(flagged, iterations=int(round(0.5 * fps)))


def to_segments(flagged, fps):
    runs, n = label(flagged)
    return [[round(float(w[0] / fps), 1), round(float((w[-1] + 1) / fps), 1)]
            for w in (np.flatnonzero(runs == k + 1) for k in range(n))]


def dominant_frequency(wave, fps, low, high):
    nfft = max(8192, len(wave))
    freqs = np.fft.rfftfreq(nfft, 1 / fps)
    power = np.abs(np.fft.rfft(wave * np.hanning(len(wave)), nfft)) ** 2
    power[(freqs < low) | (freqs > high)] = 0
    return float(freqs[power.argmax()])


def find_breaths(wave, fps, freq):
    distance = max(1, int(0.55 * fps / freq))
    return find_peaks(wave, distance=distance, prominence=0.5 * wave.std())[0]


def is_too_shaky(camera, fps):
    """camera: (frames, 2) whole-picture motion in px per frame at 320 px width."""
    return np.mean(np.hypot(camera[:, 0], camera[:, 1]) > 1.0) > 1 / 3


def _result(reason, age_months, bpm=None, **values):
    classification = INCONCLUSIVE
    if reason == "ok":
        bpm = round(bpm, 1)
        classification = classify(bpm, age_months)
        if classification == BORDERLINE:
            reason = "borderline"
    en, hi = REASONS["not_fast" if classification == NOT_FAST else reason]
    result = {
        "bpm": bpm, "bpm_peaks": None, "bpm_fft": None, "confidence": 0.0,
        "clean_seconds": 0.0, "breath_times": [],
        "waveform": {"hz": WAVEFORM_HZ, "values": []}, "flagged_segments": [],
        "classification": classification, "reason_code": reason, "reason": {"en": en, "hi": hi},
    }
    return {**result, **values}


def analyze_motion(motion, age_months, min_clean_seconds=40, settings=Settings()):
    """v2: count anywhere in the picture. Kept to reproduce the v2 evaluation.

    Return (result, debug) from extracted motion. debug is for plots only.
    """
    fast_cutoff(age_months)  # validates the age
    fps, grid = motion.fps, settings.grid
    duration = motion.n_frames / fps
    if motion.brightness < 20:
        return _result("too_dark", age_months), None
    if duration < min_clean_seconds or duration < 10:
        return _result("too_little_clean", age_months, clean_seconds=round(duration, 1)), None

    flow = motion.cells[grid].astype(float)
    camera = np.median(flow, axis=(1, 2))
    if is_too_shaky(camera, fps):
        return _result("too_shaky", age_months), None

    v = flow - camera[:, None, None, :]
    v -= np.median(v, axis=0)
    clock, ticking = clock_like(v, fps)
    usable = motion.usable[grid][..., None] & ~clock & ~near_stronger_clock(v, ticking)[..., None]
    limit = np.percentile(np.abs(v), 90, axis=0) + 1e-6
    clipped = np.clip(v, -limit, limit)  # one big movement must not drown the breaths
    low, high = settings.band_low, upper_band_hz(age_months) * settings.band_scale
    n_cells = max(3, round(settings.top_cells * grid * grid))

    # First pass finds where the child breathes, second pass leaves out big movements there.
    clean = np.ones(len(v), bool)
    for final in (False, True):
        x = breathing_band(clipped * clean[:, None, None, None], fps, low, high, settings.leak)
        freqs, score = periodicity(x, clean, fps, low, high, settings.window_s)
        cells = choose_cells(score, usable, n_cells, settings.smooth_cells)
        if len(cells) < MIN_CELLS:
            return _result("weak_signal", age_months), None
        if not final:
            clean = ~moving_frames(v, cells, fps)

    wave, coherence = combine(x, cells)
    freq = dominant_frequency(wave * clean, fps, low, high)
    quality = signal_quality(wave, coherence, clean, freq, fps, low, high, settings.window_s)
    peaks = find_breaths(wave, fps, freq)
    peaks = peaks[clean[peaks]]
    clean_seconds = clean.mean() * duration
    bpm_peaks = len(peaks) / clean_seconds * 60 if clean_seconds else 0.0
    bpm_fft = freq * 60
    gap = abs(bpm_peaks - bpm_fft)

    if clean_seconds < min_clean_seconds:
        reason = "too_little_clean"
    elif quality < settings.min_quality:
        reason = "weak_signal"
    elif gap > settings.max_disagreement:
        reason = "methods_disagree"
    else:
        reason = "ok"
    times = (np.arange(len(wave)) + 0.5) / fps  # flow sits between two frames
    sampled = np.arange(0, times[-1], 1 / WAVEFORM_HZ)
    result = _result(
        reason, age_months, bpm=bpm_peaks if reason == "ok" else None,
        bpm_peaks=round(bpm_peaks, 1), bpm_fft=round(bpm_fft, 1),
        confidence=round(float(quality * max(0.0, 1 - gap / 10)), 2),
        clean_seconds=round(float(clean_seconds), 1),
        breath_times=[round(float(t), 2) for t in times[peaks]],
        waveform={"hz": WAVEFORM_HZ,
                  "values": [round(float(w), 2) for w in np.interp(sampled, times, wave)]},
        flagged_segments=to_segments(~clean, fps),
    )
    debug = {"times": times, "wave": wave, "grid": grid, "quality": quality,
             "cells": sorted({divmod(int(c) // 2, grid) for c in cells})}
    return result, debug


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
    """Result of analyze() from the motion in the two chest boxes."""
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
        reason, age_months, bpm=float(shown.bpm) if reason == "ok" else None, bpm_peaks=round(float(shown.bpm), 1),
        bpm_fft=round(dominant_frequency(shown.wave * shown.clean, fps, low, high) * 60, 1),
        confidence=round(float(quality * max(0.0, 1 - spread / 10)), 2), clean_seconds=round(float(clean_seconds), 1),
        breath_times=[round(float(t), 2) for t in times[shown.peaks]],
        waveform={"hz": WAVEFORM_HZ,
                  "values": [round(float(w), 2) for w in np.interp(sampled, times, shown.wave)]},
        flagged_segments=to_segments(~shown.clean, fps))


def analyze(video_path, age_months, max_seconds=60, mask=None, min_clean_seconds=40,
            settings=Settings()):
    """Count breaths in the first max_seconds of a video.

    mask: rectangles to ignore, each (x, y, width, height) as fractions of the frame,
    for example an on-screen clock.
    """
    fast_cutoff(age_months)
    motions = box_motions(video_path, max_seconds, mask, settings.grid)
    return analyze_boxes(motions, age_months, min_clean_seconds, settings)


def analyze_whole_picture(video_path, age_months, max_seconds=60, mask=None, min_clean_seconds=40,
                          settings=Settings()):
    """v2. Same arguments and result as analyze(). Kept for evaluation only."""
    fast_cutoff(age_months)
    frames, fps = read_frames(video_path, max_seconds)
    motion = extract_motion(frames, fps, (settings.grid,), mask)
    return analyze_motion(motion, age_months, min_clean_seconds, settings)[0]
