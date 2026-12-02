#ifndef IMAGE_H_
#define IMAGE_H_

#include <string>
using namespace std;

class Color {
public:
    Color(float r, float g, float b, float a);

    float red() const;
    float green() const;
    float blue() const;
    float alpha() const;

    float getLuminance() const;
    Color clamp(float min, float max) const;
    Color opaque() const;

    Color m_sqrt() const;
    Color m_atan2(Color c) const;

    Color operator*(float f) const;
    Color operator/(float f) const;
    Color operator*(Color c) const;
    Color operator+(Color c) const;
    Color operator+(float f) const;

private:
    float r,g,b,a;
};

class Image {
public:
    // constructors
    Image();
    Image(string filename);
    Image(int width, int height);
    Image(const Image& image);
    ~Image();

    // methods
    int getWidth() const;
    int getHeight() const;
    void SaveAs(string filename) const;

    Color getPixel(int x, int y) const;
    void setPixel(int x, int y, Color color);

    void hypot(const Image& imageY, Image& result) const; // calculates sqrt(x^2 + y^2) between each pixel in the two images and returns an image of the results
    void m_atan2(const Image& image, Image& result) const;
//    void intensity(Image& result) const;
    void normalize();

    // operators
    void operator=(const Image &image);
    Image operator*(float val) const;

private:
    int width;
    int height;
    unsigned char* pixels;
};


#endif // IMAGE_H_
