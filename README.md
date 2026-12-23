# bad-apple-anything

Play Bad Apple!! on anything: a collection of odd programs made to show the video.

There is no playback yet. See [PLAN.md](PLAN.md) for what is planned and [DEVLOG.md](DEVLOG.md) for what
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

```sh
.venv/bin/bad-apple-anything --version
```

## Development

```sh
.venv/bin/pytest
.venv/bin/ruff check .
.venv/bin/ruff format .
```
