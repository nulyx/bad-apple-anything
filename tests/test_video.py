import shutil
import subprocess
from pathlib import Path

import pytest

from bad_apple_anything.video import VideoError, binarize, fit, probe, read_frames


def test_binarize_uses_threshold() -> None:
    assert binarize(bytes([0, 99, 100, 255]), threshold=100) == bytes([0, 0, 1, 1])


@pytest.mark.parametrize(
    ("bounds", "expected"),
    [((80, 48), (64, 48)), ((40, 200), (40, 30)), ((1, 1), (1, 1))],
)
def test_fit_keeps_aspect_ratio(bounds: tuple[int, int], expected: tuple[int, int]) -> None:
    assert fit((480, 360), bounds) == expected


def test_probe_reports_missing_video(tmp_path: Path) -> None:
    with pytest.raises(VideoError, match="video not found"):
        probe(tmp_path / "missing.mp4")


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")
def test_reads_generated_video(tmp_path: Path) -> None:
    # Ten frames, white on the left half and black on the right half.
    path = tmp_path / "video.mkv"
    source = "color=black:size=64x48:rate=10:duration=1,drawbox=w=32:color=white:t=fill"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", source, "-c:v", "ffv1", str(path)],
        check=True,
    )

    info = probe(path)
    frames = list(read_frames(path, 8, 6))

    assert info == (64, 48, 10.0)
    assert len(frames) == 10
    assert all(frame.row(y) == bytes([1] * 4 + [0] * 4) for frame in frames for y in range(6))
