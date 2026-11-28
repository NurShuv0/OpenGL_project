"""
primitives.py - small reusable maths and drawing helpers.

All shapes are built from basic OpenGL primitives (glBegin / glEnd).
Unless a colour is passed in, a shape uses whatever colour is current.
"""

import math
from functools import lru_cache

from OpenGL.GL import (
    GL_COMPILE, GL_LINE_LOOP, GL_LINE_STRIP, GL_ONE, GL_ONE_MINUS_SRC_ALPHA,
    GL_POLYGON, GL_QUADS, GL_SRC_ALPHA, GL_TRIANGLE_FAN, GL_TRIANGLES,
    glBegin, glBlendFunc, glCallList, glColor3f, glColor4f, glEnd, glEndList,
    glGenLists, glLineWidth, glNewList, glPointSize, glPopMatrix,
    glPushMatrix, glRotatef, glScalef, glTranslatef, glVertex2f,
)

# Screen pixels per world unit. main.py updates it when the window is resized,
# so that lines and points keep the same thickness relative to the scene.
_pixel_scale = 1.0


def set_pixel_scale(scale):
    global _pixel_scale
    _pixel_scale = scale


def line_width(width):
    """glLineWidth in world units. Must be called outside glBegin/glEnd."""
    glLineWidth(max(1.0, width * _pixel_scale))


def point_size(size):
    """glPointSize in world units. Must be called outside glBegin/glEnd."""
    glPointSize(max(1.0, size * _pixel_scale))


# ---------------------------------------------------------------------------
# Maths helpers
# ---------------------------------------------------------------------------
def clamp(value, low=0.0, high=1.0):
    return max(low, min(high, value))


def lerp(a, b, t):
    """Linear interpolation: t = 0 gives a, t = 1 gives b."""
    return a + (b - a) * t


def ease_in_out(t):
    """Smoothstep curve 3t^2 - 2t^3: starts slowly, speeds up, ends slowly."""
    t = clamp(t)
    return t * t * (3.0 - 2.0 * t)


def ramp(t, start, end):
    """Eased 0 -> 1 progress of time t across the window [start, end]."""
    return ease_in_out((t - start) / (end - start))


def mix_color(a, b, t):
    """Blend two RGB colours."""
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))


def scale_color(color, factor):
    """Multiply two RGB colours component by component."""
    return (color[0] * factor[0], color[1] * factor[1], color[2] * factor[2])


def rotate_point(x, y, degrees):
    """Rotate (x, y) counter-clockwise about the origin (same as glRotatef)."""
    angle = math.radians(degrees)
    c, s = math.cos(angle), math.sin(angle)
    return x * c - y * s, x * s + y * c


# ---------------------------------------------------------------------------
# Colour and blending
# ---------------------------------------------------------------------------
def color(rgb, alpha=1.0):
    if alpha >= 1.0:
        glColor3f(*rgb)
    else:
        glColor4f(rgb[0], rgb[1], rgb[2], alpha)


def additive_blending():
    """New colour is ADDED to the screen: used for glows (light adds up)."""
    glBlendFunc(GL_SRC_ALPHA, GL_ONE)


def normal_blending():
    """Standard transparency."""
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)


# ---------------------------------------------------------------------------
# Shapes
# ---------------------------------------------------------------------------
@lru_cache(maxsize=32)
def unit_circle(segments):
    """Pre-computed (cos, sin) pairs, so trigonometry is done only once."""
    step = 2.0 * math.pi / segments
    return tuple((math.cos(i * step), math.sin(i * step))
                 for i in range(segments + 1))


def segments_for(radius):
    """Big circles need more segments than small ones to look round."""
    return int(clamp(radius * 0.9, 10, 40))


@lru_cache(maxsize=32)
def _unit_disc_list(segments):
    """
    A display list holding a filled circle of radius 1. Its vertices are sent
    to OpenGL only once; afterwards one glCallList draws the whole circle.
    (Needs an open window, so it is built the first time it is used.)
    """
    list_id = glGenLists(1)
    glNewList(list_id, GL_COMPILE)
    glBegin(GL_POLYGON)
    for c, s in unit_circle(segments)[:-1]:
        glVertex2f(c, s)
    glEnd()
    glEndList()
    return list_id


@lru_cache(maxsize=32)
def _unit_ring_list(segments):
    """The same idea for the outline of the unit circle."""
    list_id = glGenLists(1)
    glNewList(list_id, GL_COMPILE)
    glBegin(GL_LINE_LOOP)
    for c, s in unit_circle(segments)[:-1]:
        glVertex2f(c, s)
    glEnd()
    glEndList()
    return list_id


def ellipse(cx, cy, rx, ry, angle=0.0, segments=None):
    """
    Filled ellipse, optionally rotated by `angle` degrees. It is the unit
    circle transformed: scaled to (rx, ry), rotated, then moved to (cx, cy).
    OpenGL applies these in reverse order of the calls.
    """
    disc = _unit_disc_list(segments or segments_for(max(rx, ry)))
    glPushMatrix()
    glTranslatef(cx, cy, 0)
    if angle:
        glRotatef(angle, 0, 0, 1)
    glScalef(rx, ry, 1)
    glCallList(disc)
    glPopMatrix()


def circle(cx, cy, radius, segments=None):
    ellipse(cx, cy, radius, radius, segments=segments)


def ellipse_outline(cx, cy, rx, ry, segments=None):
    ring = _unit_ring_list(segments or segments_for(rx))
    glPushMatrix()
    glTranslatef(cx, cy, 0)
    glScalef(rx, ry, 1)
    glCallList(ring)
    glPopMatrix()


def glow(cx, cy, radius, rgb, alpha, segments=24):
    """Soft disc: opaque-ish in the middle, fully transparent at the edge."""
    glBegin(GL_TRIANGLE_FAN)
    glColor4f(rgb[0], rgb[1], rgb[2], alpha)
    glVertex2f(cx, cy)
    glColor4f(rgb[0], rgb[1], rgb[2], 0.0)
    for c, s in unit_circle(segments):
        glVertex2f(cx + c * radius, cy + s * radius)
    glEnd()


def polygon(points):
    """Filled CONVEX polygon."""
    glBegin(GL_POLYGON)
    for x, y in points:
        glVertex2f(x, y)
    glEnd()


def quad(x0, y0, x1, y1):
    """Axis-aligned filled rectangle."""
    glBegin(GL_QUADS)
    glVertex2f(x0, y0)
    glVertex2f(x1, y0)
    glVertex2f(x1, y1)
    glVertex2f(x0, y1)
    glEnd()


def gradient_quad(x0, y0, x1, y1, bottom, top, alpha=1.0):
    """Rectangle whose colour is interpolated from bottom to top by OpenGL."""
    glBegin(GL_QUADS)
    color(bottom, alpha)
    glVertex2f(x0, y0)
    glVertex2f(x1, y0)
    color(top, alpha)
    glVertex2f(x1, y1)
    glVertex2f(x0, y1)
    glEnd()


def triangle(p0, p1, p2):
    glBegin(GL_TRIANGLES)
    glVertex2f(*p0)
    glVertex2f(*p1)
    glVertex2f(*p2)
    glEnd()


def capsule(x0, y0, x1, y1, width0, width1=None):
    """
    A thick, optionally tapered segment with round ends (used for limbs and
    branches): one quad plus a circle at each end.
    """
    width1 = width0 if width1 is None else width1
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy) or 1.0
    # Unit vector perpendicular to the segment
    nx, ny = -dy / length, dx / length
    r0, r1 = width0 * 0.5, width1 * 0.5
    glBegin(GL_QUADS)
    glVertex2f(x0 + nx * r0, y0 + ny * r0)
    glVertex2f(x0 - nx * r0, y0 - ny * r0)
    glVertex2f(x1 - nx * r1, y1 - ny * r1)
    glVertex2f(x1 + nx * r1, y1 + ny * r1)
    glEnd()
    circle(x0, y0, r0, segments=14)
    circle(x1, y1, r1, segments=14)


def polyline(points, width=1.0):
    line_width(width)
    glBegin(GL_LINE_STRIP)
    for x, y in points:
        glVertex2f(x, y)
    glEnd()
