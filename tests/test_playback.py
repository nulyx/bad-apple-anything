from bad_apple_anything.playback import StopPlayback, parse_position, play
from bad_apple_anything.video import Frame


class FakeTime:
    def __init__(self) -> None:
        self.now = 0.0

    def position(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


def numbered_frames(count: int) -> list[Frame]:
    return [Frame(1, 1, bytes([index])) for index in range(count)]


def test_play_shows_every_frame_on_time() -> None:
    time = FakeTime()
    shown_at: list[float] = []

    stats = play(
        numbered_frames(4), 4, time.position, lambda _: shown_at.append(time.now), time.sleep
    )

    assert stats == (4, 0)
    assert all(abs(at - index / 4) < 1e-6 for index, at in enumerate(shown_at))


def test_play_skips_late_frames() -> None:
    time = FakeTime()
    shown: list[int] = []

    def slow_draw(frame: Frame) -> None:
        shown.append(frame.pixels[0])
        time.now += 0.75  # three frames long

    stats = play(numbered_frames(8), 4, time.position, slow_draw, time.sleep)

    assert stats.shown + stats.skipped == 8
    assert stats.skipped > 0
    # Each frame shown is at most one frame late, however slow drawing is.
    assert shown == [0, 2, 5]


def test_parse_position() -> None:
    assert parse_position(b"   1.23 M-A: -0.000 fd=0\r   1.26 M-A:  0.000 fd=0\r") == 1.26
    assert parse_position(b"    nan M-A:    nan fd=0\r") is None
    assert parse_position(b"  -0.03 M-A:  0.000 fd=0\r") == -0.03


def test_play_ends_when_the_target_closes() -> None:
    time = FakeTime()

    def draw(frame: Frame) -> None:
        if frame.pixels[0] == 2:
            raise StopPlayback

    assert play(numbered_frames(5), 4, time.position, draw, time.sleep) == (2, 0)
