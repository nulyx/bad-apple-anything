# Plan

In the order I want to build them. Finished things move to [DEVLOG.md](DEVLOG.md).

## Next: Garry's Mod

A wall of cubes in the game, where every cube is a pixel. Python cannot control the game, so it writes
the frames and the sound to the game's `data` folder and a Lua addon plays them.

- [ ] Check in the game's docs what an addon can read, and how many cubes it can handle
- [ ] Write the addon, with a console command that starts the video
- [ ] Have `bad-apple-anything gmod` install the addon and open the game through Steam
- [ ] Start at 48x36 cubes, in single player only

## Maybe: GNOME Files

- [ ] See if renaming files works there as it does in Dolphin
