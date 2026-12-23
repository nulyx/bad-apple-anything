"""Play the video in the terminal, with half blocks or ASCII characters."""

import shutil
import sys
from collections.abc import Callable, Iterator
from pathlib import Path

from bad_apple_anything.playback import AudioClock, Stats, WallClock, play
from bad_apple_anything.video import Frame, fit, probe, read_frames

# Indexed by [top pixel][bottom pixel].
BLOCKS = ((" ", "▄"), ("▀", "█"))
# From black to white.
ASCII_RAMP = " .:-=+*#%@"
# Maps each gray level to the code of its character, for bytes.translate().
ASCII_TABLE = bytes(ord(ASCII_RAMP[gray * len(ASCII_RAMP) // 256]) for gray in range(256))

ENTER = "\x1b[?1049h\x1b[?25l\x1b[38;2;255;255;255m\x1b[48;2;0;0;0m\x1b[2J"
LEAVE = "\x1b[0m\x1b[?25h\x1b[?1049l"
# Synchronized output: the terminal shows the whole frame at once, without tearing.
BEGIN_FRAME = "\x1b[?2026h"
END_FRAME = "\x1b[?2026l"


def render_blocks(frame: Frame) -> list[str]:
    """Return a black-and-white frame as lines of half-block characters. The height must be even."""
    return [
        "".join(
            BLOCKS[top][bottom] for top, bottom in zip(frame.row(y), frame.row(y + 1), strict=True)
        )
        for y in range(0, frame.height, 2)
    ]


def render_ascii(frame: Frame) -> list[str]:
    """Return a gray frame as lines of ASCII characters, one pixel each."""
    text = frame._replace(pixels=frame.pixels.translate(ASCII_TABLE))
    return [text.row(y).decode("ascii") for y in range(text.height)]


def run_blocks(video: Path, audio: bool, threshold: int) -> Stats:
    info = probe(video)
    columns, lines = shutil.get_terminal_size()
    width, height = fit((info.width, info.height), (columns, lines * 2))
    height = max(2, height - height % 2)
    frames = read_frames(video, width, height, threshold)
    return _show(frames, (width, height // 2), render_blocks, video, info.fps, audio)


def run_ascii(video: Path, audio: bool) -> Stats:
    info = probe(video)
    # A character cell is about twice as tall as it is wide.
    width, height = fit((info.width * 2, info.height), tuple(shutil.get_terminal_size()))
    frames = read_frames(video, width, height, threshold=None)
    return _show(frames, (width, height), render_ascii, video, info.fps, audio)


def _show(
    frames: Iterator[Frame],
    size: tuple[int, int],
    render: Callable[[Frame], list[str]],
    video: Path,
    fps: float,
    audio: bool,
) -> Stats:
    """Play the frames in the middle of the terminal. The size is in character cells."""
    columns, lines = shutil.get_terminal_size()
    left = (columns - size[0]) // 2 + 1
    top = (lines - size[1]) // 2 + 1

    def draw(frame: Frame) -> None:
        rows = (f"\x1b[{top + y};{left}H{line}" for y, line in enumerate(render(frame)))
        sys.stdout.write(BEGIN_FRAME + "".join(rows) + END_FRAME)
        sys.stdout.flush()

    sys.stdout.write(ENTER)
    try:
        if audio:
            with AudioClock(video) as clock:
                return play(frames, fps, clock.position, draw)
        return play(frames, fps, WallClock().position, draw)
    finally:
        sys.stdout.write(LEAVE)
        sys.stdout.flush()
