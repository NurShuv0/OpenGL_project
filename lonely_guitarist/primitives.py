"""
primitives.py - small reusable maths and drawing helpers.

All shapes are built from basic OpenGL primitives (glBegin / glEnd).
Unless a colour is passed in, a shape uses whatever colour is current.
"""

import math
from ctypes import c_float
from functools import lru_cache

from OpenGL.GL import (
    GL_COLOR_ARRAY, GL_FLOAT, GL_VERTEX_ARRAY, glColorPointer,
    glDisableClientState, glDrawArrays, glEnableClientState, glVertexPointer,
    GL_COMPILE, GL_LINE_LOOP, GL_LINE_STRIP, GL_ONE, GL_ONE_MINUS_SRC_ALPHA,
    GL_POLYGON, GL_QUADS, GL_SRC_ALPHA, GL_TRIANGLE_FAN, GL_TRIANGLE_STRIP,
    GL_TRIANGLES,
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
# Poses and joints (used by both characters)
# ---------------------------------------------------------------------------
def blend_poses(a, b, t):
    """Interpolate every value of two poses (dictionaries with the same keys)."""
    return {key: lerp(a[key], b[key], t) for key in b}


def two_bone_angles(shoulder, hand, upper_length, fore_length, bend):
    """
    Two-bone inverse kinematics: the shoulder angle and the (relative) elbow
    angle, in degrees, that put the hand on its target.

    The shoulder, elbow and hand form a triangle with known side lengths, so
    the law of cosines gives the angle at the shoulder. `bend` (+1 or -1)
    chooses which of the two mirror solutions is used.
    """
    dx, dy = hand[0] - shoulder[0], hand[1] - shoulder[1]
    a, b = upper_length, fore_length
    # Keep the target within reach
    distance = clamp(math.hypot(dx, dy), abs(a - b) + 0.5, a + b - 0.5)
    direction = math.atan2(dy, dx)
    inner = math.acos(clamp(
        (a * a + distance * distance - b * b) / (2 * a * distance), -1.0, 1.0))
    upper = direction + bend * inner
    # The forearm points from the elbow to the hand
    fore = math.atan2(distance * math.sin(direction) - a * math.sin(upper),
                      distance * math.cos(direction) - a * math.cos(upper))
    relative = (math.degrees(fore - upper) + 180.0) % 360.0 - 180.0
    return math.degrees(upper), relative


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


def draw_arrays(mode, coords, colors=None):
    """
    Draw many vertices with a single call (an OpenGL vertex array), which is
    much faster in Python than one glVertex2f per point.
    coords: x0, y0, x1, y1, ...     colors (optional): r, g, b, a per vertex
    """
    vertices = (c_float * len(coords))(*coords)
    glEnableClientState(GL_VERTEX_ARRAY)
    glVertexPointer(2, GL_FLOAT, 0, vertices)
    if colors:
        values = (c_float * len(colors))(*colors)
        glEnableClientState(GL_COLOR_ARRAY)
        glColorPointer(4, GL_FLOAT, 0, values)
    glDrawArrays(mode, 0, len(coords) // 2)
    if colors:
        glDisableClientState(GL_COLOR_ARRAY)
    glDisableClientState(GL_VERTEX_ARRAY)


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


# ---------------------------------------------------------------------------
# Curved shapes
# ---------------------------------------------------------------------------
def bezier_curve(p0, control, p1, steps=10):
    """
    Points on a quadratic Bezier curve from p0 to p1, pulled towards `control`:
        B(t) = (1-t)^2 p0 + 2 (1-t) t control + t^2 p1
    """
    points = []
    for i in range(steps + 1):
        t = i / steps
        a, b, c = (1 - t) ** 2, 2 * (1 - t) * t, t ** 2
        points.append((a * p0[0] + b * control[0] + c * p1[0],
                       a * p0[1] + b * control[1] + c * p1[1]))
    return points


@lru_cache(maxsize=32)
def bezier_path(start, curves, steps=7):
    """
    A closed outline made of joined Bezier curves. `curves` is a tuple of
    (control point, end point) pairs; the last one should end at `start`.
    """
    points = [start]
    for control, end in curves:
        points.extend(bezier_curve(points[-1], control, end, steps)[1:])
    if math.dist(points[0], points[-1]) < 1e-6:
        points.pop()
    return tuple(points)


def _cross(a, b, c):
    """Positive if the path a -> b -> c turns left (counter-clockwise)."""
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


@lru_cache(maxsize=32)
def triangulate(points):
    """
    Split any simple polygon, including concave ones, into triangles using
    "ear clipping": repeatedly cut off a corner that points outwards and has no
    other vertex inside it. (GL_POLYGON only handles convex shapes.)
    """
    remaining = list(points)
    area = sum(a[0] * b[1] - b[0] * a[1]
               for a, b in zip(remaining, remaining[1:] + remaining[:1]))
    if area < 0:
        remaining.reverse()                 # make it counter-clockwise
    triangles = []
    while len(remaining) > 3:
        for i in range(len(remaining)):
            a = remaining[i - 1]
            b = remaining[i]
            c = remaining[(i + 1) % len(remaining)]
            if _cross(a, b, c) <= 0:
                continue                    # inward corner, not an ear
            if any(p not in (a, b, c)
                   and _cross(a, b, p) >= 0 and _cross(b, c, p) >= 0
                   and _cross(c, a, p) >= 0 for p in remaining):
                continue                    # another vertex is in the way
            triangles.append((a, b, c))
            del remaining[i]
            break
        else:
            break                           # only flat slivers are left
    triangles.append(tuple(remaining[:3]))
    return tuple(triangles)


def _emit_triangles(points, bend=None):
    glBegin(GL_TRIANGLES)
    for triangle_points in triangulate(points):
        for x, y in triangle_points:
            glVertex2f(bend(x, y) if bend else x, y)
    glEnd()


@lru_cache(maxsize=32)
def _shape_list(points):
    """A display list for a curved shape that never changes."""
    list_id = glGenLists(1)
    glNewList(list_id, GL_COMPILE)
    _emit_triangles(points)
    glEndList()
    return list_id


def filled_shape(points, bend=None):
    """
    Fill a curved outline. `bend(x, y)`, if given, returns a new x for each
    vertex, which lets a shape sway.
    """
    if bend:
        _emit_triangles(points, bend)       # vertices move, so send them again
    else:
        glCallList(_shape_list(points))


def ribbon(points, start_width, end_width, middle_width=None):
    """
    A smooth band along a curve whose width changes from one end to the other
    (used for hair strands, eyebrows and smiles). Each point is pushed half the
    width to both sides, at right angles to the curve.
    """
    if middle_width is None:
        middle_width = (start_width + end_width) / 2
    last = len(points) - 1
    glBegin(GL_TRIANGLE_STRIP)
    for i, (x, y) in enumerate(points):
        u = i / last
        if u < 0.5:
            width = lerp(start_width, middle_width, u * 2)
        else:
            width = lerp(middle_width, end_width, u * 2 - 1)
        # Direction of the curve, from the neighbouring points
        before, after = points[max(0, i - 1)], points[min(last, i + 1)]
        dx, dy = after[0] - before[0], after[1] - before[1]
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        glVertex2f(x + nx, y + ny)
        glVertex2f(x - nx, y - ny)
    glEnd()


def polyline(points, width=1.0):
    line_width(width)
    glBegin(GL_LINE_STRIP)
    for x, y in points:
        glVertex2f(x, y)
    glEnd()
