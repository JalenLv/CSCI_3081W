# OBJ / STL to DXF Slicer

This standalone C++17 program reads an OBJ or STL mesh and exports horizontal
cross-sections as DXF files. It uses the C++ standard library.

## Build and run

```sh
cd "/Users/a1234/2026_Fall/CSCI_3081W/Project/Test 3 building slice"
c++ -std=c++17 -O2 -Wall -Wextra -Wpedantic main.cpp -o mesh_to_dxf
./mesh_to_dxf --input obj_1_8454850c770d343a1f6874533af08522.stl --size 100 --layers 20
```

Use `--input FILE` to select an OBJ, binary STL, or ASCII STL. Quote the path
if it contains spaces. The source cube is also available for comparison:

```sh
./mesh_to_dxf --input "../Test 2 cube slice/cube.obj" --size 20 --layers 20
```

The optional `--size` sets the target length in millimeters of the longest side
of the mesh's bounding box. Scaling is uniform and moves the minimum corner of
the bounding box to the origin. `--layers` sets the number of equally thick
layers along Z. Both settings default to 20. The mesh must be oriented Z-up.

Each run creates its own directory under `output/` in the current working
directory. For the supplied building and the example above, the layer pitch is
5 mm and the sampling heights are 2.5, 7.5, …, 97.5 mm. Each DXF stores the
closed XY contours for its layer as 2D polylines with millimeter units.

The slicer expects valid triangle surfaces. The OBJ reader also triangulates
planar convex polygon faces. An open, branched, or coplanar cross-section
causes an error with the layer number. A cross-section without any intersections
produces an empty drawing. If a run fails after writing some layers, the error
reports the directory that may contain partial output.
