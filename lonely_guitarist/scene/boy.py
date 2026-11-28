"""
boy.py - the main character: a hierarchical model plus an animation state
machine.

HOW THE ANIMATION WORKS
-----------------------
1. A "pose" is a dictionary of numbers: joint angles, head tilt, eyebrow angle,
   mouth curve and so on.
2. Each state has a function that returns the TARGET pose at time t.
3. When the state changes we remember the current pose. For a short "blend
   time" the drawn pose is

        pose = lerp(remembered_pose, target_pose(t), ease_in_out(t / blend))

   so the character always moves smoothly, even when the F key interrupts him.

HOW THE MODEL IS BUILT (matrix stack)
-------------------------------------
    hips (translate, scale)
    |-- legs
    +-- torso (rotate: lean)
        |-- neck/head (translate, rotate: tilt) -- face, hair
        |-- guitar (translate, rotate) -- body, hole, neck, strings
        |-- right arm: shoulder (rotate) -> elbow (translate, rotate) -> hand
        +-- left arm : shoulder (rotate) -> elbow (translate, rotate) -> hand
"""

import math

from OpenGL.GL import (
    glPopMatrix, glPushMatrix, glRotatef, glScalef, glTranslatef,
)

import algorithms
import config
import primitives as prim

# Shorter names for the states
PLAYING = config.STATE_PLAYING
MISTAKE = config.STATE_MISTAKE
FRUSTRATED = config.STATE_FRUSTRATED
SIGH = config.STATE_SIGH
TRY_AGAIN = config.STATE_TRY_AGAIN

RIGHT = "right"     # his right (strumming) arm, on the viewer's left
LEFT = "left"       # his left (fretting) arm, on the viewer's right

NEUTRAL_POSE = {
    "lean": 0.0,            # torso rotation in degrees
    "slump": 0.0,           # 0 upright, 1 shoulders fully dropped
    "head_tilt": 0.0,       # degrees
    "head_drop": 0.0,       # 0 up, 1 hanging forward
    "head_bob": 0.0,        # vertical offset
    "face_turn": 0.0,       # -1 looking left .. +1 looking right (river)
    "look": 0.0,            # pupil direction, -1 .. +1
    "brow": 0.0,            # -1 sad .. 0 relaxed .. +1 furrowed
    "mouth": 0.2,           # -1 frown .. +1 smile
    "mouth_open": 0.0,
    "eye_open": 1.0,
    "ruffle": 0.0,          # how messed up the hair is
    "r_upper": 245.0, "r_fore": 100.0,      # right arm joint angles
    "l_upper": -70.0, "l_fore": 100.0,      # left arm joint angles
    "strings": 0.0,         # string vibration strength
}


# ===========================================================================
# Geometry helpers
# ===========================================================================
def solve_arm(arm, hand_x, hand_y, slump):
    """
    Two-bone inverse kinematics: find the shoulder and elbow angles that put
    the hand on (hand_x, hand_y), given in torso coordinates.

    The shoulder, elbow and hand form a triangle with known side lengths, so
    the law of cosines gives the angle at the shoulder.
    """
    side = -1 if arm == RIGHT else 1
    shoulder_x = side * config.SHOULDER_X
    shoulder_y = config.SHOULDER_Y - slump * config.SLUMP_DEPTH
    dx, dy = hand_x - shoulder_x, hand_y - shoulder_y
    a, b = config.UPPER_ARM, config.FOREARM
    # Keep the target within reach
    distance = prim.clamp(math.hypot(dx, dy), abs(a - b) + 0.5, a + b - 0.5)
    direction = math.degrees(math.atan2(dy, dx))
    inner = math.degrees(math.acos(
        prim.clamp((a * a + distance * distance - b * b) / (2 * a * distance),
                   -1.0, 1.0)))

    # `bend` chooses which of the two mirror solutions we want: the one with
    # the elbow pointing away from the body.
    if arm == RIGHT:
        bend = 1 if dy > 20 else -1             # raised hand / lowered hand
    else:
        bend = -1
    upper = direction + bend * inner

    elbow_x = shoulder_x + a * math.cos(math.radians(upper))
    elbow_y = shoulder_y + a * math.sin(math.radians(upper))
    reach_x = shoulder_x + distance * math.cos(math.radians(direction))
    reach_y = shoulder_y + distance * math.sin(math.radians(direction))
    fore = math.degrees(math.atan2(reach_y - elbow_y, reach_x - elbow_x)) - upper
    fore = (fore + 180.0) % 360.0 - 180.0       # relative angle in -180..180

    # Keep each shoulder angle in a continuous range, so that interpolating
    # between poses swings the arm around the outside of the body.
    if arm == RIGHT:
        upper %= 360.0
    else:
        upper = (upper + 180.0) % 360.0 - 180.0
    return upper, fore


def guitar_to_torso(x, y):
    """Convert a point on the guitar into torso coordinates."""
    rx, ry = prim.rotate_point(x, y, config.GUITAR_ANGLE)
    return rx + config.GUITAR_POS[0], ry + config.GUITAR_POS[1]


def head_to_torso(pose, x, y):
    """Convert a point relative to the head centre into torso coordinates."""
    local_y = config.HEAD_OFFSET + pose["head_bob"] - 11 * pose["head_drop"] + y
    rx, ry = prim.rotate_point(x, local_y, pose["head_tilt"])
    neck_y = config.TORSO_HEIGHT - pose["slump"] * config.SLUMP_DEPTH
    return rx, ry + neck_y


def blend_poses(a, b, t):
    return {key: prim.lerp(a[key], b[key], t) for key in b}


# ===========================================================================
# The character
# ===========================================================================
class Boy:
    def __init__(self, env, notes, mood):
        self.env = env
        self.notes = notes          # MusicNotes particle system
        self.mood = mood            # symbols and sigh puffs
        self.time = 0.0
        self.state = PLAYING
        self.state_time = 0.0
        self.frustration_count = 0  # alternates hair rubbing and forehead slap
        self.note_timer = 0.3
        self.pose = dict(NEUTRAL_POSE)
        self.entry_pose = dict(NEUTRAL_POSE)
        self.pose = self._target_pose(0.0)
        self.entry_pose = dict(self.pose)

    # -----------------------------------------------------------------------
    # State machine
    # -----------------------------------------------------------------------
    def change_state(self, state):
        self.entry_pose = dict(self.pose)       # blend starts from here
        self.state = state
        self.state_time = 0.0
        if state == FRUSTRATED:
            self.frustration_count += 1

    def force_frustrated(self):
        """F key."""
        if self.state != FRUSTRATED:
            self.notes.spoil(*self._sound_hole_world())
        self.change_state(FRUSTRATED)

    @property
    def slapping(self):
        """Every second frustration is a forehead slap instead of a hair rub."""
        return self.frustration_count % 2 == 0

    def update(self, dt):
        self.time += dt
        previous = self.state_time
        self.state_time += dt

        if self.state_time >= config.STATE_DURATIONS[self.state]:
            order = config.STATE_ORDER
            following = order[(order.index(self.state) + 1) % len(order)]
            if self.state == TRY_AGAIN:
                following = PLAYING
            self.change_state(following)
            previous = 0.0

        target = self._target_pose(self.state_time)
        blend = prim.ease_in_out(self.state_time / config.STATE_BLEND[self.state])
        self.pose = blend_poses(self.entry_pose, target, blend)
        self._emit_events(previous, self.state_time, dt)

    def _emit_events(self, before, now, dt):
        """Spawn particles at particular moments of a state."""
        def crossed(moment):
            return before < moment <= now

        if self.state == PLAYING:
            self.note_timer -= dt
            if self.note_timer <= 0:
                self.note_timer = config.NOTE_SPAWN_INTERVAL
                self.notes.spawn(*self._sound_hole_world())
        elif self.state == MISTAKE:
            if crossed(config.MISTAKE_HIT_TIME):
                self.notes.spoil(*self._sound_hole_world())
        elif self.state == FRUSTRATED:
            head_x, head_y = self._head_world()
            top = head_y + config.HEAD_RADIUS * config.BOY_SCALE
            if crossed(config.EXCLAIM_TIME):
                self.mood.add_symbol(head_x + 42, top + 4, "!")
            if crossed(config.SCRIBBLE_TIME):
                self.mood.add_symbol(head_x - 12, top + 22, "#@!")
            if crossed(config.SLAP_HIT_TIME + 0.05):
                self.mood.add_symbol(head_x + 36, top + 10,
                                     "!!" if self.slapping else "!")
        elif self.state == SIGH:
            if crossed(config.SIGH_PUFF_TIME):
                x, y = self._head_world()
                self.mood.add_puff(x + 24, y - 14)

    # -----------------------------------------------------------------------
    # World positions (the same transforms as draw(), done with maths)
    # -----------------------------------------------------------------------
    def _torso_to_world(self, x, y):
        x, y = prim.rotate_point(x, y, self.pose["lean"])
        return (config.BOY_X + x * config.BOY_SCALE,
                config.BOY_Y + y * config.BOY_SCALE)

    def _sound_hole_world(self):
        hole_x, hole_y, _ = config.GUITAR_SOUND_HOLE
        return self._torso_to_world(*guitar_to_torso(hole_x, hole_y))

    def _head_world(self):
        return self._torso_to_world(*head_to_torso(self.pose, 0, 0))

    # -----------------------------------------------------------------------
    # Target poses, one function per state
    # -----------------------------------------------------------------------
    def _target_pose(self, t):
        builders = {
            PLAYING: self._pose_playing,
            MISTAKE: self._pose_mistake,
            FRUSTRATED: self._pose_frustrated,
            SIGH: self._pose_sigh,
            TRY_AGAIN: self._pose_try_again,
        }
        return builders[self.state](t, dict(NEUTRAL_POSE))

    @staticmethod
    def _set_arm(pose, arm, point):
        upper, fore = solve_arm(arm, point[0], point[1], pose["slump"])
        prefix = "r" if arm == RIGHT else "l"
        pose[prefix + "_upper"] = upper
        pose[prefix + "_fore"] = fore

    def _pose_playing(self, t, p):
        beat = 2 * math.pi * config.STRUM_FREQUENCY
        strum = math.sin(beat * t)                  # -1 .. 1, up and down
        hole_x = config.GUITAR_SOUND_HOLE[0]
        slide = math.sin(t * 1.9)                   # left hand along the neck

        p.update(
            lean=-2.0 + 1.8 * math.sin(t * 1.6),
            head_tilt=-5.0 + 5.0 * math.sin(t * 1.3),
            head_bob=2.0 * math.sin(beat * t),      # nodding with the beat
            head_drop=0.15,
            face_turn=-0.15 + 0.15 * math.sin(t * 0.9),
            look=-0.3,
            mouth=0.55,
            eye_open=0.55,
            brow=-0.15,
            strings=1.0,
        )
        self._set_arm(p, RIGHT, guitar_to_torso(
            hole_x - 4 + 2.5 * strum, 3 + config.STRUM_REACH * strum))
        self._set_arm(p, LEFT, guitar_to_torso(86 + 15 * slide, -5))
        return p

    def _pose_mistake(self, t, p):
        hit = config.MISTAKE_HIT_TIME
        windup = prim.ramp(t, 0.0, hit - 0.1)
        slam = prim.ramp(t, hit - 0.1, hit)
        # Hand goes high, then slams far below the strings
        hand_y = prim.lerp(prim.lerp(0.0, 29.0, windup), -27.0, slam)
        shock = prim.ramp(t, hit, hit + 0.08)
        jolt = math.sin((t - hit) * 40) * math.exp(-max(0.0, t - hit) * 6) * shock

        p.update(
            lean=-2.0 + 4.0 * shock,
            head_tilt=-4.0 + 7.0 * jolt,
            head_drop=0.1,
            mouth=prim.lerp(0.4, -0.7, shock),
            mouth_open=shock * 0.8,
            eye_open=prim.lerp(0.6, 1.25, shock),
            brow=prim.lerp(0.0, -0.8, shock),
            strings=1.0 + 2.2 * shock * math.exp(-max(0.0, t - hit) * 2.5),
        )
        self._set_arm(p, RIGHT, guitar_to_torso(
            config.GUITAR_SOUND_HOLE[0] - 6, hand_y))
        self._set_arm(p, LEFT, guitar_to_torso(92 + 3 * jolt, -5))
        return p

    def _pose_frustrated(self, t, p):
        # Timeline: shake head -> head drops -> hand goes to the head
        shake_envelope = prim.ramp(t, *config.SHAKE_IN)             * (1.0 - prim.ramp(t, *config.SHAKE_OUT))
        shake = math.sin((t - config.SHAKE_IN[0]) * 2 * math.pi
                         * config.SHAKE_FREQUENCY) * shake_envelope
        drop = prim.ramp(t, *config.HEAD_DROP)

        p.update(
            lean=1.0 + 3.0 * drop,
            slump=0.55 * drop,
            face_turn=0.9 * shake,
            head_tilt=7.0 * shake + 9.0 * drop,
            head_drop=0.85 * drop,
            look=0.0,
            brow=1.0,
            mouth=-1.0,
            eye_open=prim.lerp(0.75, 0.12, prim.ramp(t, *config.EYES_SQUEEZE)),
        )
        self._set_arm(p, LEFT, guitar_to_torso(80, -7))

        # Where the right hand rests before moving, and where it ends up
        rest = guitar_to_torso(-8, -12)
        self._set_arm(p, RIGHT, rest)
        rest_angles = (p["r_upper"], p["r_fore"])

        if self.slapping:
            hit = config.SLAP_HIT_TIME
            # Draw the hand back first (anticipation), then strike quickly
            back = (-66.0, 92.0)
            forehead = head_to_torso(p, -7, 9)
            lift = prim.ramp(t, config.SLAP_LIFT_START, hit - 0.2)
            strike = prim.ramp(t, hit - 0.13, hit)
            self._set_arm(p, RIGHT, back)
            lifted = (p["r_upper"], p["r_fore"])
            self._set_arm(p, RIGHT, forehead)
            struck = (p["r_upper"], p["r_fore"])
            upper = prim.lerp(prim.lerp(rest_angles[0], lifted[0], lift),
                              struck[0], strike)
            fore = prim.lerp(prim.lerp(rest_angles[1], lifted[1], lift),
                             struck[1], strike)
            # The head is knocked back by the slap
            knock = prim.ramp(t, hit - 0.02, hit + 0.06) \
                * (1.0 - prim.ramp(t, hit + 0.1, hit + 0.5))
            p["head_tilt"] -= 9.0 * knock
            p["ruffle"] = 0.3 * prim.ramp(t, hit, hit + 0.2)
        else:
            reach = prim.ramp(t, *config.RUB_REACH)
            rubbing = prim.ramp(t, *config.RUB_START)                 * (1.0 - prim.ramp(t, *config.RUB_STOP))
            # Back and forth on the hair
            scrub = math.sin(t * config.RUB_SPEED) * rubbing
            hair = head_to_torso(p, -9 + 9 * scrub, 21 + 2 * abs(scrub))
            self._set_arm(p, RIGHT, hair)
            upper = prim.lerp(rest_angles[0], p["r_upper"], reach)
            fore = prim.lerp(rest_angles[1], p["r_fore"], reach)
            p["ruffle"] = prim.ramp(t, *config.HAIR_RUFFLE)
            p["head_tilt"] += 3.0 * scrub

        p["r_upper"], p["r_fore"] = upper, fore
        return p

    def _pose_sigh(self, t, p):
        inhale = prim.ramp(t, *config.SIGH_INHALE)
        exhale = prim.ramp(t, *config.SIGH_EXHALE)
        gaze = prim.ramp(t, *config.SIGH_GAZE)      # turns to look at the river
        breath = math.sin(t * 2.2) * 0.05

        p.update(
            # Shoulders rise while breathing in, then sink
            slump=prim.lerp(prim.lerp(0.4, -0.35, inhale), 1.0 + breath, exhale),
            lean=prim.lerp(0.0, -3.0, exhale),
            head_drop=prim.lerp(0.35, 0.8, exhale) - 0.35 * gaze,
            head_tilt=-9.0 * gaze,
            face_turn=0.85 * gaze,
            look=gaze,
            brow=-0.75,
            mouth=-0.45,
            mouth_open=0.55 * exhale * (1.0 - gaze),
            eye_open=prim.lerp(0.35, 0.62, gaze),
            ruffle=0.7,
        )
        self._set_arm(p, RIGHT, guitar_to_torso(-6, -20))
        self._set_arm(p, LEFT, guitar_to_torso(68, -9))
        return p

    def _pose_try_again(self, t, p):
        ready = prim.ramp(t, *config.TRY_READY)
        p.update(
            lean=-2.0 * ready,
            slump=prim.lerp(-0.25, 0.0, ready),     # chest up, deep breath
            head_tilt=-5.0 * ready,
            head_drop=0.15 * ready,
            face_turn=-0.15 * ready,
            look=prim.lerp(0.3, -0.3, ready),
            brow=0.4 * (1.0 - ready) - 0.15 * ready,    # determined
            mouth=prim.lerp(-0.05, 0.45, ready),
            eye_open=prim.lerp(1.0, 0.7, ready),
            ruffle=0.7 * (1.0 - ready),
        )
        hole_x = config.GUITAR_SOUND_HOLE[0]
        self._set_arm(p, RIGHT, guitar_to_torso(hole_x - 4, 3))
        self._set_arm(p, LEFT, guitar_to_torso(86, -5))
        return p

    # -----------------------------------------------------------------------
    # Drawing
    # -----------------------------------------------------------------------
    def _c(self, rgb):
        """Select a body colour, lit by the current environment."""
        prim.color(self.env.shade(rgb, config.BOY_LIGHT_STRENGTH))

    def draw(self):
        p = self.pose
        glPushMatrix()                                      # ---- hips
        glTranslatef(config.BOY_X, config.BOY_Y, 0)
        glScalef(config.BOY_SCALE, config.BOY_SCALE, 1)

        glPushMatrix()                                      # ---- torso
        glRotatef(p["lean"], 0, 0, 1)
        self._draw_torso(p)
        self._draw_head(p)
        glPopMatrix()

        self._draw_legs()       # thighs overlap the bottom of the hoodie

        glPushMatrix()                                      # ---- torso again
        glRotatef(p["lean"], 0, 0, 1)
        self._draw_guitar(p)
        self._draw_arm(p, LEFT)
        self._draw_arm(p, RIGHT)
        glPopMatrix()

        glPopMatrix()

    def _draw_torso(self, p):
        drop = p["slump"] * config.SLUMP_DEPTH
        shoulder = config.SHOULDER_Y - drop
        neck = config.TORSO_HEIGHT - drop

        # Hood lying behind the neck
        self._c(config.HOODIE_SHADE_COLOR)
        prim.ellipse(0, neck - 3, 27, 13)
        # Hoodie
        self._c(config.HOODIE_COLOR)
        prim.polygon(((-26, -2), (26, -2), (31, 30), (34, shoulder - 6),
                      (24, shoulder + 7), (9, neck + 1), (-9, neck + 1),
                      (-24, shoulder + 7), (-34, shoulder - 6), (-31, 30)))
        self._c(config.HOODIE_SHADE_COLOR)
        prim.polygon(((12, -2), (26, -2), (31, 30), (34, shoulder - 6),
                      (24, shoulder + 2), (19, 30)))
        # Draw-strings
        prim.polyline(((-5, neck - 6), (-8, neck - 24)), width=2.0)
        prim.polyline(((5, neck - 6), (7, neck - 22)), width=2.0)
        # Neck
        self._c(config.SKIN_SHADE_COLOR)
        prim.capsule(0, neck - 3, 0, neck + 9, 14)

    def _draw_head(self, p):
        r = config.HEAD_RADIUS
        drop = p["slump"] * config.SLUMP_DEPTH

        glPushMatrix()                                      # ---- neck joint
        glTranslatef(0, config.TORSO_HEIGHT - drop, 0)
        glRotatef(p["head_tilt"], 0, 0, 1)
        glTranslatef(0, config.HEAD_OFFSET + p["head_bob"]
                     - 11 * p["head_drop"], 0)              # ---- head centre

        # Sliding the face features sideways and down fakes a 3D head turn
        fx = p["face_turn"] * 7.0
        fy = -p["head_drop"] * 6.0
        ruffle = p["ruffle"]

        # Back of the hair
        self._c(config.HAIR_COLOR)
        prim.ellipse(-fx * 0.25, 4, r + 3.5, r + 3)

        # Ears and face
        self._c(config.SKIN_SHADE_COLOR)
        prim.circle(-r + 1 - fx * 0.3, -3 + fy * 0.4, 5.5)
        prim.circle(r - 1 - fx * 0.3, -3 + fy * 0.4, 5.5)
        self._c(config.SKIN_COLOR)
        prim.ellipse(0, -1, r - 1, r)

        self._draw_face(p, fx, fy)
        self._draw_hair(p, fx, fy, ruffle)
        glPopMatrix()

    def _draw_face(self, p, fx, fy):
        # Blink every few seconds
        blink = 1.0
        phase = self.time % config.BLINK_PERIOD
        if phase < config.BLINK_DURATION:
            half = config.BLINK_DURATION / 2        # close, then open again
            blink = abs(phase - half) / half
        openness = max(0.0, p["eye_open"] * blink)

        for side in (-1, 1):
            ex = side * 9.0 + fx
            ey = -2.0 + fy
            if openness > 0.2:
                self._c(config.EYE_WHITE_COLOR)
                prim.ellipse(ex, ey, 4.6, 3.8 * openness, segments=14)
                self._c(config.EYE_COLOR)
                prim.ellipse(ex + p["look"] * 1.9, ey - 0.3, 2.2,
                             min(2.4, 3.2 * openness), segments=12)
            else:                               # closed eye: a curved line
                self._c(config.EYE_COLOR)
                prim.polyline(((ex - 4.5, ey + 0.5), (ex, ey - 1.5),
                               (ex + 4.5, ey + 0.5)), width=2.4)
            # Eyebrow: when furrowed the inner end drops and the outer rises
            inner_x, outer_x = ex - side * 4.5, ex + side * 5.5
            brow_y = ey + 7.0 + (openness - 0.8) * 1.5
            inner_y = brow_y - p["brow"] * 3.8
            outer_y = brow_y + p["brow"] * 1.8
            self._c(config.BROW_COLOR)
            prim.capsule(inner_x, inner_y, outer_x, outer_y, 2.4, 1.8)

        # Nose
        self._c(config.SKIN_SHADE_COLOR)
        prim.polyline(((fx * 1.15, -4 + fy), (fx * 1.3 + 1.8, -9 + fy),
                       (fx * 1.15 - 0.5, -9.5 + fy)), width=2.0)

        # Mouth: a parabola whose bend is the "mouth" value
        mx, my = fx, -15.5 + fy * 0.8
        self._c(config.MOUTH_COLOR)
        if p["mouth_open"] > 0.12:
            prim.ellipse(mx, my, 4.5, 1.0 + 4.0 * p["mouth_open"], segments=16)
        else:
            curve = []
            for i in range(9):
                u = i / 4.0 - 1.0                   # -1 .. +1 across the mouth
                curve.append((mx + u * 7.0,
                              my + p["mouth"] * 3.2 * (u * u - 0.5)))
            prim.polyline(curve, width=2.6)

    def _draw_hair(self, p, fx, fy, ruffle):
        """Messy hair: a cap plus separate pointed locks."""
        r = config.HEAD_RADIUS
        hx = fx * 0.35
        hy = fy * 0.55
        wind = math.sin(self.time * 2.3) * 1.2 * self.env.wind()

        self._c(config.HAIR_COLOR)
        prim.polygon(((-r - 1, 4 + hy), (-r + 3, 17), (-13, 26), (0, 29),
                      (14, 26), (r - 2, 17), (r + 1, 4 + hy), (15, 12 + hy),
                      (0, 14 + hy), (-15, 12 + hy)))
        # Fringe falling over the forehead
        fringe = (
            ((-22, 15), (-8, 18), (-17 + hx, 3 + hy)),
            ((-13, 18), (4, 20), (-5 + hx, 5 + hy)),
            ((-2, 20), (14, 18), (8 + hx, 8 + hy)),
            ((9, 20), (23, 12), (20 + hx, 4 + hy)),
        )
        for a, b, tip in fringe:
            prim.triangle(a, b, tip)
        # Locks sticking out on top; they stand up more after rubbing
        locks = ((-19, 17, -31, 24), (-11, 24, -17, 35), (-1, 26, 3, 37),
                 (9, 24, 18, 33), (18, 17, 30, 21))
        for i, (bx, by, tx, ty) in enumerate(locks):
            mess = ruffle * math.sin(i * 2.7 + 1.0) * 6.0
            lift = 1.0 + 0.22 * ruffle
            prim.triangle((bx - 6, by - 3), (bx + 6, by + 1),
                          (tx * lift + mess + wind, ty * lift + abs(mess) * 0.5))
        self._c(config.HAIR_LIGHT_COLOR)
        prim.polyline(((-14, 21), (-6, 25), (4, 25)), width=2.2)

    def _draw_legs(self):
        for (hip, knee, ankle), side in ((config.LEG_LEFT, -1),
                                         (config.LEG_RIGHT, 1)):
            self._c(config.JEANS_COLOR)
            prim.capsule(*hip, *knee, 25, 22)               # thigh
            self._c(config.JEANS_SHADE_COLOR)
            prim.capsule(*knee, *ankle, 20, 14)             # shin
            self._c(config.JEANS_COLOR)
            prim.circle(knee[0], knee[1], 11)
            # Shoe
            foot_x, foot_y = ankle[0] + side * 7, ankle[1] - 5
            self._c(config.SHOE_SOLE_COLOR)
            prim.ellipse(foot_x, foot_y - 3.5, 16, 6)
            self._c(config.SHOE_COLOR)
            prim.ellipse(foot_x, foot_y, 14.5, 7.5)
            prim.circle(ankle[0], ankle[1] - 1, 8)
            self._c(config.SHOE_SOLE_COLOR)
            prim.polyline(((foot_x - 5, foot_y + 4), (foot_x + 5, foot_y + 2)),
                          width=1.6)
        self._c(config.JEANS_COLOR)                         # seat
        prim.ellipse(0, 2, 29, 13)

    def _draw_guitar(self, p):
        scale = config.BOY_SCALE
        lower_x, lower_y, lower_r = config.GUITAR_LOWER_BOUT
        upper_x, upper_y, upper_r = config.GUITAR_UPPER_BOUT
        hole_x, hole_y, hole_r = config.GUITAR_SOUND_HOLE
        neck_start, neck_end, neck_half = config.GUITAR_NECK
        bridge = config.GUITAR_BRIDGE_X

        glPushMatrix()                                      # ---- guitar
        glTranslatef(config.GUITAR_POS[0], config.GUITAR_POS[1], 0)
        glRotatef(config.GUITAR_ANGLE, 0, 0, 1)

        # Body: two overlapping circles joined at a narrower waist.
        # First a slightly bigger dark copy to act as the outline.
        for grow, rgb in ((2.5, config.GUITAR_EDGE_COLOR),
                          (0.0, config.GUITAR_BODY_COLOR)):
            self._c(rgb)
            prim.circle(lower_x, lower_y, lower_r + grow, segments=36)
            prim.circle(upper_x, upper_y, upper_r + grow, segments=32)
            prim.ellipse(-2, 0, 22 + grow, 19 + grow)

        # Pick guard
        self._c(config.GUITAR_EDGE_COLOR)
        prim.ellipse(2, -14, 13, 7, angle=-12)

        # Neck, frets and headstock
        self._c(config.GUITAR_NECK_COLOR)
        prim.polygon(((neck_start, -neck_half - 1), (neck_end, -neck_half + 1),
                      (neck_end, neck_half - 1), (neck_start, neck_half + 1)))
        head_end = config.GUITAR_HEAD_END
        prim.polygon(((neck_end, -neck_half), (head_end, -neck_half - 4),
                      (head_end + 3, neck_half + 3), (neck_end, neck_half)))
        self._c(config.GUITAR_FRET_COLOR)
        for i in range(8):                  # frets get closer along the neck
            x = neck_start + 6 + i * 11.5 - i * i * 0.28
            prim.polyline(((x, -neck_half), (x, neck_half)), width=1.2)
        for i in range(3):                  # tuning pegs
            x = neck_end + 5 + i * 7
            prim.circle(x, neck_half + 5 + i * 0.6, 2.4, segments=10)
            prim.circle(x, -neck_half - 5 - i * 0.9, 2.4, segments=10)

        # Sound hole: our midpoint circle algorithm
        self._c(config.GUITAR_HOLE_COLOR)
        algorithms.draw_filled_midpoint_circle(
            hole_x, hole_y, hole_r, resolution=config.STRING_RESOLUTION)
        self._c(config.GUITAR_ROSETTE_COLOR)
        for ring in (hole_r + 1.5, hole_r + 4.0):
            algorithms.draw_midpoint_circle(
                hole_x, hole_y, ring, point_size=1.1 * scale,
                resolution=config.STRING_RESOLUTION)

        # Bridge
        self._c(config.GUITAR_NECK_COLOR)
        prim.quad(bridge - 4, -9, bridge + 1, 9)

        self._draw_strings(p["strings"], bridge, neck_end)
        glPopMatrix()

    def _draw_strings(self, vibration, bridge, nut):
        """
        Six strings drawn with our midpoint line algorithm. A vibrating string
        is bent into a standing wave: the ends stay fixed (sin(pi*u) is zero
        at u = 0 and u = 1) while the middle swings from side to side.
        """
        self._c(config.STRING_COLOR)
        count = config.STRING_COUNT
        amplitude = vibration * config.STRING_VIBRATION
        segments = config.STRING_SEGMENTS if amplitude > 0.05 else 1

        for i in range(count):
            base_y = (i - (count - 1) / 2.0) * config.STRING_SPACING
            swing = amplitude * math.sin(self.time * (47 + i * 6) + i * 1.7)
            previous = (bridge, base_y)
            for s in range(1, segments + 1):
                u = s / segments
                point = (prim.lerp(bridge, nut, u),
                         base_y + swing * math.sin(math.pi * u))
                algorithms.draw_midpoint_line(
                    previous[0], previous[1], point[0], point[1],
                    point_size=0.75 * config.BOY_SCALE,
                    resolution=config.STRING_RESOLUTION)
                previous = point

    def _draw_arm(self, p, arm):
        side = -1 if arm == RIGHT else 1
        prefix = "r" if arm == RIGHT else "l"
        shoulder_y = config.SHOULDER_Y - p["slump"] * config.SLUMP_DEPTH

        glPushMatrix()                                      # ---- shoulder
        glTranslatef(side * config.SHOULDER_X, shoulder_y, 0)
        glRotatef(p[prefix + "_upper"], 0, 0, 1)
        self._c(config.HOODIE_SHADE_COLOR)
        prim.capsule(0, 0, config.UPPER_ARM, 0, 20, 15)
        self._c(config.HOODIE_COLOR)
        prim.capsule(0, 0, config.UPPER_ARM, 0, 16, 11.5)

        glTranslatef(config.UPPER_ARM, 0, 0)                # ---- elbow
        glRotatef(p[prefix + "_fore"], 0, 0, 1)
        cuff = config.FOREARM - 9
        self._c(config.HOODIE_SHADE_COLOR)
        prim.capsule(0, 0, cuff, 0, 15.5, 12.5)
        self._c(config.HOODIE_COLOR)
        prim.capsule(0, 0, cuff - 3, 0, 12, 9)

        glTranslatef(config.FOREARM, 0, 0)                  # ---- hand
        self._c(config.SKIN_SHADE_COLOR)
        prim.capsule(-9, 0, 0, 0, 8.5)
        self._c(config.SKIN_COLOR)
        prim.circle(0, 0, 6.6)
        prim.capsule(0, 0, 7, 2.5, 4.2, 3.2)                # fingers
        prim.capsule(0, 0, 7.5, -1.8, 4.2, 3.2)
        prim.capsule(-2, 3, 3, 8, 3.8, 3.0)                 # thumb
        glPopMatrix()
