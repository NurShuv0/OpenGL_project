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
ROCK_OUTLINE = (
    (448, 62), (436, 100), (458, 134), (498, 153), (560, 158),
    (626, 150), (668, 128), (690, 94), (680, 62), (630, 50), (508, 48),
)
ROCK_TOP_FACE = ((458, 134), (498, 153), (560, 158), (626, 150), (598, 134), (516, 130))
ROCK_SIDE_FACE = ((626, 150), (668, 128), (690, 94), (680, 62), (630, 50), (642, 100))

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
NOTE_DRIFT_SPEED = (48.0, 88.0)     # sideways speed, left or right
NOTE_COLORS = ((1.00, 0.87, 0.52), (0.66, 0.92, 1.00), (1.00, 0.72, 0.86))
NOTE_BAD_COLOR = (1.00, 0.18, 0.14)
NOTE_WOBBLE_TIME = 0.55             # red and shaking before it breaks
NOTE_GRAVITY = 270.0
NOTES_ON_MISTAKE = 4                # extra bad notes created by the harsh strum

SYMBOL_LIFE = 1.5
SYMBOL_COLOR = (1.00, 0.80, 0.30)
PUFF_LIFE = 1.7
PUFF_COLOR = (0.88, 0.90, 0.98)

# ---------------------------------------------------------------------------
# The boy: state durations and blend (transition) times, in seconds
# ---------------------------------------------------------------------------
STATE_PLAYING = "PLAYING"
STATE_MISTAKE = "MISTAKE"
STATE_FRUSTRATED = "FRUSTRATED"
STATE_SIGH = "SIGH / STILL"
STATE_TRY_AGAIN = "TRY AGAIN"

STATE_DURATIONS = {
    STATE_PLAYING: 4.0,
    STATE_MISTAKE: 1.0,
    STATE_FRUSTRATED: 3.0,
    STATE_SIGH: 2.4,
    STATE_TRY_AGAIN: 1.4,
}
STATE_ORDER = (
    STATE_PLAYING, STATE_MISTAKE, STATE_FRUSTRATED, STATE_SIGH, STATE_TRY_AGAIN,
)
# Time taken to ease from the previous pose into the new state's pose
STATE_BLEND = {
    STATE_PLAYING: 0.45,
    STATE_MISTAKE: 0.12,
    STATE_FRUSTRATED: 0.45,
    STATE_SIGH: 0.90,
    STATE_TRY_AGAIN: 0.80,
}

STRUM_FREQUENCY = 2.6               # strums per second while playing
STRUM_REACH = 17.0                  # how far the hand travels across the strings
MISTAKE_HIT_TIME = 0.28             # moment of the harsh strum inside MISTAKE

# Timeline inside each state, in seconds from the start of the state.
# A pair (start, end) is the window over which a movement eases in.
# FRUSTRATED: head shake -> head drop -> hand goes to the head
SHAKE_IN = (0.15, 0.40)
SHAKE_OUT = (1.00, 1.35)
SHAKE_FREQUENCY = 2.4               # head shakes per second
HEAD_DROP = (1.00, 1.50)
EYES_SQUEEZE = (1.20, 1.60)
RUB_REACH = (1.00, 1.75)            # hand travels up to the hair
RUB_START = (1.60, 1.85)
RUB_STOP = (2.75, 3.00)
RUB_SPEED = 17.0                    # radians per second of the scrubbing
HAIR_RUFFLE = (1.70, 2.40)
SLAP_LIFT_START = 0.85              # hand starts to draw back
SLAP_HIT_TIME = 1.65                # moment the hand hits the forehead
EXCLAIM_TIME = 0.35                 # first "!" appears
SCRIBBLE_TIME = 0.90                # "#@!" appears
# SIGH
SIGH_INHALE = (0.00, 0.45)
SIGH_EXHALE = (0.45, 1.15)
SIGH_GAZE = (0.90, 1.60)            # turns to look at the river
SIGH_PUFF_TIME = 0.55
# TRY AGAIN
TRY_READY = (0.50, 1.20)
# Blinking
BLINK_PERIOD = 3.7
BLINK_DURATION = 0.16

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
SLUMP_DEPTH = 8                     # how far the shoulders drop when sad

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
HAIR_COLOR = (0.12, 0.08, 0.09)
HAIR_LIGHT_COLOR = (0.24, 0.16, 0.16)
EYE_WHITE_COLOR = (0.96, 0.96, 0.98)
EYE_COLOR = (0.10, 0.07, 0.08)
BROW_COLOR = (0.10, 0.06, 0.07)
MOUTH_COLOR = (0.45, 0.16, 0.16)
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

# The character keeps a bit more light than the scenery so he stays readable.
BOY_LIGHT_STRENGTH = 0.65

# ---------------------------------------------------------------------------
# On-screen help
# ---------------------------------------------------------------------------
HELP_LINES = (
    "SPACE  pause / resume",
    "F      get frustrated",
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
