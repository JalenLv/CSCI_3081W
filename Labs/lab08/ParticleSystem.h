#ifndef PARTICLE_SYSTEM_H_
#define PARTICLE_SYSTEM_H_

#include "Particle.h"
#include "Obstacle.h"
#include "Force.h"

#define MAX_FORCES 10
#define MAX_OBS 100

class ParticleSystem {
public: 
    ParticleSystem(int maxX, int maxY) : particles(nullptr), numParticles(0), numForces(0), numObs(0), maxX(maxX), maxY(maxY), speed(5.0) {}
    // Don't allow copy constructor or assignment operator (Big 3)
    ParticleSystem(const ParticleSystem& system) = delete;
    void operator=(const ParticleSystem& system) = delete;

    void addParticles(int num, float x, float y, char ch);
    const Particle& getParticle(int i) { return particles[i]; }
    int size() { return numParticles; }
    void addForce(Force* force);
    void addObstacle(Obstacle* obs);
    void integrate(float dt);
    Obstacle** getObstacles() { return obstacles; }
    int getNumbObstacles() { return numObs; }

private:
    Particle* particles;
    Force* forces[MAX_FORCES];
    int numParticles;
    Obstacle* obstacles[MAX_OBS];
    int numForces;
    int numObs;
    int maxX;
    int maxY;
    float speed;
};

#endif