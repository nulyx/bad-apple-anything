import random

from bad_apple_anything.targets.windows import Rect, split
from bad_apple_anything.video import Frame


def test_split_takes_the_largest_rectangle_first() -> None:
    # A 5x4 block with one more pixel to the right of its first row.
    rows = [bytes([1] * 6), *[bytes([1] * 5 + [0])] * 3]

    assert split(Frame(6, 4, b"".join(rows))) == [Rect(0, 0, 5, 4), Rect(5, 0, 1, 1)]


def test_split_of_a_black_frame_is_empty() -> None:
    assert split(Frame(4, 3, bytes(12))) == []


def test_split_covers_every_white_pixel_once() -> None:
    generator = random.Random(1)
    for density in (0.2, 0.5, 0.9):
        pixels = bytes(generator.random() < density for _ in range(24 * 18))
        covered = bytearray(24 * 18)
        for rect in split(Frame(24, 18, pixels)):
            for y in range(rect.y, rect.y + rect.height):
                for x in range(rect.x, rect.x + rect.width):
                    covered[y * 24 + x] += 1
        assert covered == pixels
