# Devlog

What got done, newest day first. Ideas for later are in [PLAN.md](PLAN.md).

## 2026-12-23

- Set up the Python project with pytest and ruff.
- ffmpeg now reads the video and turns it into small black-and-white frames.
- Playback follows the position that ffplay reports and skips frames that are late.
- First target: `terminal`, with two pixels per character.
- `ascii` came next. It keeps the gray levels and picks a character for each one.
- `neovim` rewrites a buffer over Neovim's RPC socket.
- `calc` colors spreadsheet cells. I tried three ways to do it. Conditional formatting dropped to 8 fps
  at 96x72 cells and coloring runs of cells one by one got 13. Coloring all changed cells in a single
  call got 25, so that is what it uses.
- `htop` starts a process for every row and has it overwrite its own command line. Half blocks showed up
  as spaces, so it draws with ASCII characters.
- The README has a GIF of each target.
