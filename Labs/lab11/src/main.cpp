#include <iostream>
#include "Image.h"

int main(int argc, char* argv[]) {
  if (argc < 2) {
    std::cout << "Usage: ./build/bin/ImageToText <input image>" << std::endl;
    std::cout << "Example: ./build/bin/ImageToText data/dog.png" << std::endl;

    return 1;
  }

  std::string input = argv[1];

  Image image(input);

  /* # Source - https://stackoverflow.com/a/74186686
     # Posted by chungaloider
     # Retrieved 2026-12-04, License - CC BY-SA 4.0 */
  std::string scale = ".-':_,^=;><+!rc*/z?sLTv)J7(|Fi{C}fI31tlu[neoZ5Yxjya]2ESwqkP6h9d4VpOGbUAKXHm8RD#$Bg0MNWQ%&@";

  for (int y = 0; y < image.getHeight(); y++) {
    for (int x = 0; x < image.getWidth(); x++) {
      Color color = image.getPixel(x, y);
      
      //std::cout << color.getLuminance() << " ";
      float val = 1.0f*color.getLuminance()/255;
      if (y % 1 == 0 && x % 1 == 0) {
        std::cout << scale[(scale.size()-1)-(scale.size()-1)*val];
      }
    }


    if (y % 1 == 0) {
      std::cout << std::endl;
    }
  }

  return 0;
}
