# bad-apple-anything

Play Bad Apple!! on anything.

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
