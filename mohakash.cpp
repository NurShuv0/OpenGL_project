// #include <GL/glut.h>
#include <GL/freeglut.h>
#include <vector>
#include <cmath>
#include <cstdlib>

struct Particle {
    float x, y, brightness, speed;
};

std::vector<Particle> stars, fireflies;
float meteorX = -1.0f, meteorY = 1.0f;

void init() {
    glClearColor(0.01f, 0.01f, 0.05f, 1.0f); // Very dark blue night
    // Initialize 100 stars and 50 fireflies with random positions
    for(int i=0; i<100; i++) 
        stars.push_back({(rand()%200)/100.0f-1, (rand()%100)/100.0f, (rand()%100)/100.0f, 0});
    for(int i=0; i<50; i++) 
        fireflies.push_back({(rand()%200)/100.0f-1, (rand()%100)/100.0f-0.5f, 1.0f, 0.01f});
}

void drawScene() {
    glClear(GL_COLOR_BUFFER_BIT);

    // 1. Draw Twinkling Stars
    glPointSize(2.0);
    glBegin(GL_POINTS);
    for(auto &s : stars) {
        float twinkle = (sin(glutGet(GLUT_ELAPSED_TIME) * 0.005f + s.x * 10) + 1) / 2;
        glColor3f(twinkle, twinkle, twinkle);
        glVertex2f(s.x, s.y);
    }
    glEnd();

    // 2. Draw Meteor
    glColor3f(1.0, 1.0, 0.8);
    glBegin(GL_LINES);
    glVertex2f(meteorX, meteorY);
    glVertex2f(meteorX - 0.1f, meteorY + 0.1f);
    glEnd();
    meteorX += 0.02f; meteorY -= 0.02f;
    if(meteorX > 1.0) { meteorX = -1.5f; meteorY = 1.2f; }

    // 3. Draw Road (Gray Quad)
    glColor3f(0.1f, 0.1f, 0.1f);
    glBegin(GL_QUADS);
    glVertex2f(-1.0, -0.8); glVertex2f(1.0, -0.8);
    glVertex2f(0.8, -1.0); glVertex2f(-0.8, -1.0);
    glEnd();

    // 4. Draw Fireflies (Moving yellow points)
    glPointSize(3.0);
    glBegin(GL_POINTS);
    for(auto &f : fireflies) {
        f.x += (rand()%10 - 5)/500.0f; // Random jitter
        f.y += (rand()%10 - 5)/500.0f;
        glColor3f(0.8f, 0.8f, 0.0f); // Yellow glow
        glVertex2f(f.x, f.y);
    }
    glEnd();

    glutSwapBuffers();
}

void timer(int) {
    glutPostRedisplay();
    glutTimerFunc(16, timer, 0); // ~60 FPS
}

int main(int argc, char** argv) {
    glutInit(&argc, argv);
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB);
    glutInitWindowSize(800, 600);
    glutCreateWindow("Night Forest OpenGL");
    init();
    glutDisplayFunc(drawScene);
    glutTimerFunc(0, timer, 0);
    glutMainLoop();
    return 0;
}