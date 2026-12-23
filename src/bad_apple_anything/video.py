"""Read a video file as a stream of small frames, using ffmpeg."""

import json
import subprocess
from collections.abc import Iterator
from fractions import Fraction
from pathlib import Path
from typing import NamedTuple

DEFAULT_VIDEO = Path("media/bad-apple.mp4")
DEFAULT_THRESHOLD = 128


class VideoError(Exception):
    """The video cannot be read."""


class VideoInfo(NamedTuple):
    width: int
    height: int
    fps: float


class Frame(NamedTuple):
    """A picture with one byte per pixel, row by row.

    Black-and-white frames use 1 for white and 0 for black. Gray frames use 0 to 255.
    """

    width: int
    height: int
    pixels: bytes

    def row(self, y: int) -> bytes:
        return self.pixels[y * self.width : (y + 1) * self.width]


def probe(path: Path) -> VideoInfo:
    """Return the size and frame rate of the first video stream."""
    if not path.is_file():
        raise VideoError(f"video not found: {path}\nSee the Video section of README.md to get it.")
    command = ["ffprobe", "-v", "error", "-select_streams", "v:0", "-of", "json"]
    command += ["-show_entries", "stream=width,height,avg_frame_rate", str(path)]
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=True)
    except FileNotFoundError:
        raise VideoError("ffprobe not found: install ffmpeg first") from None
    except subprocess.CalledProcessError as error:
        raise VideoError(f"cannot read {path}: {error.stderr.strip()}") from None
    streams = json.loads(result.stdout)["streams"]
    if not streams:
        raise VideoError(f"no video stream in {path}")
    stream = streams[0]
    return VideoInfo(stream["width"], stream["height"], float(Fraction(stream["avg_frame_rate"])))


def fit(source: tuple[int, int], bounds: tuple[int, int]) -> tuple[int, int]:
    """Return the largest size with the source's aspect ratio that fits in the bounds."""
    scale = min(bounds[0] / source[0], bounds[1] / source[1])
    return max(1, int(source[0] * scale)), max(1, int(source[1] * scale))


def binarize(gray: bytes, threshold: int = DEFAULT_THRESHOLD) -> bytes:
    """Turn 8-bit gray pixels into 1 (at or above the threshold) and 0 (below it)."""
    return gray.translate(bytes(value >= threshold for value in range(256)))


def read_frames(
    path: Path, width: int, height: int, threshold: int | None = DEFAULT_THRESHOLD
) -> Iterator[Frame]:
    """Decode the video lazily, scaled to the given size. Without a threshold, frames are gray."""
    command = ["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-map", "0:v:0"]
    command += ["-vf", f"scale={width}:{height}:flags=area", "-pix_fmt", "gray"]
    command += ["-f", "rawvideo", "-"]
    size = width * height
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    assert process.stdout is not None
    try:
        while len(gray := process.stdout.read(size)) == size:
            pixels = gray if threshold is None else binarize(gray, threshold)
            yield Frame(width, height, pixels)
    finally:
        process.kill()
        process.stdout.close()
        process.wait()
