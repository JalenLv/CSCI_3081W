# Writing 5: OBJ Export for Terrain and Buildings

Zelin Li · Team Export to 3D Print (Group 9) · CSCI 3081W, Fall 2026

## Introduction

I am designing OBJ export for terrain and buildings in Gopher GIS. This feature will let users edit the model in Blender and provide input for later slicing. The first version will export geometry only, with terrain and buildings as separate objects in one file. Both will use the same origin and coordinates in meters.

The prototype already generates these meshes. `buildTileGrid()` creates terrain vertices and triangle indices, and `extrudeFootprint()` builds roofs and walls. Rendering uploads the geometry to the GPU and releases the CPU data. Export needs to reuse this generation code and pass the results to a file writer [1].

## Design 1

My first approach was to have one export function call the terrain and building functions, then pass their results to `ObjExporter`. As Figure 1 shows, the export function knows which geometry to collect and how to generate it. It follows the Facade pattern by coordinating these steps through one call.

The export function prepares the scene and output file. Both mesh types use the same `SceneFrame` so their coordinates and elevation settings agree. `ObjExporter` holds the output stream and tracks the number of vertices already written, so face indices remain correct across objects. The export function checks the result and closes the file when done.

Display and export share the geometry functions, so a correction to either mesh calculation applies to both. Adding road export would require another call in the export function.

![Figure 1: Design 1](design-1.png)

**Figure 1:** Design 1

## Design 2

After reviewing polymorphism and the Open/Closed Principle in the lecture slides, I considered a common interface for exporting geometry. The abstract class in Figure 2 defines `exportGeometry(frame, exporter)`, with separate implementations for terrain and buildings [2].

The export function creates one `ObjExporter`, loops through the registered objects, and calls `exportGeometry()` on each. The terrain implementation calls `buildTileGrid()`; the building implementation calls `extrudeFootprint()`. Each passes its geometry to the same writer. The export function checks and finishes the output after the loop.

This interface is separate from `MapLayer`. Initially, only terrain and buildings need to adopt it. Since `ImageryTile` currently manages terrain, a terrain adapter can call its shared generation function. A building adapter provides the other implementation. Road export would need a new implementation and registration; the existing loop could stay the same.

![Figure 2: Design 2](design-2.png)

**Figure 2:** Design 2

## Discussion

Both designs reuse the existing geometry functions and separate mesh generation from file output. They differ in where the knowledge of each layer lives. Design 1 puts it in the export function. Design 2 puts it in the interface implementations.

Design 1 needs fewer changes and is easier to debug. I would choose it if terrain and buildings were the only export targets. This fits KISS and YAGNI: keep the implementation simple and avoid features we do not yet need [2].

Design 2 adds an interface and two adapters. It also requires agreement on the geometry data and how failures are reported. That takes more work at the start. In return, adding a layer does not require changing the collection loop, which follows the Open/Closed Principle. Registration still needs updating.

Gopher GIS already has other layers, including roads, so I prefer Design 2. An independent interface keeps the initial changes limited to terrain and buildings while giving other layers a way to join the export process.

## Conclusion

I recommend Design 2, starting with terrain and building geometry. The terrain mesh calculation has already been extracted, and the building function is available for reuse. Next, I plan to implement the common interface and file writer so both can use the same export process.

When we work with other teams, this design may need changes to support their layers. We should document the abstract class, the data each layer must provide, and how to connect a new implementation. That will give us a shared reference when developing the export feature together.

## References

[1] Gopher GIS prototype. Working copy, commit 4923c42. `src/Graphics.cpp`, `src/Buildings.cpp`, `include/Scene.h`.

[2] CSCI 3081W. Lecture 15: Inheritance and Polymorphism. Slides 56–65, 80–85.
