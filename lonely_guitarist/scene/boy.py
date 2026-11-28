"""
boy.py - the guitarist: a hierarchical model plus the animation state machine
that both characters follow.

HOW THE ANIMATION WORKS
-----------------------
1. A "pose" is a dictionary of numbers: hand positions, head tilt, smile,
   how closed the eyes are and so on.
2. Each state has a function that returns the TARGET pose at time t.
3. When the state changes we remember the current pose. For a short "blend
   time" the drawn pose is

        pose = lerp(remembered_pose, target_pose(t), ease_in_out(t / blend))

   so the character always moves smoothly.
4. The states repeat: PLAYING -> SOFT PAUSE -> PLAYING.
   The girl (girl.py) reads self.state and self.state_time to stay in step.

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
    GL_TRIANGLE_STRIP, glBegin, glEnd, glPopMatrix, glPushMatrix, glRotatef,
    glScalef, glTranslatef, glVertex2f,
)

import algorithms
import config
import primitives as prim
from scene import face

# Shorter names for the states
PLAYING = config.STATE_PLAYING
PAUSE = config.STATE_PAUSE

RIGHT = "right"     # his right (strumming) arm, on the viewer's left
LEFT = "left"       # his left (fretting) arm, on the viewer's right

NEUTRAL_POSE = {
    "lean": -2.0,           # torso rotation in degrees
    "head_tilt": -3.0,      # degrees (positive: towards the girl)
    "head_bob": 0.0,        # vertical offset
    "face_turn": -0.1,      # -1 looking left (her) .. +1 right (the river)
    "look": -0.2,           # pupil direction, -1 .. +1
    "brow": 0.5,            # 0 relaxed .. 1 raised
    "smile": 0.8,
    "mouth_open": 0.0,
    "joy": 0.0,             # 1 = eyes closed in happy curves
    "r_x": 0.0, "r_y": 30.0,        # right hand, in torso coordinates
    "l_x": 68.0, "l_y": 52.0,       # left hand
    "strings": 0.0,         # string vibration strength
}


# ===========================================================================
# Geometry helpers
# ===========================================================================
def guitar_to_torso(x, y):
    """Convert a point on the guitar into torso coordinates."""
    rx, ry = prim.rotate_point(x, y, config.GUITAR_ANGLE)
    return rx + config.GUITAR_POS[0], ry + config.GUITAR_POS[1]


# ===========================================================================
# The character
# ===========================================================================
class Boy:
    def __init__(self, env, notes):
        self.env = env
        self.notes = notes          # MusicNotes particle system
        self.time = 0.0
        self.state = PLAYING
        self.state_time = 0.0
        self.note_timer = 0.3
        self.blinker = face.Blinker()
        self.pose = self._target_pose(0.0)
        self.entry_pose = dict(self.pose)

    # -----------------------------------------------------------------------
    # State machine
    # -----------------------------------------------------------------------
    def change_state(self, state):
        self.entry_pose = dict(self.pose)       # blend starts from here
        self.state = state
        self.state_time = 0.0

    def update(self, dt):
        self.time += dt
        self.blinker.update(dt)
        previous = self.state_time
        self.state_time += dt

        if self.state_time >= config.STATE_DURATIONS[self.state]:
            self.change_state(config.STATE_NEXT[self.state])
            previous = 0.0

        target = self._target_pose(self.state_time)
        blend = prim.ease_in_out(self.state_time / config.STATE_BLEND[self.state])
        self.pose = prim.blend_poses(self.entry_pose, target, blend)
        self._emit_notes(previous, self.state_time, dt)

    def _emit_notes(self, before, now, dt):
        if self.state == PLAYING:
            self.note_timer -= dt
            if self.note_timer <= 0:
                self.note_timer = config.NOTE_SPAWN_INTERVAL
                self.notes.spawn(*self._sound_hole_world())
        elif self.state == PAUSE:
            # A few notes at the moment of the gentle final strum
            if before < config.FINAL_STRUM_NOTES_TIME <= now:
                for _ in range(config.FINAL_STRUM_NOTES):
                    self.notes.spawn(*self._sound_hole_world())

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

    def head_world(self):
        x, y = prim.rotate_point(
            0, config.HEAD_OFFSET + self.pose["head_bob"], self.pose["head_tilt"])
        return self._torso_to_world(x, y + config.TORSO_HEIGHT)

    # -----------------------------------------------------------------------
    # Target poses, one function per state
    # -----------------------------------------------------------------------
    def _target_pose(self, t):
        builders = {
            PLAYING: self._pose_playing,
            PAUSE: self._pose_pause,
        }
        return builders[self.state](t, dict(NEUTRAL_POSE))

    @staticmethod
    def _place_hands(pose, strum_point, neck_point):
        """Both hands are given as points on the guitar."""
        pose["r_x"], pose["r_y"] = guitar_to_torso(*strum_point)
        pose["l_x"], pose["l_y"] = guitar_to_torso(*neck_point)

    def _pose_playing(self, t, p):
        beat = 2 * math.pi * config.STRUM_FREQUENCY
        strum = math.sin(beat * t)                  # -1 .. 1, up and down
        hole_x = config.GUITAR_SOUND_HOLE[0]
        slide = math.sin(t * 1.9)                   # left hand along the neck

        p.update(
            lean=-2.0 + 1.8 * math.sin(t * 1.6),
            head_tilt=-4.0 + 5.0 * math.sin(beat * t / 4.0),
            head_bob=config.HEAD_BOB * math.sin(beat * t),  # to the rhythm
            face_turn=-0.15 + 0.15 * math.sin(t * 0.9),
            look=-0.3,
            # Every so often he closes his eyes happily
            joy=prim.ramp(math.sin(t * config.JOY_SPEED), 0.45, 0.75),
            strings=1.0,
        )
        self._place_hands(p, (hole_x - 4 + 2.5 * strum,
                              3 + config.STRUM_REACH * strum),
                          (86 + 15 * slide, -5))
        return p

    def _pose_pause(self, t, p):
        # One slow down-stroke, then the strings ring and die away
        lift = prim.ramp(t, *config.FINAL_STRUM_LIFT)
        sweep = prim.ramp(t, *config.FINAL_STRUM_SWEEP)
        hand_y = prim.lerp(prim.lerp(4.0, 17.0, lift), -17.0, sweep)
        since = max(0.0, t - config.FINAL_STRUM_SWEEP[0])

        p.update(
            lean=-3.0,
            head_tilt=-6.0,
            face_turn=0.8,                  # looking out at the river
            look=1.0,
            brow=0.7,
            smile=1.0,
            mouth_open=0.2,
            strings=1.4 * sweep * math.exp(-since * 1.8),
        )
        self._place_hands(p, (config.GUITAR_SOUND_HOLE[0] - 4, hand_y), (80, -5))
        return p

    # -----------------------------------------------------------------------
    # Drawing
    # -----------------------------------------------------------------------
    def _shade(self, rgb):
        """A body colour, lit by the current environment."""
        return self.env.shade(rgb, config.CHARACTER_LIGHT_STRENGTH)

    def _c(self, rgb):
        prim.color(self._shade(rgb))

    def draw(self):
        p = self.pose
        glPushMatrix()                                      # ---- hips
        glTranslatef(config.BOY_X, config.BOY_Y, 0)
        glScalef(config.BOY_SCALE, config.BOY_SCALE, 1)

        glPushMatrix()                                      # ---- torso
        glRotatef(p["lean"], 0, 0, 1)
        self._draw_torso()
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

    def _draw_torso(self):
        shoulder = config.SHOULDER_Y
        neck = config.TORSO_HEIGHT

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

        glPushMatrix()                                      # ---- neck joint
        glTranslatef(0, config.TORSO_HEIGHT, 0)
        glRotatef(p["head_tilt"], 0, 0, 1)
        glTranslatef(0, config.HEAD_OFFSET + p["head_bob"], 0)  # head centre

        # Sliding the face features sideways fakes a 3D head turn
        fx = p["face_turn"] * 7.0

        self._draw_hair_back()
        # Ears and face
        self._c(config.SKIN_SHADE_COLOR)
        prim.circle(-r + 1 - fx * 0.3, -3, 5.5)
        prim.circle(r - 1 - fx * 0.3, -3, 5.5)
        self._c(config.SKIN_COLOR)
        prim.ellipse(0, -1, r - 1, r)

        face.draw_face(self._shade, config.BOY_FACE, p,
                       self.blinker.openness, fx, 0.0)
        self._draw_hair(p, fx)
        glPopMatrix()

    # -- hair: a textured crop with faded sides and a short quiff -----------
    def _draw_hair_back(self):
        """A thin layer of short hair around the upper half of the skull."""
        r = config.HEAD_RADIUS
        self._c(config.HAIR_FADE_COLOR)
        points = [((r + 0.8) * math.cos(math.radians(a)),
                   -1 + (r + 1.8) * math.sin(math.radians(a)))
                  for a in range(8, 173, 12)]
        prim.polygon(points)

    def _draw_fade(self):
        """
        The faded sides above the ears: the colour is almost transparent at
        the bottom and solid higher up (OpenGL blends between the vertices).
        """
        r = config.HEAD_RADIUS
        fade = self._shade(config.HAIR_FADE_COLOR)
        for side in (-1, 1):
            glBegin(GL_TRIANGLE_STRIP)
            for angle in range(6, 61, 9):
                c = math.cos(math.radians(angle)) * side
                s = math.sin(math.radians(angle))
                prim.color(fade, 0.55 + 0.45 * prim.ramp(angle, 6, 45))
                glVertex2f((r + 0.8) * c, -1 + (r + 1.4) * s)
                glVertex2f((r - 4.0) * c, -1 + (r - 2.8) * s)
            glEnd()

    def _draw_hair(self, p, fx):
        """Base shape, then overlapping pointed strands, then highlights."""
        wind = self.env.wind()

        glPushMatrix()                      # follows the turn of the head
        glTranslatef(fx * 0.3, 0, 0)
        self._draw_fade()

        self._c(config.HAIR_COLOR)
        prim.filled_shape(prim.bezier_path(*config.HAIR_BASE_SHAPE))

        shades = (config.HAIR_COLOR, config.HAIR_MID_COLOR,
                  config.HAIR_LIGHT_COLOR)
        for i, strand in enumerate(config.HAIR_STRANDS):
            base, control, tip, width, shade = strand
            # Tips sway with the wind and bounce behind the head bob
            dx = math.sin(self.time * config.HAIR_SWAY_SPEED + i * 0.8) \
                * config.HAIR_SWAY * wind
            dy = -p["head_bob"] * config.HAIR_BOUNCE
            moved_control = (control[0] + dx * 0.4, control[1] + dy * 0.4)
            moved_tip = (tip[0] + dx, tip[1] + dy)
            path = prim.bezier_curve(base, moved_control, moved_tip, 8)
            if shade < 2:                   # dark edge separates the strands
                self._c(config.HAIR_COLOR)
                prim.ribbon(path, width + 2.2, 0.4)
            self._c(shades[shade])
            prim.ribbon(path, width if shade else width - 1.0, 0.2)
        glPopMatrix()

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
            shape = [(prim.lerp(bridge, nut, s / segments),
                      base_y + swing * math.sin(math.pi * s / segments))
                     for s in range(segments + 1)]
            algorithms.draw_midpoint_polyline(
                shape, point_size=0.75 * config.BOY_SCALE,
                resolution=config.STRING_RESOLUTION)

    def _draw_arm(self, p, arm):
        side = -1 if arm == RIGHT else 1
        prefix = "r" if arm == RIGHT else "l"
        shoulder = (side * config.SHOULDER_X, config.SHOULDER_Y)
        # Inverse kinematics: the joint angles that reach the hand position.
        # bend = -1 keeps both elbows away from the body while playing.
        upper, fore = prim.two_bone_angles(
            shoulder, (p[prefix + "_x"], p[prefix + "_y"]),
            config.UPPER_ARM, config.FOREARM, bend=-1)

        glPushMatrix()                                      # ---- shoulder
        glTranslatef(shoulder[0], shoulder[1], 0)
        glRotatef(upper, 0, 0, 1)
        self._c(config.HOODIE_SHADE_COLOR)
        prim.capsule(0, 0, config.UPPER_ARM, 0, 20, 15)
        self._c(config.HOODIE_COLOR)
        prim.capsule(0, 0, config.UPPER_ARM, 0, 16, 11.5)

        glTranslatef(config.UPPER_ARM, 0, 0)                # ---- elbow
        glRotatef(fore, 0, 0, 1)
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
