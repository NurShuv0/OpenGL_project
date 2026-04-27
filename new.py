"""
Village Scenery - Enhanced Edition
New features:
  - Day / Night cycle with smooth sky & color transitions
  - Stars and Moon appear at night
  - Rain / Snow weather toggle
  - All original functionality preserved (boats, clouds, keyboard, mouse)

Controls:
  S       - Stop boat 1
  R       - Run boat 1
  N       - Toggle rain / snow / clear weather
  Left-click  - Boat 1 faster
  Right-click - Boat 1 slower
"""

import pygame
import sys
import math
import random

# ─── Window & World ──────────────────────────────────────────────────────────
WIN_W, WIN_H = 1300, 700
WORLD_X_MIN, WORLD_X_MAX = -12, 38
WORLD_Y_MIN, WORLD_Y_MAX = -19, 14

# ─── Animation state ─────────────────────────────────────────────────────────
moveC  = 0.0
moveB1 = 0.0
moveB2 = 0.0
speed  = 0.02

last_cloud = last_b1 = last_b2 = 0
TIMER_MS = 20

# ─── Day / Night ─────────────────────────────────────────────────────────────
# day_t cycles 0→1→0 every DAY_DURATION ms  (0=noon, 1=midnight)
DAY_DURATION = 30_000          # full day-night cycle in ms
day_t        = 0.0             # 0.0 = bright day, 1.0 = full night

# ─── Weather ─────────────────────────────────────────────────────────────────
WEATHER_MODES = ["clear", "rain", "snow"]
weather_index = 0

# Each particle: [wx, wy, speed_y, drift_x]  (world coords)
MAX_PARTICLES = 220
particles: list[list[float]] = []

# ─── Stars (fixed positions generated once) ──────────────────────────────────
random.seed(42)
STARS = [(random.uniform(-12, 38), random.uniform(3.5, 14),
          random.uniform(0.04, 0.14)) for _ in range(120)]   # x, y, size

# ─── Helpers ─────────────────────────────────────────────────────────────────

def world_to_screen(wx, wy):
    sx = (wx - WORLD_X_MIN) / (WORLD_X_MAX - WORLD_X_MIN) * WIN_W
    sy = (1 - (wy - WORLD_Y_MIN) / (WORLD_Y_MAX - WORLD_Y_MIN)) * WIN_H
    return int(sx), int(sy)

def polygon(surface, color, world_points):
    pts = [world_to_screen(x, y) for x, y in world_points]
    if len(pts) >= 3:
        pygame.draw.polygon(surface, clamp_color(color), pts)

def circle(surface, color, wx, wy, world_radius):
    sx, sy = world_to_screen(wx, wy)
    rx = world_radius / (WORLD_X_MAX - WORLD_X_MIN) * WIN_W
    ry = world_radius / (WORLD_Y_MAX - WORLD_Y_MIN) * WIN_H
    r  = int((rx + ry) / 2)
    if r > 0:
        pygame.draw.ellipse(surface, clamp_color(color), (sx-r, sy-r, r*2, r*2))

def clamp_color(c):
    return tuple(max(0, min(255, int(v))) for v in c)

def lerp(a, b, t):
    return a + (b - a) * t

def lerp_color(c1, c2, t):
    return tuple(lerp(c1[i], c2[i], t) for i in range(3))

# ─── Colour palettes for time-of-day ─────────────────────────────────────────
# Each entry: (sky_top, sky_horizon, ground, sea)
PALETTE_DAY = {
    "sky":      (112, 160, 228),
    "ground":   (25,  128,   0),
    "sea":      (65,  105, 225),
    "sun_col":  (255, 200,   0),
    "cloud":    (255, 255, 255),
}
PALETTE_SUNSET = {
    "sky":      (255, 120,  60),
    "ground":   (20,   90,   0),
    "sea":      (180,  80,  40),
    "sun_col":  (255,  80,   0),
    "cloud":    (255, 200, 160),
}
PALETTE_NIGHT = {
    "sky":      ( 5,   8,  35),
    "ground":   ( 8,  40,   5),
    "sea":      ( 5,  20,  70),
    "sun_col":  (255, 255, 220),  # moon colour
    "cloud":    ( 80,  80, 100),
}

def get_palette(t):
    """Blend between day→sunset→night→sunset→day as t goes 0→1."""
    # t=0 noon, t=0.5 midnight, t=1 back to noon
    if t < 0.35:          # day → sunset
        f = t / 0.35
        return blend_palette(PALETTE_DAY, PALETTE_SUNSET, f)
    elif t < 0.5:         # sunset → night
        f = (t - 0.35) / 0.15
        return blend_palette(PALETTE_SUNSET, PALETTE_NIGHT, f)
    elif t < 0.65:        # night → sunset
        f = (t - 0.5) / 0.15
        return blend_palette(PALETTE_NIGHT, PALETTE_SUNSET, f)
    else:                 # sunset → day
        f = (t - 0.65) / 0.35
        return blend_palette(PALETTE_SUNSET, PALETTE_DAY, f)

def blend_palette(p1, p2, t):
    return {k: lerp_color(p1[k], p2[k], t) for k in p1}

def night_alpha(t):
    """0 at noon, 1 at midnight — for stars/moon visibility."""
    return max(0.0, min(1.0, (t - 0.35) / 0.15)) if t < 0.5 \
        else max(0.0, min(1.0, 1.0 - (t - 0.5) / 0.15))

# ─── Overlay surface for night darkening ─────────────────────────────────────
def apply_night_overlay(surface, alpha_01):
    if alpha_01 <= 0:
        return
    ov = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
    a  = int(alpha_01 * 110)   # max darkness overlay
    ov.fill((0, 0, 20, a))
    surface.blit(ov, (0, 0))

# ─── Stars & Moon ────────────────────────────────────────────────────────────
def draw_stars_moon(surface, t):
    na = night_alpha(t)
    if na <= 0:
        return
    star_surf = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
    alpha = int(na * 255)

    # Stars
    for (sx_w, sy_w, sz) in STARS:
        sx, sy = world_to_screen(sx_w, sy_w)
        r = max(1, int(sz * WIN_W / (WORLD_X_MAX - WORLD_X_MIN)))
        twinkle = int(180 + 75 * math.sin(pygame.time.get_ticks() * 0.003 + sx_w))
        col = (twinkle, twinkle, min(255, twinkle + 30), alpha)
        pygame.draw.circle(star_surf, col, (sx, sy), r)

    # Moon
    mx, my = world_to_screen(28.0, 11.5)
    moon_r = int(1.4 / (WORLD_X_MAX - WORLD_X_MIN) * WIN_W)
    pygame.draw.circle(star_surf, (240, 240, 200, alpha), (mx, my), moon_r)
    # crater shading
    pygame.draw.circle(star_surf, (210, 210, 170, alpha), (mx + moon_r//4, my - moon_r//5), moon_r // 4)

    surface.blit(star_surf, (0, 0))

# ─── Weather particles ────────────────────────────────────────────────────────
def init_particles():
    global particles
    particles = []
    mode = WEATHER_MODES[weather_index]
    if mode == "clear":
        return
    for _ in range(MAX_PARTICLES):
        particles.append(make_particle(random.uniform(WORLD_Y_MIN, WORLD_Y_MAX + 5)))

def make_particle(start_y=None):
    mode = WEATHER_MODES[weather_index]
    x  = random.uniform(WORLD_X_MIN, WORLD_X_MAX)
    y  = WORLD_Y_MAX + random.uniform(0, 4) if start_y is None else start_y
    if mode == "rain":
        return [x, y, random.uniform(0.25, 0.45), random.uniform(-0.03, 0.03)]
    else:  # snow
        return [x, y, random.uniform(0.06, 0.14), random.uniform(-0.06, 0.06)]

def update_particles():
    mode = WEATHER_MODES[weather_index]
    if mode == "clear":
        return
    for p in particles:
        p[1] -= p[2]           # fall
        p[0] += p[3]           # drift
        if mode == "snow":
            p[3] += random.uniform(-0.005, 0.005)   # wobble
            p[3]  = max(-0.12, min(0.12, p[3]))
        if p[1] < WORLD_Y_MIN:
            np = make_particle()
            p[0], p[1], p[2], p[3] = np

def draw_particles(surface):
    mode = WEATHER_MODES[weather_index]
    if mode == "clear" or not particles:
        return
    part_surf = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
    for p in particles:
        sx, sy = world_to_screen(p[0], p[1])
        if mode == "rain":
            ex = sx + int(p[3] * 8)
            ey = sy + int(p[2] / (WORLD_Y_MAX - WORLD_Y_MIN) * WIN_H * 4)
            pygame.draw.line(part_surf, (150, 180, 255, 180), (sx, sy), (ex, ey), 1)
        else:  # snow
            r = random.randint(2, 4)
            pygame.draw.circle(part_surf, (220, 235, 255, 200), (sx, sy), r)
    surface.blit(part_surf, (0, 0))

# ─── Dim a colour by night factor ────────────────────────────────────────────
def dim(color, t):
    na = night_alpha(t)
    f  = 1.0 - na * 0.55
    return clamp_color((color[0]*f, color[1]*f, color[2]*f))

# ─── Main draw ───────────────────────────────────────────────────────────────
def draw_scene(surface, moveC, moveB1, moveB2, day_t):
    pal  = get_palette(day_t)
    na   = night_alpha(day_t)
    sky  = pal["sky"]
    gnd  = pal["ground"]
    sea  = pal["sea"]
    ccol = pal["cloud"]
    scol = pal["sun_col"]

    surface.fill((255, 255, 255))

    # Sky
    polygon(surface, sky, [(38, 3), (38, 14), (-12, 14), (-12, 3)])

    # Stars & Moon (drawn on top of sky, below everything else)
    draw_stars_moon(surface, day_t)

    # Sun / Moon disc  (sun fades at night, moon drawn separately in stars)
    sun_alpha = 1.0 - na
    if sun_alpha > 0.05:
        sc = clamp_color(tuple(v * sun_alpha for v in scol))
        circle(surface, sc, 1.0, 7.0, 1.0)

    # Clouds (tinted by palette)
    for (cx, cy, r) in [
        (1.0,6.0,0.7),(1.0,7.0,0.7),(2.0,7.0,0.7),
        (2.0,6.0,0.7),(0.0,6.5,0.7),(3.0,6.5,0.7),
    ]:
        circle(surface, ccol, cx+moveC, cy, r)
    for (cx, cy, r) in [
        (15.0,9.0,0.8),(15.0,8.0,0.8),(16.0,8.0,0.8),
        (16.0,9.0,0.8),(14.0,8.5,0.8),(17.0,8.5,0.8),
    ]:
        circle(surface, ccol, cx+moveC, cy, r)
    for (cx, cy, r) in [
        (22.0,8.0,0.75),(22.0,7.0,0.75),(23.0,8.0,0.75),
        (23.0,7.0,0.75),(24.0,7.5,0.75),(21.0,7.5,0.75),
    ]:
        circle(surface, ccol, cx+moveC, cy, r)

    # Sea
    polygon(surface, sea, [(40,-19),(38,-11),(-12,-11),(-12,-19)])

    # Ground
    polygon(surface, gnd, [(90,-12.5),(38,-12),(38,3),(-12,3),(-12,-11)])

    # ── Houses ───────────────────────────────────────────────────────────────
    h1_roof1 = dim((162,116, 36), day_t)
    h1_wall1 = dim((214, 42, 50), day_t)
    h1_door  = dim(( 19,105, 51), day_t)
    h1_roof2 = dim((124, 85, 17), day_t)
    h1_wall2 = dim((156,  9, 16), day_t)
    h1_win   = dim((216,215,111), day_t)

    polygon(surface, h1_roof1, [(-8,-2),(-6,0),(-4,-2)])
    polygon(surface, h1_wall1, [(-8.023,-5.184),(-8,-2),(-4,-2),(-3.999,-7.219)])
    polygon(surface, h1_door,  [(-6.73,-5.67),(-6.76,-3.58),(-5.19,-3.58),(-5.19,-6.62)])
    polygon(surface, h1_roof2, [(-6,0),(4,0),(6,-2),(-4,-2)])
    polygon(surface, h1_wall2, [(-4,-2),(5.22,-2),(5.26,-5.11),(-3.99,-7.22)])
    polygon(surface, h1_win,   [(-0.39,-6.40),(-0.42,-3.62),(1.95,-3.58),(1.97,-5.86)])
    polygon(surface, h1_door,  [(-0.42,-3.62),(0.38,-4.38),(0.38,-5.53),(-0.39,-6.40)])
    polygon(surface, h1_door,  [(1.95,-3.58),(1.21,-4.38),(1.21,-5.46),(1.97,-5.86)])

    # House 1 window glows at night
    if na > 0.3:
        glow_alpha = int(na * 180)
        glow_surf  = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
        wx1, wy1   = world_to_screen(-0.42, -3.62)
        wx2, wy2   = world_to_screen( 1.97, -5.86)
        gw = abs(wx2 - wx1) + 10
        gh = abs(wy2 - wy1) + 10
        pygame.draw.ellipse(glow_surf, (255, 220, 80, glow_alpha),
                            (min(wx1,wx2)-5, min(wy1,wy2)-5, gw, gh))
        surface.blit(glow_surf, (0, 0))

    h2_roof = dim((0,0,0),     day_t)
    h2_wall = dim((145,0,12),  day_t)
    h2_door = dim((245,10,49), day_t)
    polygon(surface, h2_roof, [(8.09,-5.01),(10.96,-2.02),(14.10,-5.01)])
    polygon(surface, h2_wall, [(9.15,-5.01),(9.14,-9.02),(12.85,-9.04),(12.84,-5.01)])
    polygon(surface, h2_door, [(10.36,-6.79),(10.35,-8.91),(11.59,-8.99),(11.58,-6.79)])

    # ── Trees ────────────────────────────────────────────────────────────────
    t1_leaf  = dim((22,208, 70), day_t)
    t1_trunk = dim((191,158,24), day_t)
    polygon(surface, t1_leaf,  [(14.88,-6.00),(20,0),(24.98,-6.16),(21.05,-4.96),(19.09,-4.95)])
    polygon(surface, t1_trunk, [(19.02,-6.06),(20.96,-6.09),(21,-10.08),(19.01,-10.08)])
    polygon(surface, dim((17,218,45), day_t), [(27.02,-6.16),(30,0),(32.93,-6)])
    polygon(surface, t1_trunk, [(29.09,-6.10),(31.03,-6.05),(31.05,-10.03),(29.06,-9.97)])

    # ── Rail line ────────────────────────────────────────────────────────────
    rail_col    = dim((155,29,29), day_t)
    sleeper_col = dim((40,25,10),  day_t)
    polygon(surface, rail_col, [(-12,2),(38,3),(37.98,2.69),(-11.98,1.71)])
    polygon(surface, rail_col, [(-12.07,0.72),(-12.07,0.48),(38.02,1.52),(38,1.70)])
    for s in [
        [(-8,2.08),(-7.64,2.08),(-7.63,0.63),(-8,0.62)],
        [(0.97,2.31),(1.28,2.27),(1.34,0.76),(0.97,0.75)],
        [(11.98,2.48),(12.48,2.49),(12.5,1),(11.98,0.98)],
        [(25.45,2.75),(26.09,2.76),(26.09,1.27),(25.45,1.26)],
        [(33.99,2.92),(34.48,2.93),(34.58,1.45),(34.03,1.44)],
        [(18.39,2.69),(19.16,2.62),(19.18,1.13),(18.42,1.11)],
    ]:
        polygon(surface, sleeper_col, s)

    # ── Boats ────────────────────────────────────────────────────────────────
    b1 = moveB1
    bw = dim((139,69,19), day_t)
    bk = dim((30,20,10),  day_t)
    polygon(surface, bw, [(1.0+b1,-14.0),(1.50+b1,-13.0),(-2.0+b1,-13.0),(-3.0+b1,-14.0)])
    polygon(surface, bk, [(2.0+b1,-14.5),(2.0+b1,-14.0),(-3.0+b1,-14.0),(-3.0+b1,-14.5)])
    polygon(surface, bk, [(-3.0+b1,-14.5),(-3.0+b1,-14.0),(-4.5+b1,-13.7)])
    polygon(surface, bk, [(2.0+b1,-14.5),(3.5+b1,-13.7),(2.0+b1,-14.0)])
    polygon(surface, bk, [(2.0+b1,-14.0),(1.5+b1,-13.0),(1.0+b1,-14.0)])

    b2 = moveB2
    br = dim((255,99,71),  day_t)
    polygon(surface, bw, [(22.0+b2,-17.5),(21.0+b2,-16.5),(17.50+b2,-16.5),(18.0+b2,-17.5)])
    polygon(surface, bk, [(22.0+b2,-18.0),(22.0+b2,-17.5),(17.0+b2,-17.5),(17.0+b2,-18.0)])
    polygon(surface, br, [(20.5+b2,-16.5),(21.0+b2,-14.5),(18.5+b2,-14.5),(18.0+b2,-16.5)])
    polygon(surface, bw, [(19.8+b2,-14.5),(19.8+b2,-14.0),(19.7+b2,-14.0),(19.7+b2,-14.5)])
    polygon(surface, bk, [(17.0+b2,-18.0),(17.0+b2,-17.5),(15.5+b2,-17.2)])
    polygon(surface, bk, [(22.0+b2,-17.5),(22.0+b2,-18.0),(23.5+b2,-17.2)])
    polygon(surface, bk, [(17.0+b2,-17.5),(18.0+b2,-17.5),(17.5+b2,-16.5)])

    # ── Night overlay (subtle darkening) ─────────────────────────────────────
    apply_night_overlay(surface, na)

    # ── Weather particles (drawn on top of everything) ────────────────────────
    draw_particles(surface)

    # ── HUD ──────────────────────────────────────────────────────────────────
    font = pygame.font.SysFont("monospace", 17)
    mode_name = WEATHER_MODES[weather_index].upper()
    time_label = "NIGHT" if na > 0.5 else ("SUNSET" if na > 0.1 else "DAY")
    hud_bg = pygame.Surface((WIN_W, 30), pygame.SRCALPHA)
    hud_bg.fill((0, 0, 0, 120))
    surface.blit(hud_bg, (0, 0))
    txt = (f"Speed:{speed:.3f}  [S]Stop [R]Run  LClick:faster RClick:slower  "
           f"[N]Weather:{mode_name}   Time:{time_label}")
    surface.blit(font.render(txt, True, (220, 230, 255)), (8, 7))


# ─── Main loop ───────────────────────────────────────────────────────────────
def main():
    global moveC, moveB1, moveB2, speed
    global last_cloud, last_b1, last_b2
    global day_t, weather_index, particles

    pygame.init()
    screen = pygame.display.set_mode((WIN_W, WIN_H))
    pygame.display.set_caption(" Village Scenery — Enhanced ")
    clock = pygame.time.Clock()

    now = last_cloud = last_b1 = last_b2 = pygame.time.get_ticks()
    start_time = now

    init_particles()

    running = True
    while running:
        now = pygame.time.get_ticks()

        # ── Day/Night progress ────────────────────────────────────────────────
        elapsed = (now - start_time) % DAY_DURATION
        day_t   = elapsed / DAY_DURATION   # 0→1 over one full cycle

        # ── Events ───────────────────────────────────────────────────────────
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_s:
                    speed = 0.0
                elif event.key == pygame.K_r:
                    speed = 0.02
                elif event.key == pygame.K_n:
                    weather_index = (weather_index + 1) % len(WEATHER_MODES)
                    init_particles()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    speed += 0.05
                elif event.button == 3:
                    speed -= 0.05

        # ── Timers ───────────────────────────────────────────────────────────
        if now - last_cloud >= TIMER_MS:
            last_cloud = now
            moveC += 0.15
            if moveC > 36:
                moveC = -38

        if now - last_b1 >= TIMER_MS:
            last_b1  = now
            moveB1  += speed
            if moveB1 > 38:
                moveB1 = -38

        if now - last_b2 >= TIMER_MS:
            last_b2  = now
            moveB2  -= 0.13
            if moveB2 < -36:
                moveB2 = 38

        update_particles()

        # ── Draw ─────────────────────────────────────────────────────────────
        draw_scene(screen, moveC, moveB1, moveB2, day_t)
        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()