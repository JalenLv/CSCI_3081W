#ifndef OBSTACLE_H_
#define OBSTACLE_H_

#include "Particle.h"

class Obstacle {
public:
    Obstacle(float x, float y, int size) : x(x), y(y), size(size) {
        create();
    }

    virtual ~Obstacle() { delete[] array; }
    // virtual ~Obstacle() {}
    
    void handleCollision(Particle& particle);
    int getSize() { return size; }
    char& getCharAt(int x, int y) { return array[y*size + x]; }
    void getPos(float& x, float& y);

protected:
    virtual void create();

private:
    char* array;
    int size;
    float x, y;
};

#endif
