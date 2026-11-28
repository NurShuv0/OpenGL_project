"""
sky.py - the shared environment (time of day, rain, wind), the sky gradient,
stars, moon and clouds.
"""

import math
import random

from OpenGL.GL import (
    GL_LINES, GL_POINTS, GL_QUADS, glBegin, glEnd, glVertex2f,
)

import algorithms
import config
import primitives as prim


class Environment:
    """
    The "weather and light" that every other object reads.

    darkness : 0 = dusk, 1 = night
    rain     : 0 = dry,  1 = heavy rain (fades smoothly when toggled)
    """

    def __init__(self):
        self.time = 0.0
        self.cycle_time = 0.0
        self.night_locked = False
        self.raining = False
        self.rain = 0.0
        self.darkness = 0.0

    def update(self, dt):
        self.time += dt

        if not self.night_locked:
            total = (config.CYCLE_DARKEN_TIME + config.CYCLE_NIGHT_HOLD
                     + config.CYCLE_RETURN_TIME)
            self.cycle_time = (self.cycle_time + dt) % total

        # Move the rain amount gradually towards its target
        target = 1.0 if self.raining else 0.0
        step = config.RAIN_FADE_SPEED * dt
        self.rain += prim.clamp(target - self.rain, -step, step)

        self.darkness = self._cycle_darkness()

    def draw(self):
        """The environment is invisible; it only holds state."""

    def _cycle_darkness(self):
        if self.night_locked:
            return 1.0
        t = self.cycle_time
        if t < config.CYCLE_DARKEN_TIME:
            return t / config.CYCLE_DARKEN_TIME
        t -= config.CYCLE_DARKEN_TIME
        if t < config.CYCLE_NIGHT_HOLD:
            return 1.0
        t -= config.CYCLE_NIGHT_HOLD
        return 1.0 - prim.ease_in_out(t / config.CYCLE_RETURN_TIME)

    # -- keyboard actions ---------------------------------------------------
    def toggle_night(self):
        """Jump instantly: to night (held), or back to dusk (cycle restarts)."""
        if self.darkness < 0.5:
            self.night_locked = True
        else:
            self.night_locked = False
            self.cycle_time = 0.0
        self.darkness = self._cycle_darkness()

    def toggle_rain(self):
        self.raining = not self.raining

    # -- helpers for other objects -------------------------------------------
    def dusk_night(self, dusk, night):
        """Pick the colour between its dusk and night versions."""
        return prim.mix_color(dusk, night, self.darkness)

    def shade(self, rgb, strength=1.0):
        """
        Apply ambient light to an object's own colour. strength < 1 makes the
        object react less to darkness.
        """
        light = prim.mix_color(config.AMBIENT_DUSK, config.AMBIENT_NIGHT,
                               self.darkness)
        light = prim.mix_color(
            light, prim.scale_color(light, config.RAIN_AMBIENT), self.rain)
        light = prim.mix_color((1.0, 1.0, 1.0), light, strength)
        return prim.scale_color(rgb, light)

    def wind(self):
        """Wind strength: a slow gust pattern, stronger when raining."""
        gust = 0.75 + 0.25 * math.sin(self.time * 0.47) \
            + 0.15 * math.sin(self.time * 1.31)
        return gust + 0.8 * self.rain


class Sky:
    """Vertical gradient made of stacked quads."""

    def __init__(self, env):
        self.env = env

    def update(self, dt):
        pass

    def color_at(self, y):
        """Sky colour at height y (clouds use this to blend into the sky)."""
        stops = config.SKY_STOPS
        previous_y, previous = stops[0][0], self._stop_color(stops[0])
        for stop in stops[1:]:
            current_y, current = stop[0], self._stop_color(stop)
            if y <= current_y:
                t = prim.clamp((y - previous_y) / (current_y - previous_y))
                return prim.mix_color(previous, current, t)
            previous_y, previous = current_y, current
        return previous

    def _stop_color(self, stop):
        _, dusk, night = stop
        base = self.env.dusk_night(dusk, night)
        grey = prim.scale_color(config.RAIN_SKY_COLOR,
                                (1.0 - 0.6 * self.env.darkness,) * 3)
        return prim.mix_color(base, grey, config.RAIN_SKY_MIX * self.env.rain)

    def draw(self):
        stops = config.SKY_STOPS
        for lower, upper in zip(stops, stops[1:]):
            prim.gradient_quad(0, lower[0], config.WINDOW_WIDTH, upper[0],
                               self._stop_color(lower), self._stop_color(upper))


class Stars:
    """Twinkling points that fade in as the sky darkens."""

    def __init__(self, env):
        self.env = env
        rng = random.Random(7)          # fixed seed: same star map every run
        self.stars = [
            (rng.uniform(0, config.WINDOW_WIDTH),
             rng.uniform(config.STAR_MIN_Y, config.WINDOW_HEIGHT),
             rng.choice((1.0, 1.0, 1.5, 2.0, 2.6)),  # size
             rng.uniform(1.0, 3.5),                  # twinkle speed
             rng.uniform(0, 2 * math.pi))            # twinkle phase
            for _ in range(config.STAR_COUNT)
        ]

    def update(self, dt):
        pass

    def draw(self):
        low, high = config.STAR_FADE_IN
        visibility = prim.ramp(self.env.darkness, low, high) * (1.0 - self.env.rain)
        if visibility <= 0.01:
            return
        t = self.env.time
        # glPointSize cannot change inside glBegin, so draw one batch per size
        for size in (1.0, 1.5, 2.0, 2.6):
            prim.point_size(size)
            glBegin(GL_POINTS)
            for x, y, star_size, speed, phase in self.stars:
                if star_size != size:
                    continue
                twinkle = 0.65 + 0.35 * math.sin(t * speed + phase)
                # Stars near the horizon are fainter
                height = prim.clamp((y - config.STAR_MIN_Y) / 200.0, 0.25, 1.0)
                prim.color(config.STAR_COLOR, visibility * twinkle * height)
                glVertex2f(x, y)
            glEnd()
        # A small cross-shaped glint on the largest stars
        prim.line_width(1.0)
        glBegin(GL_LINES)
        for x, y, size, speed, phase in self.stars:
            if size < 2.6:
                continue
            flare = max(0.0, math.sin(t * speed + phase))
            prim.color(config.STAR_COLOR, 0.5 * visibility * flare)
            arm = 2.0 + 3.0 * flare
            glVertex2f(x - arm, y)
            glVertex2f(x + arm, y)
            glVertex2f(x, y - arm)
            glVertex2f(x, y + arm)
        glEnd()


class Moon:
    """A full moon that rises as night falls, with a layered soft glow."""

    def __init__(self, env, sky):
        self.env = env
        self.sky = sky
        self.x, self.y = config.MOON_START

    def update(self, dt):
        rise = prim.ease_in_out(self.env.darkness)
        self.x = prim.lerp(config.MOON_START[0], config.MOON_END[0], rise)
        self.y = prim.lerp(config.MOON_START[1], config.MOON_END[1], rise)

    def brightness(self):
        """0..1, used by the river reflection as well."""
        return (0.65 + 0.35 * self.env.darkness) * (1.0 - 0.75 * self.env.rain)

    def draw(self):
        bright = self.brightness()
        pulse = 1.0 + 0.04 * math.sin(self.env.time * 0.8)
        radius = config.MOON_RADIUS

        # Glow: several translucent discs, added on top of each other
        prim.additive_blending()
        for scale, alpha in config.MOON_GLOW_LAYERS:
            prim.glow(self.x, self.y, radius * scale * pulse,
                      config.MOON_GLOW_COLOR, alpha * bright, segments=36)
        prim.normal_blending()

        # A hazy moon is mixed with the sky colour. (Transparency would make
        # the overlapping crater circles look brighter than the disc.)
        behind = self.sky.color_at(self.y)
        solidity = 0.35 + 0.65 * bright

        # Moon disc and rim using our own midpoint circle algorithm
        prim.color(prim.mix_color(behind, config.MOON_COLOR, solidity))
        algorithms.draw_filled_midpoint_circle(self.x, self.y, radius)
        prim.color(prim.mix_color(behind, config.MOON_RIM_COLOR, solidity))
        algorithms.draw_midpoint_circle(self.x, self.y, radius, point_size=1.6)

        prim.color(prim.mix_color(behind, config.MOON_CRATER_COLOR, solidity))
        for dx, dy, r in config.MOON_CRATERS:
            algorithms.draw_filled_midpoint_circle(self.x + dx, self.y + dy, r)


class Cloud:
    """A group of overlapping circles drifting from left to right."""

    def __init__(self, env, sky, x, y, scale, speed):
        self.env = env
        self.sky = sky
        self.x, self.y = x, y
        self.scale = scale
        self.speed = speed

    def update(self, dt):
        self.x += self.speed * self.env.wind() * dt
        half = config.CLOUD_HALF_WIDTH * self.scale
        if self.x - half > config.WINDOW_WIDTH:     # left the screen on the right
            self.x = -half                          # re-enter from the left

    def draw(self):
        behind = self.sky.color_at(self.y)
        dim = (1.0 - 0.35 * self.env.rain,) * 3
        # The circles are opaque (pre-mixed with the sky colour); transparent
        # circles would show darker patches wherever they overlap.
        layers = (
            (config.CLOUD_BELLY_DUSK, config.CLOUD_BELLY_NIGHT, -5.0, 0.60),
            (config.CLOUD_COLOR_DUSK, config.CLOUD_COLOR_NIGHT, 0.0,
             config.CLOUD_OPACITY),
        )
        for dusk, night, offset_y, opacity in layers:
            own = prim.scale_color(self.env.dusk_night(dusk, night), dim)
            prim.color(prim.mix_color(behind, own, opacity))
            for dx, dy, radius in config.CLOUD_PUFFS:
                prim.circle(self.x + dx * self.scale,
                            self.y + (dy + offset_y) * self.scale,
                            radius * self.scale)


class Clouds:
    def __init__(self, env, sky):
        self.clouds = [Cloud(env, sky, *spec) for spec in config.CLOUDS]
        self.env = env

    def update(self, dt):
        for cloud in self.clouds:
            cloud.update(dt)

    def draw(self):
        for cloud in self.clouds:
            cloud.draw()
        if self.env.rain > 0.01:        # an extra overcast band while raining
            glBegin(GL_QUADS)
            prim.color(config.RAIN_SKY_COLOR, 0.55 * self.env.rain)
            glVertex2f(0, config.WINDOW_HEIGHT)
            glVertex2f(config.WINDOW_WIDTH, config.WINDOW_HEIGHT)
            prim.color(config.RAIN_SKY_COLOR, 0.001)
            glVertex2f(config.WINDOW_WIDTH, config.WINDOW_HEIGHT - 200)
            glVertex2f(0, config.WINDOW_HEIGHT - 200)
            glEnd()
