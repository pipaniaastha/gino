"""analyze() on whole videos: counting inside the chest boxes (v3)."""
import json

import cv2
import numpy as np
import pytest

from core.analyze import analyze, analyze_whole_picture
from core.boxes import GUIDE, chest_boxes, crop, mask_in_box
from test_analyze import FPS, breathing_frames


@pytest.fixture
def video(tmp_path):
    def write(frames):
        path = tmp_path / "clip.avi"
        size = frames.shape[2], frames.shape[1]
        out = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), FPS, size)
        assert out.isOpened()
        for frame in frames:
            out.write(cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR))
        out.release()
        return path
    return write


def with_slow_mover(frames, bpm=23):
    """Add something at the edge that moves slowly and far, like the adult holding the child."""
    out = frames.copy()
    texture = np.random.default_rng(5).integers(0, 255, (80, 110)).astype(np.uint8)
    texture = cv2.GaussianBlur(texture, (0, 0), 2)
    for i, frame in enumerate(out):
        shift = round(4 * np.sin(2 * np.pi * bpm / 60 * i / FPS))
        frame[50 + shift:130 + shift, :30] = texture[:, :30]
    return out


@pytest.mark.parametrize("bpm,age,expected", [(30, 6, "NOT_FAST"), (45, 24, "FAST"), (66, 6, "FAST")])
def test_counts_breathing_in_the_box(video, bpm, age, expected):
    result = analyze(video(breathing_frames(bpm)), age)
    assert abs(result["bpm"] - bpm) <= 2
    assert result["classification"] == expected
    assert len(result["breath_times"]) == pytest.approx(bpm, abs=2)


def test_ignores_a_slow_mover_outside_the_box(video):
    result = analyze(video(with_slow_mover(breathing_frames(66))), 6)
    assert result["classification"] == "FAST" and abs(result["bpm"] - 66) <= 2


def test_same_result_keys_and_plain_json_as_v2(video):
    path = video(breathing_frames(30))
    new, old = analyze(path, 6), analyze_whole_picture(path, 6)
    assert list(new) == list(old)
    assert json.loads(json.dumps(new)) == new
    assert "does not mean the child is well" in new["reason"]["en"] and new["reason"]["hi"]


def test_unsafe_videos_are_inconclusive(video):
    assert analyze(video(breathing_frames(0)), 6)["classification"] == "INCONCLUSIVE"
    assert analyze(video(breathing_frames(0, clock=True)), 6)["classification"] == "INCONCLUSIVE"
    assert analyze(video(breathing_frames(30) // 12), 6)["reason_code"] == "too_dark"
    assert analyze(video(breathing_frames(30, seconds=30)), 6)["reason_code"] == "too_little_clean"


def test_shaky_video_is_inconclusive(video):
    rng = np.random.default_rng(0)
    shaken = np.stack([np.roll(f, rng.integers(-6, 7, 2), (0, 1)) for f in breathing_frames(30)])
    assert analyze(video(shaken), 6)["classification"] == "INCONCLUSIVE"


def test_guide_matches_the_app():
    css = open("web/styles.css", encoding="utf-8").read()
    left, top, right, bottom = GUIDE
    inset = f"inset: {top:.0%} {1 - right:.0%} {1 - bottom:.0%}"
    assert inset in css and round(left + right, 9) == 1


@pytest.mark.parametrize("width,height", [(1920, 1080), (1280, 720), (720, 1280), (720, 960), (640, 480)])
def test_boxes_stay_in_the_picture_and_differ(width, height):
    small, wide = (np.array(b) for b in chest_boxes(width, height))
    for box in (small, wide):
        assert (box >= -1e-9).all() and (box <= 1 + 1e-9).all() and (box[2:] > box[:2]).all()
    area = lambda b: np.prod(b[2:] - b[:2])
    assert area(wide) > 1.2 * area(small)


def test_crop_and_mask_in_box():
    picture = np.zeros((1080, 1920), np.uint8)
    assert crop(picture, GUIDE).shape == (133, 320)
    assert crop(picture, chest_boxes(1920, 1080)[0]).shape[1] == 240
    assert mask_in_box([(0, 0, 0.1, 0.1)], GUIDE) == []
    assert np.allclose(mask_in_box([(0, 0, 0.5, 0.52)], GUIDE), [(0, 0, 0.5, 0.5)])
