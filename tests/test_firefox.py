import threading
import urllib.request

import pytest

from bad_apple_anything.playback import StopPlayback
from bad_apple_anything.targets.firefox import PageServer
from bad_apple_anything.video import Frame


def test_page_gets_each_frame_it_asks_for() -> None:
    frames = [Frame(2, 1, bytes([0, 1])), Frame(2, 1, bytes([1, 0]))]
    with PageServer() as server:
        sender = threading.Thread(
            target=lambda: [server.send(frame, lambda: True) for frame in frames]
        )
        sender.start()
        for frame in frames:
            request = urllib.request.Request(server.url + "frame", method="POST")
            with urllib.request.urlopen(request, timeout=5) as response:
                assert response.read() == frame.pixels
        sender.join(5)


def test_send_stops_when_the_browser_closes() -> None:
    with PageServer() as server, pytest.raises(StopPlayback):
        server.send(Frame(1, 1, b"\0"), lambda: False)
