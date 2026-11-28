"""
landscape.py - mountains, the river banks, grass, trees and the rock.
"""

import math
import random

from OpenGL.GL import (
    GL_QUAD_STRIP, GL_TRIANGLES, glBegin, glEnd, glPopMatrix, glPushMatrix,
    glRotatef, glTranslatef, glVertex2f,
)

import config
import primitives as prim


def bank_height(x):
    """Height of the near river bank at horizontal position x."""
    return (config.BANK_Y
            + config.BANK_BUMP * math.sin(x * 0.011)
            + config.BANK_BUMP * 0.5 * math.sin(x * 0.037 + 1.7))


def _fill_under(profile, bottom):
    """
    Fill the area between a list of (x, y) points and a flat bottom line.
    A quad strip is used because GL_POLYGON only works for convex shapes.
    """
    glBegin(GL_QUAD_STRIP)
    for x, y in profile:
        glVertex2f(x, bottom)
        glVertex2f(x, y)
    glEnd()


class Mountains:
    """Layered silhouettes: farther layers are lighter (atmospheric depth)."""

    def __init__(self, env):
        self.env = env
        self.layers = []
        xs = range(0, config.WINDOW_WIDTH + config.MOUNTAIN_STEP,
                   config.MOUNTAIN_STEP)
        for base, amplitude, seed, dusk, night in config.MOUNTAIN_LAYERS:
            rng = random.Random(seed)
            p1, p2, p3 = (rng.uniform(0, 6.28) for _ in range(3))
            # A sum of sine waves with different frequencies looks like hills
            profile = [
                (x, base
                 + amplitude * (0.60 * math.sin(x * 0.0058 + p1)
                                + 0.30 * math.sin(x * 0.0153 + p2)
                                + 0.12 * math.sin(x * 0.0410 + p3))
                 + rng.uniform(-2.0, 2.0))
                for x in xs
            ]
            self.layers.append((profile, dusk, night))

        # Small pine trees along the far shore
        rng = random.Random(31)
        self.pines = [
            (rng.uniform(0, config.WINDOW_WIDTH), rng.uniform(10, 30))
            for _ in range(config.TREELINE_COUNT)
        ]

    def update(self, dt):
        pass

    def draw(self):
        rain_tint = prim.mix_color((1, 1, 1), config.RAIN_AMBIENT, self.env.rain)
        for profile, dusk, night in self.layers:
            prim.color(prim.scale_color(
                self.env.dusk_night(dusk, night), rain_tint))
            _fill_under(profile, config.RIVER_TOP - 5)

        base = config.RIVER_TOP + 2
        prim.color(self.env.shade(config.TREELINE_COLOR))
        glBegin(GL_TRIANGLES)
        for x, height in self.pines:
            glVertex2f(x - height * 0.32, base)
            glVertex2f(x + height * 0.32, base)
            glVertex2f(x, base + height)
        glEnd()

        prim.color(self.env.shade(config.FAR_BANK_COLOR))
        prim.quad(0, config.RIVER_TOP - 3, config.WINDOW_WIDTH, base + 5)


class Ground:
    """The grassy bank in the foreground."""

    def __init__(self, env):
        self.env = env
        self.edge = [(x, bank_height(x))
                     for x in range(0, config.WINDOW_WIDTH + 16, 16)]
        rng = random.Random(5)
        self.pebbles = [
            (rng.uniform(0, config.WINDOW_WIDTH), rng.uniform(8, 120),
             rng.uniform(2, 6))
            for _ in range(40)
        ]

    def update(self, dt):
        pass

    def draw(self):
        top = self.env.shade(config.GROUND_COLOR_TOP)
        bottom = self.env.shade(config.GROUND_COLOR_BOTTOM)
        glBegin(GL_QUAD_STRIP)
        for x, y in self.edge:
            prim.color(bottom)
            glVertex2f(x, 0)
            prim.color(top)
            glVertex2f(x, y)
        glEnd()
        # A lighter line where the grass meets the water
        prim.color(self.env.shade(config.BANK_EDGE_COLOR))
        prim.polyline(self.edge, width=3.0)

        prim.color(self.env.shade(config.ROCK_DARK_COLOR), 0.55)
        for x, y, r in self.pebbles:
            prim.ellipse(x, y, r, r * 0.55, segments=10)


class Grass:
    """
    Triangle-shaped blades. Only the tip moves: its horizontal offset is
    sin(time + x), so the wind appears to travel across the field.
    """

    def __init__(self, env, count, y_range, height_range, seed,
                 on_bank_edge=False):
        self.env = env
        rng = random.Random(seed)
        self.blades = []
        tufts = count // 5
        for _ in range(tufts):
            tuft_x = rng.uniform(0, config.WINDOW_WIDTH)
            if on_bank_edge:
                tuft_y = bank_height(tuft_x) - rng.uniform(*y_range)
            else:
                tuft_y = rng.uniform(*y_range)
            for _ in range(5):                      # five blades per tuft
                self.blades.append((
                    tuft_x + rng.uniform(-9, 9),
                    tuft_y + rng.uniform(-3, 3),
                    rng.uniform(*height_range),
                    rng.uniform(-5, 5),             # natural lean
                    rng.uniform(1.4, 2.8),          # half width at the base
                    rng.randrange(len(config.GRASS_COLORS)),
                ))
        self.blades.sort(key=lambda blade: -blade[1])   # far blades first

    def update(self, dt):
        pass

    def draw(self):
        colors = [self.env.shade(c) for c in config.GRASS_COLORS]
        wind = self.env.wind()
        phase = self.env.time * config.GRASS_SWAY_SPEED
        glBegin(GL_TRIANGLES)
        for x, y, height, lean, half_width, shade in self.blades:
            sway = math.sin(phase + x * 0.025) * config.GRASS_SWAY * wind
            prim.color(colors[shade])
            glVertex2f(x - half_width, y)
            glVertex2f(x + half_width, y)
            glVertex2f(x + lean + sway * height / 30.0, y + height)
        glEnd()


class Tree:
    """
    Hierarchy: tree base -> (rotate) trunk -> (translate to the top, rotate a
    bit more) crown. The crown inherits the trunk's sway and adds its own.
    """

    def __init__(self, env, x, y, height, scale, phase):
        self.env = env
        self.x, self.y = x, y
        self.height = height
        self.scale = scale
        self.phase = phase
        self.sway = 0.0

    def update(self, dt):
        t = self.env.time * config.TREE_SWAY_SPEED + self.phase
        self.sway = (math.sin(t) + 0.35 * math.sin(2.7 * t)) \
            * config.TREE_SWAY_DEGREES * self.env.wind() * 0.6

    def random_leaf_position(self):
        """A point inside the crown where a falling leaf can start."""
        dx, dy, radius, _ = random.choice(config.CROWN_BLOBS)
        x = self.x + (dx + random.uniform(-0.6, 0.6) * radius) * self.scale
        y = self.y + self.height + (dy - 0.5 * radius) * self.scale
        return x, y

    def draw(self):
        trunk = self.env.shade(config.TRUNK_COLOR)
        trunk_dark = self.env.shade(config.TRUNK_SHADE_COLOR)
        width = 30 * self.scale
        h = self.height

        glPushMatrix()
        glTranslatef(self.x, self.y, 0)
        glRotatef(self.sway * 0.35, 0, 0, 1)        # trunk bends a little

        prim.color(trunk)
        prim.polygon(((-width * 0.65, 0), (width * 0.65, 0),
                      (width * 0.28, h), (-width * 0.28, h)))
        prim.color(trunk_dark)
        prim.polygon(((width * 0.15, 0), (width * 0.65, 0),
                      (width * 0.28, h), (width * 0.08, h)))
        # Roots and two branches
        prim.color(trunk)
        prim.capsule(-width * 0.4, 8, -width * 1.2, -3, width * 0.5, 4)
        prim.capsule(width * 0.4, 8, width * 1.2, -3, width * 0.5, 4)
        prim.capsule(0, h * 0.62, -52 * self.scale, h * 0.93, 12 * self.scale, 5)
        prim.capsule(0, h * 0.70, 46 * self.scale, h * 0.96, 11 * self.scale, 5)

        glTranslatef(0, h, 0)
        glRotatef(self.sway, 0, 0, 1)               # crown sways more
        colors = [self.env.shade(c) for c in config.CROWN_COLORS]
        t = self.env.time * 1.8 + self.phase
        for i, (dx, dy, radius, shade) in enumerate(config.CROWN_BLOBS):
            # Each cluster of leaves also rustles individually
            jitter_x = math.sin(t + i * 1.3) * 1.8 * self.env.wind()
            jitter_y = math.cos(t * 0.8 + i * 2.1) * 1.0
            prim.color(colors[shade])
            prim.circle(dx * self.scale + jitter_x,
                        dy * self.scale + jitter_y,
                        radius * self.scale, segments=22)
        glPopMatrix()


class Trees:
    def __init__(self, env):
        self.trees = [Tree(env, *spec) for spec in config.TREES]

    def update(self, dt):
        for tree in self.trees:
            tree.update(dt)

    def draw(self):
        for tree in self.trees:
            tree.draw()

    def random_leaf_position(self):
        return random.choice(self.trees).random_leaf_position()


class Rock:
    """The big grey rock where the boy sits."""

    def __init__(self, env):
        self.env = env

    def update(self, dt):
        pass

    def draw(self):
        shade = self.env.shade
        cx = config.ROCK_CENTER_X

        prim.color((0.0, 0.0, 0.0), 0.28)           # soft shadow on the grass
        prim.ellipse(cx + 8, 53, 148, 17)

        prim.color(shade(config.ROCK_COLOR))
        prim.polygon(config.ROCK_OUTLINE)
        prim.color(shade(config.ROCK_LIGHT_COLOR))
        prim.polygon(config.ROCK_TOP_FACE)
        prim.color(shade(config.ROCK_DARK_COLOR))
        prim.polygon(config.ROCK_SIDE_FACE)

        # Cracks
        prim.polyline(((470, 118), (488, 98), (482, 82), (496, 66)), width=1.5)
        prim.polyline(((636, 104), (618, 86), (622, 70)), width=1.5)
        # Moss
        prim.color(shade(config.ROCK_MOSS_COLOR))
        for x, y, rx, ry in ((468, 70, 20, 8), (486, 61, 24, 9),
                             (656, 66, 18, 7), (450, 92, 8, 13)):
            prim.ellipse(x, y, rx, ry)
