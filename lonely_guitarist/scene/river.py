"""
river.py - flowing water: sine-wave ripple lines, moving highlights, the
wavy reflection of the moon and expanding ripple rings.
"""

import math
import random

from OpenGL.GL import (
    GL_LINE_STRIP, GL_LINES, GL_QUADS, glBegin, glEnd, glVertex2f,
)

import config
import primitives as prim


def _depth(y):
    """0 at the far shore, 1 at the near bank (for simple perspective)."""
    return prim.clamp((config.RIVER_TOP - y)
                      / (config.RIVER_TOP - config.RIVER_BOTTOM))


class Ripple:
    """A ring that grows and fades where something touched the water."""

    def __init__(self, x, y, strength):
        self.x, self.y = x, y
        self.strength = strength        # scales size and opacity
        self.age = 0.0

    @property
    def alive(self):
        return self.age < config.RIPPLE_LIFE

    def update(self, dt):
        self.age += dt

    def draw(self):
        progress = self.age / config.RIPPLE_LIFE
        alpha = (1.0 - progress) * 0.75 * min(1.0, self.strength)
        # Two rings, the second one starting a little later
        for delay in (0.0, 0.28):
            p = progress - delay
            if p <= 0:
                continue
            radius = (3 + config.RIPPLE_MAX_RADIUS * p) * self.strength
            prim.color(config.RIPPLE_COLOR, alpha)
            prim.ellipse_outline(self.x, self.y, radius,
                                 radius * config.RIPPLE_SQUASH, segments=22)


class River:
    def __init__(self, env, moon):
        self.env = env
        self.moon = moon
        self.ripples = []
        rng = random.Random(19)
        # Highlight dashes: [x, y, length, relative speed, phase]
        self.highlights = [
            [rng.uniform(0, config.WINDOW_WIDTH),
             rng.uniform(config.RIVER_BOTTOM + 25, config.RIVER_TOP - 6),
             rng.uniform(14, 48), rng.uniform(0.7, 1.4), rng.uniform(0, 6.28)]
            for _ in range(config.RIVER_HIGHLIGHTS)
        ]

    def add_ripple(self, x, y, strength=1.0):
        if len(self.ripples) < config.MAX_RIPPLES:
            self.ripples.append(Ripple(x, y, strength))

    def update(self, dt):
        for dash in self.highlights:
            # Water near the viewer appears to move faster
            speed = config.RIVER_FLOW_SPEED * dash[3] * (0.5 + _depth(dash[1]))
            dash[0] += speed * dt
            if dash[0] > config.WINDOW_WIDTH + dash[2]:
                dash[0] = -dash[2]
        for ripple in self.ripples:
            ripple.update(dt)
        self.ripples = [r for r in self.ripples if r.alive]

    def draw(self):
        self._draw_water()
        self._draw_reflection()
        self._draw_waves()
        self._draw_highlights()
        prim.line_width(1.4)
        for ripple in self.ripples:
            ripple.draw()

    def _draw_water(self):
        rain_tint = prim.mix_color((1, 1, 1), config.RAIN_AMBIENT, self.env.rain)
        far = self.env.dusk_night(config.RIVER_COLOR_FAR_DUSK,
                                  config.RIVER_COLOR_FAR_NIGHT)
        near = self.env.dusk_night(config.RIVER_COLOR_NEAR_DUSK,
                                   config.RIVER_COLOR_NEAR_NIGHT)
        prim.gradient_quad(0, config.RIVER_BOTTOM,
                           config.WINDOW_WIDTH, config.RIVER_TOP,
                           prim.scale_color(near, rain_tint),
                           prim.scale_color(far, rain_tint))

    def _draw_reflection(self):
        """
        The moon's reflection: horizontal slivers under the moon. Each is
        pushed sideways by a sine wave that moves with time, which makes the
        reflection shimmer.
        """
        brightness = self.moon.brightness()
        t = self.env.time
        top, bottom = config.RIVER_TOP - 4, config.RIVER_BOTTOM + 14
        spacing = (top - bottom) / config.REFLECTION_STRIPS

        prim.additive_blending()
        glBegin(GL_QUADS)
        for i in range(config.REFLECTION_STRIPS):
            y = top - i * spacing
            depth = _depth(y)
            wobble = math.sin(t * 2.3 + i * 0.85) * (3 + 13 * depth) \
                + math.sin(t * 3.7 - i * 1.9) * 3
            half = config.MOON_RADIUS * (0.55 + 0.5 * depth) \
                * (0.65 + 0.35 * math.sin(t * 3.1 + i * 2.3))
            alpha = brightness * (0.55 - 0.35 * depth)
            x = self.moon.x + wobble
            height = 1.2 + 1.4 * depth
            # Transparent ends, bright centre
            for side in (-1, 1):
                prim.color(config.REFLECTION_COLOR, 0.001)
                glVertex2f(x + side * half * 1.3, y - height * 0.5)
                glVertex2f(x + side * half * 1.3, y + height * 0.5)
                prim.color(config.REFLECTION_COLOR, alpha)
                glVertex2f(x, y + height)
                glVertex2f(x, y - height)
        glEnd()
        prim.normal_blending()

    def _draw_waves(self):
        """Rows of sine waves that slide to the right."""
        t = self.env.time
        color = self.env.shade(config.RIVER_WAVE_COLOR, 0.5)
        rows = config.RIVER_WAVE_ROWS
        for row in range(rows):
            # Rows get farther apart towards the viewer
            f = (row + 1) / (rows + 1)
            y = config.RIVER_TOP - (config.RIVER_TOP - config.RIVER_BOTTOM) * f ** 1.25
            depth = _depth(y)
            amplitude = (0.8 + 3.2 * depth) * (1.0 + 0.5 * self.env.rain)
            wavelength = 55 + 95 * depth
            k = 2 * math.pi / wavelength                        # wave number
            omega = k * config.RIVER_FLOW_SPEED * (0.6 + depth)  # phase speed

            step = int(wavelength / config.RIVER_SAMPLES_PER_WAVE)
            prim.line_width(1.0 + depth)
            coords, colors = [], []
            for x in range(0, config.WINDOW_WIDTH + step, step):
                # y = A sin(kx - wt): a wave travelling in the +x direction
                wave = math.sin(k * x - omega * t + row * 1.9)
                # Alpha varies along the line so it looks broken, like water
                patch = 0.5 + 0.5 * math.sin(x * 0.019 - t * 0.9 + row * 2.7)
                colors.extend((*color, 0.04 + 0.30 * patch * patch))
                coords.extend((x, y + wave * amplitude))
            prim.draw_arrays(GL_LINE_STRIP, coords, colors)

    def _draw_highlights(self):
        t = self.env.time
        color = self.env.shade(config.RIVER_HIGHLIGHT_COLOR, 0.5)
        prim.line_width(1.6)
        glBegin(GL_LINES)
        for x, y, length, speed, phase in self.highlights:
            glint = max(0.0, math.sin(t * 1.7 * speed + phase))
            bob = math.sin(t * 2.0 + phase) * 1.5
            prim.color(color, 0.6 * glint)
            glVertex2f(x - length * 0.5, y + bob)
            glVertex2f(x + length * 0.5, y + bob)
        glEnd()
