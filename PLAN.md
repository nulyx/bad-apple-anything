# Plan

Planned features, in the order we intend to build them. When one is finished, remove it from here and
add it to [DEVLOG.md](DEVLOG.md).

## Next: Neovim

- [ ] Update a text buffer from outside the editor

## Later targets

1. **LibreOffice Calc**: one cell per pixel, using background colors. Needs updates limited to changed
   pixels. Try a single frame first to measure speed.
2. **htop**: fake processes whose names form the rows of the picture.
3. **Wireshark**: packets whose list rows form the picture. Try a single frame first to check how
   smooth it can be.
4. **Audacity**: generate an audio file whose spectrogram shows the frames.
5. **Blender or Minecraft**: cubes or blocks as pixels.

## Design notes

- Extract a shared target interface only after LibreOffice Calc works, once it is clear what the
  targets really have in common.
