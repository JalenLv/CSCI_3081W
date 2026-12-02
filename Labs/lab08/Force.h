#ifndef FORCE_H_
#define FORCE_H_

#include "Particle.h"

class Force {
public:
    virtual ~Force() {}
    virtual void addAcceleration(float& ax, float& ay) = 0;
};

class Gravity : public Force {
public:
    Gravity(float gravity) : gravity(gravity) {}
    virtual void addAcceleration(float& ax, float& ay) {
        ay += gravity;
    }
private:
    float gravity;
};

#endif