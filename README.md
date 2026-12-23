# bad-apple-anything

Play Bad Apple!! on anything: a collection of odd programs made to show the video.

There is no playback yet. See [PLAN.md](PLAN.md) for what is planned and [DEVLOG.md](DEVLOG.md) for what
has been added.

## Setup

```sh
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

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
