from bad_apple_anything.targets.terminal import render
from bad_apple_anything.video import Frame


def test_render_packs_two_rows_into_one_line() -> None:
    frame = Frame(4, 2, bytes([0, 0, 1, 1]) + bytes([0, 1, 0, 1]))

    assert render(frame) == [" ▄▀█"]
