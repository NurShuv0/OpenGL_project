"""
config.py - every tunable number in the project lives here.

Colours are (r, g, b) floats in the range 0..1, which is what glColor expects.
Positions are in "world units". The world is 1280 x 720 with the origin at the
bottom-left corner, so at the default window size one unit equals one pixel.
"""

# ---------------------------------------------------------------------------
# Window and timing
# ---------------------------------------------------------------------------
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720
WINDOW_TITLE = b"Lonely Riverside Guitarist"

TARGET_FPS = 60
FRAME_MS = int(1000 / TARGET_FPS)   # delay handed to glutTimerFunc
MAX_FRAME_DT = 0.05                 # clamp for dt, so a stall never "teleports" objects

SPEED_DEFAULT = 1.0
SPEED_MIN = 0.25
SPEED_MAX = 3.0
SPEED_STEP = 0.25

# PyOpenGL calls glGetError after most calls. It helps while developing, but
# costs frame time, so it is off for the finished animation.
GL_ERROR_CHECKING = False

# ---------------------------------------------------------------------------
# Dusk -> night cycle (seconds)
# ---------------------------------------------------------------------------
CYCLE_DARKEN_TIME = 60.0    # dusk slowly turns into night
CYCLE_NIGHT_HOLD = 8.0      # stay at night for a moment
CYCLE_RETURN_TIME = 8.0     # ease back to dusk, then loop

RAIN_FADE_SPEED = 0.7       # how quickly rain starts / stops (per second)

# Ambient light multiplies the colour of everything on the ground.
AMBIENT_DUSK = (1.00, 0.96, 0.96)
AMBIENT_NIGHT = (0.46, 0.53, 0.76)
RAIN_AMBIENT = (0.70, 0.74, 0.82)   # extra multiplier at full rain

# ---------------------------------------------------------------------------
# Sky, stars, moon, clouds
# ---------------------------------------------------------------------------
HORIZON_Y = 305

# Sky gradient stops, bottom to top: (height, dusk colour, night colour)
SKY_STOPS = (
    (HORIZON_Y - 40, (1.00, 0.58, 0.36), (0.20, 0.16, 0.30)),
    (HORIZON_Y + 80, (0.93, 0.45, 0.49), (0.12, 0.12, 0.27)),
    (HORIZON_Y + 220, (0.45, 0.25, 0.52), (0.06, 0.07, 0.19)),
    (WINDOW_HEIGHT, (0.12, 0.08, 0.28), (0.01, 0.02, 0.08)),
)
RAIN_SKY_COLOR = (0.23, 0.25, 0.32)
RAIN_SKY_MIX = 0.65

STAR_COUNT = 170
STAR_MIN_Y = HORIZON_Y + 90
STAR_COLOR = (0.95, 0.96, 1.00)
STAR_FADE_IN = (0.12, 0.85)         # darkness range over which stars appear

MOON_RADIUS = 38
MOON_START = (985, 430)             # position at dusk
MOON_END = (930, 618)               # position at full night
MOON_COLOR = (0.98, 0.96, 0.86)
MOON_RIM_COLOR = (1.00, 1.00, 0.93)
MOON_CRATER_COLOR = (0.86, 0.84, 0.76)
MOON_CRATERS = ((-12, 10, 8), (13, -6, 6), (-3, -17, 5), (15, 17, 4))  # dx, dy, r
MOON_GLOW_COLOR = (0.85, 0.85, 0.95)
MOON_GLOW_LAYERS = ((3.4, 0.07), (2.3, 0.10), (1.55, 0.14))  # radius scale, alpha

# x, y, scale, speed (units per second)
CLOUDS = (
    (180, 610, 1.15, 11.0),
    (700, 520, 0.85, 17.0),
    (1120, 655, 0.95, 8.0),
)
# Circle offsets that make up one cloud: dx, dy, radius
CLOUD_PUFFS = (
    (-70, 0, 24), (-40, 12, 34), (0, 22, 42), (42, 12, 33),
    (74, 0, 23), (-15, -2, 32), (25, -3, 30),
)
CLOUD_HALF_WIDTH = 110
CLOUD_COLOR_DUSK = (0.74, 0.48, 0.62)
CLOUD_COLOR_NIGHT = (0.20, 0.21, 0.36)
CLOUD_BELLY_DUSK = (1.00, 0.64, 0.52)
CLOUD_BELLY_NIGHT = (0.27, 0.27, 0.43)
CLOUD_OPACITY = 0.82                # how strongly a cloud covers the sky colour

# ---------------------------------------------------------------------------
# Mountains and distant tree line
# ---------------------------------------------------------------------------
MOUNTAIN_STEP = 16                  # horizontal resolution of the silhouettes
# base height, amplitude, random seed, dusk colour, night colour
MOUNTAIN_LAYERS = (
    (385, 62, 4, (0.45, 0.27, 0.46), (0.11, 0.11, 0.23)),
    (350, 48, 11, (0.30, 0.19, 0.37), (0.08, 0.08, 0.18)),
    (322, 28, 23, (0.18, 0.13, 0.27), (0.05, 0.06, 0.13)),
)
TREELINE_COLOR = (0.09, 0.10, 0.17)
TREELINE_COUNT = 95
FAR_BANK_COLOR = (0.10, 0.12, 0.16)

# ---------------------------------------------------------------------------
# River
# ---------------------------------------------------------------------------
RIVER_TOP = 300
RIVER_BOTTOM = 140                  # hidden under the near bank
RIVER_COLOR_FAR_DUSK = (0.62, 0.38, 0.48)
RIVER_COLOR_NEAR_DUSK = (0.13, 0.17, 0.35)
RIVER_COLOR_FAR_NIGHT = (0.14, 0.17, 0.32)
RIVER_COLOR_NEAR_NIGHT = (0.03, 0.06, 0.15)
RIVER_WAVE_COLOR = (0.72, 0.70, 0.90)
RIVER_HIGHLIGHT_COLOR = (1.00, 0.87, 0.80)
RIVER_WAVE_ROWS = 11
RIVER_SAMPLES_PER_WAVE = 5          # line segments per sine wave length
RIVER_FLOW_SPEED = 38.0             # units per second, left to right
RIVER_HIGHLIGHTS = 46
REFLECTION_STRIPS = 27
REFLECTION_COLOR = (0.98, 0.95, 0.82)
RIPPLE_COLOR = (0.85, 0.88, 1.00)
RIPPLE_LIFE = 1.5
RIPPLE_MAX_RADIUS = 30
RIPPLE_SQUASH = 0.32                # ripples are flattened ellipses (perspective)
MAX_RIPPLES = 70

# Falling objects "land" on the water somewhere inside this band.
WATER_LAND_MIN_Y = 180
WATER_LAND_MAX_Y = 284

# ---------------------------------------------------------------------------
# Boats
# ---------------------------------------------------------------------------
# x, waterline y, scale, speed (negative = leftwards), kind, phase
BOATS = (
    (900, 273, 0.74, 24.0, "sail", 0.0),    # far away
    (300, 218, 1.08, -33.0, "row", 2.1),    # nearer
)
BOAT_HALF_LENGTH = 95               # used to wrap around the screen edges
BOAT_WAKE_INTERVAL = 0.55           # seconds between rings behind a boat
BOAT_LIGHT_STRENGTH = 0.8
# Outlines (same format as the hair shapes); the waterline is y = 0
BOAT_HULL_SHAPE = (
    (-72, 22),
    (
        ((0, 2), (76, 26)),             # top edge, dipping in the middle
        ((62, -2), (34, -7)),
        ((0, -9), (-36, -7)),
        ((-60, 0), (-72, 22)),
    ),
)
BOAT_SAIL_SHAPE = (
    (2, 94),
    (
        ((46, 76), (43, 28)),
        ((22, 36), (2, 26)),
        ((3, 60), (2, 94)),
    ),
)
BOAT_CANOPY_SHAPE = (
    (-27, 12),
    (
        ((2, 64), (31, 12)),
        ((2, 8), (-27, 12)),
    ),
)
BOAT_WOOD_COLOR = (0.40, 0.23, 0.13)
BOAT_WOOD_DARK_COLOR = (0.22, 0.12, 0.08)
BOAT_RIM_COLOR = (0.66, 0.45, 0.24)
BOAT_SAIL_COLOR = (0.90, 0.74, 0.56)
BOAT_SAIL_SHADE_COLOR = (0.68, 0.50, 0.40)
BOAT_FLAG_COLOR = (0.80, 0.25, 0.22)
BOAT_CANOPY_COLOR = (0.70, 0.56, 0.30)
BOAT_REFLECTION_COLOR = (0.08, 0.05, 0.10)
BOATMAN_COLOR = (0.14, 0.11, 0.16)
LANTERN_COLOR = (1.00, 0.76, 0.32)

# ---------------------------------------------------------------------------
# Near bank, grass, trees, rock
# ---------------------------------------------------------------------------
BANK_Y = 166
BANK_BUMP = 8
GROUND_COLOR_TOP = (0.18, 0.27, 0.17)
GROUND_COLOR_BOTTOM = (0.05, 0.10, 0.08)
BANK_EDGE_COLOR = (0.30, 0.38, 0.22)

GRASS_COLORS = ((0.20, 0.34, 0.17), (0.28, 0.42, 0.20), (0.14, 0.25, 0.14))
GRASS_BACK_COUNT = 200              # blades behind the boy
GRASS_FRONT_COUNT = 90              # blades in the foreground
GRASS_SWAY = 6.0                    # maximum tip offset from the wind
GRASS_SWAY_SPEED = 2.1

# x, base y, height, crown scale, phase
TREES = (
    (205, 118, 270, 1.15, 0.0),
    (1150, 124, 215, 0.88, 2.4),
)
TRUNK_COLOR = (0.24, 0.15, 0.12)
TRUNK_SHADE_COLOR = (0.16, 0.10, 0.09)
# Crown circles: dx, dy, radius, colour index (relative to the top of the trunk)
CROWN_BLOBS = (
    (-62, -4, 36, 0), (58, 0, 38, 0), (0, 52, 46, 0), (-40, 36, 38, 0),
    (44, 40, 36, 0), (0, 0, 48, 1), (-48, 8, 30, 1), (34, 6, 32, 1),
    (-14, 38, 34, 1), (24, 54, 26, 2), (-34, 50, 22, 2), (-62, 14, 18, 2),
    (6, 78, 22, 2), (58, 18, 18, 2),
)
CROWN_COLORS = ((0.09, 0.19, 0.17), (0.13, 0.27, 0.20), (0.21, 0.36, 0.23))
TREE_SWAY_DEGREES = 2.2
TREE_SWAY_SPEED = 0.9

ROCK_CENTER_X = 560
ROCK_COLOR = (0.43, 0.42, 0.48)
ROCK_LIGHT_COLOR = (0.56, 0.54, 0.60)
ROCK_DARK_COLOR = (0.27, 0.27, 0.34)
ROCK_MOSS_COLOR = (0.22, 0.34, 0.20)
# A wide rock with room for two (must stay a convex polygon)
ROCK_OUTLINE = (
    (306, 66), (298, 96), (316, 124), (362, 144), (458, 156), (560, 158),
    (626, 150), (668, 128), (690, 94), (680, 62), (630, 50), (390, 47),
)
ROCK_TOP_FACE = (
    (316, 124), (362, 144), (458, 156), (560, 158), (626, 150), (598, 134),
    (516, 127), (380, 120),
)
ROCK_SIDE_FACE = ((626, 150), (668, 128), (690, 94), (680, 62), (630, 50), (642, 100))
ROCK_SHADOW = (500, 53, 222, 18)    # centre x, y, radius x, radius y
ROCK_CRACKS = (
    ((470, 118), (488, 98), (482, 82), (496, 66)),
    ((636, 104), (618, 86), (622, 70)),
    ((348, 112), (362, 96), (356, 78)),
)
ROCK_MOSS = (                       # centre x, y, radius x, radius y
    (468, 70, 20, 8), (486, 61, 24, 9), (656, 66, 18, 7),
    (330, 70, 19, 8), (312, 91, 8, 13),
)

# ---------------------------------------------------------------------------
# Effects
# ---------------------------------------------------------------------------
FIREFLY_COUNT = 15
FIREFLY_AREA = (60, 1220, 80, 400)  # min x, max x, min y, max y
FIREFLY_COLOR = (0.82, 1.00, 0.35)
FIREFLY_SPEED = 28.0
FIREFLY_GLOW_RADIUS = 13

LEAF_SPAWN_RANGE = (1.2, 3.2)       # seconds between falling leaves
LEAF_FALL_SPEED = (28.0, 46.0)
LEAF_FLOAT_TIME = 5.0
LEAF_COLORS = ((0.55, 0.62, 0.22), (0.80, 0.55, 0.18), (0.66, 0.34, 0.16))

RAIN_MAX_DROPS = 380
RAIN_SPEED = (620.0, 860.0)
RAIN_SLANT = 0.18                   # horizontal movement per unit of fall
RAIN_LENGTH = 17
RAIN_COLOR = (0.72, 0.80, 0.98)
RAIN_RIPPLES_PER_SECOND = 28.0

NOTE_SPAWN_INTERVAL = 0.42
NOTE_LIFE = 3.2
NOTE_RISE_SPEED = 48.0
# Most notes drift right, away from the faces; a few drift gently left
NOTE_DRIFT_RIGHT = (48.0, 90.0)
NOTE_DRIFT_LEFT = (14.0, 34.0)
NOTE_LEFT_CHANCE = 0.25
NOTE_COLORS = ((1.00, 0.87, 0.52), (0.66, 0.92, 1.00), (1.00, 0.72, 0.86))

HEART_COLORS = ((1.00, 0.36, 0.52), (1.00, 0.55, 0.68), (0.94, 0.22, 0.38))
HEART_LIFE = 2.4
HEART_RISE_SPEED = 34.0
HEART_BURST_COUNT = 22              # hearts made by the H key
HEART_BURST_SPEED = (50.0, 170.0)

# ---------------------------------------------------------------------------
# The animation loop: state durations and blend (transition) times, in seconds
# ---------------------------------------------------------------------------
STATE_PLAYING = "PLAYING"
STATE_PAUSE = "SOFT PAUSE"

STATE_DURATIONS = {
    STATE_PLAYING: 6.0,
    STATE_PAUSE: 2.2,
}
STATE_NEXT = {
    STATE_PLAYING: STATE_PAUSE,
    STATE_PAUSE: STATE_PLAYING,
}
# Time taken to ease from the previous pose into the new state's pose
STATE_BLEND = {
    STATE_PLAYING: 0.60,
    STATE_PAUSE: 0.70,
}

STRUM_FREQUENCY = 2.0               # strums (and knee taps) per second
STRUM_REACH = 17.0                  # how far the hand travels across the strings
HEAD_BOB = 2.4                      # how far his head moves with the beat
JOY_SPEED = 1.1                     # how often he closes his eyes happily

# SOFT PAUSE timeline; a pair (start, end) is an eased movement
FINAL_STRUM_LIFT = (0.10, 0.50)
FINAL_STRUM_SWEEP = (0.60, 1.10)
FINAL_STRUM_NOTES_TIME = 0.85
FINAL_STRUM_NOTES = 4
CLAP_START = (0.10, 0.55)
CLAP_STOP = (1.70, 2.15)
CLAP_FREQUENCY = 3.2                # claps per second

# ---------------------------------------------------------------------------
# Faces (shared drawing code in scene/face.py)
# ---------------------------------------------------------------------------
BLINK_INTERVAL = (2.0, 5.0)         # seconds between blinks, chosen at random
BLINK_DURATION = 0.18
SMILE_CURVE = 4.6                   # how strongly a smile bends
MOUTH_OPEN_HEIGHT = 7.0             # depth of a fully open smile
BLUSH_COLOR = (1.00, 0.36, 0.50)
MOUTH_INSIDE_COLOR = (0.36, 0.08, 0.12)
TEETH_COLOR = (0.98, 0.96, 0.94)

# Positions are relative to the centre of the head
BOY_FACE = {
    "eye_x": 9.0, "eye_y": -2.0, "eye_rx": 4.4, "eye_ry": 3.8,
    "lid_width": 1.7, "lashes": False, "iris": (0.16, 0.09, 0.07),
    "brow_y": 5.8, "brow_width": 2.7,
    "mouth_y": -14.5, "mouth_half": 7.6, "lip": (0.55, 0.20, 0.20),
    "blush_x": 15.0, "blush_y": -9.0, "blush_radius": 7.0, "blush_alpha": 0.42,
}
GIRL_FACE = {
    "eye_x": 8.2, "eye_y": -2.5, "eye_rx": 4.5, "eye_ry": 4.1,
    "lid_width": 2.2, "lashes": True, "iris": (0.24, 0.12, 0.08),
    "brow_y": 5.4, "brow_width": 1.8,
    "mouth_y": -13.5, "mouth_half": 6.4, "lip": (0.80, 0.24, 0.34),
    "blush_x": 13.5, "blush_y": -8.5, "blush_radius": 7.2, "blush_alpha": 0.62,
}

# ---------------------------------------------------------------------------
# The boy's hair: a textured crop with faded sides and a short quiff.
# Coordinates are relative to the centre of the head. A shape is
# (start point, curves); each curve is (control point, end point).
# ---------------------------------------------------------------------------
HAIR_BASE_SHAPE = (
    (-22.5, 7),                                 # left temple
    (
        ((-26, 24), (-14, 30)), ((-4, 35), (8, 35)),        # over the top
        ((22, 33), (25, 21)), ((26, 15), (22.5, 7)),
        ((20, 14), (15, 15.5)), ((7, 18), (0, 16.5)),       # clean hairline
        ((-8, 18), (-16, 15.5)), ((-21, 14), (-22.5, 7)),
    ),
)
# Pointed strands: (base, control, tip, base width, shade 0 dark .. 2 light)
HAIR_STRANDS = (
    ((-18, 17), (-23, 29), (-8, 33), 9.0, 1),
    ((19, 15), (25, 23), (27, 20), 7.0, 0),
    ((-12, 19), (-16, 34), (4, 39), 11.0, 0),
    ((12, 18), (17, 31), (27, 29), 10.0, 1),
    ((-4, 19), (-7, 37), (15, 41), 12.0, 1),
    ((6, 20), (8, 34), (24, 36), 9.0, 0),
    ((-9, 25), (-2, 37), (13, 38), 4.0, 2),             # highlight streak
    ((-1, 23), (-7, 17), (-16, 12.5), 8.0, 1),          # small fringe
    ((5, 22), (3, 16), (-4, 12.0), 6.0, 0),
)
HAIR_SWAY = 1.2                     # how far the tips move in the wind
HAIR_SWAY_SPEED = 2.4
HAIR_BOUNCE = 0.45                  # tips lag behind the head bob

# ---------------------------------------------------------------------------
# The girl: placement, body, dress and hair
# ---------------------------------------------------------------------------
GIRL_X = 372
GIRL_Y = 148
GIRL_SCALE = 1.34

GIRL_TORSO_HEIGHT = 63              # hips -> base of the neck
GIRL_SHOULDER_X = 17
GIRL_SHOULDER_Y = 52
GIRL_UPPER_ARM = 32
GIRL_FOREARM = 30
GIRL_HEAD_OFFSET = 27
GIRL_HEAD_RADIUS = 23
GIRL_SWAY_DEGREES = 6.0             # side to side sway while listening
GIRL_TAP_HEIGHT = 10.0              # how high her hand lifts to tap

# Hand targets, relative to her hips
GIRL_KNEE_HAND = (-41, 8)           # resting on her knee (viewer's left)
GIRL_REST_HAND = (30, 2)            # resting on the rock (viewer's right)
GIRL_CLAP_POINT = (4, 31)

GIRL_BODICE = (
    (-15, -2), (15, -2), (16, 24), (22, 49), (15, 58), (7, 64), (-7, 64),
    (-15, 58), (-22, 49), (-16, 24),
)
GIRL_SKIRT_SHAPE = (
    (-14, 13),
    (
        ((2, 18), (16, 12)), ((30, 2), (24, -10)), ((4, -19), (-22, -17)),
        ((-45, -22), (-60, -10)), ((-68, 4), (-50, 11)),
        ((-30, 13), (-14, 13)),
    ),
)
GIRL_SKIRT_FOLDS = (                # start, control, end
    ((-6, 10), (-22, 0), (-44, -2)),
    ((10, 6), (-4, -8), (-26, -13)),
)
GIRL_LEGS = (                       # (knee, ankle): far leg, then near leg
    ((-40, -11), (-4, -34)),
    ((-54, -7), (-22, -40)),
)

GIRL_HAIR_BACK_SHAPE = (
    (0, 29),
    (
        ((22, 30), (26, 10)), ((32, -2), (27, -14)), ((22, -24), (31, -33)),
        ((38, -43), (28, -54)), ((25, -45), (18, -51)), ((11, -58), (2, -47)),
        ((-7, -60), (-18, -52)), ((-27, -45), (-30, -55)),
        ((-40, -42), (-31, -32)), ((-23, -22), (-28, -13)),
        ((-33, 0), (-26, 12)), ((-22, 30), (0, 29)),
    ),
)
# Wavy locks: (start, control, middle, control, end)
GIRL_HAIR_BACK_LOCKS = (
    ((-20, 8), (-33, -8), (-25, -22), (-18, -36), (-30, -47)),
    ((20, 8), (33, -8), (25, -22), (19, -36), (29, -46)),
    ((-14, -14), (-22, -28), (-13, -34), (-7, -42), (-14, -49)),
)
GIRL_HAIR_SIDE_LOCKS = (
    ((-19, 13), (-29, -2), (-23, -16), (-15, -30), (-25, -42)),
    ((19, 12), (28, -2), (23, -14), (17, -26), (25, -38)),
)
GIRL_HAIR_SIDE_SHINE = (
    ((-20, 9), (-27, -3), (-23, -15), (-18, -26), (-23, -34)),
    ((20, 8), (26, -3), (23, -13), (20, -22), (24, -30)),
)
GIRL_HAIR_TOP_SHAPE = (             # crown with a side-swept fringe
    (-22, -1),
    (
        ((-29, 22), (-12, 27)), ((3, 34), (16, 26)), ((28, 16), (22, -1)),
        ((21, 10), (13, 12.5)), ((1, 14), (-7, 21)),
        ((-9, 13), (-18, 9.5)), ((-21, 6), (-22, -1)),
    ),
)
GIRL_HAIR_TOP_SHINE = (             # start, control, end
    ((-7, 24), (-18, 22), (-21, 8)),
    ((-3, 25), (12, 28), (21, 11)),
    ((-6, 22), (2, 15), (15, 14)),
)
GIRL_FLOWER_POSITION = (17, 18)

GIRL_HAIR_COLOR = (0.30, 0.12, 0.09)
GIRL_HAIR_LIGHT_COLOR = (0.55, 0.26, 0.15)
GIRL_HAIR_SWAY = 3.4                # how far the ends move in the wind
GIRL_HAIR_SWAY_SPEED = 1.9
GIRL_HAIR_GRAVITY = 0.6             # 1 = ends hang straight when head tilts
GIRL_DRESS_COLOR = (0.98, 0.78, 0.45)
GIRL_DRESS_SHADE_COLOR = (0.88, 0.62, 0.36)
GIRL_COLLAR_COLOR = (0.99, 0.95, 0.88)
GIRL_SHOE_COLOR = (0.62, 0.42, 0.68)
GIRL_FLOWER_COLOR = (1.00, 0.93, 0.95)
GIRL_FLOWER_CENTRE_COLOR = (1.00, 0.72, 0.22)

# ---------------------------------------------------------------------------
# The boy: placement and body measurements (local units, origin at the hips)
# ---------------------------------------------------------------------------
BOY_X = ROCK_CENTER_X
BOY_Y = 149
BOY_SCALE = 1.4

TORSO_HEIGHT = 80                   # hips -> base of the neck
SHOULDER_X = 28
SHOULDER_Y = 70
UPPER_ARM = 44
FOREARM = 41
HEAD_OFFSET = 29                    # base of neck -> centre of head
HEAD_RADIUS = 25

# Legs (hip, knee, ankle) for the viewer's left and right
LEG_LEFT = ((-17, 4), (-58, 6), (-62, -55))
LEG_RIGHT = ((17, 4), (59, 13), (73, -52))

# Guitar: placed relative to the hips; its own x axis runs along the neck
GUITAR_POS = (-12, 27)
GUITAR_ANGLE = 19.0
GUITAR_LOWER_BOUT = (-24, 0, 31)    # x, y, radius
GUITAR_UPPER_BOUT = (17, 0, 23)
GUITAR_SOUND_HOLE = (5, 0, 10)
GUITAR_BRIDGE_X = -30
GUITAR_NECK = (36, 118, 6.5)        # start x, end x, half width
GUITAR_HEAD_END = 140
STRING_COUNT = 6
STRING_SPACING = 1.9
STRING_SEGMENTS = 10                # pieces used to bend a vibrating string
STRING_VIBRATION = 1.3              # amplitude while playing
STRING_RESOLUTION = 1.6             # raster cells per unit for the line algorithm

SKIN_COLOR = (0.93, 0.72, 0.58)
SKIN_SHADE_COLOR = (0.80, 0.57, 0.46)
HAIR_COLOR = (0.12, 0.07, 0.05)
HAIR_MID_COLOR = (0.28, 0.17, 0.10)
HAIR_LIGHT_COLOR = (0.52, 0.34, 0.19)
HAIR_FADE_COLOR = (0.37, 0.25, 0.20)
EYE_WHITE_COLOR = (0.96, 0.96, 0.98)
EYE_COLOR = (0.10, 0.07, 0.08)
BROW_COLOR = (0.10, 0.06, 0.07)
HOODIE_COLOR = (0.22, 0.52, 0.60)
HOODIE_SHADE_COLOR = (0.14, 0.36, 0.45)
JEANS_COLOR = (0.19, 0.24, 0.42)
JEANS_SHADE_COLOR = (0.13, 0.17, 0.31)
SHOE_COLOR = (0.66, 0.20, 0.20)
SHOE_SOLE_COLOR = (0.90, 0.88, 0.84)

GUITAR_BODY_COLOR = (0.78, 0.46, 0.18)
GUITAR_EDGE_COLOR = (0.38, 0.19, 0.08)
GUITAR_NECK_COLOR = (0.33, 0.19, 0.10)
GUITAR_HOLE_COLOR = (0.09, 0.05, 0.03)
GUITAR_ROSETTE_COLOR = (0.95, 0.80, 0.50)
GUITAR_FRET_COLOR = (0.72, 0.70, 0.66)
STRING_COLOR = (0.96, 0.94, 0.86)

# The characters keep a bit more light than the scenery so they stay readable.
CHARACTER_LIGHT_STRENGTH = 0.65

# ---------------------------------------------------------------------------
# On-screen help
# ---------------------------------------------------------------------------
HELP_LINES = (
    "SPACE  pause / resume",
    "H      burst of hearts",
    "N      dusk / night",
    "R      rain on / off",
    "+ / -  speed",
    "ESC    quit",
)
HUD_TEXT_COLOR = (0.95, 0.93, 1.00)
HUD_PANEL_COLOR = (0.02, 0.02, 0.08)
HUD_PANEL_ALPHA = 0.45
HUD_MARGIN = 12
HUD_LINE_HEIGHT = 16
HUD_PANEL_WIDTH = 190
