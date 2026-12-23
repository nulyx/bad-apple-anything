"""Play the video in a LibreOffice Calc sheet, with one cell per pixel."""

import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from types import ModuleType
from typing import Any

from bad_apple_anything.playback import Stats, StopPlayback, TargetError, play_video
from bad_apple_anything.video import Frame, fit, probe, read_frames

DEFAULT_COLUMNS = 96
START_TIMEOUT = 60.0
COLORS = (0x000000, 0xFFFFFF)


def changed_runs(new: Frame, old: Frame) -> tuple[list[tuple[int, int, int]], ...]:
    """Return the runs of pixels that became black, and those that became white.

    A run is a row with its first and last column.
    """
    runs: tuple[list[tuple[int, int, int]], ...] = ([], [])
    for y in range(new.height):
        new_row, old_row = new.row(y), old.row(y)
        if new_row == old_row:
            continue
        x = 0
        while x < new.width:
            start, color = x, new_row[x]
            while x < new.width and new_row[x] == color != old_row[x]:
                x += 1
            if x > start:
                runs[color].append((y, start, x - 1))
            else:
                x += 1
    return runs


def run(video: Path, audio: bool, threshold: int, columns: int = DEFAULT_COLUMNS) -> Stats:
    info = probe(video)
    uno = _import_uno()
    width, height = fit((info.width, info.height), (columns, sys.maxsize))
    with tempfile.TemporaryDirectory(prefix="bad-apple-", ignore_cleanup_errors=True) as directory:
        # A temporary profile keeps the user's settings and open documents out of this.
        pipe = Path(directory).name
        command = ["soffice", f"-env:UserInstallation={Path(directory).as_uri()}"]
        command += ["--norestore", "--nologo", "--nodefault", "--nofirststartwizard"]
        command += [f"--accept=pipe,name={pipe};urp;"]
        try:
            process = subprocess.Popen(
                command,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
        except FileNotFoundError:
            raise TargetError("soffice not found: install LibreOffice first") from None
        try:
            sheet = _Sheet(uno, _connect(uno, process, pipe), width, height)
            frames = read_frames(video, width, height, threshold)
            return play_video(video, frames, info.fps, audio, sheet.draw)
        finally:
            # soffice starts other processes. There is nothing to save in the temporary profile.
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()


class _Sheet:
    """An empty sheet in a new window, with square cells that fill the visible area."""

    def __init__(self, uno: ModuleType, context: Any, width: int, height: int) -> None:
        self._uno = uno
        self._address = uno.getClass("com.sun.star.table.CellRangeAddress")
        self._error = uno.getClass("com.sun.star.uno.RuntimeException")
        services = context.ServiceManager
        desktop = services.createInstanceWithContext("com.sun.star.frame.Desktop", context)
        self._toolkit = services.createInstanceWithContext("com.sun.star.awt.Toolkit", context)
        self._document = desktop.loadComponentFromURL("private:factory/scalc", "_blank", 0, ())
        self._document.UndoManager.lock()
        # Closing the window should not ask whether to save.
        self._document.disableSetModified()
        controller = self._document.CurrentController
        controller.Frame.ContainerWindow.IsMaximized = True
        controller.Sidebar.setVisible(False)
        self._settle()

        sheet = self._document.Sheets.getByIndex(0)
        visible = controller.VisibleRange
        area = sheet.getCellRangeByPosition(0, 0, visible.EndColumn, visible.EndRow).Size
        side = min(area.Width // width, area.Height // height)
        cells = sheet.getCellRangeByPosition(0, 0, width - 1, height - 1)
        cells.Columns.Width = side
        cells.Rows.Height = side
        cells.CellBackColor = COLORS[0]
        self._settle()
        self._shown = Frame(width, height, bytes(width * height))

    def draw(self, frame: Frame) -> None:
        try:
            for color, runs in zip(COLORS, changed_runs(frame, self._shown), strict=True):
                if runs:
                    # Coloring all runs in one call is much faster than one call for each.
                    ranges = self._document.createInstance("com.sun.star.sheet.SheetCellRanges")
                    if ranges is None:  # The document is being closed.
                        raise StopPlayback
                    addresses = (self._address(0, first, y, last, y) for y, first, last in runs)
                    ranges.addRangeAddresses(tuple(addresses), False)
                    ranges.CellBackColor = color
            # Let Calc repaint before the next frame, so slow drawing leads to skipped frames.
            self._toolkit.reschedule()
        except self._error:
            raise StopPlayback from None
        self._shown = frame

    def _settle(self) -> None:
        """Give the window time to apply its new layout."""
        for _ in range(10):
            self._toolkit.reschedule()
            time.sleep(0.05)


def _import_uno() -> ModuleType:
    """Import LibreOffice's Python bridge, which is installed for the system's Python only."""
    try:
        import uno
    except ImportError:
        code = "import os, uno; print(os.path.dirname(uno.__file__))"
        try:
            result = subprocess.run(
                ["/usr/bin/python3", "-c", code], capture_output=True, text=True, check=True
            )
            sys.path.append(result.stdout.strip())
            import uno
        except (ImportError, OSError, subprocess.CalledProcessError):
            raise TargetError(
                "cannot load LibreOffice's Python bridge (uno): install LibreOffice with Python "
                "support, and create .venv with the system's Python version"
            ) from None
    return uno


def _connect(uno: ModuleType, process: subprocess.Popen[bytes], pipe: str) -> Any:
    local = uno.getComponentContext()
    resolver = local.ServiceManager.createInstanceWithContext(
        "com.sun.star.bridge.UnoUrlResolver", local
    )
    no_connection = uno.getClass("com.sun.star.connection.NoConnectException")
    deadline = time.monotonic() + START_TIMEOUT
    while time.monotonic() < deadline and process.poll() is None:
        try:
            return resolver.resolve(f"uno:pipe,name={pipe};urp;StarOffice.ComponentContext")
        except no_connection:
            time.sleep(0.1)
    raise TargetError("LibreOffice did not start")
