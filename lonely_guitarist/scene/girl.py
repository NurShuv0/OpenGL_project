
import math

from OpenGL.GL import (
    glPopMatrix, glPushMatrix, glRotatef, glScalef, glTranslatef,
)

import config
import primitives as prim
from scene import face

PLAYING = config.STATE_PLAYING
PAUSE = config.STATE_PAUSE

NEUTRAL_POSE = {
    "lean": -3.0,           # torso rotation in degrees (negative: towards him)
    "head_tilt": -4.0,
    "head_bob": 0.0,
    "face_turn": 0.45,      # she sits slightly turned towards the boy
    "look": 0.4,
    "brow": 0.6,
    "smile": 0.85,
    "mouth_open": 0.0,
    "joy": 0.0,
    "r_x": config.GIRL_KNEE_HAND[0],    # hand on the viewer's left
    "r_y": config.GIRL_KNEE_HAND[1],
    "l_x": config.GIRL_REST_HAND[0],    # hand on the viewer's right
    "l_y": config.GIRL_REST_HAND[1],
}


class Girl:
    def __init__(self, env, boy):
        self.env = env
        self.boy = boy              # the leader of the animation loop
        self.time = 0.0
        self.blinker = face.Blinker()
        self.state = boy.state
        self.pose = self._target_pose(0.0)
        self.entry_pose = dict(self.pose)

    # -----------------------------------------------------------------------
    # Animation
    # -----------------------------------------------------------------------
    def update(self, dt):
        self.time += dt
        self.blinker.update(dt)

        if self.state != self.boy.state:        # the boy moved to a new state
            self.entry_pose = dict(self.pose)
            self.state = self.boy.state

        t = self.boy.state_time
        blend = prim.ease_in_out(t / config.STATE_BLEND[self.state])
        self.pose = prim.blend_poses(self.entry_pose, self._target_pose(t), blend)

    def between_heads(self):
        """The world point half way between the two faces."""
        girl_x, girl_y = self._head_world()
        boy_x, boy_y = self.boy.head_world()
        return (girl_x + boy_x) / 2, (girl_y + boy_y) / 2

    def _head_world(self):
        p = self.pose
        x, y = prim.rotate_point(
            0, config.GIRL_HEAD_OFFSET + p["head_bob"], p["head_tilt"])
        x, y = prim.rotate_point(x, y + config.GIRL_TORSO_HEIGHT, p["lean"])
        return (config.GIRL_X + x * config.GIRL_SCALE,
                config.GIRL_Y + y * config.GIRL_SCALE)

    # -----------------------------------------------------------------------
    # Target poses
    # -----------------------------------------------------------------------
    def _target_pose(self, t):
        builders = {
            PLAYING: self._pose_playing,
            PAUSE: self._pose_pause,
        }
        return builders[self.state](t, dict(NEUTRAL_POSE))

    @staticmethod
    def _place_hands(pose, viewer_left, viewer_right):
        """
        The knee and the rock do not move when she leans, so their positions
        are rotated backwards into the leaning torso's coordinates.
        """
        pose["r_x"], pose["r_y"] = prim.rotate_point(*viewer_left, -pose["lean"])
        pose["l_x"], pose["l_y"] = prim.rotate_point(*viewer_right, -pose["lean"])

    def _pose_playing(self, t, p):
        beat = 2 * math.pi * config.STRUM_FREQUENCY
        sway = math.sin(beat * t / 4.0)         # one sway every four beats
        tap = max(0.0, math.sin(beat * t))      # hand lifts, then pats down

        p.update(
            lean=-3.0 + config.GIRL_SWAY_DEGREES * sway,
            head_tilt=-3.0 + 8.0 * sway,
            head_bob=1.3 * math.sin(beat * t),
            face_turn=0.3,
            joy=1.0,                            # eyes closed, enjoying it
            smile=0.9,
        )
        knee_x, knee_y = config.GIRL_KNEE_HAND
        self._place_hands(p, (knee_x, knee_y + config.GIRL_TAP_HEIGHT * tap),
                          config.GIRL_REST_HAND)
        return p

    def _pose_pause(self, t, p):
        clapping = prim.ramp(t, *config.CLAP_START) \
            * (1.0 - prim.ramp(t, *config.CLAP_STOP))
        # Distance between the two hands: closes to a touch on every clap
        gap = 2.5 + 8.0 * abs(math.sin(math.pi * config.CLAP_FREQUENCY * t))

        p.update(
            lean=-2.0,
            head_tilt=-6.0,
            face_turn=0.8,                      # looking out at the river
            look=1.0,
            brow=0.7,
            smile=1.0,
            mouth_open=0.2,
        )
        clap_x, clap_y = config.GIRL_CLAP_POINT
        left = (prim.lerp(-9.0, clap_x - gap, clapping),
                prim.lerp(13.0, clap_y, clapping))
        right = (prim.lerp(12.0, clap_x + gap, clapping),
                 prim.lerp(11.0, clap_y, clapping))
        self._place_hands(p, left, right)
        return p

    # -----------------------------------------------------------------------
    # Drawing
    # -----------------------------------------------------------------------
    def _shade(self, rgb):
        return self.env.shade(rgb, config.CHARACTER_LIGHT_STRENGTH)

    def _c(self, rgb):
        prim.color(self._shade(rgb))

    def draw(self):
        p = self.pose
        glPushMatrix()                                      # ---- hips
        glTranslatef(config.GIRL_X, config.GIRL_Y, 0)
        glScalef(config.GIRL_SCALE, config.GIRL_SCALE, 1)

        glPushMatrix()                                      # ---- torso
        glRotatef(p["lean"], 0, 0, 1)
        glPushMatrix()                                      # ---- head
        self._enter_head(p)
        self._draw_back_hair(p)
        glPopMatrix()
        self._draw_torso()
        glPushMatrix()                                      # ---- head again
        self._enter_head(p)
        self._draw_head(p)
        glPopMatrix()
        glPopMatrix()

        self._draw_legs()

        glPushMatrix()                                      # ---- torso again
        glRotatef(p["lean"], 0, 0, 1)
        self._draw_arm(p, "r", -1)
        self._draw_arm(p, "l", 1)
        glPopMatrix()

        glPopMatrix()

    def _enter_head(self, p):
        """Move from torso coordinates to head-centred coordinates."""
        glTranslatef(0, config.GIRL_TORSO_HEIGHT, 0)
        glRotatef(p["head_tilt"], 0, 0, 1)
        glTranslatef(0, config.GIRL_HEAD_OFFSET + p["head_bob"], 0)

    def _hair_bend(self, p):
        """
        Returns a function that moves a hair point sideways. Points lower down
        move more: they swing in the wind and keep hanging downwards when the
        head tilts.
        """
        sway = math.sin(self.time * config.GIRL_HAIR_SWAY_SPEED) \
            * config.GIRL_HAIR_SWAY * self.env.wind()
        tilt = math.sin(math.radians(p["head_tilt"])) * config.GIRL_HAIR_GRAVITY
        phase = self.time * config.GIRL_HAIR_SWAY_SPEED

        def bend(x, y):
            depth = prim.clamp((8.0 - y) / 60.0)    # 0 at the roots
            ripple = math.sin(phase * 1.4 + y * 0.11) * 0.8
            return x + (sway + ripple) * depth + min(0.0, y) * tilt

        return bend

    def _hair_lock(self, bend, lock, rgb, widths):
        """A wavy lock made of two joined Bezier curves."""
        start, c1, middle, c2, end = lock
        path = prim.bezier_curve(start, c1, middle, 7) \
            + prim.bezier_curve(middle, c2, end, 7)[1:]
        self._c(rgb)
        prim.ribbon([(bend(x, y), y) for x, y in path],
                    widths[0], widths[2], middle_width=widths[1])

    def _draw_back_hair(self, p):
        bend = self._hair_bend(p)
        self._c(config.GIRL_HAIR_COLOR)
        prim.filled_shape(prim.bezier_path(*config.GIRL_HAIR_BACK_SHAPE), bend)
        for lock in config.GIRL_HAIR_BACK_LOCKS:
            self._hair_lock(bend, lock, config.GIRL_HAIR_LIGHT_COLOR, (3, 4.5, 1))

    def _draw_head(self, p):
        r = config.GIRL_HEAD_RADIUS
        fx = p["face_turn"] * 6.0

        self._c(config.SKIN_SHADE_COLOR)
        prim.circle(-r + 2 - fx * 0.3, -3, 4.5)             # ears
        prim.circle(r - 2 - fx * 0.3, -3, 4.5)
        self._c(config.SKIN_COLOR)
        prim.ellipse(0, -1, r - 1.5, r)

        face.draw_face(self._shade, config.GIRL_FACE, p,
                       self.blinker.openness, fx, 0.0)
        self._draw_front_hair(p, fx)

    def _draw_front_hair(self, p, fx):
        bend = self._hair_bend(p)
        # Wavy locks falling past the cheeks and over the shoulders
        for lock in config.GIRL_HAIR_SIDE_LOCKS:
            self._hair_lock(bend, lock, config.GIRL_HAIR_COLOR, (8, 9, 1))
        for lock in config.GIRL_HAIR_SIDE_SHINE:
            self._hair_lock(bend, lock, config.GIRL_HAIR_LIGHT_COLOR, (2, 3, 0.5))

        glPushMatrix()                      # follows the turn of the head
        glTranslatef(fx * 0.25, 0, 0)
        self._c(config.GIRL_HAIR_COLOR)
        prim.filled_shape(prim.bezier_path(*config.GIRL_HAIR_TOP_SHAPE))
        self._c(config.GIRL_HAIR_LIGHT_COLOR)
        for start, control, end in config.GIRL_HAIR_TOP_SHINE:
            prim.ribbon(prim.bezier_curve(start, control, end), 0.8, 0.5,
                        middle_width=3.2)
        # A small flower clip
        self._c(config.GIRL_FLOWER_COLOR)
        clip_x, clip_y = config.GIRL_FLOWER_POSITION
        for i in range(5):
            angle = math.radians(i * 72 + 18)
            prim.circle(clip_x + 3.6 * math.cos(angle),
                        clip_y + 3.6 * math.sin(angle), 2.8, segments=12)
        self._c(config.GIRL_FLOWER_CENTRE_COLOR)
        prim.circle(clip_x, clip_y, 2.3, segments=12)
        glPopMatrix()

    def _draw_torso(self):
        self._c(config.GIRL_DRESS_COLOR)
        prim.filled_shape(config.GIRL_BODICE)
        self._c(config.GIRL_DRESS_SHADE_COLOR)
        prim.polygon(((7, 0), (15, 0), (16, 27), (21, 48), (13, 30)))
        # Neck and collar
        neck = config.GIRL_TORSO_HEIGHT
        self._c(config.SKIN_SHADE_COLOR)
        prim.capsule(0, neck - 6, 0, neck + 8, 11)
        self._c(config.GIRL_COLLAR_COLOR)
        prim.triangle((-10, neck - 1), (-1, neck - 3), (-6, neck - 11))
        prim.triangle((10, neck - 1), (1, neck - 3), (6, neck - 11))

    def _draw_legs(self):
        """Legs folded to one side: shins first, then the skirt over them."""
        for (knee, ankle), rgb in zip(
                config.GIRL_LEGS,
                (config.SKIN_SHADE_COLOR, config.SKIN_COLOR)):
            self._c(rgb)
            prim.capsule(*knee, *ankle, 14, 8)
            self._c(config.GIRL_SHOE_COLOR)
            prim.ellipse(ankle[0] + 7, ankle[1] - 3, 10, 5.5, angle=-18)
        self._c(config.GIRL_DRESS_COLOR)
        prim.filled_shape(prim.bezier_path(*config.GIRL_SKIRT_SHAPE))
        # Folds in the cloth
        self._c(config.GIRL_DRESS_SHADE_COLOR)
        for start, control, end in config.GIRL_SKIRT_FOLDS:
            prim.ribbon(prim.bezier_curve(start, control, end), 0.5, 0.5,
                        middle_width=2.4)

    def _draw_arm(self, p, prefix, side):
        shoulder = (side * config.GIRL_SHOULDER_X, config.GIRL_SHOULDER_Y)
        upper, fore = prim.two_bone_angles(
            shoulder, (p[prefix + "_x"], p[prefix + "_y"]),
            config.GIRL_UPPER_ARM, config.GIRL_FOREARM, bend=side)

        glPushMatrix()                                      # ---- shoulder
        glTranslatef(shoulder[0], shoulder[1], 0)
        glRotatef(upper, 0, 0, 1)
        self._c(config.SKIN_SHADE_COLOR)
        prim.capsule(0, 0, config.GIRL_UPPER_ARM, 0, 10, 8)
        self._c(config.GIRL_DRESS_SHADE_COLOR)              # short sleeve
        prim.capsule(0, 0, config.GIRL_UPPER_ARM * 0.55, 0, 15, 12)
        self._c(config.GIRL_DRESS_COLOR)
        prim.capsule(0, 0, config.GIRL_UPPER_ARM * 0.5, 0, 12, 9.5)

        glTranslatef(config.GIRL_UPPER_ARM, 0, 0)           # ---- elbow
        glRotatef(fore, 0, 0, 1)
        self._c(config.SKIN_COLOR)
        prim.capsule(0, 0, config.GIRL_FOREARM, 0, 8.5, 6)

        glTranslatef(config.GIRL_FOREARM, 0, 0)             # ---- hand
        prim.circle(0, 0, 4.8)
        prim.capsule(0, 0, 6, 1.6, 3.4, 2.4)                # fingers
        prim.capsule(0, 0, 6, -1.6, 3.4, 2.4)
        prim.capsule(-1, 2, 2, 6, 3.0, 2.2)                 # thumb
        glPopMatrix()
