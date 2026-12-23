# bad-apple-anything

Play Bad Apple!! on anything: a collection of odd programs made to show the video.

So far it plays in the terminal, Neovim and LibreOffice Calc. See [PLAN.md](PLAN.md) for what is planned and [DEVLOG.md](DEVLOG.md) for what
has been added.

## Setup

```sh
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

## Video

The video is not part of this repository, because it is copyrighted. Get it from the
[Bad Apple!! shadow art video on YouTube](https://www.youtube.com/watch?v=FtutLA63Cp8) and save it as
`media/bad-apple.mp4`. Git ignores the `media/` folder.

With [yt-dlp](https://github.com/yt-dlp/yt-dlp) and ffmpeg installed, run this from the repository
root:

```sh
yt-dlp -f "bv[height<=480][ext=mp4][vcodec^=avc1]+ba[ext=m4a]" \
  -o "media/bad-apple.%(ext)s" "https://www.youtube.com/watch?v=FtutLA63Cp8"
```

If you use another copy, pick a 4:3 one without black bars at the sides.

## Usage

You need ffmpeg, including `ffprobe` and `ffplay`. Run the commands from the repository root. The
picture fills the terminal, so a smaller font gives more detail. Press Ctrl+C to stop.

### Terminal

Half blocks, two pixels per character:

```sh
.venv/bin/bad-apple-anything terminal
```

![Bad Apple!! drawn with half blocks in a terminal](docs/terminal.gif)

### ASCII

Classic ASCII art, with characters for the gray levels:

```sh
.venv/bin/bad-apple-anything ascii
```

![Bad Apple!! drawn with ASCII characters in a terminal](docs/ascii.gif)

### Neovim

The picture is the text of a buffer, edited from outside the editor. This needs `nvim` installed. It
ignores your own configuration. Press `q` to quit.

```sh
.venv/bin/bad-apple-anything neovim
```

![Bad Apple!! drawn as text in a Neovim buffer](docs/neovim.gif)

### LibreOffice Calc

One cell per pixel, drawn with background colors. This needs LibreOffice with its Python bridge
(`uno`), and a `.venv` made with the system's Python. It uses a temporary profile, so your own settings
and documents are not touched. Close the window to stop.

```sh
.venv/bin/bad-apple-anything calc
```

![Bad Apple!! drawn with cell colors in LibreOffice Calc](docs/calc.gif)

More cells give a sharper picture but fewer frames per second. If it stutters, try `--columns 64`.

### Options

| Option | Meaning |
|---|---|
| `--video PATH` | Play another file instead of `media/bad-apple.mp4` |
| `--threshold N` | Gray level from 0 to 255 that counts as white (default 128), not for `ascii` |
| `--columns N` | Cells in each row (default 96), `calc` only |
| `--no-audio` | Play without sound |

## Development

```sh
.venv/bin/pytest
.venv/bin/ruff check .
.venv/bin/ruff format .
```
