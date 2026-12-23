"""Play the video in htop's process list. Every row is the name of a running process."""

import itertools
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from bad_apple_anything.playback import Stats, StopPlayback, TargetError, play_video
from bad_apple_anything.text import ascii_size, render_ascii
from bad_apple_anything.video import Frame, probe, read_frames

TITLE = "Bad Apple!!"
# htop cannot refresh more often than this.
MAX_FPS = 10
# Two lines of meters, the column names, the selected row with the title, and the function keys.
OTHER_LINES = 5
# The PID and CPU% columns. PIDs have up to 7 digits.
OTHER_COLUMNS = 14

CONFIG = """\
htop_version=3.5.3
config_reader_min_version=3
fields=0 46 1
header_margin=0
screen_tabs=0
update_process_names=1
highlight_base_name=0
highlight_deleted_exe=0
highlight_changes=0
show_program_path=1
show_merged_command=0
header_layout=two_50_50
column_meters_0=CPU Memory
column_meter_modes_0=1 1
column_meters_1=Tasks LoadAverage
column_meter_modes_1=2 2
screen:Main=PID PERCENT_CPU Command
.sort_key=PID
.sort_direction=1
.tree_view=0
"""


def run(video: Path, audio: bool) -> Stats:
    info = probe(video)
    if shutil.which("htop") is None:
        raise TargetError("htop not found: install it first")
    columns, lines = shutil.get_terminal_size()
    # htop replaces everything but ASCII in process names, so half blocks do not work here.
    width, height = ascii_size(info, columns - OTHER_COLUMNS, lines - OTHER_LINES)
    if width < 1 or height < 1:
        raise TargetError("the terminal is too small")

    count, size = height + 1, max(width, len(TITLE))
    script = Path(__file__).with_name("htop_rows.py")
    command = [sys.executable, "-I", "-S", str(script), str(count), str(size), "x" * size]
    rows = subprocess.Popen(
        command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, start_new_session=True
    )
    assert rows.stdin is not None and rows.stdout is not None
    names = rows.stdin
    pids = [int(rows.stdout.readline()) for _ in range(count)]
    # htop sorts by PID, and PIDs start again from a low number after the highest one.
    order = sorted(range(count), key=pids.__getitem__)

    def rename(lines: list[str]) -> None:
        by_child = [b""] * count
        for child, line in zip(order, [TITLE, *lines], strict=True):
            by_child[child] = line.encode("ascii").ljust(size, b"\0")
        names.write(b"".join(by_child))
        names.flush()

    with tempfile.TemporaryDirectory(prefix="bad-apple-") as directory:
        config = Path(directory) / "htoprc"
        config.write_text(CONFIG)
        rename([" " * width] * height)
        htop = subprocess.Popen(
            ["htop", "--readonly", "--delay=1", "--pid=" + ",".join(map(str, pids))],
            env={**os.environ, "HTOPRC": str(config)},
        )

        def draw(frame: Frame) -> None:
            if htop.poll() is not None:
                raise StopPlayback
            rename(render_ascii(frame))

        try:
            step = max(1, round(info.fps / MAX_FPS))
            frames = itertools.islice(read_frames(video, width, height, None), 0, None, step)
            return play_video(video, frames, info.fps / step, audio, draw)
        finally:
            # On SIGTERM, htop restores the terminal before it exits.
            htop.terminate()
            htop.wait()
            names.close()
            rows.stdout.close()
            rows.wait()
