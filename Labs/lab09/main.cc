#include <iostream>
#include <map>
#include <vector>
#include <string>
#include <memory>
#include "image.h"

using namespace std;

/// Filter interface
class Filter {
public:
    virtual ~Filter();
    virtual void Apply(const Image& original, Image& filtered) = 0;
};

class SimpleFilter : public Filter {
    virtual void Apply(const Image& original, Image& filtered) = 0;
};

// Filter that copies one image to another.
class Identity : public SimpleFilter {
    virtual void Apply(const Image& original, Image& filtered) {
        filtered = original;
        for (int i = 0; i < original.getWidth(); ++i){
            for (int j = 0; j < original.getHeight(); ++j){
                Color p = original.getPixel(i, j);
                Color newP = Color(p.red(), p.green(), p.blue(), p.alpha());
                filtered.setPixel(i, j, newP);
            }
        }
    }
};

class Red : public SimpleFilter {
    virtual void Apply(const Image& original, Image& filtered) {
        filtered = original;
        for (int i = 0; i < original.getWidth(); ++i){
            for (int j = 0; j < original.getHeight(); ++j){
                Color p = original.getPixel(i, j);
                Color newP = Color(p.red(), 0, 0, p.alpha());
                filtered.setPixel(i, j, newP);
            }
        }
    }
};

class Greyscale : public SimpleFilter {
    virtual void Apply(const Image& original, Image& filtered) {
        filtered = original;
        for (int i = 0; i < original.getWidth(); ++i){
            for (int j = 0; j < original.getHeight(); ++j){
                Color p = original.getPixel(i, j);
                float L = p.getLuminance();
                Color newP = Color(L, L, L, 1);
                filtered.setPixel(i, j, newP);
            }
        }
    }
};

class Threshold : public SimpleFilter {
public:
    Threshold(float value) : SimpleFilter(), value(value) {}

    virtual void Apply(const Image& original, Image& filtered) {
        filtered = original;
        for (int i = 0; i < original.getWidth(); ++i){
            for (int j = 0; j < original.getHeight(); ++j){
                Color p = original.getPixel(i, j);
                if (p.getLuminance() < value) {
                    Color newP = Color(0, 0, 0, 1);
                    filtered.setPixel(i, j, newP);
                } else {
                    Color newP = Color(1, 1, 1, 1);
                    filtered.setPixel(i, j, newP);
                }
            }
        }
    }

private:
    const float value;
};

int main(int argc, const char* argv[]) {
    // Get input file, filter type, and output file from command line
    // argc = # of arguments
    // argv = an array of arguments
    std::string inputFile(argv[1]);
    std::string filterType(argv[2]);
    std::string outputFile(argv[3]);

    // Create available filters
    std::map<std::string, unique_ptr<SimpleFilter>> filters;
    filters["copy"] = unique_ptr<SimpleFilter>(new Identity());

    /********** Milestone 1 ************/
    filters["red"] = unique_ptr<SimpleFilter>(new Red());

    /********** Milestone 2 ************/
    filters["greyscale"] = unique_ptr<SimpleFilter>(new Greyscale());
    filters["threshold"] = unique_ptr<SimpleFilter>(new Threshold(0.5));
    filters["threshold-low"] = unique_ptr<SimpleFilter>(new Threshold(0.25));
    filters["threshold-high"] = unique_ptr<SimpleFilter>(new Threshold(0.75));

    /********** Milestone 4 ************/
    //filters["mean_blur"] = unique_ptr<Filter>(new MeanBlur());

    // Create input and output images
    Image input(inputFile);
    Image output;

    // Apply filter based on filter type
    filters[filterType]->Apply(input, output);
    
    // Save output image
    output.SaveAs(outputFile);
}
