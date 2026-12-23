# Devlog

Features that have been added, newest first. Planned work is in [PLAN.md](PLAN.md).

## 2026-12-23

- Added the Python project skeleton: src layout, `pyproject.toml`, pytest and ruff.
- Added the `bad-apple-anything` command with `--help` and `--version`.
- Added the video core: ffmpeg decodes, scales and converts the video to black-and-white frames.
- Added playback that follows the sound position reported by ffplay and skips late frames.
- Added the `terminal` target, which draws two pixels per character with half blocks.
- Added the `ascii` target, which draws gray levels with ASCII characters.
- Added a demo GIF for each target to the README.
- Added the `neovim` target, which edits a Neovim buffer over its RPC socket.
- Added the `calc` target, which colors LibreOffice Calc cells. Coloring all changed cells in one call
  was the fastest of three methods: about 27 frames per second at 96x72 cells.
