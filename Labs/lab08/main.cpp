#include <ncurses.h>
#include <stdlib.h>
#include <time.h>
#include "ParticleSystem.h"

#define MAX_RAIN 1

void init_colors() {
    start_color();
    init_pair(1, COLOR_GREEN, COLOR_BLACK);
    init_pair(2, COLOR_CYAN, COLOR_BLACK);
    init_pair(3, COLOR_MAGENTA, COLOR_BLACK);
    init_pair(4, COLOR_YELLOW, COLOR_BLACK);
}

void drawObstacle(Obstacle obs) {
    float x, y;
    obs.getPos(x, y);
    for (int a = 0; a < obs.getSize(); a++) {
        for (int b = 0; b < obs.getSize(); b++) {
            char c = obs.getCharAt(a, b);
            if (c != ' ') {
                attron(COLOR_PAIR(1));
                mvaddch((int)y + b - obs.getSize()/2, (int)x + a - obs.getSize()/2, c);
                attroff(COLOR_PAIR(1));
            }
        }
    }
}

int main() {
    initscr();
    cbreak();
    noecho();
    curs_set(0);
    keypad(stdscr, TRUE);
    nodelay(stdscr, TRUE);

    // Enables keypad mode. This makes (at least for me) mouse events getting
    // reported as KEY_MOUSE, instead as of random letters.
    keypad(stdscr, TRUE);

    // Don't mask any mouse events
    mousemask(ALL_MOUSE_EVENTS | REPORT_MOUSE_POSITION, NULL);

    printf("\033[?1003h\n");

    int max_x, max_y;
    getmaxyx(stdscr, max_y, max_x);
    int mouse_x = max_x/2, mouse_y = max_y/2;
    init_colors();

    srand(time(NULL));

    ParticleSystem particleSystem(max_x, max_y);
    particleSystem.addForce(new Gravity(0.5f));

    while (1) {
        int ch = getch();

        if (ch == 'q') {
            break;
        }

        if (ch == KEY_MOUSE) {
            MEVENT event;
            if (getmouse(&event) == OK) {
                mouse_x = event.x;
                mouse_y = event.y;
            }
        }
        // If keys 1-9 are pressed, create an obstacle
        else if (ch >= 49 && ch <=57) {
            Obstacle* obs = new Obstacle(mouse_x, mouse_y, (((int)ch)-48)*2);
            particleSystem.addObstacle(obs);
            drawObstacle(*obs);
        }
        // If any other character is typed, add particles.
        else if (ch > 32 && ch < 126) {
            if (mouse_x < 0 || mouse_x > max_x || mouse_y < 0 || mouse_y > max_y) {
                mouse_x = max_x/2;
                mouse_y = max_y/2;
            }
            particleSystem.addParticles(20, mouse_x, mouse_y, ch);
        }

        // Erase last frame of particles
        for (int i = 0; i < particleSystem.size(); i++) {
            const Particle& particle = particleSystem.getParticle(i);
            attron(COLOR_PAIR(particle.color));
            mvaddch((int)particle.position[1], (int)particle.position[0], ' ');
            attroff(COLOR_PAIR(particle.color));
        }

        // Integrate physics system
        particleSystem.integrate(0.5f);

        // Draw particles
        for (int i = 0; i < particleSystem.size(); i++) {
            const Particle& particle = particleSystem.getParticle(i);
            attron(COLOR_PAIR(particle.color));
            mvaddch((int)particle.position[1], (int)particle.position[0], particle.ch);
            attroff(COLOR_PAIR(particle.color));
        }
  
        // Draw obstacles
        Obstacle** obstacles = particleSystem.getObstacles();
        for (int i = 0; i < particleSystem.getNumbObstacles(); i++) {
            drawObstacle(*(obstacles[i]));
        }

        // Refresh the screen
        refresh();
        napms(50);
    }

    endwin();
    return 0;
}
