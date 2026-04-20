import pygame
import sys
import math

# Window dimensions
WIN_W, WIN_H = 1300, 700

# World coordinate range (from gluOrtho2D)
WORLD_X_MIN, WORLD_X_MAX = -12, 38
WORLD_Y_MIN, WORLD_Y_MAX = -19, 14

# Animation state
moveC = 0.0    # cloud x offset
moveB1 = 0.0   # boat1 x offset (left to right)
moveB2 = 0.0   # boat2 x offset (right to left)
speed = 0.02   # boat1 speed (mapped to pygame units per frame)

# Timing accumulators (milliseconds)
last_cloud = 0
last_b1 = 0
last_b2 = 0
TIMER_INTERVAL = 20  # ms


def world_to_screen(wx, wy):
    """Convert world coordinates to screen pixel coordinates."""
    sx = (wx - WORLD_X_MIN) / (WORLD_X_MAX - WORLD_X_MIN) * WIN_W
    sy = (1 - (wy - WORLD_Y_MIN) / (WORLD_Y_MAX - WORLD_Y_MIN)) * WIN_H
    return int(sx), int(sy)


def polygon(surface, color, world_points):
    """Draw a filled polygon from world-coordinate points."""
    screen_points = [world_to_screen(x, y) for x, y in world_points]
    if len(screen_points) >= 3:
        pygame.draw.polygon(surface, color, screen_points)


def circle(surface, color, wx, wy, world_radius):
    """Draw a filled circle at world coordinates with world-space radius."""
    sx, sy = world_to_screen(wx, wy)
    # Scale radius using x-axis ratio
    rx = world_radius / (WORLD_X_MAX - WORLD_X_MIN) * WIN_W
    ry = world_radius / (WORLD_Y_MAX - WORLD_Y_MIN) * WIN_H
    r = int((rx + ry) / 2)
    pygame.draw.ellipse(surface, color, (sx - r, sy - r, r * 2, r * 2))


def draw_cloud(surface, color, cx, cy, radius, tx, ty):
    """Draw a single cloud sphere translated by (tx, ty) in world coords."""
    circle(surface, color, cx + tx, cy + ty, radius)


def draw_scene(surface, moveC, moveB1, moveB2):
    surface.fill((255, 255, 255))

    # --- Sky ---
    polygon(surface, (112, 160, 228), [
        (38, 3), (38, 14), (-12, 14), (-12, 3)
    ])

    # --- Sun ---
    circle(surface, (255, 165, 0), 1.0, 7.0, 1.0)

    # --- Cloud 01 ---
    c_color = (255, 255, 255)
    for (cx, cy, r) in [
        (1.0, 6.0, 0.7), (1.0, 7.0, 0.7), (2.0, 7.0, 0.7),
        (2.0, 6.0, 0.7), (0.0, 6.5, 0.7), (3.0, 6.5, 0.7),
    ]:
        circle(surface, c_color, cx + moveC, cy, r)

    # --- Cloud 02 ---
    for (cx, cy, r) in [
        (15.0, 9.0, 0.8), (15.0, 8.0, 0.8), (16.0, 8.0, 0.8),
        (16.0, 9.0, 0.8), (14.0, 8.5, 0.8), (17.0, 8.5, 0.8),
    ]:
        circle(surface, c_color, cx + moveC, cy, r)

    # --- Cloud 03 ---
    for (cx, cy, r) in [
        (22.0, 8.0, 0.75), (22.0, 7.0, 0.75), (23.0, 8.0, 0.75),
        (23.0, 7.0, 0.75), (24.0, 7.5, 0.75), (21.0, 7.5, 0.75),
    ]:
        circle(surface, c_color, cx + moveC, cy, r)

    # --- Sea ---
    polygon(surface, (65, 105, 225), [
        (40, -19), (38, -11), (-12, -11), (-12, -19)
    ])

    # --- Ground ---
    polygon(surface, (25, 128, 0), [
        (90, -12.5), (38, -12), (38, 3), (-12, 3), (-12, -11)
    ])

    # ===================== HOUSES =====================

    # House 1 - Roof triangle
    polygon(surface, (162, 116, 36), [
        (-8, -2), (-6, 0), (-4, -2)
    ])
    # House 1 - Front wall
    polygon(surface, (214, 42, 50), [
        (-8.023, -5.184), (-8, -2), (-4, -2), (-3.999, -7.219)
    ])
    # House 1 - Door (green)
    polygon(surface, (19, 105, 51), [
        (-6.73, -5.67), (-6.76, -3.58), (-5.19, -3.58), (-5.19, -6.62)
    ])
    # House 1 - Roof extension
    polygon(surface, (124, 85, 17), [
        (-6, 0), (4, 0), (6, -2), (-4, -2)
    ])
    # House 1 - Side wall
    polygon(surface, (156, 9, 16), [
        (-4, -2), (5.22, -2), (5.26, -5.11), (-3.99, -7.22)
    ])
    # House 1 - Window (yellow)
    polygon(surface, (216, 215, 111), [
        (-0.39, -6.40), (-0.42, -3.62), (1.95, -3.58), (1.97, -5.86)
    ])
    # Window left frame
    polygon(surface, (19, 105, 51), [
        (-0.42, -3.62), (0.38, -4.38), (0.38, -5.53), (-0.39, -6.40)
    ])
    # Window right frame
    polygon(surface, (19, 105, 51), [
        (1.95, -3.58), (1.21, -4.38), (1.21, -5.46), (1.97, -5.86)
    ])

    # House 2 - Roof triangle
    polygon(surface, (0, 0, 0), [
        (8.09, -5.01), (10.96, -2.02), (14.10, -5.01)
    ])
    # House 2 - Walls
    polygon(surface, (145, 0, 12), [
        (9.15, -5.01), (9.14, -9.02), (12.85, -9.04), (12.84, -5.01)
    ])
    # House 2 - Door
    polygon(surface, (245, 10, 49), [
        (10.36, -6.79), (10.35, -8.91), (11.59, -8.99), (11.58, -6.79)
    ])

    # ===================== TREES =====================

    # Tree 1 - Leaves (quad-ish as polygon)
    polygon(surface, (22, 208, 70), [
        (14.88, -6.00), (20, 0), (24.98, -6.16),
        (21.05, -4.96), (19.09, -4.95)
    ])
    # Tree 1 - Trunk
    polygon(surface, (191, 158, 24), [
        (19.02, -6.06), (20.96, -6.09), (21, -10.08), (19.01, -10.08)
    ])

    # Tree 2 - Leaves
    polygon(surface, (17, 218, 45), [
        (27.02, -6.16), (30, 0), (32.93, -6)
    ])
    # Tree 2 - Trunk
    polygon(surface, (191, 158, 24), [
        (29.09, -6.10), (31.03, -6.05), (31.05, -10.03), (29.06, -9.97)
    ])

    # ===================== RAIL LINE =====================
    polygon(surface, (155, 29, 29), [
        (-12, 2), (38, 3), (37.98, 2.69), (-11.98, 1.71)
    ])
    polygon(surface, (155, 29, 29), [
        (-12.07, 0.72), (-12.07, 0.48), (38.02, 1.52), (38, 1.70)
    ])
    # Sleepers
    sleepers = [
        [(-8, 2.08), (-7.64, 2.08), (-7.63, 0.63), (-8, 0.62)],
        [(0.97, 2.31), (1.28, 2.27), (1.34, 0.76), (0.97, 0.75)],
        [(11.98, 2.48), (12.48, 2.49), (12.5, 1), (11.98, 0.98)],
        [(25.45, 2.75), (26.09, 2.76), (26.09, 1.27), (25.45, 1.26)],
        [(33.99, 2.92), (34.48, 2.93), (34.58, 1.45), (34.03, 1.44)],
        [(18.39, 2.69), (19.16, 2.62), (19.18, 1.13), (18.42, 1.11)],
    ]
    for s in sleepers:
        polygon(surface, (0, 0, 0), s)

    # ===================== BOAT 1 (left to right) =====================
    b1 = moveB1
    polygon(surface, (139, 69, 19), [
        (1.0 + b1, -14.0), (1.50 + b1, -13.0),
        (-2.0 + b1, -13.0), (-3.0 + b1, -14.0)
    ])
    polygon(surface, (0, 0, 0), [
        (2.0 + b1, -14.5), (2.0 + b1, -14.0),
        (-3.0 + b1, -14.0), (-3.0 + b1, -14.5)
    ])
    polygon(surface, (0, 0, 0), [
        (-3.0 + b1, -14.5), (-3.0 + b1, -14.0), (-4.5 + b1, -13.7)
    ])
    polygon(surface, (0, 0, 0), [
        (2.0 + b1, -14.5), (3.5 + b1, -13.7), (2.0 + b1, -14.0)
    ])
    polygon(surface, (0, 0, 0), [
        (2.0 + b1, -14.0), (1.5 + b1, -13.0), (1.0 + b1, -14.0)
    ])

    # ===================== BOAT 2 (right to left) =====================
    b2 = moveB2
    polygon(surface, (139, 69, 19), [
        (22.0 + b2, -17.5), (21.0 + b2, -16.5),
        (17.50 + b2, -16.5), (18.0 + b2, -17.5)
    ])
    polygon(surface, (0, 0, 0), [
        (22.0 + b2, -18.0), (22.0 + b2, -17.5),
        (17.0 + b2, -17.5), (17.0 + b2, -18.0)
    ])
    polygon(surface, (255, 99, 71), [
        (20.5 + b2, -16.5), (21.0 + b2, -14.5),
        (18.5 + b2, -14.5), (18.0 + b2, -16.5)
    ])
    polygon(surface, (139, 69, 19), [
        (19.8 + b2, -14.5), (19.8 + b2, -14.0),
        (19.7 + b2, -14.0), (19.7 + b2, -14.5)
    ])
    polygon(surface, (0, 0, 0), [
        (17.0 + b2, -18.0), (17.0 + b2, -17.5), (15.5 + b2, -17.2)
    ])
    polygon(surface, (0, 0, 0), [
        (22.0 + b2, -17.5), (22.0 + b2, -18.0), (23.5 + b2, -17.2)
    ])
    polygon(surface, (0, 0, 0), [
        (17.0 + b2, -17.5), (18.0 + b2, -17.5), (17.5 + b2, -16.5)
    ])

    # --- HUD: speed info ---
    font = pygame.font.SysFont("monospace", 18)
    info = font.render(
        f"Speed: {speed:.3f}  |  [S] Stop  [R] Run  |  Left-click: faster  Right-click: slower",
        True, (30, 30, 30)
    )
    surface.blit(info, (10, 10))


def main():
    global moveC, moveB1, moveB2, speed
    global last_cloud, last_b1, last_b2

    pygame.init()
    screen = pygame.display.set_mode((WIN_W, WIN_H))
    pygame.display.set_caption(" Village Scenery ")
    clock = pygame.time.Clock()

    last_cloud = pygame.time.get_ticks()
    last_b1 = last_cloud
    last_b2 = last_cloud

    running = True
    while running:
        now = pygame.time.get_ticks()

        # --- Events ---
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_s:
                    speed = 0.0
                elif event.key == pygame.K_r:
                    speed = 0.02

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:    # left click
                    speed += 0.05
                elif event.button == 3:  # right click
                    speed -= 0.05

        # --- Update cloud (every 20 ms, step 0.15 world units) ---
        if now - last_cloud >= TIMER_INTERVAL:
            last_cloud = now
            moveC += 0.15
            if moveC > 36:
                moveC = -38

        # --- Update boat 1 (every 20 ms) ---
        if now - last_b1 >= TIMER_INTERVAL:
            last_b1 = now
            moveB1 += speed
            if moveB1 > 38:
                moveB1 = -38

        # --- Update boat 2 (every 20 ms, step 0.13 world units) ---
        if now - last_b2 >= TIMER_INTERVAL:
            last_b2 = now
            moveB2 -= 0.13
            if moveB2 < -36:
                moveB2 = 38

        # --- Draw ---
        draw_scene(screen, moveC, moveB1, moveB2)
        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()