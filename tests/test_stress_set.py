import numpy as np
import pytest

from scripts.make_stress_set import CHALLENGES, N_CLIPS, breathing, clear_of, label_row, stress_specs


@pytest.mark.parametrize("rate", [20, 45, 80])
@pytest.mark.parametrize("seed", range(5))
def test_breathing_has_exactly_the_labelled_rate(rate, seed):
    height = breathing(np.arange(0, 65, 0.01), rate, np.random.default_rng(seed))[:6000]
    above = height > 0.4
    assert np.sum(above & ~np.roll(above, 1)) == rate  # roll joins a breath cut at 60 s to its start


def test_stress_set_mix():
    specs = stress_specs()
    rows = [label_row(spec) for spec in specs]
    assert len(specs) == N_CLIPS and stress_specs() == specs  # the same every time
    assert sum(row["rate"] >= 45 for row in rows) == N_CLIPS / 2
    assert min(row["rate"] for row in rows) == 20 and max(row["rate"] for row in rows) == 80
    assert sum(row["challenges"] == "none" for row in rows) == 12
    assert 0.75 < np.mean([row["chest_in_guide"] for row in rows]) < 0.95
    for name, count in CHALLENGES.items():
        assert count <= sum(name in spec["challenges"] for spec in specs) <= count + 12


def test_distractors_are_slow_and_away_from_the_chest():
    others = [(spec, spec["distractor"]) for spec in stress_specs() if "distractor" in spec]
    assert all(15 <= other["rate"] <= 30 and abs(other["rate"] - spec["rate"]) >= 4 for spec, other in others)
    assert all(clear_of(*other["place"], spec["chest"], margin=1) for spec, other in others)
    assert 0.3 < np.mean([other["strength"] > 1 for _, other in others]) < 0.9
