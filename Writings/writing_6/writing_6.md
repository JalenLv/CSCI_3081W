# Writing 6: Status Report on Measured Building Heights

*Export to 3D Print extension, Sprint 3*

Qiming Lyu · Team Export to 3D Print (Group 9) · CSCI 3081W, Fall 2026  
November 23, 2026

## Introduction

Our team’s extension, Export to 3D Print, turns a Gopher GIS scene into files for a physical model: a closed solid for a 3D printer and stacked outlines for a laser cutter. My part is making the buildings in that model look like the real ones. The task has two parts, *geometry* (a building’s solid shape) and *texture* (what covers it). My Sprint 3 feature is the first step of geometry: a `buildings` plugin that adds every building in the scene with a height measured from lidar,[^1] in place of a height guessed from OpenStreetMap (OSM) tags.

We are a team of three, and each of us owns one stage of a pipeline (Figure 1). Zelin Li is writing the `print` plugin, which closes the elevation plugin’s height map into a watertight[^2] solid and writes it as an STL[^3] file [1]. Jianze Li is writing the slicer, which cuts a mesh into horizontal layers and writes each layer’s outline as a DXF[^4] file [2]. My plugin comes first. It stops at data: for each building it publishes a footprint,[^5] a height and the source of that height. The `print` plugin turns these into blocks on the terrain solid, because it owns the mesh and the print scale, and the slicer cuts the result.

```mermaid
flowchart LR
    OFF["Offline script (Python, PDAL):<br/>2022 lidar + OSM footprints"]
    HF[/"buildings_bbox.json<br/>heights_bbox.json"/]
    BP["buildings plugin<br/>HeightResolver"]
    BN(["Buildings (scene node)"])
    EP["elevation plugin<br/>(base Gopher GIS)"]
    HM(["HeightMap (scene node)"])
    PP["print plugin<br/>(Zelin Li)"]
    STL[/"terrain.stl"/]
    SL["slicer<br/>(Jianze Li)"]
    DXF[/"DXF layers"/]

    OFF -- writes --> HF
    HF -- reads --> BP
    BP -- adds --> BN
    BN -- reads --> PP
    EP -- adds --> HM
    HM -- reads --> PP
    PP -- writes --> STL
    STL -- reads --> SL
    SL -- writes --> DXF

    style BP fill:#ddd,stroke:#000,stroke-width:2px
    style OFF stroke-dasharray: 5 5
```

**Figure 1.** The team's pipeline. The gray box is my Sprint 3 feature, and the dashed box is the half of it that I finished in Sprint 2.

The feature is significant because the new plugin framework has no buildings at all [3]. It ships imagery and elevation plugins, so today our export is bare terrain, and a campus model without buildings is not a campus model. It also matters that the heights are measured. The Sprint 1 prototype drew 334 of the 595 buildings in the default scene at an 8 m default. Walter Library was one of them, and it measures 23.0 m [4]. Every layer the slicer cuts passes through these shapes, so my teammates’ output can only be as true as the buildings are. The plugin also serves base Gopher GIS, because any team’s layer can read the same building data from the scene.

## Current Status

My approach is Design 1 from Writing 5 [5], moved to the plugin framework. It has two halves. Offline, a Python script uses PDAL, an open-source lidar library [6], to compute the height above ground of every point in the 2022 USGS lidar [7]. It takes the 95th percentile of the points inside each OSM footprint as that building’s height and writes one JSON file keyed by OSM ID. PDAL is not packaged in current Debian or Ubuntu [8], which is why this half stays outside the app. In the app, the plugin reads the footprints and the heights file. A `HeightResolver` then asks an ordered list of `HeightSource` objects for each building’s height and takes the first answer. `LidarHeightSource` looks in the file, `OsmTagHeightSource` reads the `height` tag or `building:levels` × 3 m, and `DefaultHeightSource` returns 8 m. Each source is a Strategy, and the list is a small Chain of Responsibility [9]. The chain keeps the plugin useful for any scene. Where no lidar file exists, buildings still appear at tag or default heights, and each one records which source answered.

The offline half is done. My Sprint 2 proof of concept [4] measured 593 of the 595 buildings in the default Gopher GIS scene, including 332 of the 334 that had the 8 m default. It flags 3 heights as doubtful, has 104 passing tests, and rebuilds the whole scene in about 6.5 minutes. The heights file and its footprints file are committed. The plugin half is not started. So far in Sprint 3 I have built the new framework, read its plugin code and Zelin’s branch, and worked out where the feature attaches, but I have not yet written plugin code.

It attaches as follows. In the framework, a plugin is a shared library whose `load` function registers layers with `system.addLayer<T>()`. When the app creates a scene, each enabled layer’s `load()` adds named nodes and typed components to the scene tree [3]. The elevation plugin adds a `HeightMap` node this way, and Zelin’s `print` plugin finds it by name. My `BuildingsLayer` follows the same pattern. Its `load()` adds a `Buildings` node with one child per building, each holding a `BuildingComponent` with the footprint, the height and the height source. I create the plugin with the framework’s `plugins/create.sh`, and the only file outside my plugin folder is one new header for the shared component type. No new library is needed, because the framework bundles nlohmann/json.

## Current Plan

Table 1 lists my steps and dates. Sprint 3 runs from November 16 to 29 on our project board, and it delivers a measured height for every building in the scene. I will open the issue, the branch and a draft pull request with the first step, so that Zelin can review the component type before his plugin depends on it.

**Table 1.** My plan for Sprint 3 and Sprint 4. Each date is when the step should be complete.

| Date | Step |
|:--|:--|
| | *Sprint 3: building heights (November 16 to 29)* |
| Nov 25 | Plugin skeleton. `BuildingsLayer` reads the footprints file and adds the `Buildings` node, and the `ggis` app prints it. Issue, branch and draft pull request are open. |
| Nov 27 | `HeightResolver` and its three sources, unit-tested against a small hand-written heights file. The layer reports how many heights came from each source. |
| Nov 29 | With Zelin: the `print` plugin reads the building components and adds each block to the terrain solid. Pull request reviewed and merged. |
| | *Sprint 4: roof shapes (November 30 to December 13)* |
| Dec 4 | roofer pilot on about 1 km² of campus: roof quality, run time, and whether OSM IDs survive in its output. |
| Dec 11 | Roof shapes for campus buildings through a `CityJsonSource`, or stepped buildings from `building:part` if the pilot fails. |
| Dec 13 | Feature merged with tests and README. Stretch goal: roof color, the first step of texture. |

Sprint 4 adds roof shapes, which is Design 2 of Writing 5. The open-source tool roofer [10] reconstructs roof planes from the same lidar and footprints and writes them as a CityJSON file. I have not run it, so Sprint 4 starts with a pilot, and the result picks the second step. If the pilot passes, a `CityJsonSource` reads roofer’s output for the campus buildings. If it fails, I fall back to stepped buildings from the `building:part` outlines that OSM mappers have already drawn [11], which need no new data. Either way, a building without a detailed shape keeps its Sprint 3 block.

Whether roof shapes are worth printing depends on print scale, which is our team’s decision. At the `print` plugin’s current default, the 2.3 km scene fills a 150 mm print, a scale of about 1:15,000. Walter Library is then 1.5 mm tall instead of 0.5 mm, which is visible, but a 3 m roof rise is 0.2 mm, which is not. Roof shapes pay off when we export a smaller region, so I will raise the scale decision with the team before the pilot ends.

## Discussion

The data is no longer the risk. The connections are, and I see three issues. First, two plugins must share one type. The framework matches components by their C++ type, so the `print` plugin and mine have to compile against the same `Building` header. The base code keeps shared component headers such as `Tile.h` in `include/ggis/components`, so I plan to add `Building.h` there in our fork. Second, layers load in the order their plugins were found, and a layer cannot say that it needs another one. Zelin’s layer works around this by exporting in its first `update()`, after every `load()` has run. My layer fits that convention, but it is a convention and not a guarantee. Third, the base is still moving. Upstream branches add a `serialize()` method to every component, a graphics factory with an OpenGL plugin, and a Python bridge [3]. My component will need `serialize()` when that merges. Until the graphics plugin lands I cannot draw buildings on screen, so this sprint I check my work through unit tests, the `ggis` tree printout and the exported STL.

Two smaller issues are in the data. The heights file is keyed by OSM ID and matches one OSM snapshot, so I ship the footprints and the heights together instead of fetching footprints live. The lidar and the elevation plugin’s height map are also different elevation data. A block should therefore take only its height from the lidar, and its base from the height map, sampled when the `print` plugin builds the block.

Two points are confusing, and I would welcome advice on both. Is `include/ggis/components` the right place for a type that two of our plugins share, or should plugins share headers another way? And is an offline Python and PDAL step acceptable in the final extension, with the upstream `external/python` folder as its intended home?

## Conclusion

The measuring half of my feature is finished and tested: 593 of the 595 scene buildings have lidar heights in a committed file. The plugin half is not started, but its design is fixed, I know where it attaches in the framework, and it is three dated steps that end on November 29 with buildings standing on Zelin’s terrain solid. Sprint 4 adds roof shapes for campus, decided by a one-week roofer pilot with an OSM fallback. The remaining risks are the shared component type, layer order and a moving base, and the instructors’ advice on the first would help most.

[^1]: *Lidar*: laser ranging from an aircraft. It returns a cloud of measured 3D points on the ground, roofs and trees.

[^2]: *Watertight*: a mesh that is a closed solid with no holes, which a 3D printer requires.

[^3]: *STL*: the triangle-mesh file format that 3D printing software reads.

[^4]: *DXF*: a 2D drawing format that laser cutters read.

[^5]: *Footprint*: the outline of a building on the ground, as seen from directly above.

## References

[1] Z. Li, “Export the terrain as a closed STL solid,” branch `feature/closed-terrain-solid` of our team repository, November 23, 2026. <https://github.com/csci-3081-20-f26/ExportTo3DPrint/tree/feature/closed-terrain-solid>

[2] J. Li, OBJ/STL to DXF slicer. <https://github.com/csci-3081-20-f26/csci-3081-students-sprint-2-design-group-9/tree/main/docs/jianze-li>

[3] CSCI 3081W instructors, GopherGIS plugin framework (`main` and the `serialize`, `graphics` and `external` branches). <https://github.com/csci-3081-20-f26/GopherGIS>

[4] Q. Lyu, Measured building heights from lidar (Sprint 2 proof of concept). <https://github.com/csci-3081-20-f26/csci-3081-students-sprint-2-design-group-9/tree/main/poc/measured-heights>

[5] Q. Lyu, Writing 5: Design of Measured Building Geometry. <https://github.com/csci-3081-20-f26/csci-3081-students-sprint-2-design-group-9/blob/main/docs/qiming-lyu/writing-5.md>

[6] PDAL height-above-ground filters (`filters.hag_nn`, `filters.hag_delaunay`). <https://github.com/PDAL/PDAL/commit/9a3a9445bc3f6e452c2fadf8970df1eb75ab28bc>

[7] OpenTopography, MN\_CentralMissRiver\_4\_B22 dataset page. <https://portal.opentopography.org/usgsDataset?dsid=MN_CentralMissRiver_4_B22>

[8] Repology, PDAL versions. <https://repology.org/project/pdal/versions>

[9] E. Gamma, R. Helm, R. Johnson and J. Vlissides, *Design Patterns: Elements of Reusable Object-Oriented Software*. Addison-Wesley, 1994.

[10] 3DBAG, roofer. <https://github.com/3DBAG/roofer>

[11] OpenStreetMap Wiki, Simple 3D Buildings (`building:part`). <https://wiki.openstreetmap.org/wiki/Simple_3D_Buildings>
