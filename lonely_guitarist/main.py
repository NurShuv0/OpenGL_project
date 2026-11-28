"""
Lonely Riverside Guitarist - a 2D OpenGL animation.

Run with:   python main.py

This file only deals with GLUT: creating the window, the callbacks and the
main loop. All drawing lives in the scene package.
"""

import os
import sys
import time

import OpenGL

import config

# Must be set before OpenGL.GL is imported anywhere
OpenGL.ERROR_CHECKING = config.GL_ERROR_CHECKING

from OpenGL.GL import (                                          # noqa: E402
    GL_BLEND, GL_COLOR_BUFFER_BIT, GL_LINE_SMOOTH, GL_MODELVIEW,
    GL_PROJECTION, glBlendFunc, glClear, glClearColor, glEnable,
    glLoadIdentity, glMatrixMode, glPopMatrix, glPushMatrix, glRasterPos2f,
    glViewport, GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA, GL_COMPILE,
    glCallList, glEndList, glGenLists, glNewList,
)
from OpenGL.GLU import gluOrtho2D                                # noqa: E402
from OpenGL import GLUT                                          # noqa: E402

import primitives as prim                                        # noqa: E402
from scene.boats import Boats                                  # noqa: E402
from scene.boy import Boy                                        # noqa: E402
from scene.girl import Girl                                      # noqa: E402
from scene.effects import (                                      # noqa: E402
    FallingLeaves, Fireflies, Hearts, MusicNotes, Rain,
)
from scene.landscape import (                                    # noqa: E402
    Grass, Ground, Mountains, Rock, Trees,
)
from scene.river import River                                    # noqa: E402
from scene.sky import Clouds, Environment, Moon, Sky, Stars      # noqa: E402


class Animation:
    """Owns the scene objects and the pause / speed settings."""

    def __init__(self):
        self.paused = False
        self.speed = config.SPEED_DEFAULT
        self.viewport = (0, 0, config.WINDOW_WIDTH, config.WINDOW_HEIGHT)
        self.last_time = None
        self.help_list = None       # cached drawing commands of the help box
        self.help_key = None

        env = self.env = Environment()
        sky = Sky(env)
        moon = Moon(env, sky)
        river = River(env, moon)
        trees = Trees(env)
        notes = MusicNotes()
        self.hearts = Hearts()
        self.boy = Boy(env, notes)
        self.girl = Girl(env, self.boy)

        # The list order is the drawing order: back to front.
        self.objects = [
            env,                                    # state only
            sky,
            Stars(env),
            moon,
            Clouds(env, sky),
            Mountains(env),
            river,
            Boats(env, river),
            Ground(env),
            Grass(env, config.GRASS_BACK_COUNT, y_range=(-3, 40),
                  height_range=(9, 20), seed=2, on_bank_edge=True),
            trees,
            Rock(env),
            self.girl,
            self.boy,
            Grass(env, config.GRASS_FRONT_COUNT, y_range=(2, 48),
                  height_range=(16, 34), seed=8),
            FallingLeaves(env, trees, river),
            notes,
            self.hearts,
            Rain(env, river),
            Fireflies(env),
        ]

    # -- simulation ----------------------------------------------------------
    def update(self, dt):
        for obj in self.objects:
            obj.update(dt)

    def tick(self):
        """Measure the real time since the last frame and advance the scene."""
        now = time.perf_counter()
        elapsed = 0.0 if self.last_time is None else now - self.last_time
        self.last_time = now
        if not self.paused:
            # Delta time: motion depends on seconds passed, not on frame count
            self.update(min(elapsed, config.MAX_FRAME_DT) * self.speed)

    # -- rendering -------------------------------------------------------------
    def render(self):
        glClear(GL_COLOR_BUFFER_BIT)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        for obj in self.objects:
            obj.draw()
        self._draw_help()

    def _draw_help(self):
        status = "State: " + self.boy.state
        settings = "Speed: {:.2f}x{}{}".format(
            self.speed,
            "   RAIN" if self.env.raining else "",
            "   PAUSED" if self.paused else "")
        lines = config.HELP_LINES + ("", status, settings)

        # The help box is positioned in window pixels, so that it stays in the
        # corner at the same readable size however the window is resized.
        _, _, width, height = self.viewport

        # Bitmap text is drawn one character at a time, so we record it in a
        # display list and only rebuild the list when the text changes.
        key = (lines, width, height)
        if key != self.help_key:
            if self.help_list is None:
                self.help_list = glGenLists(1)
            glNewList(self.help_list, GL_COMPILE)
            self._record_help(lines, height)
            glEndList()
            self.help_key = key

        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        gluOrtho2D(0, width, 0, height)
        glMatrixMode(GL_MODELVIEW)

        glCallList(self.help_list)

        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)

    @staticmethod
    def _record_help(lines, height):
        margin = config.HUD_MARGIN
        line_height = config.HUD_LINE_HEIGHT
        panel_bottom = height - margin - line_height * len(lines) - 10
        prim.color(config.HUD_PANEL_COLOR, config.HUD_PANEL_ALPHA)
        prim.quad(margin, panel_bottom,
                  margin + config.HUD_PANEL_WIDTH, height - margin)

        prim.color(config.HUD_TEXT_COLOR)
        y = height - margin - line_height
        for line in lines:
            glRasterPos2f(margin + 10, y)
            for char in line:
                GLUT.glutBitmapCharacter(GLUT.GLUT_BITMAP_8_BY_13, ord(char))
            y -= line_height

    # -- window events ---------------------------------------------------------
    def resize(self, width, height):
        """Keep the 16:9 picture undistorted (black bars if necessary)."""
        width, height = max(1, width), max(1, height)
        scale = min(width / config.WINDOW_WIDTH, height / config.WINDOW_HEIGHT)
        view_w = int(config.WINDOW_WIDTH * scale)
        view_h = int(config.WINDOW_HEIGHT * scale)
        self.viewport = ((width - view_w) // 2, (height - view_h) // 2,
                         view_w, view_h)
        glViewport(*self.viewport)
        prim.set_pixel_scale(scale)

        # 2D orthographic projection: world units map straight to the screen
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluOrtho2D(0, config.WINDOW_WIDTH, 0, config.WINDOW_HEIGHT)
        glMatrixMode(GL_MODELVIEW)

    def handle_key(self, key):
        """Returns False when the program should quit."""
        if key == b"\x1b":                                   # ESC
            return False
        if key == b" ":
            self.paused = not self.paused
        elif key in (b"h", b"H"):
            self.hearts.burst(*self.girl.between_heads())
        elif key in (b"n", b"N"):
            self.env.toggle_night()
            self.update(0.0)            # refresh positions even while paused
        elif key in (b"r", b"R"):
            self.env.toggle_rain()
        elif key in (b"+", b"="):
            self.speed = min(config.SPEED_MAX, self.speed + config.SPEED_STEP)
        elif key in (b"-", b"_"):
            self.speed = max(config.SPEED_MIN, self.speed - config.SPEED_STEP)
        return True


def init_gl():
    glClearColor(0.0, 0.0, 0.0, 1.0)
    # Blending is needed for glows, fades and transparency
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glEnable(GL_LINE_SMOOTH)


def create_window():
    """Initialise GLUT and open the window."""
    try:
        GLUT.glutInit(sys.argv)
    except Exception as error:
        sys.exit("Could not initialise GLUT: {}\n"
                 "Install freeglut (see the Windows notes in README.md)."
                 .format(error))

    GLUT.glutInitDisplayMode(
        GLUT.GLUT_DOUBLE | GLUT.GLUT_RGBA | GLUT.GLUT_MULTISAMPLE)
    GLUT.glutInitWindowSize(config.WINDOW_WIDTH, config.WINDOW_HEIGHT)
    screen_w = GLUT.glutGet(GLUT.GLUT_SCREEN_WIDTH)
    screen_h = GLUT.glutGet(GLUT.GLUT_SCREEN_HEIGHT)
    GLUT.glutInitWindowPosition(
        max(0, (screen_w - config.WINDOW_WIDTH) // 2),
        max(0, (screen_h - config.WINDOW_HEIGHT) // 2))
    GLUT.glutCreateWindow(config.WINDOW_TITLE)

    # freeglut only: make closing the window end glutMainLoop cleanly
    if bool(GLUT.glutSetOption):
        GLUT.glutSetOption(GLUT.GLUT_ACTION_ON_WINDOW_CLOSE,
                           GLUT.GLUT_ACTION_GLUTMAINLOOP_RETURNS)
    init_gl()


def main():
    create_window()
    animation = Animation()

    def display():
        animation.render()
        GLUT.glutSwapBuffers()      # double buffering: no flicker

    def timer(_value):
        # Ask for the next tick first, so drawing time does not add to the gap
        GLUT.glutTimerFunc(config.FRAME_MS, timer, 0)
        animation.tick()
        GLUT.glutPostRedisplay()

    def keyboard(key, _x, _y):
        if not animation.handle_key(key):
            if bool(GLUT.glutLeaveMainLoop):
                GLUT.glutLeaveMainLoop()
            else:
                os._exit(0)         # classic GLUT cannot leave its main loop

    GLUT.glutDisplayFunc(display)
    GLUT.glutReshapeFunc(animation.resize)
    GLUT.glutKeyboardFunc(keyboard)
    GLUT.glutTimerFunc(config.FRAME_MS, timer, 0)
    GLUT.glutMainLoop()


if __name__ == "__main__":
    main()
