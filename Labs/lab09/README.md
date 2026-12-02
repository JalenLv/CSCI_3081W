# Lab 09 - The Strategy and Template Method Patterns

In this lab, your goal is to create a set of image filters using inheritence and polymorphism.

$\color{blue}{\textsf{As usual, make sure to get checked off by a TA at the end of lab for full credit.}}$

## What You Will Learn

1. A real world application of the strategy and template method patterns.
2. How to read a UML diagram and use it to create a class structure.
3. How to override virtual methods.
4. How to call methods from a base class.
5. Examples of how to use unique pointers, vectors, and maps.
6. How to create simple image filters.

### Getting Started

In one of the development environments (VOLE / CSE Labs, SSH, Docker), clone the group repository you are in. Since it is a private repository, you will need to use the SSH method instead of HTTPS if you are cloning via the command line. [Click here for a guide on how to add an SSH key to your computer.](https://github.com/csci-3081-20-f26/SSH-Key-Guide)

### What's in public-lab09

- Makefile:
  - This makefile is provided to automate the building of your project.  You may edit this if you need.

- main.cc:
  - This file contains the main application that handles image processing (loading in an image, filtering it, and saving the results).  You may edit this file to meet your needs.

### What You Will Add / Edit

- main.cc
  - You may create all your classes in main.cc for simplicity.  You do not need .h or .cc files.  Although you are welcome to create these if you like.

- Other Necessary Files 
  - Any other file or classes needed to read in images (e.g. image.h/.cc, stb_image.h, and stb_image_write.h).  You are welcome to add other classes that could be helpful.

### Goal

<hr>
  **The primary goal of this lab is for you to create a set of filters that can be applied to images.  This gives you experience with the strategy pattern, where filters are algorithms that implement a simple interface (Filter).  To do this, you will need to use inheritence and polymorphism.**
<hr>

### Getting Started

Navigate to public-lab09 in one of the development environments (VOLE / CSE Labs, SSH, local).

You can run the program with the following commands using the provided `Makefile` and `main.cc`.

```bash
% cd public-lab09
% make
% ./image_processor data/statue.png copy data/statue-copy.png
```

### Study the Filter UML

Study the UML below depicting a simple Filter inheritance hierarchy:

<img src="data/uml-a.png" alt="" width="1000"/>

The diagram shows Filter as a base class and five derived classes.  Each subclass overrides the Apply(...) method.  This is shown as psuedocode in the UML class diagram.  Two of the classes are implemented for you (Filter and Identity).  We will implement all of the other classes:

 * **Filter** - The Filter class is an abstract class that defines the pure virtual method Apply(original, filtered).  Original is the input image and filtered is the output image.
 * **Identity** - Returns a one to one copy of an image.
 * **Red** - Filters an image so that only the red channel is preserved of the red, green, and blue.
 * **Greyscale** - Changes the image into a grey scale image based on image luminance (see calculation below).  It takes each pixel, calculates the luminance by aggregrating each component, and sets a new output pixel that uses this luminance value for red, green, and blue.
 * **Threshold** - Calculates the luminance for each pixel and sets the output pixel as black or write depending on the threshold value passed in through the constructor.
 * **MeanBlur** - This is actually a convolution filter (which we will talk about soon in class).  For each pixel, it takes an average of all surrounding pixels including itself.  So, since there are 9 pixels total in the neighborhood, we add all pixels together and divide by 9.0.  This math should be done using floating point arithmetic verses integer arithmetic.

### Working with Colors

A Color class is provided to help you handle the calculations needed for adding colors together and multiplying by constants.  Colors can be added, subtracted, and multiplied by scalars (e.g. +, -, and * operators).  It is sometimes easier to treat the red, green, blue, and alpha channels as numbers between 0 and 1, rather than between 0 and 255.  Therefore, to translate a pixel value from a byte to a floating point value you can use the following formula: `color.red = 1.0(pixel.red)/255.0`.  To change it back into a byte, you can use: `pixel.red = color.red*255`.  Instead of working with raw bytes, the Color class uses this calculation to help with `Image::GetPixel(...)` and `Image::SetPixel(...)`.

You can calculate the luminance with the following function:

```c++
float GetLuminance() {
     return 0.2126*red + 0.7152*green + 0.0722*blue;
}
```

For more information on the theory behind this calculation, please refer to <https://en.wikipedia.org/wiki/Luma_(video)>.  

### Applying the Filters

After creating the filters (going through the milestones below) and including them in _main.cc_, you should be able to use them to filter images.  You can build and run with the following command:

```bash
% make clean
% make
% ./image_processor <inputPath> <filterType> <outputPath>
```

The input path can be any path to a PNG file.  The output path is a PNG where the output is saved.  Finally, the filter type allows us to specify the specific filter operation we would like to accomplish.  In _main.cc_ there is a map (similar to a dictionary in Javascript or Python), which maps strings to Filters.  The filter type that is passed in will find the associated filter and call Apply(...).  Since Apply(...) is a vitual method, it will call the overridden Apply(...) method in the subclass though polymorphism.

The following are examples that show how to filter images:

```bash
% # Copy an image
% ./image_processor data/statue.png copy data/statue-copy.png
% # Apply a red channel filter
% ./image_processor data/statue.png red data/statue-red.png
% # Apply a greyscale filter
% ./image_processor data/statue.png greyscale data/statue-greyscale.png
% # Apply a threshold filter
% ./image_processor data/statue.png threshold data/statue-threshold.png
% # Apply a threshold at 0.25
% ./image_processor data/statue.png threshold-low data/statue-threshold-low.png
% # Apply a threshold at 0.75
% ./image_processor data/statue.png threshold-high data/statue-threshold-high.png
% # Apply a mean blur filter
% ./image_processor data/statue.png mean_blur data/statue-mean_blur.png
```

If your program correctly filters the images with the commands above, you are done with this checkpoint!
```

### Milestone 1 - Implement the Red Filter

For this milestone you will implement the red filter.  Refer to the UML above for pseudocode.  The implementation should be similar to the Identity filter except the green and blue components will be set to 0.  Be sure to comment out the section in _main.cc_ where 
the red filter is added to the filters map.
___
For **Milestone 1** you should be able to call the following. These commands will make a copy and create a red statue.  
```bash
% # Copy an image
% ./image_processor data/statue.png copy data/statue-copy.png
% # Apply a red channel filter
% ./image_processor data/statue.png red data/statue-red.png
```
___

### Milestone 2 - Implement the Greyscale and Threshold Filters

For this milestone you will implement the greyscale and threshold filters as described in the UML above.  Be sure to comment out the section in _main.cc_ where the filters are added to the filters map.

___
For **Milestone 2** you should be able to call the following an your image
```bash
% # Apply a greyscale filter
% ./image_processor data/statue.png greyscale data/statue-greyscale.png
% # Apply a threshold filter
% ./image_processor data/statue.png threshold data/statue-threshold.png
% # Apply a threshold at 0.25
% ./image_processor data/statue.png threshold-low data/statue-threshold-low.png
% # Apply a threshold at 0.75
% ./image_processor data/statue.png threshold-high data/statue-threshold-high.png
```
___

### Milestone 3 - Implement the Template Method Pattern

For Milestone 3, you will modify your filters that you created to use the **Template Method Pattern**.  This pattern allows you to keep an algorithm's structure and move divergent logic to the subclasses.  In this case, the template method pattern allows us to reuse the filtered image initialization and the for loop across the Simple Filters.  The apply(...) method loops through all the pixels and calls the subclass for the specific algorithm that is used for each filter.  Here is a UML diagram that explains the structure of your code:

<img src="data/uml-b.png" alt="" width="1000"/>

___
For **Milestone 3** ensure that the following filters still work and the for loop is out of the subclasses:
```bash
% # Apply a red channel filter
% ./image_processor data/statue.png red data/statue-red.png
% # Apply a greyscale filter
% ./image_processor data/statue.png greyscale data/statue-greyscale.png
% # Apply a threshold filter
% ./image_processor data/statue.png threshold data/statue-threshold.png
% # Apply a threshold at 0.25
% ./image_processor data/statue.png threshold-low data/statue-threshold-low.png
% # Apply a threshold at 0.75
% ./image_processor data/statue.png threshold-high data/statue-threshold-high.png
```
___


### Milestone 4 - Create the MeanBlur Filter

For Milestone 4, we will implement the Mean Blur Filter convolution filter described in the UML below.  This filter averages the pixel and all 8 of the surrounding pixels.

<img src="data/uml-c.png" alt="" width="750"/>

___
For **Milestone 4** ensure that the following blurs the image:
```bash
% # Apply a mean blur filter
% ./image_processor data/statue.png mean_blur data/statue-mean_blur.png
```
___
