from pathlib import Path

from bad_apple_anything.targets.dolphin import changes, file_name, file_url, grid_size
from bad_apple_anything.video import Frame


def test_grid_has_more_rows_because_cells_are_wide() -> None:
    assert grid_size((480, 360), 24) == (24, 30)


def test_names_sort_column_by_column() -> None:
    names = [file_name(x, y, 3, 0) for x in range(2) for y in range(3)]
    assert names == sorted(names)
    assert names[3] == "00003.black"


def test_changes_renames_only_the_pixels_that_differ() -> None:
    old = Frame(2, 2, bytes([0, 1, 0, 1]))
    new = Frame(2, 2, bytes([0, 0, 1, 1]))
    assert changes(old, new) == [
        ("00002.white", "00002.black"),
        ("00001.black", "00001.white"),
    ]


def test_file_url_keeps_exclamation_marks() -> None:
    assert file_url(Path("/tmp/Bad Apple!!/a#1")) == "file:///tmp/Bad%20Apple!!/a%231"
