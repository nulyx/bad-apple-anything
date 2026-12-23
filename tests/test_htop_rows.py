import subprocess
import sys
import time
from pathlib import Path

import pytest

from bad_apple_anything.targets import htop_rows


@pytest.mark.skipif(sys.platform != "linux", reason="needs /proc")
def test_children_take_their_rows_as_names() -> None:
    command = [sys.executable, "-I", "-S", htop_rows.__file__, "2", "4", "xxxx"]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as process:
        assert process.stdin is not None and process.stdout is not None
        files = [Path(f"/proc/{int(process.stdout.readline())}/cmdline") for _ in range(2)]

        for rows in ([b"#  #", b" ## "], [b"@@@@", b"a\0\0\0"]):
            process.stdin.write(b"".join(rows))
            process.stdin.flush()
            expected = [row.rstrip(b"\0") for row in rows]
            deadline = time.monotonic() + 5
            while (names := [f.read_bytes().rstrip(b"\0") for f in files]) != expected:
                assert time.monotonic() < deadline, names
                time.sleep(0.01)

        process.stdin.close()
        assert process.wait(5) == 0
