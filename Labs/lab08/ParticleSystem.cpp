#include "ParticleSystem.h" 

#include <stdlib.h>
#include <iostream>
#include <cmath>

void ParticleSystem::addParticles(int num, float x, float y, char ch) {
    Particle* newParticles = new Particle[numParticles + num];
    for (int i = 0; i < numParticles; i++) {
        newParticles[i] = particles[i];
    }
    delete particles;

    particles = newParticles;

    int color = rand() % 4 + 1;

    for (int i = numParticles; i < numParticles + num; i++) {
        particles[i].origin[0] = x;
        particles[i].origin[1] = y;
        particles[i].position[0] = x;
        particles[i].position[1] = y;
        particles[i].velocity[0] = speed*((rand() % 1000)/1000.0 - 0.5);
        particles[i].velocity[1] = speed*((rand() % 1000)/1000.0 - 0.5);
        particles[i].color = color;
        particles[i].ch = ch;
    }

    numParticles += num;
}

void ParticleSystem::addForce(Force* force) {
    if (numForces < MAX_FORCES) {
        forces[numForces] = force;
        numForces++;
    }
}

void ParticleSystem::addObstacle(Obstacle* obs) {
    if (numObs < MAX_OBS) {
        obstacles[numObs] = obs;
        numObs++;
    } else {
        delete obs;
    }
}

void ParticleSystem::integrate(float dt) {
    float a[2] = {0.0f, 0.0f};
    for (int i = 0; i < numForces; i++) {
        forces[i]->addAcceleration(a[0], a[1]);
    }

    for (int p = 0; p < numParticles; p++) {
        for (int i = 0; i < 2; i++) {
            particles[p].velocity[i] = particles[p].velocity[i] + a[i]*dt;
            particles[p].position[i] = particles[p].position[i] + particles[p].velocity[i]*dt;

            if (particles[p].position[1] > maxY-1) {
                particles[p].position[1] = maxY-1;
                particles[p].velocity[0] *= 0.75f;
                particles[p].velocity[1] *= -0.75f;
                if (particles[p].duration > rand() % 500) {
                    particles[p].position[0] = particles[p].origin[0];
                    particles[p].position[1] = particles[p].origin[1];
                    particles[p].velocity[0] = speed*((rand() % 1000)/1000.0 - 0.5);
                    particles[p].velocity[1] = speed*((rand() % 1000)/1000.0 - 0.5);
                    particles[p].duration = 0.0;
                }
            }
        }

        for (int i = 0; i < numObs; i++) {
            obstacles[i]->handleCollision(particles[p]);
        }

        particles[p].duration += dt;

    }

}
