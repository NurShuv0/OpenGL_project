"""
algorithms.py - classic raster graphics algorithms, written from scratch.

Both algorithms work purely with integers: they decide which grid cell to light
next by looking at the sign of a "decision variable", so no sqrt, sin, cos or
division is needed inside the loop.

The *_points / *_spans functions are the algorithms themselves. The draw_*
functions send the results to OpenGL (GL_POINTS or GL_QUADS). Points are sent
together as one vertex array, which keeps the animation fast.

`resolution` is the number of grid cells per world unit. It is 1 for ordinary
pixel drawing. The guitar uses a finer grid, because it is scaled and rotated
and its strings are less than two units apart.
"""

from functools import lru_cache

from OpenGL.GL import GL_POINTS, GL_QUADS, glBegin, glEnd, glVertex2f

import primitives


# ---------------------------------------------------------------------------
# Midpoint circle algorithm
# ---------------------------------------------------------------------------
@lru_cache(maxsize=256)
def _circle_octant(radius):
    """
    Points of the second octant (from 90 degrees down to 45 degrees) of a circle
    centred on the origin.

    We start at (0, r) and step x by one each time. The only question is whether
    y stays the same (East) or drops by one (South-East). We answer it by testing
    the midpoint between those two candidates against f(x, y) = x^2 + y^2 - r^2.

        d < 0  : midpoint is inside the circle  -> go East
        d >= 0 : midpoint is outside the circle -> go South-East
    """
    points = []
    x, y = 0, radius
    d = 1 - radius                      # f(1, r - 1/2), rounded to an integer
    while x <= y:
        points.append((x, y))
        if d < 0:
            d += 2 * x + 3              # East
        else:
            d += 2 * (x - y) + 5        # South-East
            y -= 1
        x += 1
    return tuple(points)


def midpoint_circle_points(cx, cy, radius):
    """All points on a circle outline, using its 8-way symmetry."""
    points = set()
    for x, y in _circle_octant(radius):
        for dx, dy in ((x, y), (y, x)):
            points.add((cx + dx, cy + dy))
            points.add((cx - dx, cy + dy))
            points.add((cx + dx, cy - dy))
            points.add((cx - dx, cy - dy))
    return list(points)


@lru_cache(maxsize=256)
def _circle_half_widths(radius):
    """For every scanline dy in [-r, r], the half width of the filled circle."""
    widths = {}
    for x, y in _circle_octant(radius):
        # Each octant point (x, y) tells us the width of rows +-y and +-x.
        for row, half in ((y, x), (-y, x), (x, y), (-x, y)):
            widths[row] = max(half, widths.get(row, 0))
    return tuple(sorted(widths.items()))


def midpoint_filled_circle_spans(cx, cy, radius):
    """
    Horizontal spans (x_start, x_end, y) that fill a circle.

    Every row appears exactly once, so a translucent circle is not blended
    twice anywhere.
    """
    return [(cx - half, cx + half, cy + dy)
            for dy, half in _circle_half_widths(radius)]


# ---------------------------------------------------------------------------
# Midpoint (Bresenham) line algorithm
# ---------------------------------------------------------------------------
def midpoint_line_points(x0, y0, x1, y1):
    """
    Integer points on the line from (x0, y0) to (x1, y1), for any slope.

    The textbook algorithm handles slopes between 0 and 1. Other cases are
    reduced to that one:
      * steep line (|dy| > |dx|)  -> swap x and y, and swap back when plotting
      * drawn right to left       -> swap the two end points
      * going downwards           -> step y by -1 instead of +1
    """
    steep = abs(y1 - y0) > abs(x1 - x0)
    if steep:
        x0, y0, x1, y1 = y0, x0, y1, x1
    if x0 > x1:
        x0, y0, x1, y1 = x1, y1, x0, y0

    dx = x1 - x0
    dy = abs(y1 - y0)
    y_step = 1 if y1 >= y0 else -1

    d = 2 * dy - dx                     # decision variable at the first midpoint
    increment_east = 2 * dy
    increment_north_east = 2 * (dy - dx)

    points = []
    y = y0
    for x in range(x0, x1 + 1):
        points.append((y, x) if steep else (x, y))
        if d > 0:                       # line passes above the midpoint
            y += y_step
            d += increment_north_east
        else:
            d += increment_east
    return points


# ---------------------------------------------------------------------------
# OpenGL drawing wrappers (the current glColor is used)
# ---------------------------------------------------------------------------
def _plot(points, resolution, point_size):
    """Send integer grid points to OpenGL as GL_POINTS."""
    primitives.point_size(point_size)
    inverse = 1.0 / resolution
    primitives.draw_arrays(
        GL_POINTS, [value * inverse for point in points for value in point])


def draw_midpoint_circle(cx, cy, radius, point_size=1.0, resolution=1.0):
    """Circle outline."""
    _plot(midpoint_circle_points(round(cx * resolution), round(cy * resolution),
                                 round(radius * resolution)),
          resolution, point_size)


def draw_filled_midpoint_circle(cx, cy, radius, resolution=1.0):
    """Filled circle: one thin quad for every scanline span."""
    spans = midpoint_filled_circle_spans(
        round(cx * resolution), round(cy * resolution), round(radius * resolution))
    inverse = 1.0 / resolution
    glBegin(GL_QUADS)
    for x_start, x_end, y in spans:
        left, right = (x_start - 0.5) * inverse, (x_end + 0.5) * inverse
        bottom, top = (y - 0.5) * inverse, (y + 0.5) * inverse
        glVertex2f(left, bottom)
        glVertex2f(right, bottom)
        glVertex2f(right, top)
        glVertex2f(left, top)
    glEnd()


def draw_midpoint_polyline(points, point_size=1.0, resolution=1.0):
    """
    Connected straight lines through the given points. Each piece is rasterised
    with the midpoint line algorithm, then all of them are drawn together.
    """
    grid = [(round(x * resolution), round(y * resolution)) for x, y in points]
    cells = []
    for (x0, y0), (x1, y1) in zip(grid, grid[1:]):
        cells.extend(midpoint_line_points(x0, y0, x1, y1))
    _plot(cells, resolution, point_size)
