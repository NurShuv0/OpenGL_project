"""
Village Scenery - Final Edition
================================
Features:
  - Animated Sun RISES from east horizon at dawn, SETS into west at dusk
  - Moon arcs across the night sky the same way
  - Day/Night/Sunset full colour cycle
  - Twinkling stars fade in at night
  - Rain sound (procedurally generated — no audio file needed)
  - Snow sound (soft wind hiss)
  - Rain / Snow / Clear weather toggle  [N]
  - All original boat / cloud / keyboard / mouse controls preserved

Controls:
  S           Stop boat 1
  R           Run  boat 1
  N           Cycle weather: Clear → Rain → Snow
  Left-click  Boat 1 faster
  Right-click Boat 1 slower
"""

import pygame
import sys
import math
import random
import numpy as np

# ── Window & World ────────────────────────────────────────────────────────────
WIN_W, WIN_H = 1300, 700
WX0, WX1 = -12, 38
WY0, WY1 = -19, 14

# ── Animation globals ────────────────────────────────────────────────────────
moveC  = 0.0
moveB1 = 0.0
moveB2 = 0.0
speed  = 0.02
last_cloud = last_b1 = last_b2 = 0
TIMER_MS = 20

# ── Day/Night ────────────────────────────────────────────────────────────────
DAY_DURATION = 40_000   # ms for one full day cycle
day_t        = 0.0      # 0.0 = sunrise, 0.5 = noon, 1.0 = back to sunrise

# ── Weather ───────────────────────────────────────────────────────────────────
WEATHER      = ["clear", "rain", "snow"]
weather_idx  = 0
particles    = []
MAX_P        = 260
rain_channel = None   # pygame mixer channel for rain loop

# ── Stars ─────────────────────────────────────────────────────────────────────
random.seed(7)
STARS = [(random.uniform(WX0, WX1), random.uniform(4.0, WY1),
          random.uniform(0.03, 0.13)) for _ in range(130)]

# ── Flowers (fixed positions on ground) ──────────────────────────────────────
# Each flower: (stem_base_x, stem_base_y, petal_color, center_color)
FLOWERS = [
    ( 6.5,  -7.8,  (255,  80, 120), (255, 230,  50)),
    ( 7.8,  -7.5,  (255, 160,  30), (255, 255, 100)),
    ( 9.0,  -7.9,  (200,  80, 220), (255, 240,  80)),
    (33.5,  -6.5,  (255,  60,  90), (255, 220,  60)),
    (35.0,  -6.3,  (100, 180, 255), (255, 250, 130)),
    (36.2,  -6.6,  (255, 140,  40), (255, 255, 100)),
]

# ── Butterfly state ───────────────────────────────────────────────────────────
# Butterfly flies a looping path visiting each flower cluster
# path_t: 0→1 over BUTTERFLY_PERIOD ms
BUTTERFLY_PERIOD = 9000   # ms for one full loop

# ── Fireflies ─────────────────────────────────────────────────────────────────
# Each firefly: [wx, wy, vx, vy, phase_offset, glow_timer, is_glowing]
#   wx,wy       = world position (floats)
#   vx,vy       = velocity (world units / frame)
#   phase       = individual blink phase offset (radians)
#   trail       = list of recent (sx,sy) screen positions for trail effect
NUM_FIREFLIES = 28
fireflies: list = []

def init_fireflies():
    """Create fireflies scattered over ground and near trees."""
    global fireflies
    fireflies = []
    random.seed(99)
    for _ in range(NUM_FIREFLIES):
        wx = random.uniform(WX0 + 1, WX1 - 1)
        wy = random.uniform(-11.0, 1.5)          # ground level up to just below rail
        vx = random.uniform(-0.018, 0.018)
        vy = random.uniform(-0.010, 0.010)
        phase = random.uniform(0, math.pi * 2)
        fireflies.append([wx, wy, vx, vy, phase, []])

def update_fireflies(now_ms):
    for f in fireflies:
        # Gentle random walk — small nudge each frame
        f[2] += random.uniform(-0.002, 0.002)
        f[3] += random.uniform(-0.002, 0.002)
        # Clamp speed
        f[2] = max(-0.025, min(0.025, f[2]))
        f[3] = max(-0.015, min(0.015, f[3]))
        # Move
        f[0] += f[2]
        f[1] += f[3]
        # Wrap horizontally, bounce vertically
        if f[0] < WX0: f[0] = WX1
        if f[0] > WX1: f[0] = WX0
        if f[1] > 1.8:  f[3] -= 0.003   # drift back down
        if f[1] < -11.5: f[3] += 0.003  # drift back up
        # Record trail (screen coords)
        sx, sy = w2s(f[0], f[1])
        trail = f[5]
        trail.append((sx, sy))
        if len(trail) > 12:
            trail.pop(0)

def draw_fireflies(surf, now_ms, na):
    """Draw glowing fireflies. Only visible at night (na > 0.3)."""
    if na < 0.30:
        return
    # Fade in from na=0.3→0.55, full glow from 0.55 onward
    visibility = min(1.0, (na - 0.30) / 0.25)

    ff_surf = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)

    for f in fireflies:
        sx, sy = w2s(f[0], f[1])
        phase  = f[4]
        # Blink: sine wave with individual phase — slow pulse ~1.5 Hz
        blink  = 0.5 + 0.5 * math.sin(now_ms * 0.0095 + phase)
        # Some fireflies go dark between pulses (threshold)
        if blink < 0.18:
            continue

        intensity = blink * visibility
        core_a    = int(intensity * 255)
        glow_a    = int(intensity * 130)
        trail_base = int(intensity * 90)

        # ── Trail (fading dots behind movement) ──────────────────────────
        trail = f[5]
        for i, (tx, ty) in enumerate(trail[:-1]):
            t_alpha = int(trail_base * (i / len(trail)) * 0.6)
            tr = max(1, int(2 * (i / len(trail))))
            pygame.draw.circle(ff_surf, (180, 255, 100, t_alpha), (tx, ty), tr)

        # ── Outer soft glow (large, very transparent) ────────────────────
        for radius, alpha_mul in [(14, 0.18), (9, 0.35), (6, 0.55)]:
            pygame.draw.circle(ff_surf,
                               (160, 255, 80, int(glow_a * alpha_mul)),
                               (sx, sy), radius)

        # ── Bright core ──────────────────────────────────────────────────
        pygame.draw.circle(ff_surf, (220, 255, 150, core_a), (sx, sy), 3)
        # Tiny white hot centre
        pygame.draw.circle(ff_surf, (255, 255, 230, core_a), (sx, sy), 1)

    surf.blit(ff_surf, (0, 0))

# ═══════════════════════  AUDIO  ═════════════════════════════════════════════

SAMPLE_RATE = 22050

def _make_rain_sound(duration_s=3.0):
    """Synthesise a loopable rain/white-noise buffer."""
    n      = int(SAMPLE_RATE * duration_s)
    noise  = np.random.uniform(-1, 1, n).astype(np.float32)
    # Low-pass: average over 8 samples → softens the hiss
    kernel = np.ones(8, dtype=np.float32) / 8
    smooth = np.convolve(noise, kernel, mode='same')
    # Occasional drip spikes
    for _ in range(int(duration_s * 18)):
        idx = random.randint(0, n - 80)
        t   = np.linspace(0, 1, 80, dtype=np.float32)
        smooth[idx:idx+80] += 0.35 * np.sin(2*math.pi*1200*t/SAMPLE_RATE*80) * (1-t)
    smooth = np.clip(smooth * 0.45, -1, 1)
    pcm    = (smooth * 32767).astype(np.int16)
    stereo = np.column_stack((pcm, pcm))
    return pygame.sndarray.make_sound(stereo)

def _make_snow_sound(duration_s=3.0):
    """Soft wind hiss for snow."""
    n      = int(SAMPLE_RATE * duration_s)
    noise  = np.random.uniform(-1, 1, n).astype(np.float32)
    kernel = np.ones(40, dtype=np.float32) / 40
    smooth = np.convolve(noise, kernel, mode='same')
    smooth = np.clip(smooth * 0.25, -1, 1)
    pcm    = (smooth * 32767).astype(np.int16)
    stereo = np.column_stack((pcm, pcm))
    return pygame.sndarray.make_sound(stereo)

rain_sound = None
snow_sound = None

def init_audio():
    global rain_sound, snow_sound
    try:
        pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=2, buffer=1024)
        rain_sound = _make_rain_sound(3.0)
        snow_sound = _make_snow_sound(3.0)
    except Exception as e:
        print(f"[Audio] Could not initialise mixer: {e}")

def update_audio():
    """Start/stop weather sounds based on current weather mode."""
    global rain_channel
    mode = WEATHER[weather_idx]
    if not pygame.mixer.get_init():
        return
    # Stop everything first
    if rain_sound:
        rain_sound.stop()
    if snow_sound:
        snow_sound.stop()
    # Start the right one
    if mode == "rain" and rain_sound:
        rain_channel = rain_sound.play(-1)   # -1 = loop forever
        if rain_channel:
            rain_channel.set_volume(0.55)
    elif mode == "snow" and snow_sound:
        ch = snow_sound.play(-1)
        if ch:
            ch.set_volume(0.20)

# ═══════════════════════  HELPERS  ═══════════════════════════════════════════

def w2s(wx, wy):
    sx = (wx - WX0) / (WX1 - WX0) * WIN_W
    sy = (1 - (wy - WY0) / (WY1 - WY0)) * WIN_H
    return int(sx), int(sy)

def cc(c):
    return tuple(max(0, min(255, int(v))) for v in c)

def polygon(surf, col, pts):
    sp = [w2s(x, y) for x, y in pts]
    if len(sp) >= 3:
        pygame.draw.polygon(surf, cc(col), sp)

def wcircle(surf, col, wx, wy, wr):
    sx, sy = w2s(wx, wy)
    rx = wr / (WX1 - WX0) * WIN_W
    ry = wr / (WY1 - WY0) * WIN_H
    r  = int((rx + ry) / 2)
    if r > 0:
        pygame.draw.ellipse(surf, cc(col), (sx-r, sy-r, r*2, r*2))

def lerp(a, b, t):   return a + (b-a)*t
def lc(c1, c2, t):   return tuple(lerp(c1[i], c2[i], t) for i in range(3))

# ═══════════════════════  PALETTES  ══════════════════════════════════════════

PAL_SUNRISE = dict(sky=(255,130,60),  ground=(30,100,10),  sea=(160,80,60),  cloud=(255,200,150))
PAL_DAY     = dict(sky=(112,160,228), ground=(25,128,0),   sea=(65,105,225), cloud=(255,255,255))
PAL_SUNSET  = dict(sky=(255,90,30),   ground=(20,80,0),    sea=(180,70,30),  cloud=(255,180,120))
PAL_NIGHT   = dict(sky=(5,8,35),      ground=(8,40,5),     sea=(5,20,70),    cloud=(60,65,90))

def get_palette(t):
    """
    t=0.0  sunrise
    t=0.15 full day
    t=0.40 sunset begins
    t=0.55 full night
    t=0.75 pre-sunrise
    t=1.0  sunrise again
    """
    if   t < 0.10: return _bp(PAL_SUNRISE, PAL_DAY,     t/0.10)
    elif t < 0.40: return _bp(PAL_DAY,     PAL_DAY,     1.0)
    elif t < 0.55: return _bp(PAL_DAY,     PAL_SUNSET,  (t-0.40)/0.15)
    elif t < 0.65: return _bp(PAL_SUNSET,  PAL_NIGHT,   (t-0.55)/0.10)
    elif t < 0.80: return _bp(PAL_NIGHT,   PAL_NIGHT,   1.0)
    elif t < 0.90: return _bp(PAL_NIGHT,   PAL_SUNRISE, (t-0.80)/0.10)
    else:          return _bp(PAL_SUNRISE,  PAL_DAY,    (t-0.90)/0.10)

def _bp(p1, p2, t):
    return {k: lc(p1[k], p2[k], t) for k in p1}

def night_alpha(t):
    """0 = full day, 1 = full night"""
    if   t < 0.40: return 0.0
    elif t < 0.65: return (t-0.40)/0.25
    elif t < 0.80: return 1.0
    elif t < 0.90: return 1.0 - (t-0.80)/0.10
    else:          return 0.0

def dim(col, t):
    f = 1.0 - night_alpha(t) * 0.60
    return cc((col[0]*f, col[1]*f, col[2]*f))

# ═══════════════════════  SUN / MOON ARC  ════════════════════════════════════

def sun_position(t):
    """
    Sun travels along a semicircle arc:
      - rises from east (right side, x≈36, y≈3) at t=0
      - is highest at t=0.25 (noon)
      - sets into west (left side, x≈-10, y≈3) at t=0.50
    Returns (wx, wy, alpha) — alpha 0 when below horizon.
    """
    if t > 0.55:
        return None   # below horizon (night)
    # map t 0→0.55 to angle 0→π
    angle  = math.pi * (t / 0.55)
    # arc centre x = midpoint of scene, y = horizon ≈ 3
    cx, cy = 13.0, 3.0
    rx, ry = 23.0, 9.0   # semi-axes in world units
    wx = cx - rx * math.cos(angle)   # east→west
    wy = cy + ry * math.sin(angle)
    # fade near horizon
    alpha = min(1.0, min(t, 0.55-t) / 0.04) if (t < 0.55) else 0.0
    return wx, wy, alpha

def moon_position(t):
    """
    Moon arcs from west→east during night (t=0.55→1.0).
    """
    if t < 0.55 or t > 1.0:
        return None
    nt    = (t - 0.55) / 0.45   # 0→1 over the night
    angle = math.pi * nt
    cx, cy = 13.0, 3.0
    rx, ry = 20.0, 8.5
    wx = cx + rx * math.cos(angle)   # west→east at night
    wy = cy + ry * math.sin(angle)
    alpha = min(1.0, min(nt, 1.0-nt) / 0.08)
    return wx, wy, alpha

def draw_sun(surf, t):
    pos = sun_position(t)
    if pos is None:
        return
    wx, wy, alpha = pos
    if alpha <= 0 or wy < WY0:
        return
    # Glow halo
    halo_surf = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
    sx, sy = w2s(wx, wy)
    for hr in range(40, 0, -8):
        a = int(alpha * 40 * (1 - hr/40))
        pygame.draw.circle(halo_surf, (255, 220, 80, a), (sx, sy), hr)
    surf.blit(halo_surf, (0,0))
    # Sun disc colour shifts dawn/sunset ↔ noon
    if t < 0.12 or t > 0.43:   # near horizon → orange-red
        scol = lc((255,80,0), (255,200,0), min(1, min(t,0.55-t)/0.12))
    else:
        scol = (255, 210, 0)
    sc = cc(tuple(v*alpha for v in scol))
    wcircle(surf, sc, wx, wy, 1.1)

def draw_moon(surf, t):
    pos = moon_position(t)
    if pos is None:
        return
    wx, wy, alpha = pos
    na = night_alpha(t)
    if alpha <= 0 or na <= 0:
        return
    moon_surf = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
    sx, sy    = w2s(wx, wy)
    moon_r    = int(1.3 / (WX1-WX0) * WIN_W)
    a         = int(alpha * na * 255)
    pygame.draw.circle(moon_surf, (240,240,200,a), (sx,sy), moon_r)
    pygame.draw.circle(moon_surf, (200,200,160,a),
                       (sx+moon_r//4, sy-moon_r//5), moon_r//4)
    surf.blit(moon_surf, (0,0))

# ═══════════════════════  STARS  ═════════════════════════════════════════════

def draw_stars(surf, t):
    na = night_alpha(t)
    if na <= 0:
        return
    ss = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
    for (swx, swy, sz) in STARS:
        sx, sy = w2s(swx, swy)
        r      = max(1, int(sz * WIN_W / (WX1-WX0)))
        tw     = int(160 + 95 * math.sin(pygame.time.get_ticks()*0.002 + swx*1.3))
        a      = int(na * tw)
        pygame.draw.circle(ss, (tw, tw, min(255,tw+40), a), (sx,sy), r)
    surf.blit(ss, (0,0))

# ═══════════════════════  WEATHER PARTICLES  ═════════════════════════════════

def init_particles():
    global particles
    particles = []
    if WEATHER[weather_idx] == "clear":
        return
    for _ in range(MAX_P):
        particles.append(_mp(random.uniform(WY0, WY1+5)))

def _mp(sy=None):
    mode = WEATHER[weather_idx]
    x = random.uniform(WX0-2, WX1+2)
    y = WY1 + random.uniform(0,5) if sy is None else sy
    if mode == "rain":
        return [x, y, random.uniform(0.28,0.50), random.uniform(-0.04,0.04)]
    return     [x, y, random.uniform(0.05,0.13), random.uniform(-0.07,0.07)]

def update_particles():
    if WEATHER[weather_idx] == "clear":
        return
    mode = WEATHER[weather_idx]
    for p in particles:
        p[1] -= p[2]; p[0] += p[3]
        if mode == "snow":
            p[3] += random.uniform(-0.004,0.004)
            p[3]  = max(-0.12, min(0.12, p[3]))
        if p[1] < WY0:
            np_ = _mp(); p[0],p[1],p[2],p[3] = np_

def draw_particles(surf):
    mode = WEATHER[weather_idx]
    if mode == "clear" or not particles:
        return
    ps = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
    for p in particles:
        sx, sy = w2s(p[0], p[1])
        if mode == "rain":
            ex = sx + int(p[3]*10)
            ey = sy + int(p[2]/(WY1-WY0)*WIN_H*5)
            pygame.draw.line(ps, (140,180,255,170), (sx,sy), (ex,ey), 1)
        else:
            pygame.draw.circle(ps, (215,230,255,200), (sx,sy), random.randint(2,3))
    surf.blit(ps, (0,0))

def apply_night_overlay(surf, na):
    if na <= 0: return
    ov = pygame.Surface((WIN_W,WIN_H), pygame.SRCALPHA)
    ov.fill((0, 0, 20, int(na*115)))
    surf.blit(ov, (0,0))

# ═══════════════════════  FLOWERS  ═══════════════════════════════════════════

def draw_flowers(surf, day_t):
    na = night_alpha(day_t)
    for (fx, fy, pcol, ccol) in FLOWERS:
        # Stem
        stem_col = dim((30, 140, 30), day_t)
        sx0, sy0 = w2s(fx, fy)
        sx1, sy1 = w2s(fx, fy + 1.0)
        pygame.draw.line(surf, stem_col, (sx0, sy0), (sx1, sy1), 2)

        # Leaf (small ellipse off the stem)
        leaf_col = dim((40, 160, 40), day_t)
        lx, ly   = w2s(fx + 0.3, fy + 0.5)
        pygame.draw.ellipse(surf, leaf_col, (lx - 6, ly - 3, 12, 6))

        # 5 petals around centre
        pc = dim(pcol, day_t)
        cx_s, cy_s = w2s(fx, fy + 1.0)
        pr = int(WIN_W * 0.30 / (WX1 - WX0))   # petal radius in pixels
        for i in range(5):
            angle = math.pi * 2 * i / 5
            px = cx_s + int(math.cos(angle) * pr)
            py = cy_s + int(math.sin(angle) * pr)
            pygame.draw.circle(surf, pc, (px, py), pr)

        # Centre circle
        cc2 = dim(ccol, day_t)
        pygame.draw.circle(surf, cc2, (cx_s, cy_s), max(2, pr // 2))


# ═══════════════════════  BUTTERFLY  ═════════════════════════════════════════

# Waypoints: butterfly visits left flower cluster → right cluster → loop
# Smooth Catmull-Rom path through these world-coord waypoints
_BF_WAYPOINTS = [
    ( 6.5, -6.5),   # hover left cluster
    ( 7.8, -6.2),
    ( 9.0, -6.6),
    (11.0, -5.5),   # drift across ground
    (20.0, -4.8),   # mid-ground drift
    (33.5, -5.2),   # approach right cluster
    (35.0, -5.0),   # hover right cluster
    (36.2, -5.4),
    (34.0, -4.5),   # lift up and curve back
    (25.0, -3.8),
    (15.0, -4.2),
    ( 8.0, -5.2),   # return to left
]

def _catmull_rom(p0, p1, p2, p3, t):
    """Catmull-Rom spline interpolation between p1 and p2."""
    t2 = t*t; t3 = t2*t
    x = 0.5*((2*p1[0]) + (-p0[0]+p2[0])*t +
              (2*p0[0]-5*p1[0]+4*p2[0]-p3[0])*t2 +
              (-p0[0]+3*p1[0]-3*p2[0]+p3[0])*t3)
    y = 0.5*((2*p1[1]) + (-p0[1]+p2[1])*t +
              (2*p0[1]-5*p1[1]+4*p2[1]-p3[1])*t2 +
              (-p0[1]+3*p1[1]-3*p2[1]+p3[1])*t3)
    return x, y

def butterfly_pos(path_t):
    """Return (wx, wy) along the butterfly's spline path for path_t in [0,1]."""
    n   = len(_BF_WAYPOINTS)
    ft  = path_t * n
    seg = int(ft) % n
    lt  = ft - int(ft)
    p0  = _BF_WAYPOINTS[(seg - 1) % n]
    p1  = _BF_WAYPOINTS[seg % n]
    p2  = _BF_WAYPOINTS[(seg + 1) % n]
    p3  = _BF_WAYPOINTS[(seg + 2) % n]
    return _catmull_rom(p0, p1, p2, p3, lt)

def draw_butterfly(surf, path_t, now_ms, day_t):
    """Draw butterfly at its current spline position with flapping wings."""
    na = night_alpha(day_t)
    # Hide at deep night
    if na > 0.75:
        return

    wx, wy    = butterfly_pos(path_t)
    sx, sy    = w2s(wx, wy)

    # Wing flap: fast oscillation
    flap      = math.sin(now_ms * 0.012)   # -1 .. 1
    wing_open = 0.5 + 0.5 * abs(flap)      # 0.5 .. 1.0

    # Pixel size of wings (world ~0.6 units wide)
    pw = int(WIN_W * 0.6 / (WX1 - WX0))
    ph = int(WIN_H * 0.5 / (WY1 - WY0))

    alpha = int((1.0 - max(0, (na - 0.5) / 0.25)) * 230)

    bf_surf = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)

    # Upper wings (larger, orange with black edge)
    for side in (-1, 1):
        # Upper wing
        uw_w = int(pw * wing_open)
        uw_h = int(ph * 0.9)
        ux   = sx + side * uw_w // 2
        uy   = sy - uw_h // 2
        pygame.draw.ellipse(bf_surf, (220, 100, 10, alpha),
                            (ux - uw_w//2, uy, uw_w, uw_h))
        # Black border
        pygame.draw.ellipse(bf_surf, (20, 10, 5, alpha),
                            (ux - uw_w//2, uy, uw_w, uw_h), 2)
        # White spots on upper wing
        spot_x = ux + side * uw_w // 5
        pygame.draw.circle(bf_surf, (255, 255, 255, alpha),
                           (spot_x, uy + uw_h // 4), max(2, uw_w // 8))

        # Lower wing (smaller, more rounded)
        lw_w = int(pw * wing_open * 0.65)
        lw_h = int(ph * 0.65)
        lx   = sx + side * lw_w // 2
        ly   = sy
        pygame.draw.ellipse(bf_surf, (200, 80, 5, alpha),
                            (lx - lw_w//2, ly, lw_w, lw_h))
        pygame.draw.ellipse(bf_surf, (20, 10, 5, alpha),
                            (lx - lw_w//2, ly, lw_w, lw_h), 2)

    # Body (thin black oval)
    body_h = max(6, ph // 2)
    pygame.draw.ellipse(bf_surf, (15, 10, 5, alpha),
                        (sx - 2, sy - body_h // 2, 4, body_h))

    # Antennae
    for side in (-1, 1):
        ax = sx + side * 4
        pygame.draw.line(bf_surf, (15, 10, 5, alpha),
                         (ax, sy - body_h // 2),
                         (ax + side * 8, sy - body_h // 2 - 10), 1)
        pygame.draw.circle(bf_surf, (15, 10, 5, alpha),
                           (ax + side * 8, sy - body_h // 2 - 10), 2)

    surf.blit(bf_surf, (0, 0))


# ═══════════════════════  MAIN DRAW  ═════════════════════════════════════════

def draw_scene(surf, mC, mB1, mB2, t, path_t=0.0, now_ms=0):
    pal  = get_palette(t)
    na   = night_alpha(t)
    sky  = pal["sky"];  gnd = pal["ground"]
    sea  = pal["sea"];  cc_ = pal["cloud"]

    surf.fill((20,20,20))

    # Sky
    polygon(surf, sky, [(38,3),(38,14),(-12,14),(-12,3)])

    # Stars → Sun → Moon  (layered in sky)
    draw_stars(surf, t)
    draw_sun(surf, t)
    draw_moon(surf, t)

    # Clouds
    for cx,cy,r in [(1,6,.7),(1,7,.7),(2,7,.7),(2,6,.7),(0,6.5,.7),(3,6.5,.7)]:
        wcircle(surf, cc_, cx+mC, cy, r)
    for cx,cy,r in [(15,9,.8),(15,8,.8),(16,8,.8),(16,9,.8),(14,8.5,.8),(17,8.5,.8)]:
        wcircle(surf, cc_, cx+mC, cy, r)
    for cx,cy,r in [(22,8,.75),(22,7,.75),(23,8,.75),(23,7,.75),(24,7.5,.75),(21,7.5,.75)]:
        wcircle(surf, cc_, cx+mC, cy, r)

    # Sea & Ground
    polygon(surf, sea, [(40,-19),(38,-11),(-12,-11),(-12,-19)])
    polygon(surf, gnd, [(90,-12.5),(38,-12),(38,3),(-12,3),(-12,-11)])

    # ── Houses ───────────────────────────────────────────────────────────────
    polygon(surf, dim((162,116,36),t), [(-8,-2),(-6,0),(-4,-2)])
    polygon(surf, dim((214,42,50), t), [(-8.023,-5.184),(-8,-2),(-4,-2),(-3.999,-7.219)])
    polygon(surf, dim((19,105,51), t), [(-6.73,-5.67),(-6.76,-3.58),(-5.19,-3.58),(-5.19,-6.62)])
    polygon(surf, dim((124,85,17), t), [(-6,0),(4,0),(6,-2),(-4,-2)])
    polygon(surf, dim((156,9,16),  t), [(-4,-2),(5.22,-2),(5.26,-5.11),(-3.99,-7.22)])
    polygon(surf, dim((216,215,111),t),[(-0.39,-6.40),(-0.42,-3.62),(1.95,-3.58),(1.97,-5.86)])
    polygon(surf, dim((19,105,51), t), [(-0.42,-3.62),(0.38,-4.38),(0.38,-5.53),(-0.39,-6.40)])
    polygon(surf, dim((19,105,51), t), [(1.95,-3.58),(1.21,-4.38),(1.21,-5.46),(1.97,-5.86)])

    # Window night-glow — tight to the window polygon, no bleed
    if na > 0.3:
        gs = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
        wx1, wy1 = w2s(-0.42, -3.62)
        wx2, wy2 = w2s( 1.95, -5.86)
        rx = min(wx1, wx2); ry = min(wy1, wy2)
        rw = abs(wx2 - wx1); rh = abs(wy2 - wy1)
        pygame.draw.rect(gs, (255, 220, 80, int(na * 160)), (rx, ry, rw, rh))
        surf.blit(gs, (0, 0))

    polygon(surf, dim((0,0,0),    t), [(8.09,-5.01),(10.96,-2.02),(14.10,-5.01)])
    polygon(surf, dim((145,0,12), t), [(9.15,-5.01),(9.14,-9.02),(12.85,-9.04),(12.84,-5.01)])
    polygon(surf, dim((245,10,49),t), [(10.36,-6.79),(10.35,-8.91),(11.59,-8.99),(11.58,-6.79)])

    # ── Trees ────────────────────────────────────────────────────────────────
    trunk = dim((191,158,24),t)
    polygon(surf, dim((22,208,70),t),  [(14.88,-6),(20,0),(24.98,-6.16),(21.05,-4.96),(19.09,-4.95)])
    polygon(surf, trunk,               [(19.02,-6.06),(20.96,-6.09),(21,-10.08),(19.01,-10.08)])
    polygon(surf, dim((17,218,45),t),  [(27.02,-6.16),(30,0),(32.93,-6)])
    polygon(surf, trunk,               [(29.09,-6.10),(31.03,-6.05),(31.05,-10.03),(29.06,-9.97)])

    # ── Flowers ──────────────────────────────────────────────────────────────
    draw_flowers(surf, t)

    # ── Butterfly ────────────────────────────────────────────────────────────
    draw_butterfly(surf, path_t, now_ms, t)

    # ── Rail ─────────────────────────────────────────────────────────────────
    rc = dim((155,29,29),t); sl = dim((40,25,10),t)
    polygon(surf, rc, [(-12,2),(38,3),(37.98,2.69),(-11.98,1.71)])
    polygon(surf, rc, [(-12.07,.72),(-12.07,.48),(38.02,1.52),(38,1.70)])
    for s in [[(-8,2.08),(-7.64,2.08),(-7.63,.63),(-8,.62)],
              [(0.97,2.31),(1.28,2.27),(1.34,.76),(0.97,.75)],
              [(11.98,2.48),(12.48,2.49),(12.5,1),(11.98,.98)],
              [(25.45,2.75),(26.09,2.76),(26.09,1.27),(25.45,1.26)],
              [(33.99,2.92),(34.48,2.93),(34.58,1.45),(34.03,1.44)],
              [(18.39,2.69),(19.16,2.62),(19.18,1.13),(18.42,1.11)]]:
        polygon(surf, sl, s)

    # ── Boats ────────────────────────────────────────────────────────────────
    bw=dim((139,69,19),t); bk=dim((30,20,10),t); br=dim((255,99,71),t)
    b1=mB1
    polygon(surf,bw,[(1+b1,-14),(1.5+b1,-13),(-2+b1,-13),(-3+b1,-14)])
    polygon(surf,bk,[(2+b1,-14.5),(2+b1,-14),(-3+b1,-14),(-3+b1,-14.5)])
    polygon(surf,bk,[(-3+b1,-14.5),(-3+b1,-14),(-4.5+b1,-13.7)])
    polygon(surf,bk,[(2+b1,-14.5),(3.5+b1,-13.7),(2+b1,-14)])
    polygon(surf,bk,[(2+b1,-14),(1.5+b1,-13),(1+b1,-14)])
    b2=mB2
    polygon(surf,bw,[(22+b2,-17.5),(21+b2,-16.5),(17.5+b2,-16.5),(18+b2,-17.5)])
    polygon(surf,bk,[(22+b2,-18),(22+b2,-17.5),(17+b2,-17.5),(17+b2,-18)])
    polygon(surf,br,[(20.5+b2,-16.5),(21+b2,-14.5),(18.5+b2,-14.5),(18+b2,-16.5)])
    polygon(surf,bw,[(19.8+b2,-14.5),(19.8+b2,-14),(19.7+b2,-14),(19.7+b2,-14.5)])
    polygon(surf,bk,[(17+b2,-18),(17+b2,-17.5),(15.5+b2,-17.2)])
    polygon(surf,bk,[(22+b2,-17.5),(22+b2,-18),(23.5+b2,-17.2)])
    polygon(surf,bk,[(17+b2,-17.5),(18+b2,-17.5),(17.5+b2,-16.5)])

    # Night overlay
    apply_night_overlay(surf, na)

    # ── Fireflies (glow on top of night overlay) ──────────────────────────────
    draw_fireflies(surf, now_ms, na)

    # Weather particles
    draw_particles(surf)

    # ── HUD ──────────────────────────────────────────────────────────────────
    font = pygame.font.SysFont("monospace", 17)
    wname = WEATHER[weather_idx].upper()
    if   na > 0.6: tl = "🌙 NIGHT"
    elif na > 0.1: tl = "🌇 SUNSET/SUNRISE"
    else:          tl = "☀  DAY"
    hbg = pygame.Surface((WIN_W, 30), pygame.SRCALPHA)
    hbg.fill((0,0,0,130)); surf.blit(hbg,(0,0))
    txt = (f"Speed:{speed:.3f}  [S]Stop [R]Run  "
           f"LClick:+ RClick:-   [N]Weather:{wname}   {tl}")
    surf.blit(font.render(txt, True, (210,230,255)), (8,7))

# ═══════════════════════  MAIN LOOP  ═════════════════════════════════════════

def main():
    global moveC,moveB1,moveB2,speed
    global last_cloud,last_b1,last_b2
    global day_t, weather_idx, particles

    pygame.init()
    init_audio()

    screen = pygame.display.set_mode((WIN_W, WIN_H))
    pygame.display.set_caption(" Village Scenery — Final Edition ")
    clock = pygame.time.Clock()

    now = last_cloud = last_b1 = last_b2 = pygame.time.get_ticks()
    start_time = now
    init_particles()
    init_fireflies()

    running = True
    while running:
        now   = pygame.time.get_ticks()
        day_t = ((now - start_time) % DAY_DURATION) / DAY_DURATION

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if   event.key == pygame.K_s: speed = 0.0
                elif event.key == pygame.K_r: speed = 0.02
                elif event.key == pygame.K_n:
                    weather_idx = (weather_idx + 1) % len(WEATHER)
                    init_particles()
                    update_audio()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if   event.button == 1: speed += 0.05
                elif event.button == 3: speed -= 0.05

        # Timers
        if now - last_cloud >= TIMER_MS:
            last_cloud = now
            moveC += 0.15
            if moveC > 36: moveC = -38

        if now - last_b1 >= TIMER_MS:
            last_b1 = now
            moveB1 += speed
            if moveB1 > 38: moveB1 = -38

        if now - last_b2 >= TIMER_MS:
            last_b2 = now
            moveB2 -= 0.13
            if moveB2 < -36: moveB2 = 38

        update_particles()
        update_fireflies(now)
        path_t = (now - start_time) % BUTTERFLY_PERIOD / BUTTERFLY_PERIOD
        draw_scene(screen, moveC, moveB1, moveB2, day_t, path_t, now)
        pygame.display.flip()
        clock.tick(60)

    if pygame.mixer.get_init():
        pygame.mixer.stop()
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()