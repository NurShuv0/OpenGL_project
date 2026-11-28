# Lonely Riverside Guitarist

A 2D animation written in Python with PyOpenGL and GLUT. A teenage boy and a
girl sit together on a rock beside a river at dusk. He plays guitar, she sways,
taps along and claps, while boats pass by and the world around them keeps
moving.

Everything is drawn with OpenGL primitives. There are no images, textures,
sprites or game engines.

## Setup and run

Requires Python 3.10 or newer.

```bash
cd lonely_guitarist
pip install -r requirements.txt
python main.py
```

## Controls

| Key       | Action                             |
|-----------|------------------------------------|
| `SPACE`   | Pause / resume                     |
| `H`       | Burst of floating hearts           |
| `N`       | Toggle dusk / night instantly      |
| `R`       | Toggle rain                        |
| `+` / `-` | Speed the animation up / down      |
| `ESC`     | Quit                               |

`N` locks the scene at night. Pressing it again returns to dusk and restarts the
automatic cycle.

## Windows notes

* **`glutInit` fails** (`NullFunctionError: Attempt to call an undefined
  function glutInit`): PyOpenGL cannot find a freeglut DLL.
  * First upgrade: `pip install --upgrade PyOpenGL`. Version 3.1.10 ships with
    freeglut DLLs inside `OpenGL/DLLS`.
  * If your version has no bundled DLLs, install a PyOpenGL wheel that bundles
    freeglut (for example Christoph Gohlke's build:
    `pip install path\to\PyOpenGL-...-win_amd64.whl`).
  * Or download freeglut and copy `freeglut.dll` next to `main.py` or into a
    folder on `PATH`. A 64-bit Python needs the 64-bit DLL.
* **`PyOpenGL_accelerate` fails to install:** it is optional. Run
  `pip install PyOpenGL` alone.
* **MSYS2 / MinGW Python:** use the standard Python from python.org (the `py`
  launcher), or install the MSYS2 packages for PyOpenGL and freeglut.

## Project structure

```
lonely_guitarist/
  main.py          GLUT window, display / timer / keyboard / reshape callbacks
  config.py        window size, colours, timings, measurements
  algorithms.py    midpoint circle, midpoint (Bresenham) line, filled circle
  primitives.py    circle, ellipse, polygon, gradient, glow, capsule, easing
  scene/
    sky.py         environment (time, rain, wind), gradient, stars, moon, clouds
    landscape.py   mountains, ground, grass, trees, rock
    river.py       waves, highlights, moon reflection, ripples
    boats.py       sailing boat and rowing boat passing on the river
    effects.py     fireflies, falling leaves, rain, music notes, hearts
    face.py        shared face: blinking, eyes, eyebrows, smile, blush
    boy.py         boy and guitar model, poses, state machine
    girl.py        girl model, long hair, poses
```

Every scene class has `update(dt)` and `draw()`. `main.py` keeps them in one
list ordered back to front, updates all of them, then draws them.

## The animation state machine

```
PLAYING (6 s) -> SOFT PAUSE (2.2 s)
   ^                    |
   +--------------------+
```

| State              | Boy | Girl |
|--------------------|-----|------|
| PLAYING            | Strums, slides his left hand, bobs his head, sometimes closes his eyes happily; notes float up | Sways, taps her knee to the beat, smiles with eyes closed |
| SOFT PAUSE         | One gentle final strum, then looks at the river | Small claps, then looks at the river |

`boy.py` owns the state machine and `girl.py` follows it, so the two always
move together. Each character has its own target pose per state.

## Concepts used (viva notes)

### 1. 2D orthographic projection
`gluOrtho2D(0, 1280, 0, 720)` maps world units directly to the window. The
reshape callback keeps the 16:9 shape by adjusting `glViewport`.

### 2. Midpoint circle algorithm (`algorithms.py`)
Computes one octant using only integer additions and mirrors it eight ways. The
decision variable starts at `d = 1 - r`. If `d < 0` we step East
(`d += 2x + 3`), otherwise South-East (`d += 2(x - y) + 5`).
**Used for:** the moon (fill, rim, craters) and the guitar sound hole and
rosette.

### 3. Midpoint / Bresenham line algorithm (`algorithms.py`)
Starts with `d = 2dy - dx` and adds `2dy` or `2(dy - dx)` at each step. Steep,
reversed and downward lines are reduced to the basic case by swapping
coordinates.
**Used for:** the six guitar strings.

The guitar is scaled and rotated, so these functions accept a `resolution` (grid
cells per unit) to rasterise on a finer grid than one world unit.

### 4. Hierarchical modelling and transformations (`boy.py`, `girl.py`, `landscape.py`)
`glPushMatrix` / `glPopMatrix` save and restore the coordinate system. A child
inherits its parent's transformation:

```
hips -> torso (lean) -> shoulder (rotate) -> elbow (translate, rotate) -> hand
                     -> neck (rotate) -> head -> face and hair
                     -> guitar (translate, rotate) -> hole, neck, strings
```

The girl uses the same kind of hierarchy. Trees work the same way: the crown
inherits the trunk's sway and adds its own.

### 5. Inverse kinematics
`two_bone_angles` finds the shoulder and elbow angles that place a hand on a
target (the strings, the neck, her knee, a clap) using the law of cosines.

### 6. Interpolation and easing
`lerp(a, b, t) = a + (b - a) t`. Using `t' = 3t^2 - 2t^3` (smoothstep) gives a
slow start and slow stop. On each state change each character saves its pose and
blended into the new target pose, so there are no snaps.

### 7. Timer-based animation with delta time
`glutTimerFunc` requests about 60 frames per second. Each update receives `dt`,
the real time elapsed, so movement is `speed * dt` and does not depend on the
frame rate. `dt` is clamped to avoid large jumps after a stall.

### 8. Procedural motion
* River: `y = A sin(kx - wt)` gives travelling waves.
* Moon reflection: horizontal slivers shifted by sine waves.
* Grass and trees: sine-based sway scaled by a shared wind value.
* Fireflies: random walk with pulsing brightness.
* Notes, hearts and leaves: particle systems with velocity and lifetime.
* Hair, dress and boats: outlines made of quadratic Bezier curves, filled by
  ear clipping (needed because the shapes are concave).
* Hair strands, eyebrows and smiles: bands of changing width along a curve
  (`ribbon`). Hair tips follow the wind and head movement.
* Blinking: each character picks a random time, 2 to 5 seconds ahead.
* Boats: bobbing, rocking, mirrored to face their direction of travel, and
  wrapped around the screen so that they keep passing.
* Strings: standing wave `A sin(pi u) sin(wt)`, fixed at both ends.

### 9. Alpha blending
`GL_BLEND` with `(SRC_ALPHA, ONE_MINUS_SRC_ALPHA)` handles fades and
transparency. Additive blending `(SRC_ALPHA, ONE)` makes the moon, firefly and
reflection glows add light. The cheek blush and the faded sides of the boy's
hair use vertex alpha, so they blend softly into the skin.

### 10. Drawing speed
Repeated shapes (circles, static curved outlines, the help text) are stored in
display lists, and long point lists (strings, circle outlines, waves) are sent
as vertex arrays. Both reduce the number of Python-to-OpenGL calls.

## Customising

Colours, timings and layout are in `config.py`. For example, change
`STATE_DURATIONS` to make him play longer, or `CYCLE_DARKEN_TIME` to change how
quickly night falls. If you want OpenGL errors reported while editing, set
`GL_ERROR_CHECKING = True`.
