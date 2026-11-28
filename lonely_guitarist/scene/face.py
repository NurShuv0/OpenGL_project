"""
face.py - the face drawing shared by the boy and the girl: random blinking,
eyes (open, closed and happy "^ ^"), eyebrows, nose, smile and blush.

All coordinates are relative to the centre of the head. `shade` is a function
that returns a colour as lit by the environment. `spec` describes one face
(see BOY_FACE and GIRL_FACE in config.py). `pose` supplies the expression:

    look        pupil direction, -1 left .. +1 right
    joy         0 eyes open .. 1 eyes closed in happy curves
    brow        0 relaxed .. 1 raised
    smile       how much the corners of the mouth turn up
    mouth_open  0 closed smile .. 1 wide open smile
"""

import random

from OpenGL.GL import (
    GL_TRIANGLE_STRIP, glBegin, glEnd, glPopMatrix, glPushMatrix, glScalef,
    glTranslatef, glVertex2f,
)

import config
import primitives as prim

# Evenly spaced positions across a curve, from -1 (left end) to +1 (right end)
_ACROSS = tuple(i / 6.0 - 1.0 for i in range(13))


class Blinker:
    """Blinks at random moments, a few seconds apart."""

    def __init__(self):
        self.countdown = random.uniform(*config.BLINK_INTERVAL)

    def update(self, dt):
        self.countdown -= dt
        if self.countdown <= -config.BLINK_DURATION:    # blink has finished
            self.countdown = random.uniform(*config.BLINK_INTERVAL)

    @property
    def openness(self):
        """1 = open. During a blink it drops to 0 and comes back."""
        if self.countdown > 0:
            return 1.0
        progress = -self.countdown / config.BLINK_DURATION
        return prim.clamp(abs(2.0 * progress - 1.0))


def draw_face(shade, spec, pose, blink, fx, fy):
    """Draw all the features. (fx, fy) shifts them when the head turns."""
    _draw_blush(shade, spec, fx, fy)
    for side in (-1, 1):
        ex = side * spec["eye_x"] + fx
        ey = spec["eye_y"] + fy
        _draw_eye(shade, spec, pose, blink, ex, ey, side)
        _draw_brow(shade, spec, pose, ex, spec["brow_y"] + fy)
    _draw_nose(shade, fx, fy)
    _draw_smile(shade, spec, pose, fx, spec["mouth_y"] + fy * 0.8)


def _draw_blush(shade, spec, fx, fy):
    """Soft translucent pink patches: opaque centre fading to nothing."""
    for side in (-1, 1):
        glPushMatrix()
        glTranslatef(side * spec["blush_x"] + fx * 0.8, spec["blush_y"] + fy, 0)
        glScalef(1.0, 0.62, 1.0)                    # flatten into an oval
        prim.glow(0, 0, spec["blush_radius"], shade(config.BLUSH_COLOR),
                  spec["blush_alpha"], segments=18)
        glPopMatrix()


def _draw_eye(shade, spec, pose, blink, ex, ey, side):
    rx, ry = spec["eye_rx"], spec["eye_ry"]
    joy = pose["joy"]
    # As joy rises the eye narrows; past the half-way point it becomes a curve
    openness = blink * (1.0 - prim.ramp(joy, 0.0, 0.5))

    if joy >= 0.5:                                  # happy eye: ^
        height = 3.4 * prim.ramp(joy, 0.5, 1.0)
        arc = [(ex + u * (rx + 0.6), ey - 1.2 + height * (1.0 - u * u))
               for u in _ACROSS]
        prim.color(shade(config.EYE_COLOR))
        prim.ribbon(arc, 1.0, 1.0, middle_width=2.5)
        lash_base = (ex + side * rx, ey - 0.6)
    elif openness < 0.22:                           # blinking: a gentle line
        line = [(ex + u * rx, ey - 1.0 + 1.3 * u * u) for u in _ACROSS]
        prim.color(shade(config.EYE_COLOR))
        prim.ribbon(line, 1.0, 1.0, middle_width=2.0)
        lash_base = (ex + side * rx, ey)
    else:                                           # open eye
        prim.color(shade(config.EYE_WHITE_COLOR))
        prim.ellipse(ex, ey, rx, ry * openness, segments=16)
        iris_x = ex + pose["look"] * 1.7
        prim.color(shade(spec["iris"]))
        prim.ellipse(iris_x, ey - 0.2, 2.5, min(2.9, ry * openness),
                     segments=14)
        if openness > 0.6:                          # sparkle in the eye
            prim.color(shade(config.EYE_WHITE_COLOR))
            prim.circle(iris_x + 0.9, ey + 0.9, 0.85, segments=8)
        lid = [(ex + u * (rx + 0.4),
                ey + (ry * openness + 0.3) * (1.0 - 0.75 * u * u))
               for u in _ACROSS]
        prim.color(shade(config.EYE_COLOR))
        prim.ribbon(lid, 0.8, 0.8, middle_width=spec["lid_width"])
        lash_base = (ex + side * rx, ey + ry * openness * 0.35)

    if spec["lashes"]:
        x, y = lash_base
        prim.color(shade(config.EYE_COLOR))
        for dx, dy in ((3.6, 0.4), (3.2, 2.4), (1.9, 3.8)):
            prim.capsule(x, y, x + side * dx, y + dy, 1.3, 0.4)


def _draw_brow(shade, spec, pose, ex, y):
    """A relaxed arch that lifts a little when `brow` rises."""
    arch = [(ex + u * 5.2, y + 2.0 * pose["brow"] + 1.4 * (1.0 - u * u))
            for u in _ACROSS]
    prim.color(shade(config.BROW_COLOR))
    prim.ribbon(arch, 0.7, 0.7, middle_width=spec["brow_width"])


def _draw_nose(shade, fx, fy):
    prim.color(shade(config.SKIN_SHADE_COLOR))
    prim.polyline(((fx * 1.15, -4 + fy), (fx * 1.3 + 1.8, -8.6 + fy),
                   (fx * 1.15 - 0.5, -9.2 + fy)), width=2.0)


def _band(upper, lower):
    """Fill the area between two curves that have the same number of points."""
    glBegin(GL_TRIANGLE_STRIP)
    for top, bottom in zip(upper, lower):
        glVertex2f(*top)
        glVertex2f(*bottom)
    glEnd()


def _draw_smile(shade, spec, pose, x, y):
    """
    A smooth arc: height = smile * curve * (u^2 - 1/2), so a positive smile
    lifts the corners. An open smile adds a second, lower arc.
    """
    half = spec["mouth_half"] * (0.78 + 0.22 * pose["smile"])
    bend = pose["smile"] * config.SMILE_CURVE
    opening = pose["mouth_open"] * config.MOUTH_OPEN_HEIGHT

    top = [(x + u * half, y + bend * (u * u - 0.5)) for u in _ACROSS]
    if opening > 0.6:
        bottom = [(px, py - opening * (1.0 - u * u))
                  for (px, py), u in zip(top, _ACROSS)]
        prim.color(shade(config.MOUTH_INSIDE_COLOR))
        _band(top, bottom)
        teeth = min(1.9, opening * 0.45)
        prim.color(shade(config.TEETH_COLOR))
        _band(top, [(px, py - teeth * (1.0 - u * u))
                    for (px, py), u in zip(top, _ACROSS)])
        prim.color(shade(spec["lip"]))
        prim.ribbon(bottom, 0.8, 0.8, middle_width=1.9)
    prim.color(shade(spec["lip"]))
    prim.ribbon(top, 1.0, 1.0, middle_width=2.3)
