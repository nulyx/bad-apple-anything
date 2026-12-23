from bad_apple_anything.targets.calc import changed_runs
from bad_apple_anything.video import Frame


def test_changed_runs_groups_pixels_by_color() -> None:
    old = Frame(5, 3, bytes([0, 0, 0, 0, 0]) + bytes([1, 1, 0, 0, 1]) + bytes([1, 0, 1, 0, 1]))
    new = Frame(5, 3, bytes([1, 1, 0, 1, 1]) + bytes([0, 0, 1, 1, 1]) + bytes([1, 0, 1, 0, 1]))

    black, white = changed_runs(new, old)

    assert black == [(1, 0, 1)]
    assert white == [(0, 0, 1), (0, 3, 4), (1, 2, 3)]
