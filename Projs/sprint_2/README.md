# Sprint 2 - Design & Proof of Concept

For Sprint 2, you and your team will design your full extension and provide a Hello World proof of concept (i.e. a simple prototype - Command Line application is fine).

**Individual Design Task:** As a team, separate the work that needs to be done into multiple small features.  Each team member will work on designing a separate feature.

**Complete the following Checklist** to prepare for the Sprint 2 Review:
- [x] Sprint 1 Review was scheduled / attended (Week of November 2)
- [x] Sprint 1 Items are Archived (After Sprint 1 Review)
- [x] Uncompleted Sprint 1 tasks are moved to the backlog or moved to Sprint 2.
- [x] More than 5 project features items exist in the Backlog (you do not need to complete these).
- [x] Each person is assigned a design task (the design of one of the features).
- [x] Each person has a completed design task.
- [ ] Proof of Concept / Prototype is checked into your repository (`Hello World` of your extension).
- [ ] Proof of Concept is detailed in the `README.md`
- [x] Evidence that weekly project meetings are scheduled and team members participate (e.g. screenshot / spreadsheet / calendar invite).
- [x] Everyone on the team has submitted `Writing 5` detailing separate subsystem designs of your project (More details when Writing 5 is released next Monday).
- [x] Design Document (Cohesive compilation of `Writing 5`) was submitted.

## Repository layout

Each proof of concept has its own folder under `poc/`, and each team member has a folder under `docs/` for their Writing 5 and figures.

| Folder | Contents | Member |
|---|---|---|
| [`poc/obj-export/`](poc/obj-export/) | OBJ export of terrain and buildings, built on the Sprint 1 prototype (C++) | Zelin Li |
| [`poc/measured-heights/`](poc/measured-heights/) | Building heights measured from 2022 USGS lidar (Python and PDAL) | Qiming Lyu |
| [`docs/zelin-li/`](docs/zelin-li/) | Writing 5, its figures and the OBJ export preview | Zelin Li |
| [`docs/qiming-lyu/`](docs/qiming-lyu/) | Writing 5 and the lidar screenshots | Qiming Lyu |
| [`docs/jianze-li/`](docs/jianze-li/) | mesh_to_dxf slice tool | Jianze Li |

## Proof of Concept: Export Terrain and Buildings to OBJ

Issue: [#2 Design and proof of concept: export terrain and buildings to OBJ](https://github.com/csci-3081-20-f26/csci-3081-students-sprint-2-design-group-9/issues/2)

The proof of concept adds a command-line OBJ export to the Gopher GIS prototype. It builds the start scene (UMN campus, zoom 15, 5 x 5 imagery tiles) without opening a window and writes the terrain and the buildings as two objects, `terrain` and `buildings`, in one OBJ file. Coordinates are in meters around the scene center, with y up so the file opens upright in Blender.

### Build and run

The prototype code, in [`poc/obj-export/`](poc/obj-export/), is the Gopher GIS starter code with three changes:

- `buildTileGrid()` (`poc/obj-export/src/Graphics.cpp`) computes the terrain grid of a tile on the CPU. `ImageryTile::buildMesh()` calls it and then uploads the result to the GPU.
- `buildBuildingMesh()` (`poc/obj-export/src/Buildings.cpp`) extrudes every building into a `gfx::ColorMesh` on the CPU. `BuildingsLayer::load()` calls it and then uploads the mesh.
- `exportStartSceneToObj()` (`poc/obj-export/src/ObjExport.cpp`) calls both functions and writes the OBJ file. `main.cpp` runs it when the program gets `--export-obj <file>`.

The 3D view and the export call the same mesh functions, so they produce the same geometry.

On Ubuntu or WSL, install `cmake`, `build-essential`, `libglu1-mesa-dev`, `xorg-dev` and `libcurl4-openssl-dev`. Put the terrain and OSM files in `poc/obj-export/data/` (`poc/obj-export/fetch_prototype_data.sh` downloads them when run from that folder), then run from the repository root:

```bash
cd poc/obj-export
mkdir -p build && cd build && cmake .. && make && cd ..
./build/MapViewer --export-obj scene.obj
```

### Result

| Object | Vertices | Triangles |
|---|---|---|
| `terrain` | 27,225 | 51,200 |
| `buildings` | 541,773 | 180,591 |

The scene covers 4.3 km x 4.3 km. Terrain heights range from 0 to 77 m above the lowest point of the scene, and the tallest building reaches 134 m. The export runs in about 5 seconds and writes a 37 MB file.

![Top-down view of the exported scene.obj](docs/zelin-li/scene-preview.png)

The preview above is a top-down plot of the exported file: terrain colored by height, building roofs in dark gray. The Mississippi River and the UMN campus are visible, so positions and scale match the map.

### Limitations

- Geometry only: no textures or materials yet ([#4](https://github.com/csci-3081-20-f26/csci-3081-students-sprint-2-design-group-9/issues/4)).
- The region is fixed to the start scene ([#3](https://github.com/csci-3081-20-f26/csci-3081-students-sprint-2-design-group-9/issues/3)).
- The terrain is an open surface and buildings have no floors, so the model is not yet a closed solid for 3D printing (Sprint 3 task).
- Vertical exaggeration is fixed at 1 so buildings and terrain stay in proportion.

## Proof of Concept: measured building heights (Qiming)

This proof of concept is the offline half of Design 1 from my [Writing 5](docs/qiming-lyu/writing-5.md): it measures building heights from 2022 USGS lidar instead of guessing them from OSM tags. A script streams the lidar with PDAL (the Point Data Abstraction Library, an open-source lidar library), takes the 95th percentile of the heights above ground of the lidar points inside each OSM footprint, and writes one heights file for the 595 buildings of the default GopherGIS scene. 593 of them get a measured height, including 332 of the 334 buildings that the Sprint 1 prototype drew at the 8 m default. Each entry also carries caution flags, so the 3 heights that are probably wrong (tiny raised parts that pick up a tower's points) and the structures that do not reach the ground can be told apart. There is no GopherGIS plugin yet, because the new framework has no buildings layer; a command-line lookup shows what a future `LidarHeightSource` would answer. Details, setup, real outputs and limitations are in [`poc/measured-heights/README.md`](poc/measured-heights/README.md).

```
python3 poc/measured-heights/height.py "Walter Library"     # 23.0 m measured; the Sprint 1 prototype drew 8 m
```
