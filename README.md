# bad-apple-anything

Bad Apple!! running in programs that were never meant to play video. So far that means the terminal,
Neovim, htop, LibreOffice Calc, Firefox, the Dolphin file manager and the desktop itself.

[PLAN.md](PLAN.md) has the programs I want to try next, and [DEVLOG.md](DEVLOG.md) has what is done.

## Setup

```sh
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

## Video

The video is copyrighted, so you have to download it yourself. I use the
[this upload on YouTube](https://www.youtube.com/watch?v=FtutLA63Cp8). With
[yt-dlp](https://github.com/yt-dlp/yt-dlp) and ffmpeg installed, this saves it as
`media/bad-apple.mp4`:

```sh
yt-dlp -f "bv[height<=480][ext=mp4][vcodec^=avc1]+ba[ext=m4a]" \
  -o "media/bad-apple.%(ext)s" "https://www.youtube.com/watch?v=FtutLA63Cp8"
```

Other copies work too, as long as they are 4:3 with no black bars at the sides.

## Usage

Run everything from the repository root. You need ffmpeg, along with the `ffprobe` and `ffplay` that
come with it. Ctrl+C stops playback.

### Terminal

```sh
.venv/bin/bad-apple-anything terminal
```

![Black-and-white silhouettes made of half blocks](docs/terminal.gif)

Every character is a half block, so it holds two pixels. The picture is as big as the terminal, and
shrinking the font makes it a lot sharper.

### ASCII

```sh
.venv/bin/bad-apple-anything ascii
```

![The same scene made of ASCII characters](docs/ascii.gif)

This one has half the resolution of `terminal`, but it can show gray, which softens the edges.

### Neovim

```sh
.venv/bin/bad-apple-anything neovim
```

![The scene as numbered lines of text in Neovim](docs/neovim.gif)

This opens Neovim and rewrites a text buffer for every frame. Your own config is not loaded. Press `q`
to quit.

### htop

```sh
.venv/bin/bad-apple-anything htop
```

![The scene in htop, where each row is the name of a process](docs/htop.gif)

Every row is a real process that keeps changing its own name. htop refreshes at most ten times a
second, so this runs at 10 fps. It also blanks out everything except ASCII in process names, which is
why there are no half blocks here. Linux only. Press `q` to quit.

### LibreOffice Calc

```sh
.venv/bin/bad-apple-anything calc
```

![The scene in a spreadsheet, one colored cell per pixel](docs/calc.gif)

Each pixel is a cell with a black or white background. At the default 96x72 cells I get 23 to 27 frames
per second, and late frames are skipped to stay in sync with the sound. If that is too choppy, try
`--columns 64`.

LibreOffice starts with a temporary profile, so it leaves your settings and documents alone. Close the
window to stop. If you get an error about `uno`, make `.venv` again with your system's Python, because
LibreOffice's Python module only works with that version.

### Firefox

```sh
.venv/bin/bad-apple-anything firefox
```

![The scene made of checkboxes on a page in Firefox](docs/firefox.gif)

A page with 6912 checkboxes, 96 by 72. Checked means white. I get about 27 frames per second, or a
steady 30 with `--columns 64`. You can click the boxes while it plays, but the next frame puts them
back.

The page comes from a small server that only your own computer can reach. Firefox opens it with a
temporary profile, away from your tabs and history. Close the window to stop.

### Dolphin

```sh
.venv/bin/bad-apple-anything dolphin
```

![A Dolphin window where white and black file icons form the scene](docs/dolphin.gif)

Every pixel is an empty file in a temporary folder. Files ending in `.white` and `.black` have their own
icons, so the video plays by renaming files. Dolphin starts with temporary settings and leaves yours
alone. I tried it with Dolphin 26.12.

It plays every second frame, 15 per second. The default is 24 pixels per row, which makes 720 files. With
many more than that, Dolphin falls behind. The window is about 1080x870 pixels and grows with
`--columns`.

### Desktop windows

```sh
.venv/bin/bad-apple-anything windows
```

![The scene made of windows of different sizes on a black screen](docs/windows.gif)

This one takes over the screen. The white part of each frame is cut into rectangles, and every
rectangle is a window. Most frames need about 30 of them, the busiest close to 100. Press `Esc` or `q`,
or click a window, to stop.

The windows are placed through X11, without asking the window manager, so the desktop you use should
not matter. On Wayland it needs XWayland. I have only tried it on KDE Plasma. Moving this many windows
is slow: my laptop gets about 19 frames per second on battery. `--columns 32` is faster.

### Options

| Option | Meaning |
|---|---|
| `--video PATH` | Play another file |
| `--no-audio` | Play without sound |
| `--threshold N` | Gray level (0 to 255) where white starts, 128 by default. `ascii` and `htop` do not have it |
| `--columns N` | Pixels per row: 96 by default in `calc` and `firefox`, 48 in `windows`, 24 in `dolphin` |

## Development

```sh
.venv/bin/pytest
.venv/bin/ruff check .
.venv/bin/ruff format .
```
