from common import match_breaths, outside, speed_up_index


def test_matching_is_one_to_one_within_tolerance():
    assert match_breaths([1.0, 1.2, 5.0], [1.1, 4.4]) == 1
    assert match_breaths([1.0, 3.0], [1.5, 3.4]) == 2
    assert match_breaths([], [1.0]) == 0


def test_outside_segments():
    assert outside([1, 5, 9], [[4, 6]]) == [1, 9]


def test_speed_up_index():
    assert speed_up_index(6, 2.0).tolist() == [0, 2, 4]
    assert speed_up_index(7, 1.5).tolist() == [0, 1, 3, 4, 6]
