"""Show frames at the right time, dropping the ones that are already late."""

import re
import subprocess
import threading
import time
from collections.abc import Callable, Iterable
from pathlib import Path
from types import TracebackType
from typing import NamedTuple, Self

from bad_apple_anything.video import Frame

# How long to wait for ffplay to start before playing without sound.
AUDIO_START_TIMEOUT = 3.0
MAX_SLEEP = 0.05


class TargetError(Exception):
    """A target program cannot be used."""


class StopPlayback(Exception):
    """Raised by a target's draw function when its program has been closed."""


class Stats(NamedTuple):
    shown: int
    skipped: int


class WallClock:
    """Playback position when there is no sound: the time since the first call."""

    def __init__(self) -> None:
        self._start: float | None = None

    def position(self) -> float:
        now = time.monotonic()
        if self._start is None:
            self._start = now
        return now - self._start


class AudioClock:
    """Play the sound with ffplay and follow the position that it reports.

    The position stays at 0 until the sound really starts, so the picture waits for it. If ffplay
    cannot play, the position follows the wall clock instead.
    """

    def __init__(self, path: Path) -> None:
        command = ["ffplay", "-nodisp", "-vn", "-autoexit", "-loglevel", "error", "-stats"]
        self._created = time.monotonic()
        # The monotonic time at which the position was 0, once known.
        self._origin: float | None = None
        self._process: subprocess.Popen[bytes] | None = None
        try:
            self._process = subprocess.Popen(
                [*command, str(path)],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
        except FileNotFoundError:
            return
        threading.Thread(target=self._follow, daemon=True).start()

    def _follow(self) -> None:
        assert self._process is not None and self._process.stderr is not None
        # ffplay rewrites one status line, such as "  12.34 M-A:  0.000 ...", using "\r".
        while chunk := self._process.stderr.read1(4096):
            if (position := parse_position(chunk)) is not None:
                self._origin = time.monotonic() - position

    def position(self) -> float:
        now = time.monotonic()
        if self._origin is None:
            failed = self._process is None or self._process.poll() is not None
            if not failed and now - self._created < AUDIO_START_TIMEOUT:
                return 0.0
            self._origin = now
        return now - self._origin

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if self._process is not None:
            self._process.kill()
            self._process.wait()


def parse_position(status: bytes) -> float | None:
    """Return the last playback position in ffplay's status output, if there is one."""
    positions = re.findall(rb"(-?\d+\.\d+) [AM]-", status)
    return float(positions[-1]) if positions else None


def play(
    frames: Iterable[Frame],
    fps: float,
    position: Callable[[], float],
    draw: Callable[[Frame], None],
    sleep: Callable[[float], None] = time.sleep,
) -> Stats:
    """Draw each frame when the position reaches it, skipping frames whose time has passed.

    Playback ends early if drawing raises StopPlayback.
    """
    shown = skipped = 0
    for index, frame in enumerate(frames):
        due = index / fps
        while (wait := due - position()) > 0:
            sleep(min(wait, MAX_SLEEP))
        if -wait > 1 / fps:
            skipped += 1
            continue
        try:
            draw(frame)
        except StopPlayback:
            break
        shown += 1
    return Stats(shown, skipped)


def play_video(
    video: Path, frames: Iterable[Frame], fps: float, audio: bool, draw: Callable[[Frame], None]
) -> Stats:
    """Play the frames, in time with the video's sound if audio is on."""
    if audio:
        with AudioClock(video) as clock:
            return play(frames, fps, clock.position, draw)
    return play(frames, fps, WallClock().position, draw)
