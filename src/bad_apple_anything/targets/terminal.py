"""Play the video in the terminal, two pixels per character cell."""

import shutil
import sys
from pathlib import Path

from bad_apple_anything.playback import AudioClock, Stats, WallClock, play
from bad_apple_anything.video import Frame, fit, probe, read_frames

# Indexed by [top pixel][bottom pixel].
BLOCKS = ((" ", "▄"), ("▀", "█"))

ENTER = "\x1b[?1049h\x1b[?25l\x1b[38;2;255;255;255m\x1b[48;2;0;0;0m\x1b[2J"
LEAVE = "\x1b[0m\x1b[?25h\x1b[?1049l"
# Synchronized output: the terminal shows the whole frame at once, without tearing.
BEGIN_FRAME = "\x1b[?2026h"
END_FRAME = "\x1b[?2026l"


def render(frame: Frame) -> list[str]:
    """Return the frame as lines of half-block characters. The height must be even."""
    return [
        "".join(
            BLOCKS[top][bottom] for top, bottom in zip(frame.row(y), frame.row(y + 1), strict=True)
        )
        for y in range(0, frame.height, 2)
    ]


def run(video: Path, threshold: int, audio: bool) -> Stats:
    info = probe(video)
    columns, lines = shutil.get_terminal_size()
    width, height = fit((info.width, info.height), (columns, lines * 2))
    height = max(2, height - height % 2)
    left = (columns - width) // 2 + 1
    top = (lines - height // 2) // 2 + 1

    def draw(frame: Frame) -> None:
        rows = (f"\x1b[{top + y};{left}H{line}" for y, line in enumerate(render(frame)))
        sys.stdout.write(BEGIN_FRAME + "".join(rows) + END_FRAME)
        sys.stdout.flush()

    frames = read_frames(video, width, height, threshold)
    sys.stdout.write(ENTER)
    try:
        if audio:
            with AudioClock(video) as clock:
                return play(frames, info.fps, clock.position, draw)
        return play(frames, info.fps, WallClock().position, draw)
    finally:
        sys.stdout.write(LEAVE)
        sys.stdout.flush()
