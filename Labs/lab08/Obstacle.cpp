#include "Obstacle.h"

#include <stdlib.h>
#include <iostream>
#include <cmath>

void Obstacle::handleCollision(Particle& particle) {
    float n[2];
    n[0] = particle.position[0] - x;
    n[1] = particle.position[1] - y;
    float dist = std::sqrt(std::pow(n[0], 2.0) + std::pow(n[1], 2.0));
    n[0] /= dist;
    n[1] /= dist;
    if (dist <= 1.0f*size/2.0) {
        particle.position[0] = x + n[0]*size/2.0;
        particle.position[1] = y + n[1]*size/2.0;

        float r[2];
        float ddn = particle.velocity[0]*n[0] + particle.velocity[1]*n[1];
        r[0] = particle.velocity[0] - 2.0*ddn*n[0];
        r[1] = particle.velocity[1] - 2.0*ddn*n[1];
        particle.velocity[0] = r[0]*0.8;
        particle.velocity[1] = r[1]*0.8;
    }

}

void Obstacle::getPos(float& x, float& y) {
    x = this->x;
    y = this->y;
}

void Obstacle::create() {
    array = new char[size*size];
    for (int a = 0; a < size; a++) {
        for (int b = 0; b < size; b++) {
            char& c = getCharAt(a, b);
            float half = 1.0f*size/2.0;
            float dist = std::sqrt(std::pow(1.0f*a + 0.5 - half, 2.0) + std::pow(1.0f*b + 0.5 - half, 2.0));
            if (dist >= half) {
                c = ' ';
            }
            else {
                c = '+';
            }
        }
    }
}