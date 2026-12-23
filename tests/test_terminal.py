from bad_apple_anything.targets.terminal import render_ascii, render_blocks
from bad_apple_anything.video import Frame


def test_render_blocks_packs_two_rows_into_one_line() -> None:
    frame = Frame(4, 2, bytes([0, 0, 1, 1]) + bytes([0, 1, 0, 1]))

    assert render_blocks(frame) == [" ▄▀█"]


def test_render_ascii_maps_gray_levels_to_characters() -> None:
    frame = Frame(3, 2, bytes([0, 128, 255]) + bytes([255, 30, 0]))

    assert render_ascii(frame) == [" +@", "@. "]
