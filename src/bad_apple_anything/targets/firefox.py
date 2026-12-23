"""Play the video in a Firefox page full of checkboxes. A checked box is a white pixel."""

import os
import queue
import signal
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import TracebackType
from typing import Self

from bad_apple_anything.playback import Stats, StopPlayback, TargetError, play_video
from bad_apple_anything.video import Frame, fit, probe, read_frames

DEFAULT_COLUMNS = 96
START_TIMEOUT = 60.0
PAGE = Path(__file__).with_name("firefox.html")

# Skip the welcome pages and questions that a new profile starts with.
PREFERENCES = """\
user_pref("browser.aboutwelcome.enabled", false);
user_pref("browser.preonboarding.enabled", false);
user_pref("browser.shell.checkDefaultBrowser", false);
user_pref("browser.startup.homepage_override.mstone", "ignore");
user_pref("browser.translations.enable", false);
user_pref("datareporting.policy.dataSubmissionEnabled", false);
user_pref("termsofuse.bypassNotification", true);
user_pref("toolkit.telemetry.reportingpolicy.firstRun", false);
"""


class PageServer:
    """Serve the page on this computer, and hand it one frame each time it asks."""

    def __init__(self) -> None:
        self._requests: queue.Queue[queue.Queue[bytes]] = queue.Queue()
        requests = self._requests

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            disable_nagle_algorithm = True

            def do_GET(self) -> None:
                if self.path == "/":
                    self._reply(200, "text/html", PAGE.read_bytes())
                else:
                    self._reply(404, "text/plain", b"")

            def do_POST(self) -> None:
                answer: queue.Queue[bytes] = queue.Queue()
                requests.put(answer)
                self._reply(200, "application/octet-stream", answer.get())

            def _reply(self, status: int, kind: str, body: bytes) -> None:
                self.send_response(status)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, format: str, *args: object) -> None:
                pass

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = True
        self.url = f"http://127.0.0.1:{self._server.server_port}/"
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    def wait_for_page(self, is_open: Callable[[], bool], timeout: float) -> None:
        """Wait until the page asks for its first frame."""
        deadline = time.monotonic() + timeout
        while self._requests.empty():
            if not is_open() or time.monotonic() > deadline:
                raise TargetError("Firefox did not open the page")
            time.sleep(0.05)

    def send(self, frame: Frame, is_open: Callable[[], bool]) -> None:
        """Wait until the page has drawn the last frame, then give it this one."""
        while True:
            try:
                answer = self._requests.get(timeout=0.2)
            except queue.Empty:
                if not is_open():
                    raise StopPlayback from None
            else:
                answer.put(frame.pixels)
                return

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self._server.shutdown()
        self._server.socket.close()


def run(video: Path, audio: bool, threshold: int, columns: int = DEFAULT_COLUMNS) -> Stats:
    info = probe(video)
    width, height = fit((info.width, info.height), (columns, sys.maxsize))
    with (
        PageServer() as server,
        tempfile.TemporaryDirectory(prefix="bad-apple-", ignore_cleanup_errors=True) as profile,
    ):
        Path(profile, "user.js").write_text(PREFERENCES)
        url = f"{server.url}#{width}x{height}"
        try:
            process = subprocess.Popen(
                ["firefox", "--new-instance", "--profile", profile, url],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
        except FileNotFoundError:
            raise TargetError("firefox not found: install it first") from None

        def is_open() -> bool:
            return process.poll() is None

        try:
            server.wait_for_page(is_open, START_TIMEOUT)
            frames = read_frames(video, width, height, threshold)
            return play_video(
                video, frames, info.fps, audio, lambda frame: server.send(frame, is_open)
            )
        finally:
            # Firefox runs as several processes. The temporary profile has nothing to save.
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
