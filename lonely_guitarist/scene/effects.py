"""
effects.py - particle systems: fireflies, falling leaves, rain, music notes
and the small "mood" symbols above the boy's head.
"""

import math
import random

from OpenGL.GL import (
    GL_LINES, glBegin, glEnd, glPopMatrix, glPushMatrix, glRotatef, glScalef,
    glTranslatef, glVertex2f,
)

import algorithms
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
    """
    Life of a note:
      floating -> (fades out)
      floating -> bad (red, wobbling) -> broken into head + stem that fall
    """

    def __init__(self, x, y, bad=False):
        self.x, self.y = x, y
        # Drift out to one side, so the notes do not cover the boy's face
        self.vx = random.choice((-1, 1))             * random.uniform(*config.NOTE_DRIFT_SPEED)
        self.vy = config.NOTE_RISE_SPEED * random.uniform(0.8, 1.2)
        self.color = random.choice(config.NOTE_COLORS)
        self.double = random.random() < 0.3
        self.scale = random.uniform(0.85, 1.15)
        self.phase = random.uniform(0, 2 * math.pi)
        self.age = 0.0
        self.bad = bad
        self.bad_time = 0.0
        self.done = False

    def update(self, dt):
        self.age += dt
        self.phase += 3.0 * dt
        if self.bad:
            self.bad_time += dt
            self.x += self.vx * 0.5 * dt
            self.y += self.vy * 0.25 * dt
        else:
            self.x += (self.vx + math.sin(self.phase) * 22) * dt
            self.y += self.vy * dt
            if self.age >= config.NOTE_LIFE:
                self.done = True

    def draw(self):
        glPushMatrix()
        if self.bad:
            # Distorted: shaking, tilting and stretching
            glTranslatef(self.x + math.sin(self.bad_time * 55) * 4,
                         self.y + math.cos(self.bad_time * 43) * 2, 0)
            glRotatef(math.sin(self.bad_time * 31) * 28, 0, 0, 1)
            glScalef(self.scale * (1.0 + 0.35 * math.sin(self.bad_time * 37)),
                     self.scale * (1.0 - 0.25 * math.sin(self.bad_time * 29)), 1)
            prim.color(config.NOTE_BAD_COLOR)
        else:
            glTranslatef(self.x, self.y, 0)
            glRotatef(math.sin(self.phase) * 12, 0, 0, 1)
            glScalef(self.scale, self.scale, 1)
            fade_in = prim.clamp(self.age * 5)
            fade_out = prim.clamp((config.NOTE_LIFE - self.age)
                                  / (config.NOTE_LIFE * 0.5))
            prim.color(self.color, fade_in * fade_out)
        _draw_note_head()
        _draw_note_stem(self.double)
        glPopMatrix()


class NotePiece:
    """Half of a broken note, falling under gravity until it hits the water."""

    def __init__(self, x, y, is_head):
        self.x, self.y = x, y
        self.is_head = is_head
        self.vx = random.uniform(-85, 85)
        self.vy = random.uniform(20, 90)
        self.angle = random.uniform(-30, 30)
        self.spin = random.uniform(-260, 260)
        # Pick a landing spot on the water below the piece
        highest = min(config.WATER_LAND_MAX_Y, y - 15)
        self.water_y = random.uniform(config.WATER_LAND_MIN_Y,
                                      max(config.WATER_LAND_MIN_Y, highest))
        self.done = False

    def update(self, dt):
        self.vy -= config.NOTE_GRAVITY * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.angle += self.spin * dt

    def landed(self):
        return self.vy < 0 and self.y <= self.water_y

    def draw(self):
        glPushMatrix()
        glTranslatef(self.x, self.y, 0)
        glRotatef(self.angle, 0, 0, 1)
        prim.color(config.NOTE_BAD_COLOR, 0.95)
        if self.is_head:
            _draw_note_head()
        else:
            # A snapped, zig-zag stem
            prim.polyline(((-2, -10), (2, -3), (-2, 2), (1, 10), (7, 5)), width=2.5)
        glPopMatrix()


class MusicNotes:
    def __init__(self, river):
        self.river = river
        self.notes = []
        self.pieces = []

    def spawn(self, x, y):
        self.notes.append(Note(x + random.uniform(-8, 8), y + random.uniform(-4, 8)))

    def spoil(self, x, y):
        """The harsh strum: all notes turn bad, and a few new ones burst out."""
        for note in self.notes:
            note.bad = True
        for _ in range(config.NOTES_ON_MISTAKE):
            side = random.choice((-1, 1))
            note = Note(x + side * random.uniform(55, 120),
                        y + random.uniform(15, 85), bad=True)
            note.vx = side * random.uniform(40, 100)
            self.notes.append(note)

    def update(self, dt):
        for note in self.notes:
            note.update(dt)
            if note.bad and note.bad_time >= config.NOTE_WOBBLE_TIME:
                note.done = True            # break it into two pieces
                self.pieces.append(NotePiece(note.x, note.y, is_head=True))
                self.pieces.append(NotePiece(note.x + 6, note.y + 14, is_head=False))
        self.notes = [n for n in self.notes if not n.done]

        for piece in self.pieces:
            piece.update(dt)
            if piece.landed():
                piece.done = True
                self.river.add_ripple(piece.x, piece.water_y, 0.9)
        self.pieces = [p for p in self.pieces if not p.done]

    def draw(self):
        for note in self.notes:
            note.draw()
        for piece in self.pieces:
            piece.draw()


# ===========================================================================
# Mood symbols: "!", "#@!" scribbles and the sigh puff
# ===========================================================================
def _glyph_exclamation():
    prim.capsule(0, 5, 0.8, 16, 2.4, 4.4)
    prim.circle(0, -1, 2.2, segments=10)


def _glyph_hash():
    for x in (-3.5, 3.5):
        prim.capsule(x - 1.5, -2, x + 1.5, 15, 2.2)
    for y in (3, 10):
        prim.capsule(-8, y, 8, y + 1, 2.2)


def _glyph_at():
    # The outer ring of "@" is drawn with the midpoint circle algorithm
    algorithms.draw_midpoint_circle(0, 7, 10, point_size=3.0)
    prim.circle(-1, 7, 3.6, segments=12)
    prim.capsule(4, 11, 5, 3, 2.2)


GLYPHS = {"!": _glyph_exclamation, "#": _glyph_hash, "@": _glyph_at}


class Symbol:
    def __init__(self, x, y, text):
        self.x, self.y = x, y
        self.text = text
        self.age = 0.0
        self.drift = random.uniform(-16, 16)

    def draw(self):
        progress = self.age / config.SYMBOL_LIFE
        pop = prim.ease_in_out(self.age * 6)        # quick "pop in"
        alpha = 1.0 - prim.ramp(progress, 0.55, 1.0)
        spacing = 20
        start = -spacing * (len(self.text) - 1) / 2
        for i, char in enumerate(self.text):
            glPushMatrix()
            glTranslatef(self.x + start + i * spacing,
                         self.y + math.sin(self.age * 11 + i * 2) * 3, 0)
            glRotatef(math.sin(self.age * 14 + i) * 14, 0, 0, 1)
            glScalef(pop, pop, 1)
            prim.color(config.SYMBOL_COLOR, alpha)
            GLYPHS[char]()
            glPopMatrix()


class Puff:
    """A small cloud of breath: the sigh."""

    def __init__(self, x, y):
        self.x, self.y = x, y
        self.age = 0.0

    def draw(self):
        progress = self.age / config.PUFF_LIFE
        grow = 0.5 + progress
        prim.color(config.PUFF_COLOR, 0.45 * (1.0 - progress))
        for dx, dy, radius in ((0, 0, 7), (11, 3, 9), (22, -1, 6)):
            prim.circle(self.x + dx * grow + 38 * progress,
                        self.y + dy * grow - 6 * progress,
                        radius * grow, segments=16)


class MoodEffects:
    def __init__(self):
        self.symbols = []
        self.puffs = []

    def add_symbol(self, x, y, text):
        self.symbols.append(Symbol(x, y, text))

    def add_puff(self, x, y):
        self.puffs.append(Puff(x, y))

    def update(self, dt):
        for symbol in self.symbols:
            symbol.age += dt
            symbol.x += symbol.drift * dt
            symbol.y += 22 * dt
        for puff in self.puffs:
            puff.age += dt
        self.symbols = [s for s in self.symbols if s.age < config.SYMBOL_LIFE]
        self.puffs = [p for p in self.puffs if p.age < config.PUFF_LIFE]

    def draw(self):
        for puff in self.puffs:
            puff.draw()
        for symbol in self.symbols:
            symbol.draw()
