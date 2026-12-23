"""Play the video with desktop windows. Each window is a white rectangle of the picture."""

import re
from pathlib import Path
from types import TracebackType
from typing import Any, NamedTuple, Self

from Xlib import XK, X, Xatom, display, error
from Xlib.protocol import event

from bad_apple_anything.playback import Stats, StopPlayback, TargetError, play_video
from bad_apple_anything.video import Frame, fit, probe, read_frames

DEFAULT_COLUMNS = 48
# In pixels of the video.
SMALL_AREA = 16
TITLE = "Bad Apple!!"
TITLE_HEIGHT = 18
OFF_SCREEN = -10000
WHITE, BLACK, BLUE, GRAY = 0xFFFFFF, 0x000000, 0x1F4FA8, 0x808080


class Rect(NamedTuple):
    x: int
    y: int
    width: int
    height: int


def split(frame: Frame) -> list[Rect]:
    """Cover the white pixels with rectangles that do not overlap."""
    rows = [bytearray(frame.row(y)) for y in range(frame.height)]
    rects: list[Rect] = []
    while (rect := _largest(rows, frame.width)) is not None:
        # Looking for the largest one is slow, and small ones look the same either way.
        if rect.width * rect.height < SMALL_AREA:
            return rects + _merge_runs(rows)
        rects.append(rect)
        for y in range(rect.y, rect.y + rect.height):
            rows[y][rect.x : rect.x + rect.width] = bytes(rect.width)
    return rects


def _merge_runs(rows: list[bytearray]) -> list[Rect]:
    """Turn each run of white pixels in a row into a rectangle, joined with equal runs below it."""
    rects: list[Rect] = []
    # The first row of each rectangle that may still grow, by its left and right edge.
    growing: dict[tuple[int, int], int] = {}
    for y, row in enumerate([*rows, bytearray(len(rows[0]))]):
        runs = [match.span() for match in re.finditer(rb"\x01+", row)]
        for (left, right), top in growing.items():
            if (left, right) not in runs:
                rects.append(Rect(left, top, right - left, y - top))
        growing = {run: growing.get(run, y) for run in runs}
    return rects


def _largest(rows: list[bytearray], width: int) -> Rect | None:
    best, best_area = None, 0
    # How many white pixels there are in a line above each column, including the current row.
    heights = [0] * width
    for y, row in enumerate(rows):
        heights = [height + 1 if pixel else 0 for height, pixel in zip(heights, row, strict=True)]
        # Columns where a rectangle can start, with its height. The heights increase.
        starts: list[tuple[int, int]] = []
        for x, height in enumerate([*heights, 0]):
            start = x
            while starts and starts[-1][1] >= height:
                start, tall = starts.pop()
                if tall * (x - start) > best_area:
                    best_area = tall * (x - start)
                    best = Rect(start, y - tall + 1, x - start, tall)
            starts.append((start, height))
    return best


def run(video: Path, audio: bool, threshold: int, columns: int = DEFAULT_COLUMNS) -> Stats:
    info = probe(video)
    with _Desktop() as desktop:
        width, height = fit((info.width, info.height), (columns, columns))
        desktop.set_grid(width, height)
        frames = read_frames(video, width, height, threshold)
        return play_video(video, frames, info.fps, audio, desktop.draw)


class _Desktop:
    """A black window that covers the screen, and the white windows on top of it.

    The white windows skip the window manager (X11 calls this "override redirect"). Window managers
    have their own rules about the size and place of windows, and tiling ones would rearrange them.
    That also means nobody else draws title bars, so this class does.
    """

    def __init__(self) -> None:
        try:
            self._display = display.Display()
        except (error.DisplayError, OSError):
            raise TargetError("cannot open windows: this needs X11 or XWayland") from None
        self._screen = self._display.screen()
        self._root = self._screen.root
        self._area = self._monitor()
        self._cell = 1
        self._origin = (0, 0)
        self._windows: list[Any] = []
        # Where each window is now. None means that it is not in use.
        self._rects: list[Rect | None] = []
        # The size of each window, in pixels of the video.
        self._sizes: list[tuple[int, int]] = []
        self._font = self._display.open_font("fixed")
        self._white = self._create_gc(WHITE)
        self._blue = self._create_gc(BLUE)
        self._gray = self._create_gc(GRAY)
        self._cover_screen()

    def set_grid(self, width: int, height: int) -> None:
        area = self._area
        self._cell = min(area.width // width, area.height // height)
        self._origin = (
            area.x + (area.width - width * self._cell) // 2,
            area.y + (area.height - height * self._cell) // 2,
        )

    def draw(self, frame: Frame) -> None:
        self._check_events()
        rects = split(frame)
        # Windows that are already in the right place stay there.
        current, wanted = set(self._rects), set(rects)
        new = [rect for rect in rects if rect not in current]
        free = [i for i, rect in enumerate(self._rects) if rect not in wanted]
        for rect in self._move_same_size(new, free):
            self._place(free.pop() if free else self._add_window(), rect)
        for i in free:
            if self._rects[i] is not None:
                self._rects[i] = None
                self._windows[i].configure(x=OFF_SCREEN, y=OFF_SCREEN)
        # Wait for the X server, so slow drawing leads to skipped frames.
        self._display.sync()

    def _move_same_size(self, new: list[Rect], free: list[int]) -> list[Rect]:
        """Move windows that already have the right size, which is much faster than resizing.

        Takes them out of the free ones, and returns the rectangles that still need a window.
        """
        by_size: dict[tuple[int, int], list[int]] = {}
        for i in free:
            by_size.setdefault(self._sizes[i], []).append(i)
        rest: list[Rect] = []
        for rect in new:
            if same := by_size.get((rect.width, rect.height)):
                i = same.pop()
                free.remove(i)
                x, y = self._position(rect)
                self._windows[i].configure(x=x, y=y)
                self._rects[i] = rect
            else:
                rest.append(rect)
        return rest

    def _position(self, rect: Rect) -> tuple[int, int]:
        return self._origin[0] + rect.x * self._cell, self._origin[1] + rect.y * self._cell

    def _place(self, index: int, rect: Rect) -> None:
        window, cell = self._windows[index], self._cell
        width, height = rect.width * cell, rect.height * cell
        x, y = self._position(rect)
        window.configure(x=x, y=y, width=width, height=height)
        window.clear_area()
        window.rectangle(self._gray, 0, 0, width - 1, height - 1)
        if width >= 2 * TITLE_HEIGHT and height >= 2 * TITLE_HEIGHT:
            window.fill_rectangle(self._blue, 1, 1, width - 2, TITLE_HEIGHT)
            if width >= 130:
                window.draw_text(self._white, 6, TITLE_HEIGHT - 5, TITLE.encode())
            left, right = width - TITLE_HEIGHT + 5, width - 6
            window.line(self._white, left, 5, right, TITLE_HEIGHT - 5)
            window.line(self._white, left, TITLE_HEIGHT - 5, right, 5)
        self._rects[index] = rect
        self._sizes[index] = (rect.width, rect.height)

    def _add_window(self) -> int:
        window = self._root.create_window(
            OFF_SCREEN,
            OFF_SCREEN,
            1,
            1,
            0,
            self._screen.root_depth,
            X.InputOutput,
            X.CopyFromParent,
            background_pixel=WHITE,
            override_redirect=True,
            event_mask=X.ButtonPressMask,
        )
        window.set_wm_name(TITLE)
        window.map()
        self._windows.append(window)
        self._rects.append(None)
        self._sizes.append((0, 0))
        return len(self._windows) - 1

    def _cover_screen(self) -> None:
        """Open the black window. It is a normal one, so it can have the keyboard."""
        window = self._root.create_window(
            *self._area,
            0,
            self._screen.root_depth,
            X.InputOutput,
            X.CopyFromParent,
            background_pixel=BLACK,
            event_mask=X.KeyPressMask,
        )
        window.set_wm_name(TITLE)
        window.set_wm_class("bad-apple-anything", "bad-apple-anything")
        window.set_wm_protocols([self._display.intern_atom("WM_DELETE_WINDOW")])
        fullscreen = self._display.intern_atom("_NET_WM_STATE_FULLSCREEN")
        state = self._display.intern_atom("_NET_WM_STATE")
        window.change_property(state, Xatom.ATOM, 32, [fullscreen])
        window.map()
        # Ask for the keyboard, or the keys that stop the video may go to another window.
        message = event.ClientMessage(
            window=window,
            client_type=self._display.intern_atom("_NET_ACTIVE_WINDOW"),
            data=(32, [2, X.CurrentTime, 0, 0, 0]),
        )
        mask = X.SubstructureRedirectMask | X.SubstructureNotifyMask
        self._root.send_event(message, event_mask=mask)
        self._display.sync()

    def _check_events(self) -> None:
        while self._display.pending_events():
            happened = self._display.next_event()
            if happened.type == X.KeyPress:
                key = self._display.keycode_to_keysym(happened.detail, 0)
                stop = key in (XK.XK_Escape, XK.XK_q)
            else:
                # The window manager asks to close the black window, or a white one was clicked.
                stop = happened.type in (X.ClientMessage, X.ButtonPress)
            if stop:
                raise StopPlayback

    def _create_gc(self, color: int) -> Any:
        return self._root.create_gc(foreground=color, font=self._font)

    def _monitor(self) -> Rect:
        """Return the main monitor, or the whole screen if there is no way to tell."""
        try:
            monitors = self._root.xrandr_get_monitors().monitors
        except (AttributeError, error.XError):
            monitors = []
        for monitor in sorted(monitors, key=lambda monitor: -monitor.primary):
            return Rect(monitor.x, monitor.y, monitor.width_in_pixels, monitor.height_in_pixels)
        return Rect(0, 0, self._screen.width_in_pixels, self._screen.height_in_pixels)

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        # Closing the connection closes all the windows.
        self._display.close()
