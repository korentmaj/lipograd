# LIPOGRAD: a GTA-style 3D open world made inside of Scratch

Yes, that [Scratch](https://scratch.mit.edu). The one with the cat and the blocks.
Steal a car, hit a ramp, outrun the police, bring a skyscraper down with rockets. All of it runs on about 6,000 Scratch blocks.

![Gameplay](docs/demo.gif)

## The point

**The point is that it runs inside of Scratch.** Scratch is a block language for kids, with no 3D, no meshes and no game engine. This is a test of how far it can go.

**It is one-shot prompt output from Claude Opus 5.6.** One prompt asked for this free-roam version, and the model wrote the code, art, sound, tests and this README. It built on a first 3D prototype from the same chat. No code was written by hand.

## Play

**[Play it in the browser](https://turbowarp.org/?project_url=https://raw.githubusercontent.com/korentmaj/lipograd/main/Lipograd.sb3)** (TurboWarp, nothing to install)

Or download [`Lipograd.sb3`](Lipograd.sb3), open the [Scratch editor](https://scratch.mit.edu/create) and pick *File > Load from your computer*.

## What is in it

- **Free roam.** No missions. One small city with a car meet, a pyramid, a big wheel, stunt lots, a garage and the sea around it.
- **You spawn next to 8 special cars:** a hypercar, a muscle car, a monster truck, a tank, a hover car, a buggy, a hot rod and a sports car. All can be driven. So can the traffic and the police cars.
- **5 weapons:** pistol, rapid fire, shotgun, rockets and a shockwave that throws cars through the air. The tank has a cannon.
- **Everything breaks:** cars, trees, street lamps, explosive barrels and whole buildings. They come back later.
- **Ramps and boost pads** for stunt jumps.
- **Police** with 1 to 5 stars. Lose them, get a respray at the garage (G), or turn them off with P.
- **10 golden stars** hidden around the city.

| Key | Action |
|---|---|
| Arrows / WASD | walk and drive |
| E | get in, get out |
| Space | shoot; handbrake in a car; hop in the hover car |
| F | shoot from a car |
| 1 to 5 | pick a weapon |
| P | police on / off |
| T | back to the car meet |
| R | radio |
| Q | picture quality |

![The car meet](docs/meet.png)

## The real Scratch blocks

**[Open the game in the block editor](https://turbowarp.org/editor?project_url=https://raw.githubusercontent.com/korentmaj/lipograd/main/Lipograd.sb3)** and look at every script. The 3D renderer is in the `Engine3D` sprite, the rules and physics are in `Game`.

![The ramp physics in the block editor](docs/blocks/editor.png)

**3D rotation.** Every corner of the city goes through this script. It turns the point around the camera with sine and cosine.

![define vert](docs/blocks/vert.png)

**3D to 2D.** This script puts a car, a tree or a person on the screen. Farther away means a smaller size, then it stamps.

![define bill](docs/blocks/bill.png)

**Chain explosions.** Explosions wait in a list. At most three go off per frame.

![define booms](docs/blocks/booms.png)

<details>
<summary><b>One full 3D frame</b> (long script)</summary>

![define frame3d](docs/blocks/frame3d.png)

</details>

<details>
<summary><b>One full game step</b> (long script)</summary>

![define update](docs/blocks/update.png)

</details>

## How 3D works in Scratch

Scratch has no 3D, so the game draws every frame with the pen:

- Buildings are boxes. Each visible wall is projected and filled with vertical pen lines. Windows and floors follow the perspective.
- Sidewalks, grass, road paint and the sea are polygons, clipped at the camera and filled row by row.
- Cars and people are small 3D models, rendered ahead of time from 24 and 12 angles, then stamped at the right size.
- Everything is sorted back to front on the street grid, so buildings hide what is behind them.

In a headless test on one desktop PC it held 30 fps in TurboWarp's engine, with and without its compiler. The scratch.mit.edu player has not been measured and may be slower. Press Q for faster, rougher graphics.

## Build it yourself

The project file is generated. A small compiler turns a subset of Python into Scratch blocks.

| File | Job |
|---|---|
| `game.py` | city, rules, physics and the 3D renderer |
| `art.py` | 3D models and pictures |
| `sound.py` | synthesised sounds and music |
| `sb3c.py` | the Python to Scratch compiler |
| `tools/test_run.py` | headless tests |
| `tools/shoot_blocks.py` | the block pictures above |

```
pip install numpy pillow
python game.py
```

The text pictures use fonts that come with Windows. On other systems change the font paths in `art.py` and `game.py`.

## Notes

This is an original fan-of-the-genre project. The city, names, cars, art, sounds and music were all made for it. It is not affiliated with or endorsed by Rockstar Games, Take-Two Interactive or the Scratch Foundation, and it uses none of their assets.

License: [GPL-3.0](LICENSE)
