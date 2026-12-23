"""Play the video in the terminal, with half blocks or ASCII characters."""

import shutil
import sys
from collections.abc import Callable, Iterator
from pathlib import Path

from bad_apple_anything.playback import Stats, play_video
from bad_apple_anything.text import ascii_size, blocks_size, render_ascii, render_blocks
from bad_apple_anything.video import Frame, probe, read_frames

ENTER = "\x1b[?1049h\x1b[?25l\x1b[38;2;255;255;255m\x1b[48;2;0;0;0m\x1b[2J"
LEAVE = "\x1b[0m\x1b[?25h\x1b[?1049l"
# Synchronized output: the terminal shows the whole frame at once, without tearing.
BEGIN_FRAME = "\x1b[?2026h"
END_FRAME = "\x1b[?2026l"


def run_blocks(video: Path, audio: bool, threshold: int) -> Stats:
    info = probe(video)
    width, height = blocks_size(info, *shutil.get_terminal_size())
    frames = read_frames(video, width, height, threshold)
    return _show(frames, (width, height // 2), render_blocks, video, info.fps, audio)


def run_ascii(video: Path, audio: bool) -> Stats:
    info = probe(video)
    width, height = ascii_size(info, *shutil.get_terminal_size())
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
        return play_video(video, frames, fps, audio, draw)
    finally:
        sys.stdout.write(LEAVE)
        sys.stdout.flush()
