"""Play the video in a Neovim buffer, by editing its text from outside the editor."""

import subprocess
import tempfile
import time
from pathlib import Path

import pynvim

from bad_apple_anything.playback import Stats, StopPlayback, TargetError, play_video
from bad_apple_anything.targets.terminal import render_blocks
from bad_apple_anything.video import Frame, fit, probe, read_frames

START_TIMEOUT = 10.0
QUIT_TIMEOUT = 2.0

# Returns the number of columns and lines available for text.
SETUP = """
vim.o.termguicolors = true
vim.o.number = true
vim.o.wrap = false
vim.o.laststatus = 2
vim.o.statusline = " %f %= press q to quit "
vim.bo.buftype = "nofile"
vim.bo.swapfile = false
vim.bo.undolevels = -1
vim.api.nvim_buf_set_name(0, "bad_apple.txt")
vim.api.nvim_set_hl(0, "Normal", { fg = "#ffffff", bg = "#000000" })
for _, key in ipairs({ "q", "<C-c>" }) do
  vim.keymap.set("n", key, "<Cmd>qa!<CR>")
end
-- Reserve the final width of the line number column before measuring.
local lines = vim.api.nvim_win_get_height(0)
vim.api.nvim_buf_set_lines(0, 0, -1, true, vim.fn["repeat"]({ "" }, lines))
vim.cmd.redraw()
local info = vim.fn.getwininfo(vim.api.nvim_get_current_win())[1]
return { info.width - info.textoff, info.height }
"""

DRAW = """
local buffer, lines = ...
vim.api.nvim_buf_set_lines(buffer, 0, -1, true, lines)
vim.cmd.redraw()
"""


def run(video: Path, audio: bool, threshold: int) -> Stats:
    info = probe(video)
    with tempfile.TemporaryDirectory(prefix="bad-apple-") as directory:
        socket = Path(directory) / "nvim.sock"
        try:
            # --clean ignores the user's configuration, so that the result is predictable.
            process = subprocess.Popen(["nvim", "--clean", "--listen", str(socket)])
        except FileNotFoundError:
            raise TargetError("nvim not found: install Neovim first") from None
        try:
            nvim = _connect(process, socket)
            columns, lines = nvim.exec_lua(SETUP)
            buffer = nvim.current.buffer.number
            width, height = fit((info.width, info.height), (columns, lines * 2))
            height = max(2, height - height % 2)

            def draw(frame: Frame) -> None:
                try:
                    # This waits for Neovim to redraw, so slow drawing leads to skipped frames.
                    nvim.exec_lua(DRAW, buffer, render_blocks(frame))
                except OSError:
                    raise StopPlayback from None

            frames = read_frames(video, width, height, threshold)
            stats = play_video(video, frames, info.fps, audio, draw)
            _quit(nvim, process)
            return stats
        finally:
            # Does nothing if Neovim has already quit.
            process.terminate()
            process.wait()


def _connect(process: subprocess.Popen[bytes], socket: Path) -> pynvim.Nvim:
    """Wait until Neovim listens on the socket and has drawn its interface."""
    deadline = time.monotonic() + START_TIMEOUT
    nvim: pynvim.Nvim | None = None
    while time.monotonic() < deadline and process.poll() is None:
        if nvim is None and socket.exists():
            nvim = pynvim.attach("socket", path=str(socket))
        # The window has its real size only once the interface is attached.
        if nvim is not None and nvim.api.list_uis():
            return nvim
        time.sleep(0.02)
    raise TargetError("Neovim did not start")


def _quit(nvim: pynvim.Nvim, process: subprocess.Popen[bytes]) -> None:
    try:
        nvim.command("qa!", async_=True)
        process.wait(QUIT_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired):
        pass  # Already closed by the user, or stuck: run() ends the process.
