import cv2
import numpy as np
import pytest

from core.analyze import analyze_motion, analyze, choose_cells, classify, clock_like, is_fast, to_segments
from core.motion import Motion, apply_mask, extract_motion, usable_cells

FPS = 10
GRIDS = (8, 16, 24)


def textured(seed=0):
    noise = np.random.default_rng(seed).integers(40, 200, (180, 320)).astype(np.float32)
    return cv2.GaussianBlur(noise, (0, 0), 3)


def breathing_frames(bpm, seconds=60, clock=False, noise=1.0):
    """A still, textured scene whose centre moves up and down like a chest."""
    base = cv2.normalize(textured(), None, 40, 200, cv2.NORM_MINMAX)
    rng = np.random.default_rng(1)
    ys, xs = np.mgrid[0:180, 0:320].astype(np.float32)
    bump = np.exp(-(((xs - 160) / 50) ** 2 + ((ys - 90) / 35) ** 2)).astype(np.float32)
    frames = []
    for i in range(seconds * FPS):
        shift = 0.6 * np.sin(2 * np.pi * bpm / 60 * i / FPS) if bpm else 0
        f = cv2.remap(base, xs, (ys + shift * bump).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        f = f + rng.normal(0, noise, f.shape)
        f = np.clip(f, 0, 255).astype(np.uint8)
        if clock:
            cv2.rectangle(f, (95, 40), (225, 85), 0, -1)
            cv2.putText(f, f"12:30:{i // FPS % 60:02d}", (98, 72), 0, 0.9, 255, 2)
        frames.append(f)
    return np.stack(frames)


def run(frames, age=6, mask=None, **kwargs):
    return analyze_motion(extract_motion(frames, FPS, GRIDS, mask), age, **kwargs)[0]


@pytest.mark.parametrize("bpm,expected", [(30, "NOT_FAST"), (66, "FAST")])
def test_counts_synthetic_breathing(bpm, expected):
    result = run(breathing_frames(bpm))
    assert abs(result["bpm"] - bpm) <= 2
    assert result["classification"] == expected
    assert len(result["breath_times"]) == pytest.approx(bpm, abs=2)


def test_no_breathing_is_inconclusive():
    result = run(breathing_frames(0))
    assert result["classification"] == "INCONCLUSIVE" and result["bpm"] is None


@pytest.mark.parametrize("noise", [0.0, 0.3, 1.0])
def test_unmasked_clock_never_gives_an_answer(noise):
    result = run(breathing_frames(0, clock=True, noise=noise))
    assert result["classification"] == "INCONCLUSIVE"


def test_breathing_beside_unmasked_clock():
    assert run(breathing_frames(30, clock=True))["classification"] != "FAST"


def test_masked_clock():
    mask = [(90 / 320, 35 / 180, 140 / 320, 55 / 180)]
    assert run(breathing_frames(0, clock=True), mask=mask)["classification"] == "INCONCLUSIVE"


def test_dark_and_short_videos_are_inconclusive():
    assert run(breathing_frames(30) // 12)["reason_code"] == "too_dark"
    assert run(breathing_frames(30, seconds=30))["reason_code"] == "too_little_clean"
    assert run(breathing_frames(30, seconds=30), min_clean_seconds=20)["classification"] == "NOT_FAST"


def test_shaky_camera_is_inconclusive():
    rng = np.random.default_rng(0)
    cells = {g: np.repeat(rng.normal(0, 3, (599, 1, 1, 2)), g, 1).repeat(g, 2) for g in GRIDS}
    motion = Motion(cells, {g: usable_cells(g, None) for g in GRIDS}, FPS, 600, 100.0)
    assert analyze_motion(motion, 6)[0]["reason_code"] == "too_shaky"


def test_reasons_are_bilingual():
    reason = run(breathing_frames(0))["reason"]
    assert reason["en"] and reason["hi"]


@pytest.mark.parametrize("bpm,age,expected", [
    (57.9, 1, "NOT_FAST"), (58, 1, "BORDERLINE"), (60, 1, "BORDERLINE"), (62, 1, "BORDERLINE"),
    (62.1, 1, "FAST"), (47.9, 2, "NOT_FAST"), (50, 11, "BORDERLINE"), (52.1, 11, "FAST"),
    (37.9, 12, "NOT_FAST"), (38, 12, "BORDERLINE"), (42, 59, "BORDERLINE"), (42.1, 59, "FAST")])
def test_cutoffs(bpm, age, expected):
    assert classify(bpm, age) == expected


@pytest.mark.parametrize("bpm,age,expected", [
    (59.9, 1, False), (60, 1, True), (49.9, 2, False), (50, 11, True), (39.9, 12, False), (40, 59, True)])
def test_is_fast_is_the_plain_cutoff(bpm, age, expected):
    assert is_fast(bpm, age) is expected


def test_not_fast_is_never_reassuring():
    reason = run(breathing_frames(30))["reason"]
    assert "does not mean the child is well" in reason["en"]
    assert "If you are worried, see a health worker." in reason["en"]
    assert "इसका मतलब यह नहीं कि बच्चा ठीक है" in reason["hi"]


def test_borderline_keeps_count_and_gives_reason():
    result = run(breathing_frames(50))
    assert result["classification"] == "BORDERLINE" and result["reason_code"] == "borderline"
    assert abs(result["bpm"] - 50) <= 2 and len(result["breath_times"]) > 40
    assert result["reason"] == {"en": "Close to the fast-breathing limit — count again",
                                "hi": "तेज़ साँस की सीमा के पास — फिर से गिनें"}


def test_bad_input_raises():
    with pytest.raises(ValueError):
        classify(30, 60)
    with pytest.raises(ValueError):
        analyze("missing.mp4", 6)


@pytest.mark.parametrize("fps", [7.5, 10, 12.5])
def test_clock_like_cells(fps):
    t = np.arange(int(60 * fps)) / fps
    ticks = (np.diff(np.floor(t + 1e-6), prepend=-1) > 0) * 1.0
    locked = np.sin(2 * np.pi * t)
    drifting = np.sin(2 * np.pi * (t + 0.4 * np.sin(2 * np.pi * t / 25)))
    breathing = np.sin(2 * np.pi * 0.5 * t)
    cells = np.stack([ticks, locked, drifting, breathing], axis=1)
    assert clock_like(cells, fps)[0].tolist() == [True, True, False, False]


def test_excluded_cells_are_never_chosen():
    score = np.random.default_rng(0).random((50, 16, 16, 2))
    usable = np.zeros((16, 16, 2), bool)
    usable[5:7, 5:7] = True
    cells = choose_cells(score, usable, 20, smooth=0.7)
    assert len(cells) == 8 and usable.reshape(-1)[cells].all()


def test_mask_paints_frames_and_drops_cells():
    mask = [(0, 0, 0.25, 0.25)]
    frames = apply_mask(np.arange(2 * 20 * 40, dtype=np.uint8).reshape(2, 20, 40), mask)
    assert len(np.unique(frames[:, :5, :10])) == 1
    usable = usable_cells(16, mask)
    assert not usable[:4, :4].any() and usable[8, 8]


def test_segments():
    flagged = np.array([0, 1, 1, 0, 0, 1], bool)
    assert to_segments(flagged, 10) == [[0.1, 0.3], [0.5, 0.6]]
