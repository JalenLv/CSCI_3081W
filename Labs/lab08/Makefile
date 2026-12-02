build/particles: build/main.o build/ParticleSystem.o build/Obstacle.o
	mkdir -p build
	g++ build/main.o build/ParticleSystem.o build/Obstacle.o -lncurses -o build/particles

build/main.o: main.cpp ParticleSystem.h  Particle.h Obstacle.h Force.h
	mkdir -p build
	g++ -g -c main.cpp -o build/main.o

build/ParticleSystem.o: ParticleSystem.cpp ParticleSystem.h Particle.h Obstacle.h Force.h
	mkdir -p build
	g++ -g -c ParticleSystem.cpp -o build/ParticleSystem.o

build/Obstacle.o: Obstacle.cpp Obstacle.h Particle.h
	mkdir -p build
	g++ -g -c Obstacle.cpp -o build/Obstacle.o

clean:
	rm -rf build