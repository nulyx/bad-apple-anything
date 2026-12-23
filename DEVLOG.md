# Devlog

What got done, newest day first. Ideas for later are in [PLAN.md](PLAN.md).

## 2026-12-24

- `windows` plays the video with desktop windows. My first try used normal ones, but KDE would not make
  them small enough or let them leave the screen, and it ran at 3 fps. Now they skip the window manager
  and the program draws the title bars itself.
- Always cutting out the largest rectangle first took 25 ms for a 64x48 frame. Doing that only for the
  big ones, and joining what is left row by row, takes about 5.
- `dolphin` plays the video with file icons. Left alone, Dolphin looks for changes about twice a second,
  so the program tells it about every rename over D-Bus.
- Changing the content of the files and keeping their names looked faster, but Dolphin reads content in
  the background and the picture was a mix of old and new frames. With names the picture is right, up to
  about 800 files. At 1472 files it got through 69 of 150 frames.
- Red and blue were swapped in the Calc and Firefox GIFs. Fixed.
- Versions 0.3.0 and 0.4.0.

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
- `firefox` fills a page with checkboxes. The page asks for a frame, ticks the boxes and asks for the
  next one after it has painted, so the program knows when Firefox is falling behind. In an 8 second
  clip it showed 238 of 240 frames at 64x48, 219 at 96x72 and 162 at 128x96.
- Version 0.2.0.
- The README has a GIF of each target.
