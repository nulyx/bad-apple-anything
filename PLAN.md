# Plan

Planned features, in the order we intend to build them. When one is finished, remove it from here and
add it to [DEVLOG.md](DEVLOG.md).

## Next: LibreOffice Calc

- [ ] Try a single frame first to measure speed
- [ ] One cell per pixel, using background colors
- [ ] Update only the pixels that changed

## Later targets

1. **htop**: fake processes whose names form the rows of the picture.
2. **Wireshark**: packets whose list rows form the picture. Try a single frame first to check how
   smooth it can be.
3. **Audacity**: generate an audio file whose spectrogram shows the frames.
4. **Blender or Minecraft**: cubes or blocks as pixels.

## Design notes

- Extract a shared target interface only after LibreOffice Calc works, once it is clear what the
  targets really have in common.
