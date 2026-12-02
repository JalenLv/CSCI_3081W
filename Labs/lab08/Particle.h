#ifndef PARTICLE_H_
#define PARTICLE_H_

struct Particle {
    float position[2];
    float velocity[2];
    char ch;
    int color;
    float duration;
    float origin[2];

    Particle() {
        position[0] = 0.0f; 
        position[1] = 0.0f;
        origin[0] = 0.0f;
        origin[1] = 0.0f;
        velocity[0] = 0.0f;
        velocity[1] = 0.0f;
        ch = 'x';
        color = 1;
        duration = 0.0;
    }
};

#endif