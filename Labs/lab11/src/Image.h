#ifndef IMAGE_H_
#define IMAGE_H_

#include "Color.h"
#include <string>


/**
 * @brief RGBA image
 */
class Image {
public:
  // constructors
  /**
   * @brief Empty image
   */
  Image();
  /**
   * @brief Decode from memory
   *
   * @param buffer Encoded bytes
   * @param len Byte count
   */
  Image(const unsigned char* buffer, int len);
  /**
   * @brief Load from file
   *
   * @param filename File path
   */
  Image(const std::string &filename);
  /**
   * @brief Blank image of a given size
   *
   * @param width Width
   * @param height Height
   */
  Image(int width, int height);
  /**
   * @brief Copy constructor
   *
   * @param image Source image
   */
  Image(const Image &image);
  /**
   * @brief Free the pixels
   */
  ~Image();

  // methods
  /**
   * @brief Save as PNG
   *
   * @param filename File path
   */
  void saveAs(const std::string &filename) const;
  /**
   * @brief Get the width
   *
   * @return int Width
   */
  int getWidth() const;
  /**
   * @brief Get the height
   *
   * @return int Height
   */
  int getHeight() const;
  /**
   * @brief Get a pixel
   *
   * @param x Column
   * @param y Row
   * @return Color Pixel color
   */
  Color getPixel(int x, int y) const;
  /**
   * @brief Set a pixel
   *
   * @param x Column
   * @param y Row
   * @param color New color
   */
  void setPixel(int x, int y, const Color &color);
  /**
   * @brief Raw pixel data
   *
   * @return const unsigned char* RGBA bytes
   */
  const unsigned char *getData() const { return pixels; }
  /**
   * @brief Raw pixel data, writable
   *
   * @return unsigned char* RGBA bytes
   */
  unsigned char *getData() { return pixels; }
  /**
   * @brief Copy assignment
   *
   * @param image Source image
   */
  void operator=(const Image &image);

private:
  int width;
  int height;
  int components;
  unsigned char *pixels;
};


#endif // IMAGE_H_
