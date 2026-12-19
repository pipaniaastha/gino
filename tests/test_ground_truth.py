import numpy as np
import pytest
from scipy.ndimage import gaussian_filter1d

from ground_truth import breath_times, breaths_per_minute, warnings_for
from list_videos import load_splits, split_for


def make_label(samples, n=600):
    events = np.zeros(n)
    events[samples] = 1
    return gaussian_filter1d(events, 2)


def test_recovers_breaths_at_edges_and_close_together():
    samples = [0, 20, 22, 300, 599]
    assert breath_times(make_label(samples)) == [0.0, 2.0, 2.2, 30.0, 59.9]


def test_no_breaths():
    assert breath_times(np.zeros(600)) == []


def test_rejects_continuous_waveform():
    with pytest.raises(ValueError):
        breath_times(np.sin(np.arange(600) / 5))


def test_rate_uses_label_duration():
    assert breaths_per_minute(30, 600) == 30
    assert breaths_per_minute(30, 300) == 60


def test_warnings():
    assert warnings_for([1.0, 3.0], 30) == []
    assert len(warnings_for([1.0, 1.2, 20.0], 14)) == 3
    assert warnings_for([], 15) == warnings_for([], 90) == []


def test_splits_are_by_subject_and_unknown_is_final():
    splits = load_splits()
    assert [split_for(s, splits) for s in ("S01", "S08", "S09", "BD_RR", "new")] == [
        "tune", "tune", "final", "final", "final"]
