"""
boats.py - two country boats that keep passing along the river, behind the boy:
a sailing boat far away and a rowing boat (with a canopy and a lantern) nearer.

Each boat is modelled facing right, with its waterline at y = 0. To sail left
it is simply mirrored with glScalef(-1, 1).
"""

import math

from OpenGL.GL import (
    glPopMatrix, glPushMatrix, glRotatef, glScalef, glTranslatef,
)

import config
import primitives as prim

SAIL_BOAT = "sail"
ROW_BOAT = "row"


class Boat:
    def __init__(self, env, river, x, y, scale, speed, kind, phase):
        self.env = env
        self.river = river
        self.x, self.y = x, y
        self.scale = scale
        self.speed = speed          # negative speed: travelling to the left
        self.kind = kind
        self.phase = phase
        self.wake_timer = 0.0
        # Hull and sail outlines are curves, computed once
        self.hull = prim.bezier_path(*config.BOAT_HULL_SHAPE)
        self.sail = prim.bezier_path(*config.BOAT_SAIL_SHAPE)

    @property
    def direction(self):
        return 1.0 if self.speed >= 0 else -1.0

    def update(self, dt):
        # A sail catches the wind; rowing speed stays steady
        push = 0.75 + 0.25 * self.env.wind() if self.kind == SAIL_BOAT else 1.0
        self.x += self.speed * push * dt

        # Once completely off one side, come back in from the other side
        margin = config.BOAT_HALF_LENGTH * self.scale
        span = config.WINDOW_WIDTH + 2 * margin
        self.x = (self.x + margin) % span - margin

        # Leave rings on the water behind the stern
        self.wake_timer -= dt
        if self.wake_timer <= 0:
            self.wake_timer = config.BOAT_WAKE_INTERVAL
            stern = self.x - self.direction * 62 * self.scale
            self.river.add_ripple(stern, self.y - 4, 0.6 * self.scale)

    def _c(self, rgb, alpha=1.0):
        prim.color(self.env.shade(rgb, config.BOAT_LIGHT_STRENGTH), alpha)

    def draw(self):
        t = self.env.time + self.phase
        bob = math.sin(t * 1.7) * 1.8
        rock = math.sin(t * 1.2) * (1.4 + 1.5 * self.env.rain)

        glPushMatrix()
        glTranslatef(self.x, self.y + bob, 0)
        glScalef(self.scale * self.direction, self.scale, 1)

        self._draw_reflection()
        glRotatef(rock, 0, 0, 1)                    # gentle rocking
        if self.kind == SAIL_BOAT:
            self._draw_sail()
            self._draw_boatman(-48, 14, math.sin(t * 0.9) * 3)
        else:
            self._draw_canopy()
            self._draw_boatman(-46, 15, math.sin(t * 2.4) * 15)
        self._draw_hull()
        if self.kind == ROW_BOAT:
            self._draw_lantern(t)
        self._draw_waterline(t)
        glPopMatrix()

    def _draw_reflection(self):
        """A squashed, upside-down, transparent copy of the hull."""
        glPushMatrix()
        glTranslatef(0, -9, 0)
        glScalef(1.0, -0.55, 1.0)
        self._c(config.BOAT_REFLECTION_COLOR, 0.35)
        prim.filled_shape(self.hull)
        glPopMatrix()

    def _draw_hull(self):
        self._c(config.BOAT_WOOD_COLOR)
        prim.filled_shape(self.hull)
        # Planks and the lighter rim along the top edge
        self._c(config.BOAT_WOOD_DARK_COLOR)
        prim.polyline(prim.bezier_curve((-58, 7), (0, -4), (62, 9)), width=1.4)
        self._c(config.BOAT_RIM_COLOR)
        prim.polyline(prim.bezier_curve((-72, 22), (0, 2), (76, 26)), width=2.4)

    def _draw_sail(self):
        self._c(config.BOAT_WOOD_DARK_COLOR)
        prim.capsule(0, 8, 0, 100, 4.0, 2.0)        # mast
        glPushMatrix()
        # The sail swells and relaxes with the wind
        billow = 0.85 + 0.15 * self.env.wind() \
            + 0.04 * math.sin(self.env.time * 3.1)
        glScalef(billow, 1.0, 1.0)
        self._c(config.BOAT_SAIL_COLOR)
        prim.filled_shape(self.sail)
        self._c(config.BOAT_SAIL_SHADE_COLOR)       # seams of the cloth
        for y, reach in ((40, 38), (56, 39), (72, 31)):
            prim.polyline(prim.bezier_curve((2, y), (reach * 0.55, y + 5),
                                            (reach, y - 1)), width=1.2)
        glPopMatrix()
        self._c(config.BOAT_FLAG_COLOR)             # small flag
        flutter = math.sin(self.env.time * 7.0) * 2.5
        prim.triangle((0, 100), (0, 91), (-17, 96 + flutter))

    def _draw_canopy(self):
        """The arched bamboo shelter in the middle of the rowing boat."""
        self._c(config.BOAT_CANOPY_COLOR)
        prim.filled_shape(prim.bezier_path(*config.BOAT_CANOPY_SHAPE))
        self._c(config.BOAT_WOOD_DARK_COLOR)
        for x in (-14, 2, 18):
            prim.polyline(((x, 12), (x + 1, 40 - abs(x - 4) * 0.35)), width=1.4)
        prim.polyline(prim.bezier_curve((-27, 14), (2, 62), (31, 14)), width=2.0)

    def _draw_boatman(self, x, y, stroke):
        """A small silhouette at the stern; `stroke` swings the oar."""
        self._c(config.BOATMAN_COLOR)
        prim.capsule(x, y, x + 3, y + 24, 11, 9)            # body
        prim.circle(x + 5, y + 33, 6)                       # head
        self._c(config.BOAT_CANOPY_COLOR)                   # wide hat
        prim.triangle((x - 7, y + 36), (x + 17, y + 36), (x + 5, y + 45))
        glPushMatrix()                                      # ---- hands + oar
        glTranslatef(x + 12, y + 17, 0)
        self._c(config.BOATMAN_COLOR)
        prim.capsule(-10, 4, 0, 0, 4.5)                     # arm
        glRotatef(stroke, 0, 0, 1)
        self._c(config.BOAT_RIM_COLOR)
        prim.capsule(5, 9, -30, -36, 2.4)                   # oar shaft
        prim.capsule(-30, -36, -37, -45, 5.5, 3.0)          # blade
        glPopMatrix()

    def _draw_lantern(self, t):
        sway = math.sin(t * 2.1) * 2.0
        self._c(config.BOAT_WOOD_DARK_COLOR)
        prim.capsule(52, 14, 56, 46, 2.2)                   # pole
        prim.polyline(((56, 46), (64 + sway, 40)), width=1.2)
        flicker = 0.9 + 0.1 * math.sin(t * 11.0)
        strength = (0.35 + 0.45 * self.env.darkness) * flicker
        prim.additive_blending()                            # light adds up
        prim.glow(64 + sway, 36, 24, config.LANTERN_COLOR, strength)
        prim.normal_blending()
        prim.color(config.LANTERN_COLOR)
        prim.ellipse(64 + sway, 36, 3.5, 4.5, segments=12)

    def _draw_waterline(self, t):
        """A few streaks of water over the bottom of the hull."""
        color = self.env.shade(config.RIVER_WAVE_COLOR, 0.5)
        prim.color(color, 0.55)
        wave = [(x, -5 + math.sin(x * 0.12 - t * 4.0) * 1.2)
                for x in range(-60, 73, 11)]
        prim.polyline(wave, width=1.8)


class Boats:
    def __init__(self, env, river):
        self.boats = [Boat(env, river, *spec) for spec in config.BOATS]
        # Draw the farthest boat (highest on screen) first
        self.boats.sort(key=lambda boat: -boat.y)

    def update(self, dt):
        for boat in self.boats:
            boat.update(dt)

    def draw(self):
        for boat in self.boats:
            boat.draw()
