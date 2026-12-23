# Plan

In the order I want to build them. Finished things move to [DEVLOG.md](DEVLOG.md).

## Next: Dolphin

A folder full of files in the file manager, where every icon is a pixel.

- [ ] Measure how fast Dolphin redraws icons that change. I expect a few frames per second at 32x24
- [ ] If that is too slow, prepare a folder for each frame and switch between them
- [ ] Keep all the files in a temporary folder
- [ ] See if the same trick works in GNOME's file manager

## Last: Garry's Mod

A wall of cubes in the game, where every cube is a pixel. Python cannot control the game, so it writes
the frames and the sound to the game's `data` folder and a Lua addon plays them.

- [ ] Check in the game's docs what an addon can read, and how many cubes it can handle
- [ ] Write the addon, with a console command that starts the video
- [ ] Have `bad-apple-anything gmod` install the addon and open the game through Steam
- [ ] Start at 48x36 cubes, in single player only
