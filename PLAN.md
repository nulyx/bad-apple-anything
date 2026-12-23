# Plan

Planned features, in the order we intend to build them. When one is finished, remove it from here and
add it to [DEVLOG.md](DEVLOG.md).

## Next: core and terminal

- [ ] Extract frames from a local video with ffmpeg and convert them to black-and-white grids
- [ ] Resize frames to fit the target
- [ ] Playback clock that skips frames when the target falls behind
- [ ] Audio playback in sync with the frames
- [ ] Terminal target using half-block characters

## Later targets

1. **Neovim**: update a text buffer from outside the editor.
2. **LibreOffice Calc**: one cell per pixel, using background colors. Needs updates limited to changed
   pixels. Try a single frame first to measure speed.
3. **htop**: fake processes whose names form the rows of the picture.
4. **Wireshark**: packets whose list rows form the picture. Try a single frame first to check how
   smooth it can be.
5. **Audacity**: generate an audio file whose spectrogram shows the frames.
6. **Blender or Minecraft**: cubes or blocks as pixels.

## Design notes

- Extract a shared target interface only after LibreOffice Calc works, once it is clear what the
  targets really have in common.
