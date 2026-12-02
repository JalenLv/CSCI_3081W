#include "image.h"

#include <algorithm>

#define STB_IMAGE_IMPLEMENTATION
#include "stb_image.h"

#define STBI_MSC_SECURE_CRT
#define STB_IMAGE_WRITE_IMPLEMENTATION
#include "stb_image_write.h"

#include <iostream>

Color::Color(float r, float g, float b, float a) : r(r), g(g), b(b), a(a) {
}

float Color::red() const { return r; }

float Color::green() const { return g; }

float Color::blue() const { return b; }

float Color::alpha() const { return a; }

float Color::getLuminance() const { return 0.2126*r + 0.7152*g + 0.0722*b; }

Color Color::clamp(float min, float max) const {
        float nr = abs(r), ng = abs(g), nb = abs(b), na = abs(a);
        if (nr < min) { nr = min; }
        if (ng < min) { ng = min; }
        if (nb < min) { nb = min; }
        if (na < min) { na = min; }

        if (nr > max) { nr = max; }
        if (ng > max) { ng = max; }
        if (nb > max) { nb = max; }
        if (na > max) { na = max; }
        return Color(nr, ng, nb, na);
}

Color Color::opaque() const { return Color(r, g, b, 1); }

Color Color::operator*(float f) const { return Color(f*r, f*g, f*b, f*a); }

Color Color::operator*(Color c) const { return Color(c.r*r, c.g*g, c.b*b, c.a*a); }

Color Color::operator/(float f) const { return Color(r/f, g/f, b/f, a/f); }

Color Color::operator+(Color c) const { return Color(r + c.r, g + c.g, b + c.b, a + c.a); }

Color Color::operator+(float f) const { return Color(r + f, g + f, b + f, a + f); }

Color Color::m_sqrt() const { return Color(sqrt(r), sqrt(g), sqrt(b), sqrt(a)); }

Color Color::m_atan2(Color c) const {
    return Color(atan2(r, c.r), atan2(g, c.g), atan2(b, c.b), atan2(a, c.a));
}


Image::Image() : width(0), height(0), pixels(NULL) {
}

Image::Image(string filename) {
    int c;

	unsigned char *data = stbi_load(filename.c_str(), &width, &height, &c, STBI_rgb_alpha);

    c = 4;



	pixels = new unsigned char[width*height*c];
	std::copy(data, data + width*height*c, pixels);
	stbi_image_free(data);

}

Image::Image(int width, int height) : width(width), height(height) {
    pixels = new unsigned char[width*height*4];
}

Image::Image(const Image& image) : pixels(NULL) {
    *this = image;
}

void Image::operator=(const Image &image) {
    if (pixels) {
        delete[] pixels;
    }
    width = image.width;
    height = image.height;
    pixels = new unsigned char[width*height*4];
    std::copy(image.pixels, image.pixels+width*height*4, pixels);
}

Image Image::operator*(float val) const {
    Image result;
    result = *this;
    for (int i = 0; i < this->width; ++i){
        for (int j = 0; j < this->height; ++j){
            result.setPixel(i,j, this->getPixel(i,j) * val);
        }
    }
    return result;
}

Image::~Image() {
    delete[] pixels;
}

int Image::getWidth() const {
    return width;
}

int Image::getHeight() const {
    return height;
}

Color Image::getPixel(int x, int y) const {

    if (x < 0) { x = 0; }
    if (x >= width) { x = width - 1; }
    if (y < 0) { y = 0; }
    if (y >= height) { y = height - 1; }

    unsigned char* pixel = &pixels[(x + width*y)*4];
    Color c(
            1.0* pixel[0] / 255.0, // red
            1.0* pixel[1] / 255.0, // green
            1.0* pixel[2] / 255.0, // blue
            1.0* pixel[3] / 255.0 // alpha);
         );
    return c;
}

void Image::setPixel(int x, int y, Color color) {
    unsigned char* pixel = &pixels[(x + width*y)*4];
    pixel[0] = color.red()*255.0;
    pixel[1] = color.green()*255.0;
    pixel[2] = color.blue()*255.0;
    pixel[3] = color.alpha()*255.0;
}

void Image::hypot(const Image& imageY, Image& result) const {
    result = imageY;

    for (int i = 0; i < width; ++i){
        for (int j = 0; j < height; ++j){

            Color hypot = (this->getPixel(i,j) * this->getPixel(i,j) + imageY.getPixel(i,j) * imageY.getPixel(i,j));
            hypot = hypot.m_sqrt();
            hypot = hypot.opaque();
            result.setPixel(i, j, hypot.clamp(0,1));
        }
    }
}

void Image::m_atan2(const Image& image, Image& result) const {
    result = image;
    for (int i = 0; i < image.getWidth(); ++i){
        for (int j = 0; j < image.getHeight(); ++j){
            Color p = this->getPixel(i,j);
            Color newColor = (p.m_atan2(image.getPixel(i,j)) / (M_PI)).opaque(); // should only ever reach a max of 1/2 pi, so we scale it accordingly
            result.setPixel(i,j, (newColor));

        }
    }
}

void Image::normalize(){
    float maxR = 0;
    float maxG = 0;
    float maxB = 0;
    float maxA = 0;
    for (int i = 0; i < width; ++i){
        for (int j = 0; j < height; ++j){
            float thisMaxR = this->getPixel(i,j).red();
            float thisMaxG = this->getPixel(i,j).green();
            float thisMaxB = this->getPixel(i,j).blue();
            float thisMaxA = this->getPixel(i,j).alpha();
            if (thisMaxR > maxR){
                maxR = thisMaxR;
            }
            if (thisMaxG > maxG){
                maxG = thisMaxG;
            }
            if (thisMaxB > maxB){
                maxB = thisMaxB;
            }
            if (thisMaxA > maxA){
                maxA = thisMaxA;
            }
        }
    }
    for (int i = 0; i < width; ++i){
        for (int j = 0; j < height; ++j){
            Color current = this->getPixel(i,j);
            this->setPixel(i,j, Color(current.red() / maxR, current.green() / maxG, current.blue() / maxB, current.alpha() / maxA));
        }
    }
}

void Image::SaveAs(string filename) const {
    stbi_write_png(filename.c_str(), width, height, 4, pixels, width*4);
}

