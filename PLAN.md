# Plan

In the order I want to build them. Finished things move to [DEVLOG.md](DEVLOG.md).

## Next: Firefox

A page full of checkboxes, where a checked box is a white pixel.

- [ ] Serve the page from Python, on this computer only
- [ ] Open it in a Firefox window with a temporary profile
- [ ] Send only the boxes that changed, and skip frames when the page falls behind
- [ ] Start at 64x48 boxes and try 96x72 if that runs well

## Then: desktop windows

The desktop itself is the screen. The white parts of the picture are split into rectangles, and each
rectangle is a real window that moves and resizes with every frame.

- [ ] Test how many windows can move at once before the desktop gets slow
- [ ] Split a frame into as few rectangles as possible, and cap the number of windows
- [ ] Reuse windows between frames, since opening new ones is slow
- [ ] Make it work on KDE, GNOME and others. Wayland does not let programs place their own windows, so
      go through X11 (XWayland)
- [ ] Always leave a way to stop it with the keyboard
