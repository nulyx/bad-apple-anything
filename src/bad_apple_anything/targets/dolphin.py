"""Play the video in Dolphin, KDE's file manager. Every pixel is an empty file.

The file name extension decides the icon, so changing a pixel means renaming its file.
"""

import itertools
import os
import signal
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.parse import quote

from jeepney import DBusAddress, MessageType, new_method_call, new_signal
from jeepney.io.blocking import DBusConnection, open_dbus_connection

from bad_apple_anything.playback import Stats, StopPlayback, TargetError, play_video
from bad_apple_anything.video import Frame, probe, read_frames

DEFAULT_COLUMNS = 24
# Dolphin cannot keep up with more, and shows half-changed frames.
MAX_FPS = 15
START_TIMEOUT = 30.0
REPLY_TIMEOUT = 5.0

# Sizes in Dolphin's compact view, in pixels. The space around an icon does not grow with it.
ICON_SIZE = 22
CELL_WIDTH = ICON_SIZE + 22
CELL_HEIGHT = ICON_SIZE + 4
# The toolbar, and some room so that the last row fits but another one does not.
TOOLBAR_HEIGHT = 46
SPARE_HEIGHT = 14

# Extensions and colors for black and white. Black is a bit lighter than the background.
EXTENSIONS = ("black", "white")
COLORS = ("#1c1c1c", "#ffffff")

# Without a version number Dolphin starts like the first time: no menu bar, and only one side panel.
DOLPHIN_SETTINGS = f"""\
[General]
GlobalViewProps=true
RememberOpenedTabs=false
ShowStatusBar=Disabled
[CompactMode]
IconSize={ICON_SIZE}
PreviewSize={ICON_SIZE}
MaximumTextLines=1
TextWidthIndex=0
UseSystemFont=false
ViewFont=Noto Sans,1,-1,5,400,0,0,0,0,0,0,0,0,0,0,1
[PreviewSettings]
Plugins=
"""

# File names are black on black.
KDE_SETTINGS = """\
[Icons]
Theme=bad-apple
[Colors:View]
BackgroundNormal=0,0,0
BackgroundAlternate=0,0,0
ForegroundNormal=0,0,0
[Colors:Window]
BackgroundNormal=32,35,38
ForegroundNormal=252,252,252
[Colors:Button]
BackgroundNormal=41,44,48
ForegroundNormal=252,252,252
"""

# Compact view for every folder.
VIEW_SETTINGS = """\
[Dolphin]
Version=4
ViewMode=2
Timestamp=2026,1,1,0,0,0
"""

ICON_THEME = """\
[Icon Theme]
Name=bad-apple
Inherits=breeze-dark,breeze,hicolor
Directories=icons
[icons]
Size=16
MinSize=8
MaxSize=512
Type=Scalable
"""


def grid_size(source: tuple[int, int], columns: int) -> tuple[int, int]:
    """Return the columns and rows that keep the picture's shape. Cells are wider than tall."""
    width, height = source
    return columns, max(1, round(columns * CELL_WIDTH / CELL_HEIGHT * height / width))


def file_name(x: int, y: int, height: int, pixel: int) -> str:
    """Name the file for a pixel. Dolphin sorts by name and fills one column after another."""
    return f"{x * height + y:05}.{EXTENSIONS[pixel]}"


def changes(old: Frame, new: Frame) -> list[tuple[str, str]]:
    """List the renames, as old and new names, that turn one frame into another."""
    renames = []
    for index, (before, after) in enumerate(zip(old.pixels, new.pixels, strict=True)):
        if before != after:
            y, x = divmod(index, new.width)
            renames.append(
                (file_name(x, y, new.height, before), file_name(x, y, new.height, after))
            )
    return renames


def file_url(path: Path) -> str:
    """Write a file's address the way Qt does. Path.as_uri() also escapes characters like "!"."""
    return "file://" + quote(str(path), safe="/!$&'()*+,;=:@~")


def _svg(content: str = "") -> str:
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16">{content}</svg>'


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def _write_profile(root: Path) -> dict[str, str]:
    """Write settings, file types and icons for Dolphin. Return the variables that select them."""
    data = root / "data"
    _write(root / "config/dolphinrc", DOLPHIN_SETTINGS)
    _write(root / "config/kdeglobals", KDE_SETTINGS)
    _write(data / "dolphin/view_properties/global/.directory", VIEW_SETTINGS)

    theme = data / "icons/bad-apple"
    _write(theme / "index.theme", ICON_THEME)
    # Dolphin puts a lock on a file that was renamed again before it could look at it.
    _write(theme / "icons/emblem-locked.svg", _svg())
    types = ""
    for extension, color in zip(EXTENSIONS, COLORS, strict=True):
        square = f'<rect width="16" height="16" fill="{color}"/>'
        _write(theme / f"icons/bad-apple-{extension}.svg", _svg(square))
        types += (
            f'<mime-type type="application/x-bad-apple-{extension}">'
            f"<comment>{extension} pixel</comment>"
            f'<icon name="bad-apple-{extension}"/><glob pattern="*.{extension}"/></mime-type>'
        )
    _write(
        data / "mime/packages/bad-apple.xml",
        '<mime-info xmlns="http://www.freedesktop.org/standards/shared-mime-info">'
        f"{types}</mime-info>",
    )
    try:
        subprocess.run(
            ["update-mime-database", str(data / "mime")], check=True, capture_output=True
        )
    except (FileNotFoundError, subprocess.CalledProcessError):
        raise TargetError("update-mime-database failed: install shared-mime-info") from None
    return {
        "XDG_CONFIG_HOME": str(root / "config"),
        "XDG_DATA_HOME": str(data),
        "XDG_STATE_HOME": str(root / "state"),
        "XDG_CACHE_HOME": str(root / "cache"),
    }


class _Dolphin:
    """A Dolphin window that shows one folder, controlled over D-Bus."""

    def __init__(
        self, bus: DBusConnection, process: subprocess.Popen[bytes], folder: Path, first: Frame
    ) -> None:
        self._bus = bus
        self._process = process
        self._folder = folder
        self._shown = first

    def _call(self, interface: str, method: str, signature: str = "", *body: object) -> object:
        """Call a method of the main window. Return None if Dolphin does not answer."""
        window = DBusAddress(
            "/dolphin/Dolphin_1", f"org.kde.dolphin-{self._process.pid}", interface
        )
        message = new_method_call(window, method, signature or None, body)
        try:
            reply = self._bus.send_and_get_reply(message, timeout=REPLY_TIMEOUT)
        except TimeoutError:
            return None
        if reply.header.message_type is MessageType.error:
            return None
        return reply.body[0] if reply.body else True

    def _resize(self, width: int, height: int) -> None:
        for name, value in (("Width", width), ("Height", height)):
            # Drop the old minimum first, or the window could not shrink.
            for limit, size in (("minimum", 0), ("maximum", value), ("minimum", value)):
                self._call(
                    "org.freedesktop.DBus.Properties",
                    "Set",
                    "ssv",
                    "org.qtproject.Qt.QWidget",
                    limit + name,
                    ("i", size),
                )

    def _wait_until_visible(self, name: str) -> None:
        url = file_url(self._folder / name)
        deadline = time.monotonic() + START_TIMEOUT
        while not self._call("org.kde.dolphin.MainWindow", "isItemVisibleInAnyView", "s", url):
            if self._process.poll() is not None or time.monotonic() > deadline:
                raise TargetError("Dolphin did not show the folder")
            time.sleep(0.05)

    def prepare(self) -> None:
        """Size the window so that every column has exactly as many files as the frame has rows."""
        frame = self._shown
        self._wait_until_visible(file_name(0, 0, frame.height, frame.pixels[0]))
        self._call("org.kde.KMainWindow", "activateAction", "s", "show_places_panel")
        height = TOOLBAR_HEIGHT + frame.height * CELL_HEIGHT + SPARE_HEIGHT
        # A scroll bar would take the place of a row, so start too wide for it to appear.
        self._resize((frame.width + 4) * CELL_WIDTH, height)
        self._wait_until_visible(
            file_name(frame.width - 1, frame.height - 1, frame.height, frame.pixels[-1])
        )
        self._resize(frame.width * CELL_WIDTH + CELL_WIDTH // 2, height)

    def draw(self, frame: Frame) -> None:
        for old, new in changes(self._shown, frame):
            source, target = self._folder / old, self._folder / new
            source.rename(target)
            # Dolphin notices renames by itself, but only looks about twice a second.
            notice = DBusAddress("/", interface="org.kde.KDirNotify")
            body = (file_url(source), file_url(target), str(target))
            self._bus.send(new_signal(notice, "FileRenamedWithLocalPath", "sss", body))
        self._shown = frame
        # The answer comes after Dolphin has handled the renames.
        self._call("org.kde.dolphin.MainWindow", "isActiveWindow")
        if self._process.poll() is not None:
            raise StopPlayback


def run(video: Path, audio: bool, threshold: int, columns: int = DEFAULT_COLUMNS) -> Stats:
    info = probe(video)
    width, height = grid_size((info.width, info.height), columns)
    try:
        bus = open_dbus_connection(bus="SESSION")
    except (KeyError, OSError):
        raise TargetError("cannot control Dolphin: there is no D-Bus session") from None
    with (
        bus,
        tempfile.TemporaryDirectory(prefix="bad-apple-", ignore_cleanup_errors=True) as directory,
    ):
        root = Path(directory)
        folder = root / "Bad Apple!!"
        folder.mkdir()
        first = Frame(width, height, bytes(width * height))
        for y in range(height):
            for x in range(width):
                (folder / file_name(x, y, height, 0)).touch()
        try:
            process = subprocess.Popen(
                ["dolphin", "--new-window", str(folder)],
                env={**os.environ, **_write_profile(root)},
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
        except FileNotFoundError:
            raise TargetError("dolphin not found: install it first") from None
        try:
            window = _Dolphin(bus, process, folder, first)
            window.prepare()
            step = max(1, round(info.fps / MAX_FPS))
            frames = itertools.islice(read_frames(video, width, height, threshold), 0, None, step)
            return play_video(video, frames, info.fps / step, audio, window.draw)
        finally:
            # Dolphin starts helper processes too. The temporary profile has nothing to save.
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
