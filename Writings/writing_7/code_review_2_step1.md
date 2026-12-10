# Project - Code Review 2, Step 1

- Description
  - The code below adds the Lidar Buildings plugin (`plugins/buildings`) to our ExportTo3DPrint fork of GopherGIS. It reads OSM building footprints and a heights file that an offline Python tool measured from the 2022 USGS lidar with PDAL. It then picks each building's height from a chain of sources (lidar first, then the OSM `height` or `building:levels` tag, then 8 m) and extrudes each footprint into a closed `ggis::Mesh`, made of walls plus an earcut roof and floor. Each building becomes a child of a "Lidar Buildings" scene node and holds the mesh and a json BuildingInfo component, so the print plugin can read buildings through core types alone. The two file readers (`FootprintFile::load` and `LidarHeightSource::load`) are still stubs and are next in Sprint 4. `plugins/buildings/DESIGN.md` explains the design.
- Branch
  - <https://github.com/csci-3081-20-f26/ExportTo3DPrint/tree/feature/lidar-buildings>
  - All changes against main: <https://github.com/csci-3081-20-f26/ExportTo3DPrint/compare/main...feature/lidar-buildings>
- Commits
  - <https://github.com/csci-3081-20-f26/ExportTo3DPrint/commit/b202c42bfa98406c1fc986bd88f592cb9f71af20> (plugin skeleton, layer, and the height-source chain)
  - <https://github.com/csci-3081-20-f26/ExportTo3DPrint/commit/0cb000f6844318c4ecfe62ae57980ba10101aea8> (`BuildingMesh` extrusion and publishing core Mesh and json)
  - <https://github.com/csci-3081-20-f26/ExportTo3DPrint/commit/023421023d825905014c19b2a302db6372c2141b> (offline lidar tools; `tools/measured-heights` is the one the plugin uses)
