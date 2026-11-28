"""
effects.py - particle systems: fireflies, falling leaves, rain, music notes
and floating hearts.
"""

import math
import random

from OpenGL.GL import (
    GL_LINES, glBegin, glEnd, glPopMatrix, glPushMatrix, glRotatef, glScalef,
    glTranslatef, glVertex2f,
)

import config
import primitives as prim


# ===========================================================================
# Fireflies
# ===========================================================================
class Firefly:
    def __init__(self):
        min_x, max_x, min_y, max_y = config.FIREFLY_AREA
        self.x = random.uniform(min_x, max_x)
        self.y = random.uniform(min_y, max_y)
        self.heading = random.uniform(0, 2 * math.pi)
        self.pulse_speed = random.uniform(1.4, 3.2)
        self.phase = random.uniform(0, 2 * math.pi)

    def update(self, dt):
        min_x, max_x, min_y, max_y = config.FIREFLY_AREA
        # Random walk: the direction changes a little every frame
        self.heading += random.uniform(-4.0, 4.0) * dt
        self.x += math.cos(self.heading) * config.FIREFLY_SPEED * dt
        self.y += math.sin(self.heading) * config.FIREFLY_SPEED * 0.7 * dt
        # Bounce off the edges of the allowed area
        if not min_x < self.x < max_x:
            self.heading = math.pi - self.heading
            self.x = prim.clamp(self.x, min_x, max_x)
        if not min_y < self.y < max_y:
            self.heading = -self.heading
            self.y = prim.clamp(self.y, min_y, max_y)
        self.phase += self.pulse_speed * dt

    def glow_level(self):
        """Pulses between off and fully on."""
        return max(0.0, math.sin(self.phase)) ** 0.7


class Fireflies:
    def __init__(self, env):
        self.env = env
        self.flies = [Firefly() for _ in range(config.FIREFLY_COUNT)]

    def update(self, dt):
        for fly in self.flies:
            fly.update(dt)

    def draw(self):
        visibility = (0.65 + 0.35 * self.env.darkness) * (1.0 - 0.8 * self.env.rain)
        prim.additive_blending()
        for fly in self.flies:
            level = fly.glow_level() * visibility
            prim.glow(fly.x, fly.y, config.FIREFLY_GLOW_RADIUS,
                      config.FIREFLY_COLOR, 0.55 * level, segments=14)
            prim.color(config.FIREFLY_COLOR, 0.15 + 0.85 * level)
            prim.circle(fly.x, fly.y, 1.8, segments=8)
        prim.normal_blending()


# ===========================================================================
# Falling leaves
# ===========================================================================
class Leaf:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.fall_speed = random.uniform(*config.LEAF_FALL_SPEED)
        self.phase = random.uniform(0, 2 * math.pi)
        self.angle = random.uniform(0, 360)
        self.color = random.choice(config.LEAF_COLORS)
        self.water_y = random.uniform(config.WATER_LAND_MIN_Y,
                                      config.WATER_LAND_MAX_Y - 10)
        self.floating = False
        self.float_time = 0.0

    @property
    def alive(self):
        return self.float_time < config.LEAF_FLOAT_TIME


class FallingLeaves:
    """Leaves leave a tree crown, flutter down, and float away on the river."""

    def __init__(self, env, trees, river):
        self.env = env
        self.trees = trees
        self.river = river
        self.leaves = []
        self.timer = 1.0

    def update(self, dt):
        self.timer -= dt * self.env.wind()
        if self.timer <= 0:
            self.timer = random.uniform(*config.LEAF_SPAWN_RANGE)
            self.leaves.append(Leaf(*self.trees.random_leaf_position()))

        for leaf in self.leaves:
            if leaf.floating:
                leaf.float_time += dt
                leaf.x += config.RIVER_FLOW_SPEED * dt
                leaf.angle += 12 * dt
            else:
                leaf.phase += 2.6 * dt
                # Side-to-side flutter plus a push from the wind
                leaf.x += (math.sin(leaf.phase) * 40 + 16 * self.env.wind()) * dt
                leaf.y -= leaf.fall_speed * (0.7 + 0.3 * abs(math.cos(leaf.phase))) * dt
                leaf.angle += math.cos(leaf.phase) * 140 * dt
                if leaf.y <= leaf.water_y:
                    leaf.y = leaf.water_y
                    leaf.floating = True
                    self.river.add_ripple(leaf.x, leaf.y, 0.55)
        self.leaves = [leaf for leaf in self.leaves if leaf.alive]

    def draw(self):
        for leaf in self.leaves:
            alpha = 1.0 - prim.clamp(leaf.float_time / config.LEAF_FLOAT_TIME)
            bob = math.sin(self.env.time * 3 + leaf.phase) * 1.2 if leaf.floating else 0
            glPushMatrix()
            glTranslatef(leaf.x, leaf.y + bob, 0)
            if leaf.floating:
                glScalef(1.0, 0.5, 1.0)             # lying flat on the water
            glRotatef(leaf.angle, 0, 0, 1)
            shaded = self.env.shade(leaf.color, 0.7)
            prim.color(shaded, alpha)
            prim.polygon(((-7, 0), (-2, 3.5), (6, 1), (8, 0), (6, -1), (-2, -3.5)))
            prim.color(prim.mix_color(shaded, (0, 0, 0), 0.4), alpha)
            prim.polyline(((-9, 0), (6, 0)), width=1.0)
            glPopMatrix()


# ===========================================================================
# Rain
# ===========================================================================
class Rain:
    """Slanted line segments, plus ripples where drops hit the river."""

    def __init__(self, env, river):
        self.env = env
        self.river = river
        self.drops = [self._new_drop(random.uniform(0, config.WINDOW_HEIGHT))
                      for _ in range(config.RAIN_MAX_DROPS)]
        self.ripple_budget = 0.0

    def _new_drop(self, y=None):
        # [x, y, speed, ground level where this drop disappears]
        return [random.uniform(-config.WINDOW_HEIGHT * config.RAIN_SLANT,
                               config.WINDOW_WIDTH),
                config.WINDOW_HEIGHT + random.uniform(0, 80) if y is None else y,
                random.uniform(*config.RAIN_SPEED),
                random.uniform(0, config.RIVER_TOP - 20)]

    def update(self, dt):
        if self.env.rain <= 0.0:
            return
        for i, drop in enumerate(self.drops):
            fall = drop[2] * dt
            drop[1] -= fall
            drop[0] += fall * config.RAIN_SLANT
            if drop[1] < drop[3]:
                self.drops[i] = self._new_drop()

        # Accumulate fractional ripples so the rate does not depend on FPS
        self.ripple_budget += config.RAIN_RIPPLES_PER_SECOND * self.env.rain * dt
        while self.ripple_budget >= 1.0:
            self.ripple_budget -= 1.0
            self.river.add_ripple(
                random.uniform(0, config.WINDOW_WIDTH),
                random.uniform(config.WATER_LAND_MIN_Y, config.RIVER_TOP - 8),
                random.uniform(0.25, 0.55))

    def draw(self):
        if self.env.rain <= 0.0:
            return
        visible = int(len(self.drops) * self.env.rain)
        dx = config.RAIN_LENGTH * config.RAIN_SLANT
        prim.line_width(1.2)
        glBegin(GL_LINES)
        for x, y, _, _ in self.drops[:visible]:
            prim.color(config.RAIN_COLOR, 0.15)     # faint tail
            glVertex2f(x - dx, y + config.RAIN_LENGTH)
            prim.color(config.RAIN_COLOR, 0.65)     # bright head
            glVertex2f(x, y)
        glEnd()


# ===========================================================================
# Music notes
# ===========================================================================
def _draw_note_head():
    prim.ellipse(0, 0, 6.5, 4.8, angle=25, segments=14)


def _draw_note_stem(double):
    prim.capsule(5.5, 1.5, 5.5, 23, 2.0)
    if double:      # two joined notes
        prim.circle(17, 4, 4.8, segments=14)
        prim.capsule(21, 5, 21, 27, 2.0)
        prim.capsule(5.5, 23, 21, 27, 3.6)
    else:           # single note with a flag
        prim.capsule(5.5, 23, 12, 17, 2.8, 1.5)
        prim.capsule(12, 17, 12.5, 10, 1.5, 1.0)


class Note:
    """A note floats up from the guitar, swaying, and fades out."""

    def __init__(self, x, y):
        self.x, self.y = x, y
        # Drift out to one side, so the notes do not cover the faces
        if random.random() < config.NOTE_LEFT_CHANCE:
            self.vx = -random.uniform(*config.NOTE_DRIFT_LEFT)
        else:
            self.vx = random.uniform(*config.NOTE_DRIFT_RIGHT)
        self.vy = config.NOTE_RISE_SPEED * random.uniform(0.8, 1.2)
        self.color = random.choice(config.NOTE_COLORS)
        self.double = random.random() < 0.3
        self.scale = random.uniform(0.85, 1.15)
        self.phase = random.uniform(0, 2 * math.pi)
        self.age = 0.0

    @property
    def alive(self):
        return self.age < config.NOTE_LIFE

    def update(self, dt):
        self.age += dt
        self.phase += 3.0 * dt
        self.x += (self.vx + math.sin(self.phase) * 22) * dt
        self.y += self.vy * dt

    def draw(self):
        fade_in = prim.clamp(self.age * 5)
        fade_out = prim.clamp((config.NOTE_LIFE - self.age)
                              / (config.NOTE_LIFE * 0.5))
        glPushMatrix()
        glTranslatef(self.x, self.y, 0)
        glRotatef(math.sin(self.phase) * 12, 0, 0, 1)
        glScalef(self.scale, self.scale, 1)
        prim.color(self.color, fade_in * fade_out)
        _draw_note_head()
        _draw_note_stem(self.double)
        glPopMatrix()


class MusicNotes:
    def __init__(self):
        self.notes = []

    def spawn(self, x, y):
        self.notes.append(Note(x + random.uniform(-8, 8), y + random.uniform(-4, 8)))

    def update(self, dt):
        for note in self.notes:
            note.update(dt)
        self.notes = [n for n in self.notes if n.alive]

    def draw(self):
        for note in self.notes:
            note.draw()


# ===========================================================================
# Hearts
# ===========================================================================
def _heart_outline():
    """
    A heart is two circles side by side plus a triangle pointing down. We trace
    only their outer edge, so a fading heart has no darker overlapping parts.
    """
    radius, touch = 4.0, -40                # angle where the straight side starts
    right = [(radius + radius * math.cos(math.radians(a)),
              radius * math.sin(math.radians(a)))
             for a in range(touch, 181, 20)]
    left = [(-x, y) for x, y in reversed(right[:-1])]
    return tuple(right + left + [(0.0, -9.0)])


HEART_OUTLINE = _heart_outline()


class Heart:
    def __init__(self, x, y, vx=0.0, vy=0.0):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy           # initial push (used by bursts)
        self.color = random.choice(config.HEART_COLORS)
        self.size = random.uniform(0.75, 1.25)
        self.phase = random.uniform(0, 2 * math.pi)
        self.life = config.HEART_LIFE * random.uniform(0.85, 1.15)
        self.age = 0.0

    @property
    def alive(self):
        return self.age < self.life

    def update(self, dt):
        self.age += dt
        self.phase += 3.2 * dt
        slow = math.exp(-2.2 * dt)          # the push dies away smoothly
        self.vx *= slow
        self.vy *= slow
        self.x += (self.vx + math.sin(self.phase) * 14) * dt
        self.y += (self.vy + config.HEART_RISE_SPEED) * dt

    def draw(self):
        grow = 0.4 + 0.6 * prim.ease_in_out(self.age * 4)       # pops in
        alpha = 0.95 * (1.0 - prim.ramp(self.age, self.life * 0.45, self.life))
        glPushMatrix()
        glTranslatef(self.x, self.y, 0)
        glRotatef(math.sin(self.phase * 0.8) * 14, 0, 0, 1)
        glScalef(self.size * grow, self.size * grow, 1)
        prim.color(self.color, alpha)
        prim.filled_shape(HEART_OUTLINE)
        glPopMatrix()


class Hearts:
    def __init__(self):
        self.hearts = []

    def burst(self, x, y):
        """H key: many hearts thrown outwards in all upward directions."""
        for _ in range(config.HEART_BURST_COUNT):
            angle = random.uniform(-0.15, 1.15) * math.pi
            speed = random.uniform(*config.HEART_BURST_SPEED)
            self.hearts.append(Heart(x, y, math.cos(angle) * speed,
                                     math.sin(angle) * speed))

    def update(self, dt):
        for heart in self.hearts:
            heart.update(dt)
        self.hearts = [h for h in self.hearts if h.alive]

    def draw(self):
        for heart in self.hearts:
            heart.draw()
