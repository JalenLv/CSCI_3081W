# C++ Libraries and Integration Approaches for 3D Building Data + Fabrication Export (Gopher GIS, as of Nov 2026)

Method note: library versions, licenses, release dates and archive status were pulled on 2026-11-01 directly from the GitHub REST API (`/repos/{owner}/{repo}` and `/releases/latest` / `/tags`), Repology's API (cross-distro package versions), the Homebrew formulae API, sources.debian.org and Launchpad. Those are primary or near-primary sources. The citation links below point at the human-readable equivalents (repo release pages, Repology/Homebrew pages). "Latest" means latest as of 2026-11-01.

## 1. Reading data: which libraries for DEM/GeoTIFF, reprojection, LAZ/COPC, glTF/3D Tiles, OBJ/PLY, CityJSON?

### Takeaway
GDAL and PDAL are the "complete" answers but are heavy: Homebrew's GDAL formula pulls 44 direct dependencies and PDAL pulls 15 (including GDAL), and **PDAL is no longer packaged in current Debian/Ubuntu**, so it is risky for a mixed Linux/macOS/WSL class. The lightweight, permissively licensed choices are: cgltf (or tinygltf v3) for glTF, tinyobjloader + happly for OBJ/PLY, laz-perf or LASzip for LAZ, nlohmann/json (already in the app) for CityJSON 2.0, and PROJ only if real CRS transforms are needed. cesium-native (Apache-2.0) requires vcpkg and about 28 dependencies, which is too heavy for a student app.

### Cited Findings

**GDAL / PROJ (raster, GeoTIFF, reprojection)**
- GDAL is MIT-licensed ("GDAL is an open source MIT licensed translator library for raster and vector geospatial data formats"). Latest release is **v3.13.3 (2026-08-18)**. — [GDAL GitHub](https://github.com/OSGeo/gdal/releases)
- Homebrew `gdal` 3.13.3 declares **44 direct dependencies**, among them proj, geos, hdf5, netcdf, poppler, libspatialite, apache-arrow, libheif, openexr, python@3.15, sfcgal and xerces-c. — [Homebrew gdal formula](https://formulae.brew.sh/formula/gdal)
- Distro GDAL versions: Ubuntu 24.04 ships 3.8.4, Ubuntu 26.04 ships 3.12.2, Debian 13 ships 3.10.3, vcpkg has 3.12.4, Homebrew has 3.13.3. — [Repology: gdal](https://repology.org/project/gdal/versions)
- PROJ: latest **9.9.0 (2026-09-15)**, MIT license per Homebrew. The only Homebrew dependency is libtiff. — [PROJ releases](https://github.com/OSGeo/PROJ/releases); [Homebrew proj](https://formulae.brew.sh/formula/proj)
- PROJ build requirements: C++17 and C99 compilers, CMake ≥ 3.22.1, and **SQLite3 ≥ 3.11 (required)** plus a `sqlite3` executable to build `proj.db`. libtiff ≥ 4.0 (GeoTIFF grids) and curl ≥ 7.29 (network grids) are optional. nlohmann/json ≥ 3.7 is used if found, otherwise a vendored 3.9.1. `EMBED_RESOURCE_FILES` can embed `proj.db` into the library. — [PROJ install docs](https://proj.org/en/latest/install.html#build-requirements)
- PROJ distro versions: Ubuntu 24.04 9.4.0, Ubuntu 26.04 9.7.1, Debian 13 9.6.0, vcpkg/Homebrew 9.9.0. — [Repology: proj](https://repology.org/project/proj/versions)
- `gdal_contour -p` writes contour **polygons** covering the value bands between levels set by `-i` (interval), `-fl` (fixed levels; `MIN`/`MAX` allowed) or `-e` (exponential). `-amin`/`-amax` attach each polygon's elevation range as attributes. The C entry point is `GDALContourGenerate()`. (Also relevant to slicing, see section 3.) — [gdal_contour docs](https://gdal.org/en/stable/programs/gdal_contour.html)

**Point clouds (LAS/LAZ/COPC/EPT)**
- PDAL: BSD-3-Clause (Homebrew), latest **2.10.2 (2026-06-12)**. Homebrew's formula has 15 dependencies (apache-arrow, curl, draco, **gdal**, hdf5, libgeotiff, libpq, libxml2, lz4, numpy, openssl, proj, tiledb, xerces-c, zstd). — [PDAL releases](https://github.com/PDAL/PDAL/releases); [Homebrew pdal](https://formulae.brew.sh/formula/pdal)
- **PDAL is not in current Debian or Ubuntu.** sources.debian.org lists PDAL only for stretch/buster/bullseye (last 2.2.0). Launchpad shows Ubuntu packages only for bionic/focal/jammy (last 2.3.0 in 22.04). Repology lists PDAL only in Homebrew, vcpkg (2.10.1) and ConanCenter (2.10.1). — [Debian sources: pdal](https://sources.debian.org/src/pdal/); [Launchpad: pdal](https://launchpad.net/ubuntu/+source/pdal); [Repology: pdal](https://repology.org/project/pdal/versions)
- LASzip: Apache-2.0, latest **3.5.0 (2025-12-08)**, packaged everywhere (Debian 13, Ubuntu 24.04/26.04, Homebrew, vcpkg, Conan all at 3.5.0). — [LASzip GitHub](https://github.com/LASzip/LASzip); [Repology: laszip](https://repology.org/project/laszip/versions)
- laz-perf: Apache-2.0, latest release 3.4.0 (2023-08-23), repo still active (pushed Oct 2026). Its README says it "needs to be built as a library" with CMake, that it is **"no longer" header-only** ("primarily due to licensing issues"), and that it has "few source files and no dependencies" and needs a C++11 compiler. It can read complete LAS/LAZ files and compiles to WASM. — [laz-perf README](https://github.com/hobuinc/laz-perf)
- copc-lib (COPC reader/writer): BSD license (LICENSE.md), latest v2.6.3 (2025-05-20). Its only build dependency is **laz-perf ≥ 3.0.0** (Catch2 for tests, pybind11 for Python). It installs via conda-forge or plain `cmake .. && cmake --build .`. — [copc-lib README](https://github.com/RockRobotic/copc-lib)
- Untwine (PDAL's COPC builder) is **GPL-3.0**, latest 1.5.1. Entwine (EPT builder) is at 3.2.1. — [Untwine GitHub](https://github.com/hobuinc/untwine); [Entwine GitHub](https://github.com/connormanning/entwine)

**glTF / 3D Tiles**
- **tinygltf v3 is a rewrite.** v3.0.1 (2026-08-02) is "a C11-first implementation" with a pure C POD API (`tiny_gltf_v3.h` + `tiny_gltf_v3.c` + `tinygltf_json_c.h`), arena allocation and fuzz-hardened parsing. Filesystem and stb_image I/O are opt-in (`TINYGLTF3_ENABLE_FS`, `TINYGLTF3_ENABLE_STB_IMAGE`). It defaults to C17/C++17 with an optional C++20 coroutine facade. The **legacy C++ `tiny_gltf.h` (which bundled nlohmann `json.hpp`) is deprecated and moved to `attic/`**, "no longer built, tested, or installed". License MIT. — [tinygltf README](https://github.com/syoyo/tinygltf)
- Distros still ship the legacy C++ tinygltf (Debian 13 2.9.5, Ubuntu 24.04 2.8.20, Ubuntu 26.04 2.9.7), while vcpkg has 3.0.0. A tutorial written against one API will not compile against the other. — [Repology: tinygltf](https://repology.org/project/tinygltf/versions)
- cgltf: MIT, single-file C glTF 2.0 loader/writer, latest v1.15 (2025-02-09), in vcpkg (1.15) and Conan. — [cgltf GitHub](https://github.com/jkuhlmann/cgltf); [Repology: cgltf](https://repology.org/project/cgltf/versions)
- fastgltf: MIT, **v1.0.0 released 2026-10-31**. It is written in C++20 and the README says "For C++17 compatibility, please use v0.9.x. Later versions require C++20." It embeds simdjson and simdutf (MIT). vcpkg/Conan carry 0.9.1. — [fastgltf README](https://github.com/spnda/fastgltf)
- cesium-native: Apache-2.0, latest tag v0.66.0 (no GitHub "releases"). It covers 3D Tiles streaming and LOD selection, glTF read/write, WGS84 geospatial math and raster overlays. The README says it "currently does not have any measures for deprecation or backwards compatibility. ... Breaking changes can be made without warning" until v1.0.0. — [cesium-native README](https://github.com/CesiumGS/cesium-native)
- cesium-native build: needs GCC 11+/Clang 12+/VS2019+, CMake 3.15+, and **vcpkg in manifest mode (required)**. It uses an `ezvcpkg` helper by default. — [cesium-native developer setup](https://github.com/CesiumGS/cesium-native/blob/main/doc/topics/developer-setup.md)
- cesium-native's `vcpkg.json` lists roughly 28 dependencies: asyncplusplus, curl, doctest, expected-lite, glm, ms-gsl, rapidjson, spdlog, stb, ada-url, draco, ktx, modp-base64, meshoptimizer, openssl, s2geometry, libjpeg-turbo, sqlite3, tinyxml2, libwebp, zlib-ng, picosha2, earcut-hpp, cpp-httplib, libmorton, zstd, blend2d, asmjit, plus spz (Gaussian splats) by default. — [cesium-native vcpkg.json](https://github.com/CesiumGS/cesium-native/blob/main/vcpkg.json)
- Draco (needed to decode `KHR_draco_mesh_compression` glTF, common in 3D Tiles): Apache-2.0, latest 1.5.9 (2026-10-16). — [Draco GitHub](https://github.com/google/draco)

**OBJ / PLY photogrammetry meshes**
- Assimp: BSD-3-Clause (Homebrew lists bundled code under CC-PDDC, MIT, BSL-1.0, Unlicense and Zlib too). Latest **v6.0.5 (2026-04-30)**. It "loads 40+ 3D-file-formats into one unified and clean data structure". Packages: Homebrew 6.0.5, Ubuntu 24.04 5.3.1, Ubuntu 26.04 6.0.4, Debian 13 5.4.3. — [Assimp GitHub](https://github.com/assimp/assimp); [Homebrew assimp](https://formulae.brew.sh/formula/assimp); [Repology: assimp](https://repology.org/project/assimp/versions)
- tinyobjloader: MIT ("single file wavefront obj loader"). The last GitHub "release" is v1.0.6 (2017), but current tags are **v2.0.0rc13**, and Debian 13/Ubuntu 26.04/vcpkg ship 2.0.0~rc13. It is not in Homebrew core. — [tinyobjloader GitHub](https://github.com/tinyobjloader/tinyobjloader); [Repology: tinyobjloader](https://repology.org/project/tinyobjloader/versions)
- happly: MIT, header-only PLY reader/writer, v1.1.0 (2026-05-03). tinyply: v3.0 (2026-01-09); GitHub reports no SPDX license. — [happly GitHub](https://github.com/nmwsharp/happly); [tinyply GitHub](https://github.com/ddiakopoulos/tinyply)

**CityJSON (LOD2 buildings) with nlohmann/json**
- The current spec is **CityJSON 2.0.1** (Living Standard, 11 Apr 2024). The file's `"version"` field holds only `"2.0"`. — [CityJSON 2.0.1 spec](https://www.cityjson.org/specs/2.0.1/)
- Root `"vertices"` are **integer triples**. Real coordinates are `x = vi[0]*scale[0] + translate[0]`, and the same for y and z, using the root `"transform"`. Only root vertices are transformed, not template or texture vertices. — [CityJSON 2.0.1 spec](https://www.cityjson.org/specs/2.0.1/)
- Nesting of `"boundaries"` by geometry type: MultiSurface/CompositeSurface is surface → rings → indices (first ring exterior). Solid is shell → surface → rings → indices. MultiSolid/CompositeSolid is solid → shell → surface → rings → indices. `"lod"` is a string such as `"2"` or `"2.2"`. — [CityJSON 2.0.1 spec](https://www.cityjson.org/specs/2.0.1/)
- Semantics: `"surfaces"` holds objects with `"type"` (RoofSurface, WallSurface, GroundSurface, ...). `"values"` is nested two levels less deep than `"boundaries"`. Appearance: `"materials"` (X3D-style, e.g. `diffuseColor`), `"textures"` (PNG/JPG), `"vertices-texture"` ([u,v]). In a texture theme each ring's first entry is the texture index. — [CityJSON 2.0.1 spec](https://www.cityjson.org/specs/2.0.1/)
- `metadata.referenceSystem` is an OGC CRS URL (e.g. `https://www.opengis.net/def/crs/EPSG/0/7415`) and must be 3D. CityJSONFeature/CityJSONSeq (`.city.jsonl`) streams features that each carry local `"vertices"`. The first line holds the transform and CRS. — [CityJSON 2.0.1 spec](https://www.cityjson.org/specs/2.0.1/)
- Related tools: cjio (Python CLI, MIT, v0.10.1), val3dity (validation, **GPL-3.0**, v2.7.0), 3dfier (**GPL-3.0**, v1.5.0), City4CFD (LoD2 reconstruction, **AGPL-3.0**, v0.8.1). — [cjio](https://github.com/cityjson/cjio); [val3dity](https://github.com/tudelft3d/val3dity); [3dfier](https://github.com/tudelft3d/3dfier); [City4CFD](https://github.com/tudelft3d/City4CFD)
- nlohmann/json: MIT, latest v3.12.0 (2025-04-11). — [nlohmann/json releases](https://github.com/nlohmann/json/releases)

### Inferences
- A CityJSON adapter is cheap given the app already uses nlohmann/json: decode the transform, walk `Solid` shells or `MultiSurface` surfaces, and triangulate each (planar, possibly holed) polygon with the existing earcut.hpp after projecting it onto its best-fit plane. Semantics give per-surface roof/wall colors without textures.
- For GeoTIFF DEM/DSM, linking GDAL is the robust route but adds a large dependency tree. If the team only needs to read single-band GeoTIFF already in a known projected CRS, libtiff/libgeotiff (both GDAL dependencies, so already present wherever GDAL is) would be lighter. The app's existing lat/lon → local-meters conversion is adequate over a few-km scene. PROJ becomes necessary only once inputs arrive in different CRSs (e.g. CityJSON in EPSG:7415, LAZ in a UTM/state-plane CRS).
- For LAZ/COPC, laz-perf (Apache-2.0, no deps) plus copc-lib (BSD) gives a FetchContent-friendly path that avoids PDAL's apt gap. LASzip is the alternative that is already in every package manager.
- If 3D Tiles (e.g. photorealistic tiles) are in scope, cesium-native is the only full-featured C++ option found. Its vcpkg-only build and pre-1.0 API churn make it a poor fit for a CSCI-3081W codebase. Fetching individual `.glb` tiles and decoding them with cgltf (+ Draco + meshoptimizer decode) is a lighter alternative.
- The C++17 constraint rules out fastgltf ≥ 1.0. cgltf (C, single file) is the most stable choice. tinygltf v3 is now C, and its API differs from most online tutorials, which use legacy `tiny_gltf.h`.

### Gaps
- Exact install size and build time of GDAL/PDAL from source were not measured.
- tinyply's license could not be confirmed (GitHub reports none).
- I did not verify which GeoTIFF readers lighter than GDAL (e.g. TinyTIFF, libgeotiff alone) have current CMake support.
- cesium-native's minimum C++ standard is not stated in the developer-setup page.

## 2. Mesh processing: making terrain + buildings one watertight solid (booleans, repair, simplification)

### Takeaway
**Manifold** (Apache-2.0, C++17, no required dependencies, latest v3.5.4) is the clear choice. It guarantees manifold output from booleans, carries per-vertex properties (color/UV) and material IDs through operations, and also provides `Slice()` for laser-cut layers. CGAL's mesh algorithms are GPL-3.0+, MeshFix and VCGlib are GPL, MeshLib (MeshInspector) is non-commercial-only, and libigl is MPL2 except its copyleft wrappers. meshoptimizer (MIT) is the right tool to decimate photogrammetry/lidar meshes before booleans.

### Cited Findings

**Manifold**
- Apache-2.0, latest **v3.5.4 (2026-09-25)**, repo very active (pushed 2026-11-01). — [Manifold GitHub](https://github.com/elalish/manifold/releases)
- Its stated goal is "guaranteed manifold output without caveats or edge cases". The README calls its mesh Boolean "the first of its kind" and says it "supports arbitrary vertex properties and enables mapping of materials". — [Manifold README](https://github.com/elalish/manifold)
- Input must be manifold ("you'll get an error status if the imported mesh isn't manifold"). A `Merge` function on MeshGL fixes "slightly non-manifold meshes"; beyond that, "you may need one of the automated repair tools". — [Manifold README](https://github.com/elalish/manifold)
- "Manifold no longer has **any** required dependencies". TBB (`MANIFOLD_PAR=ON`) is optional for parallelism, and building needs only CMake, a C++ compiler and Python. — [Manifold README](https://github.com/elalish/manifold)
- CMakeLists defaults to C++17 ("guarded so ... parent projects work"). It has `MANIFOLD_DOWNLOADS` ("Allow Manifold build to download missing dependencies", default ON), `MANIFOLD_PAR` (default OFF), `MANIFOLD_TEST` (default ON), `MANIFOLD_CBIND` and `BUILD_SHARED_LIBS` (default ON), and uses `FETCHCONTENT_SOURCE_DIR_XXX` for builtin deps. — [Manifold CMakeLists.txt](https://github.com/elalish/manifold/blob/master/CMakeLists.txt)
- Homebrew `manifold` 3.5.4 lists dependencies **clipper2 and tbb**, while master's README says there are no required deps. The 3.5.x release may still use Clipper2 for `CrossSection`, or master may have dropped it; this was not resolved. — [Homebrew manifold](https://formulae.brew.sh/formula/manifold); [Manifold README](https://github.com/elalish/manifold)
- Manifold is not in Debian/Ubuntu (no Launchpad source package found). It is available via vcpkg and Homebrew. — [Launchpad search](https://launchpad.net/ubuntu/+source/manifold); [Manifold README (vcpkg row)](https://github.com/elalish/manifold)
- API (C++ docs):
  - Booleans: `Boolean(second, OpType)`, operators `+ - ^`, and `static BatchBoolean(vector<Manifold>, OpType)`. `Compose` is deprecated in favor of BatchBoolean with `OpType::Add`.
  - Splitting: `Decompose()`, `SplitByPlane(normal, offset)`, `TrimByPlane`.
  - Construction and cleanup: `Extrude(Polygons, height, ...)`, `Hull()`, `Simplify(tolerance)`, `LevelSet(sdf, ...)`.
  - Error reporting: `Status()` returns `Error` (NotManifold, NonFiniteVertex, ...).
  - Properties and IDs: `SetProperties(numProp, fn)` creates vertex properties, and `ReserveIDs(n)`/`OriginalID()`/`AsOriginal()` track materials. "Separate inputs' properties are not mixed."

  — [Manifold class reference](https://manifoldcad.org/docs/html/classmanifold_1_1_manifold.html)
- The README warns: "Please avoid saving to STL files! They are lossy ... Please consider using 3MF instead". It recommends glTF with `EXT_mesh_manifold` when vertex properties are used. Manifold's own OBJ I/O "is primarily to aid in testing", and an Assimp integration example is in `extras/meshIO.cpp`. — [Manifold README](https://github.com/elalish/manifold)
- Manifold's users include OpenSCAD, Blender, Godot Engine, BRL-CAD, Babylon.js and trimesh. — [Manifold README](https://github.com/elalish/manifold)

**CGAL**
- Latest **v6.2.1 (2026-09-04)**. Homebrew license is GPL-3.0-or-later, with dependencies boost, eigen, gmp and mpfr. — [CGAL releases](https://github.com/CGAL/cgal/releases); [Homebrew cgal](https://formulae.brew.sh/formula/cgal)
- Licensing: "Approximately, the Kernel and Support libraries are under the LGPL" and most geometric algorithms and data structures are under the GPL (v3+ since CGAL 4.0). Distributing software built on GPL CGAL packages requires releasing your source under the GPL; otherwise you need a commercial license from GeometryFactory. — [CGAL license page](https://www.cgal.org/license.html)
- Distro versions: Ubuntu 24.04 5.6, Ubuntu 26.04 6.1.1, Debian 13 6.0.1, Homebrew/vcpkg/Conan 6.2.1. — [Repology: cgal](https://repology.org/project/cgal/versions)

**libigl**
- Latest v2.6.4 (2026-09-15). GitHub's license detector reports GPL-3.0 because the repo ships `LICENSE.GPL`. The project's license page says libigl is "primarily licensed under MPL2". Files in `include/igl/copyleft` (cgal, comiso, cork, tetgen) carry the wrapped library's copyleft license (tetgen = AGPLv3), and `include/igl/triangle`, `lim`, `matlab` and `mosek` have "uncommon" or commercial licenses. — [libigl GitHub](https://github.com/libigl/libigl); [libigl license](https://libigl.github.io/license/)

**Other mesh libraries**
- meshoptimizer: MIT, latest **v1.3 (2026-09-25)**.
  - `meshopt_simplify` (topology-preserving, with `target_error` as a fraction of mesh extents) needs welded vertices.
  - `meshopt_simplifyWithAttributes` takes attribute weights for normals, vertex colors and UVs.
  - `meshopt_SimplifyPermissive` lets the simplifier collapse across seams, with `meshopt_SimplifyVertex_Protect` locks.
  - `meshopt_simplifySloppy` ignores topology.
  - Packages: vcpkg 1.3; Ubuntu 24.04 ships an old 0.20, Debian 13 0.22; not in Homebrew core.

  — [meshoptimizer README](https://github.com/zeux/meshoptimizer); [Repology: meshoptimizer](https://repology.org/project/meshoptimizer/versions)
- Geogram: BSD-3-Clause (Inria), latest v1.10.1 (2026-09-01). Homebrew 1.10.1 (deps: glfw; formula license also lists LGPL-3.0+/MIT bundled parts). Ubuntu 26.04 ships 1.9.6. — [Geogram LICENSE](https://github.com/BrunoLevy/geogram); [Homebrew geogram](https://formulae.brew.sh/formula/geogram)
- MeshFix V2.1: **dual-licensed GPL-3 / commercial**. Its README says "MeshFix cannot be used for commercial purposes without a proper licensing contract". No tagged releases. — [MeshFix-V2.1 README.txt](https://github.com/MarcoAttene/MeshFix-V2.1)
- VCGlib (MeshLab's core): **GPL-3.0**, latest tag 2025.07. — [vcglib GitHub](https://github.com/cnr-isti-vclab/vcglib)
- OpenMesh: BSD-3-Clause (Homebrew `open-mesh` 11.0.0). Debian 13/Ubuntu 26.04 ship 11.0.0, Ubuntu 24.04 ships 9.0. — [Homebrew open-mesh](https://formulae.brew.sh/formula/open-mesh); [Repology: openmesh](https://repology.org/project/openmesh/versions)
- MeshLib (MeshInspector): "fast mesh boolean, mesh repair, decimation...". Its LICENSE is a **"NON-COMMERCIAL & education LICENSE AGREEMENT"** (a terminable trial-style license, not OSI open source). — [MeshLib LICENSE](https://github.com/MeshInspector/MeshLib)
- Permissive alternatives: Adobe **Lagrange** (Apache-2.0, "A Robust Geometry Processing Library", v6.49.0, 2026-10-05), **pmp-library** (MIT, 3.0.0 from 2023), **geometry-central** (MIT, v1.1.0), **Open3D** (MIT, v0.20.0, 2026-09-16). — [Lagrange](https://github.com/adobe/lagrange); [pmp-library](https://github.com/pmp-library/pmp-library); [geometry-central](https://github.com/nmwsharp/geometry-central); [Open3D](https://github.com/isl-org/Open3D)
- Triangulation: earcut.hpp (ISC, v3.2.4, 2026-09-28, already in the app) and CDT (constrained Delaunay, MPL-2.0, v2.0.1, 2026-10-13). — [earcut.hpp](https://github.com/mapbox/earcut.hpp); [CDT](https://github.com/artem-ogre/CDT)

### Inferences
- **Terrain → closed slab (the app's own code, no library needed).** Take the DEM grid's top surface (2 triangles per cell). Add four side walls by stitching each boundary edge down to a base plane z = z_min − base_thickness, then add a bottom face (two triangles, or a grid triangulation so vertices match). With shared vertex indices this is manifold by construction, and a heightfield has no self-intersections.
- **Buildings → closed prisms.** Extrude each footprint from z_base = (minimum terrain height under the footprint − ε) up to the roof, e.g. with `Manifold::Extrude(polygons, height)` and a translate. Union everything with `BatchBoolean(..., OpType::Add)`. Sinking the base below the terrain ensures overlap, so the union welds buildings into the slab with no gaps.
- **LOD2 or photogrammetry buildings** usually aren't watertight. Run MeshGL `Merge`, check `Status()`, and fall back to the extruded footprint when the import isn't manifold. There is no permissive equivalent of MeshFix in the catalogue above. Lagrange or Geogram are the permissive places to look for repair.
- **Color.** Use `ReserveIDs` to give terrain and each building class its own originalID, or store RGB (or UV) as vertex properties via MeshGL `numProp`. After the boolean, `GetMeshGL()` returns runs by originalID, which feed per-triangle colors or textures into 3MF.
- **Scale for printing.** A 1 km tile printed at 150 mm is 1:6,667 scale, so 3 m-high features become under 0.5 mm. Decimating dense meshes with meshoptimizer before booleans saves time without visible loss. Vertical exaggeration and a minimum building height are design parameters to expose.
- **GPL in a course project.** Using GPL code (CGAL PMP, VCGlib, MeshFix, libdxfrw) is legal for an open course repo, but anything distributed must then be GPL-compatible. For AGPL code (PrusaSlicer, City4CFD) even copying a function triggers that. The permissive stack avoids the question entirely. (Not legal advice.)

### Gaps
- No benchmark comparing Manifold vs CGAL union performance on terrain + thousands of buildings was found.
- I could not confirm whether libigl is still usable header-only in 2.6.x, or the exact license of its `triangle` wrapper.
- How Manifold interpolates property channels (colors, UVs) on newly created intersection vertices is not documented on the class page.

## 3. Slicing: planar cross-sections at height z into closed polygons, and heightfield slicing

### Takeaway
For laser-cut layers, `Manifold::Slice(z)` already returns clean `Polygons` at height z, so no custom slicer is needed once the scene is a Manifold. To hand-roll one, the standard algorithm is:
1. Intersect each triangle with the plane, classifying the degenerate on-plane cases.
2. Chain the segments using mesh-topology keys (edge/vertex IDs) in a hash map. Minetto et al. show the whole pipeline runs in O(n log k + k + m) time.
3. Normalize the loops (outer/holes, orientation) with Clipper2. Clipper2 also handles kerf offsets.

Because terrain plus extruded buildings is a 2.5D heightfield, layers can also be computed directly by thresholding a combined height raster (marching squares, or `gdal_contour -p`).

### Cited Findings
- **Minetto et al., "An Optimal Algorithm for 3D Triangle Mesh Slicing,"** *Computer-Aided Design* 92:1–10 (2017), DOI 10.1016/j.cad.2017.07.001. It slices with a set of parallel planes using a sweep-plane strategy, then builds polygons from unsorted segments in linear time with a hash table. Total time is **O(n log k + k + m)** (n triangles, k planes, m triangle-plane intersections). Reference code is on GitHub. — [rminetto/slicing](https://github.com/rminetto/slicing); [project page](https://pessoal.dainf.ct.utfpr.edu.br/rminetto/projects/slicing/)
- The precursor is Gregori et al., "Slicing Triangle Meshes: An Asymptotically Optimal Algorithm" (2014). — [Gregori publications](https://utfpr-br.academia.edu/RodrigoHabibGregori)
- **Manifold:**
  - `Polygons Slice(double height = 0) const` returns the X-Y cross-section at Z = height.
  - `Polygons Project() const` returns the outline projected onto X-Y, which "often self-intersects".
  - `CrossSection` is a 2D type "guaranteed to be without self-intersections, or overlaps between polygons". It supports EvenOdd/Positive fill construction, `Offset(delta, JoinType = Round, miterLimit = 2.0, circularSegments = 0)` (positive delta grows outer contours and shrinks holes), Booleans, `Simplify(tolerance)` (recommended after Offset), `Decompose()` (one outer contour plus its holes each), `Area()` and `ToPolygons()`.

  — [Manifold class ref](https://manifoldcad.org/docs/html/classmanifold_1_1_manifold.html); [CrossSection class ref](https://manifoldcad.org/docs/html/classmanifold_1_1_cross_section.html)
- **CGAL `Polygon_mesh_slicer`** (CGAL 6.2.1 docs, "Boolean Operations on Meshes" reference, Slicing group):
  - It is a functor that takes a `Plane_3` and outputs polylines (`std::vector<Point_3>`). A polyline is closed when its first and last points coincide, and orientation is consistent relative to face normals.
  - It uses an AABB tree of mesh edges, which can be prebuilt and reused across many z-values. `UseParallelPlaneOptimization` (default true) specializes for axis-aligned planes.
  - An edge shared by two faces that both lie in the plane is not reported, so slicing through a cube's face yields that face's boundary.
  - GPL licensing (see section 2) applies.

  — [CGAL Polygon_mesh_slicer](https://doc.cgal.org/latest/Polygon_mesh_processing/classCGAL_1_1Polygon__mesh__slicer.html)
- **PrusaSlicer** (`src/libslic3r/src/libslic3r/TriangleMeshSlicer.cpp`):
  - Each intersection point records "Where is this intersection point located? On mesh vertex or mesh edge?" (a vertex index or an edge index). Segment chaining is therefore topological, not by float coordinates.
  - Facet cases enumerated: the general case (plane cuts two edges); two vertices on the plane with the third below; two on the plane with the third above; an on-plane edge shared by triangles on both sides; all three vertices on the plane (horizontal facet). Edge types are `feGeneral, feTop, feBottom, feHorizontal`.
  - It reorders each triangle's vertices "so that the first one is the one with lowest Z ... to get all intersection lines in a consistent order (external on the right of the line)". Bottom horizontal facets get reversed point order.
  - Coordinates are scaled to int32. Code comments note `slice_facet()` "may create zero length edges due to rounding".
  - PrusaSlicer is **AGPL-3.0** (latest 2.9.6, 2026-06-25), so its code is a reference to read, not to copy.

  — [PrusaSlicer TriangleMeshSlicer.cpp](https://github.com/prusa3d/PrusaSlicer/blob/master/src/libslic3r/src/libslic3r/TriangleMeshSlicer.cpp); [PrusaSlicer releases](https://github.com/prusa3d/PrusaSlicer/releases); OrcaSlicer mirror of the same lineage showing `slice_facet` return enum NoSlice/Slicing/Cutting: [TriangleMesh.hpp mirror](https://git.trueserve.org/PublicCodeMirror/OrcaSlicer-bambulab/src/commit/9a127ed0160fc41b80cd8ffbac03931546dfc02f/src/libslic3r/TriangleMesh.hpp)
- **Clipper2** (polygon booleans and offsetting, needed for kerf compensation and loop cleanup):
  - License BSL-1.0 (Boost), requires C++17.
  - **The original repo `AngusJohnson/Clipper2` is now archived.** Angus Johnson announced he is "retiring from Clipper2 development". Maintenance moved to **`PolyClipping/Clipper2`** under Seth Hillbrand (founder of KiCad Services), and "Clipper will ... become a C++ only library".
  - Latest version 2.0.1. The new repo published its 2.0.1 release on 2026-10-26; the old repo's 2.0.1 release is dated 2025-12-19.
  - Packaged in Homebrew and vcpkg (2.0.1) and Conan; not in Debian/Ubuntu per Repology.

  — [Clipper2 (archived) README](https://github.com/AngusJohnson/Clipper2); [PolyClipping/Clipper2](https://github.com/PolyClipping/Clipper2); [Homebrew clipper2](https://formulae.brew.sh/formula/clipper2); [Repology: clipper2](https://repology.org/project/clipper2/versions)
- **Heightfield route:** `gdal_contour -p` produces closed band polygons between levels (`-i`, `-fl`, `-e`) with `-amin`/`-amax` attributes. The output GeoJSON rings start and end at the same coordinate. — [gdal_contour](https://gdal.org/en/stable/programs/gdal_contour.html)

### Inferences
- **Hand-rolled slicer recipe** (if not using Manifold):
  1. For each triangle with z_min ≤ z ≤ z_max, classify vertices as above, below or on the plane. The simplest robust trick for degeneracies is to slice at z + ε, with ε far below print resolution, so no vertex lies exactly on the plane and only the "general" case remains.
  2. Compute the two edge crossings by linear interpolation.
  3. Key each crossing by its undirected mesh edge (vmin, vmax), which is shared by exactly two triangles in a manifold mesh, in an `unordered_map`.
  4. Link segments head-to-tail into loops. Orient each segment using the triangle normal (outside on the right), as PrusaSlicer does.
  5. Feed the loops to Clipper2 `Union` with `FillRule::NonZero` or `EvenOdd` to fix tiny self-intersections and get outer/hole structure.
  6. Apply `InflatePaths(paths, ±kerf/2, JoinType::Miter or Round, EndType::Polygon)`.
- **2.5D shortcut.** Terrain + extruded buildings is a heightfield, so the solid region at layer z is exactly {(x,y) : H(x,y) ≥ z}, where H = max(DEM, building roof height raster). That allows two approaches:
  - Run marching squares on H at each level, or use `gdal_contour -p -fl ...` on an H GeoTIFF.
  - Compute analytically: Clipper2-union the terrain contour polygon at z with the footprints of buildings whose roof ≥ z.

  This avoids 3D mesh booleans entirely for laser cutting. Overhanging LOD2/photogrammetry geometry is the only case needing true mesh slicing.
- **Stacking.** Laser-cut "layer" usually means a sheet of thickness t, so layer i spans [z_i, z_i + t]. The cut outline should be the slice at the layer's **bottom** for stacked contours, so each upper sheet sits within the one below. The engraving/color image should show what is visible from above within the band (see section 4).

### Gaps
- I did not obtain the full Minetto paper text for its exact degenerate-case handling, only the abstract and project page.
- Whether Manifold's `CrossSection` still uses Clipper2 internally in v3.5.x is unresolved: the Homebrew formula depends on clipper2, while the docs suggest Manifold's own predicates.
- No authoritative source was fetched confirming that GDAL's contouring uses marching squares.

## 4. Writing outputs: 3MF/STL/OBJ for printing; SVG/DXF + per-layer PNG for laser cutting

### Takeaway
Use **lib3mf** (BSD-2-Clause, v2.5.0) for 3MF with per-triangle colors (`ColorGroup`) or textures (`Texture2DGroup`). It also exposes the 3MF Slice extension (`AddSliceStack`). Get it via FetchContent/vcpkg or the prebuilt SDK, because apt ships the obsolete 1.8.1 and Homebrew core lacks it. Binary STL, OBJ+MTL, SVG and ASCII DXF are simple enough to hand-write, which avoids GPL DXF libraries (dxflib and libdxfrw are both GPL). Per-layer color PNGs are easiest via an offscreen FBO orthographic render with clip planes, written out with the app's existing stb_image_write.

### Cited Findings
- **lib3mf:**
  - BSD-2-Clause, latest **v2.5.0 (2026-02-24)**, runs on Windows/Linux/macOS, and its README recommends the "precompiled binary SDK". It bundles libzip 1.10.1, zlib 1.3.1, cpp-base64 and fast-float.
  - CMake options `USE_INCLUDED_ZLIB`, `USE_INCLUDED_LIBZIP`, `USE_INCLUDED_SSL` (LibreSSL) all default to ON, and `CMAKE_CXX_STANDARD 17`.
  - The C++ binding header (`lib3mf_implicit.hpp`) exposes `AddMeshObject`, `SetGeometry`, `AddBuildItem`, `AddColorGroup`, `AddTexture2DGroup`, `AddTexture2DFromAttachment`, `SetTriangleProperties`, `SetObjectLevelProperty`, `AddBaseMaterialGroup`, `AddCompositeMaterials`, `AddMultiPropertyGroup`, **`AddSliceStack`**, `QueryWriter` and `WriteToFile`.

  — [lib3mf README](https://github.com/3MFConsortium/lib3mf); [lib3mf CMakeLists](https://github.com/3MFConsortium/lib3mf/blob/develop/CMakeLists.txt); [lib3mf C++ bindings](https://github.com/3MFConsortium/lib3mf/blob/develop/Autogenerated/Bindings/Cpp/lib3mf_implicit.hpp)
- The lib3mf docs page shows "v2.5.0" in the title but a "v2.3.2" badge, so the docs are internally inconsistent. — [lib3mf docs](https://lib3mf.readthedocs.io/en/latest/)
- **lib3mf packaging pitfall:** Debian 13, Ubuntu 24.04 and Ubuntu 26.04 all package **lib3mf 1.8.1** (the legacy 1.x API), vcpkg has 2.5.0, and Homebrew core has no lib3mf formula. — [Repology: lib3mf](https://repology.org/project/lib3mf/versions); [Homebrew API (404 for lib3mf)](https://formulae.brew.sh/api/formula/lib3mf.json)
- Manifold recommends 3MF over STL ("STL ... lossy and inefficient ... no guarantee that the re-imported mesh will still be manifold"). — [Manifold README](https://github.com/elalish/manifold)
- **DXF libraries are GPL:**
  - dxflib (RibbonSoft/QCAD) is "GPLv2 or greater (for open source projects); Commercial License (for proprietary projects)".
  - libdxfrw (LibreCAD) is **GPL-2.0**, latest tag v0.5.12.

  — [dxflib docs](https://qcad.org/en/dxflib-documentation); [libdxfrw GitHub](https://github.com/LibreCAD/libdxfrw)
- simple-svg (C++ SVG writer) is BSD-3-Clause, but its last release was v1.0.1 (2021). It is a fork of a legacy Google Code project. — [simple-svg GitHub](https://github.com/adishavit/simple-svg)
- Other export references: QGIS's `Qgs3DSceneExporter` saves the 3D scene to OBJ and has options for scale, texture export, normal export and terrain resolution, plus a terrain export toggle since QGIS 4.0. In 4.1-master, `save()` takes an export-format argument (default OBJ) and precision. The class is not available in Python bindings. OSM2World exports glTF/glb/OBJ/POV and optionally a 3D Tiles `.tileset.json`. — [Qgs3DSceneExporter API (4.1 master)](https://api.qgis.org/api/classQgs3DSceneExporter.html); [Qgs3DSceneExporter 3.16](https://qgis.org/api/3.16/classQgs3DSceneExporter.html); [OSM2World site](https://osm2world.org/); [OSM2World FOSDEM 2026 slides](https://fosdem.org/2026/events/attachments/BMMGNT-osm2world_3d_rendering_openstreetmap_data/slides/266053/osm2world_49jn01v.pdf)

### Inferences
These follow from well-known format specs that were not re-fetched this session; verify the details while implementing.
- **Binary STL** (about 30 lines): 80-byte header, uint32 triangle count, then per triangle 12 float32 (normal + 3 vertices) and a uint16 attribute count, so 50 bytes each in little-endian. It has no color in the standard, so it suits single-color FDM only.
- **OBJ + MTL + texture** (hand-written): `v`/`vt`/`vn`/`f` lines, `mtllib`/`usemtl`, and `map_Kd terrain.jpg` reusing the downloaded Esri imagery mosaic written with stb_image_write. Vertex colors are a common but non-standard `v x y z r g b` extension. This fits full-color print services and Blender round-trips.
- **3MF**: per-triangle colors via a ColorGroup (e.g. one color per building class, or terrain colors sampled from imagery at each vertex), or textures via Texture2DGroup (imagery as PNG attachment plus per-vertex UVs). Use mm units and a single merged mesh object from Manifold.
- **SVG cut files** (hand-written): one `<path d="M ... Z">` per loop with `fill-rule="evenodd"`, holes included in the same path. Set `width`/`height` in `mm` and a `viewBox` in mm so laser software imports at true scale. Use one file per layer, or one file with a `<g>` per layer laid out on a sheet. Add registration holes or alignment marks at identical XY in every layer.
- **DXF** (hand-written ASCII): a minimal `ENTITIES` section with closed `LWPOLYLINE` entities (or R12 `POLYLINE`/`VERTEX`/`SEQEND` for maximum compatibility). That is a few dozen lines and avoids the GPL libraries.
- **Per-layer color PNG, option A (GPU):**
  1. Reuse the renderer, using an FBO at the target DPI (e.g. 300 DPI → px = mm / 25.4 × 300).
  2. Set an orthographic top-down projection whose extent matches the SVG viewBox exactly.
  3. Enable `gl_ClipDistance` planes keeping only z ∈ [z_i, z_top]; this works in GL 3.0+ and therefore in macOS's GL 4.1 core profile.
  4. Read back with `glReadPixels`, flip vertically, and write with `stbi_write_png`.
  5. Optionally mask with the rasterized slice polygon so pixels outside the cut outline are transparent.
- **Per-layer color PNG, option B (CPU):** rasterize the slice polygon with a scanline fill. For each pixel, sample the color of the topmost surface at (x,y): the imagery texel for terrain, or the building color. For a 2.5D scene that equals what option A renders, but it needs no GL context, so it can run headless in tests and in CI/WSL without a GPU.
- **Alignment rule:** derive the SVG coordinate transform, the PNG projection matrix and the 3MF/STL vertex scaling from one `FabricationFrame` object (origin, mm-per-meter scale, vertical exaggeration, layer thickness), so all outputs register.

### Gaps
- I did not confirm lib3mf's `FetchContent` friendliness in practice (e.g. whether `add_subdirectory` works cleanly or the ACT-generated bindings complicate it).
- No maintained, permissively licensed C++ DXF writer was found. The netDxf-style libraries found are C#.
- How laser software (LightBurn, Inkscape) treats SVG units was not researched; another researcher covers fabrication rules.

## 5. Software design: structuring the extension (Adapter / Strategy / Facade) and reference architectures

### Takeaway
Reference tools separate a core geometry library from GUI and per-format writers. PrusaSlicer keeps `libslic3r` as a standalone core with its slicer there. QGIS isolates 3D export in a dedicated `Qgs3DSceneExporter` with per-entity parsers and format/options parameters. OSM2World exposes conversion as library plus CLI subcommands with multiple output targets. For Gopher GIS that maps to: per-source Adapters producing a common `SceneModel`; a `SolidBuilder` (Manifold); a `Slicer`; and `Exporter` strategies (STL/OBJ/3MF/SVG/DXF/PNG), all behind an `ExportFacade`.

### Cited Findings
- PrusaSlicer places mesh slicing in its core library at `src/libslic3r/include/libslic3r/TriangleMeshSlicer.hpp` and `src/libslic3r/src/libslic3r/TriangleMeshSlicer.cpp`. The core library has its own include/src tree. License AGPL-3.0. — [PrusaSlicer repo](https://github.com/prusa3d/PrusaSlicer)
- QGIS `Qgs3DSceneExporter`:
  - It is an entity "that handles the exporting of 3D scenes".
  - Building export objects is split per entity: one method creates terrain export objects from the terrain entity, and `parseVectorLayerEntity` handles vector layers, returning false if no 3D object could be extracted.
  - Export options include scale, texture export, normals and terrain resolution, with a terrain toggle since 4.0.
  - `save()` gained a format parameter (default OBJ) and precision.

  QGIS is GPL-2.0, latest 3.44.15 LTR. — [Qgs3DSceneExporter (master)](https://api.qgis.org/api/classQgs3DSceneExporter.html); [Qgs3DSceneExporter header](https://github.com/qgis/QGIS/blob/9fe793ae965a5d2150eddebb8aba195e1080d7cb/src/3d/qgs3dsceneexporter.h); [QGIS GitHub](https://github.com/qgis/QGIS)
- OSM2World's CLI has subcommands `convert`, `server` (3D Tiles requests) and `tileset`. It can be used as a Java library, and glTF is its most feature-rich output. — [OSM2World FOSDEM 2026 slides](https://fosdem.org/2026/events/attachments/BMMGNT-osm2world_3d_rendering_openstreetmap_data/slides/266053/osm2world_49jn01v.pdf); [OSM2World Prototype Fund report](https://www.prototypefund.de/uploads/projects/Runde-16/Abschlussberichte/Abschlussbericht_OSM2World.pdf)
- Manifold separates file I/O from geometry and recommends dedicated I/O libraries ("we strongly recommend using existing packages that focus on 3D file I/O"). Its Assimp bridge lives in `extras/`. — [Manifold README](https://github.com/elalish/manifold)

### Inferences
Suggested structure for Gopher GIS, mapped onto the existing fetch → cache → parse → mesh → render pipeline:
- **Adapters (data sources):** `IElevationSource` (ArcAsciiGridAdapter (existing), GeoTiffAdapter (GDAL, optional)) and `IBuildingSource` (OverpassBuildingAdapter (existing), CityJsonAdapter, GltfAdapter (cgltf), ObjPlyAdapter (tinyobjloader/happly), LazPointCloudAdapter (laz-perf → DSM raster)). Each adapter converts raw data into common domain types (`HeightGrid`, `BuildingMesh{triangles, colors/uv, semantic}`) in the app's local-meters frame. A `CoordinateTransformer` wraps the existing lat/lon → meters code, with a PROJ-backed implementation added later behind the same interface.
- **Facade over fetching:** the existing libcurl + disk cache becomes `DataService::get(request)`, used by all adapters, so caching and HTTP stay in one place.
- **Builder:** `SolidBuilder` turns `HeightGrid` + `BuildingMesh[]` into a closed `Manifold` (slab construction plus BatchBoolean union), with `FabricationFrame` (scale, exaggeration, base thickness) as a value object.
- **Slicer (Strategy):** `ISlicer::slice(z) → vector<Polygon2D>`, with implementations `ManifoldSlicer` (mesh) and `HeightfieldSlicer` (marching squares on H). The latter is unit-testable without any 3D library.
- **Exporters (Strategy + Template Method):** `IMeshExporter` (StlExporter, ObjExporter, ThreeMfExporter) and `ILayerExporter` (SvgLayerExporter, DxfLayerExporter, PngLayerExporter). An `ExportJob`/`ExportFacade` runs build → slice → write for the chosen strategies. A small factory or registry maps a file extension or UI choice to its exporter, so the NanoGUI dialog never touches format code.
- **Testability:** keep exporters pure (input domain objects, output byte streams or `std::ostream`). The OpenGL-based PNG strategy should sit behind an interface so CI/WSL without a GPU can use the CPU rasterizer strategy.
- This mirrors the cited references: a GUI-free core like libslic3r, per-entity export parsing like QGIS, and library plus CLI like OSM2World. A CLI target (`gopher_export --bbox ... --out ...`) would make grading and testing easier.

### Gaps
- I did not fetch Blender's exporter architecture (e.g. `io_scene_*` / `ExportHelper`) or PrusaSlicer's GUI-vs-core layering docs, so no citations for those.
- No published OSS "GIS → laser-cut layers" C++ pipeline was found to use as a direct reference.

## 6. Cross-platform build pitfalls (Linux apt, macOS Apple Silicon Homebrew, WSL)

### Takeaway
The biggest traps are packaging gaps and stale versions:
- **PDAL** is absent from current Debian/Ubuntu.
- **lib3mf** apt packages are the obsolete 1.8.1, and lib3mf is not in Homebrew core.
- **meshoptimizer** and **CGAL** on Ubuntu 24.04 are years old.
- **tinygltf**'s distro packages use a different (legacy C++) API from upstream v3.
- **GDAL** is heavy everywhere.
- **WSL** OpenGL depends on the distro's Mesa: Mesa's D3D12 backend reached GL 4.6 in development (Nov 2023), but older WSLg installs report only GL 3.3–4.2, below the app's 4.3 requirement.

Header-only or small libraries via CMake FetchContent avoid most of this.

### Cited Findings
- Package availability snapshot (Repology, 2026-11-01). "—" means not listed.

| Library | Ubuntu 24.04 | Ubuntu 26.04 | Debian 13 | Homebrew | vcpkg |
|---|---|---|---|---|---|
| GDAL | 3.8.4 | 3.12.2 | 3.10.3 | 3.13.3 | 3.12.4 |
| PROJ | 9.4.0 | 9.7.1 | 9.6.0 | 9.9.0 | 9.9.0 |
| PDAL | — | — | — | 2.10.2 | 2.10.1 |
| CGAL | 5.6 | 6.1.1 | 6.0.1 | 6.2.1 | 6.2.1 |
| Assimp | 5.3.1 | 6.0.4 | 5.4.3 | 6.0.5 | 6.0.5 |
| meshoptimizer | 0.20 | 0.22 | 0.22 | — | 1.3 |
| lib3mf | 1.8.1 | 1.8.1 | 1.8.1 | — | 2.5.0 |
| Clipper2 | — | — | — | 2.0.1 | 2.0.1 |
| LASzip | 3.5.0 | 3.5.0 | 3.5.0 | 3.5.0 | 3.5.0 |
| OpenMesh | 9.0 | 11.0.0 | 11.0.0 | 11.0.0 | 11.0 |
| tinygltf | 2.8.20 | 2.9.7 | 2.9.5 | — | 3.0.0 |
| tinyobjloader | 2.0.0~rc10 | 2.0.0~rc13 | 2.0.0~rc13 | — | 2.0.0rc13 |

  Manifold is in Homebrew (3.5.4) and vcpkg but not apt. — [Repology](https://repology.org/); [Homebrew manifold](https://formulae.brew.sh/formula/manifold); [Launchpad](https://launchpad.net/ubuntu/+source/manifold)
- Homebrew dependency weight: gdal has 44 direct deps, pdal 15 (incl. gdal), cgal 4 (boost, eigen, gmp, mpfr), manifold 2 (clipper2, tbb), proj 1 (libtiff), clipper2/assimp/laszip 0. — [Homebrew formulae](https://formulae.brew.sh/)
- Ubuntu dropped PDAL after 22.04 (jammy; last 2.3.0), and Debian dropped it after bullseye (last 2.2.0). — [Launchpad: pdal](https://launchpad.net/ubuntu/+source/pdal); [Debian sources: pdal](https://sources.debian.org/src/pdal/)
- WSL OpenGL:
  - Microsoft's Mesa D3D12 Gallium driver implemented the remaining extensions for **OpenGL 4.6**, merged to Mesa Git (Phoronix, 19 Nov 2023), aimed at WSLg. Earlier work brought GL 4.4, with 4.5 for Mesa 24.0.
  - Users have reported WSLg GL core profile versions of **3.3 (Mesa 21.2.6)** and **4.2 (Mesa 23.0.4)** on older Mesa.
  - The WSLg wiki notes that the d3d12 backend defaults to the first enumerated integrated GPU on newer Mesa unless one is selected.

  — [Phoronix: OpenGL 4.6 on D3D12](https://www.phoronix.com/news/Microsoft-OpenGL-4.6-D3D12); [Phoronix: OpenGL 4.4 on D3D12](https://www.phoronix.com/news/OpenGL-4.4-On-D3D12); [WSLg issue #666](https://github.com/microsoft/wslg/issues/666); [NCHC blog on WSLg OpenGL](https://viml.nchc.org.tw/?p=811); [WSLg GPU selection wiki](https://github.com/microsoft/wslg/wiki/GPU-selection-in-WSLg)
- Version and toolchain constraints:
  - fastgltf ≥ 1.0 requires C++20, versus the app's C++17.
  - cesium-native requires vcpkg, GCC 11+ and Clang 12+.
  - PROJ requires CMake ≥ 3.22.1.
  - Manifold, lib3mf and Clipper2 are C++17.

  — [fastgltf README](https://github.com/spnda/fastgltf); [cesium-native setup](https://github.com/CesiumGS/cesium-native/blob/main/doc/topics/developer-setup.md); [PROJ install](https://proj.org/en/latest/install.html#build-requirements); [Manifold CMakeLists](https://github.com/elalish/manifold/blob/master/CMakeLists.txt); [lib3mf CMakeLists](https://github.com/3MFConsortium/lib3mf/blob/develop/CMakeLists.txt); [Clipper2 README](https://github.com/AngusJohnson/Clipper2)
- Clipper2 FetchContent URLs should now point at `PolyClipping/Clipper2`, since the original repo is archived. — [Clipper2 README](https://github.com/AngusJohnson/Clipper2)

### Inferences
- **Prefer FetchContent with pinned tags** for Manifold (`MANIFOLD_TEST=OFF`, `MANIFOLD_PAR=OFF`, `MANIFOLD_CBIND=OFF`, `BUILD_SHARED_LIBS=OFF`), Clipper2, meshoptimizer, earcut, cgltf, tinyobjloader, happly, laz-perf and lib3mf. This gives identical versions on all three platforms and avoids the stale Ubuntu 24.04 packages. Typical WSL images are Ubuntu 24.04 LTS, and Ubuntu 26.04 only recently became available.
- **Make GDAL/PROJ/PDAL optional** behind `option(GOPHER_WITH_GDAL ...)` with `find_package`. Students on Homebrew (`brew install gdal`) or apt (`libgdal-dev`) can enable GDAL. PDAL is effectively Homebrew/conda/vcpkg-only now, so do not make it required.
- **macOS caps OpenGL at 4.1.** The app already handles this, and the FBO/clip-plane PNG approach works in 4.1. Apple Silicon Homebrew installs to `/opt/homebrew`, so CMake should rely on `find_package` / `CMAKE_PREFIX_PATH` rather than hard-coded `/usr/local` paths.
- **WSL:** students should check `glxinfo -B`. If the core profile is under 4.3, export features should still work headless via the CPU rasterizer strategy and file outputs. This argues for keeping export independent of the GL context.

### Gaps
- I did not verify the Mesa version that Ubuntu 24.04/26.04 ship for WSLg, or whether current WSLg defaults expose GL 4.6.
- I did not test FetchContent builds of lib3mf or Manifold on Apple Silicon.
- vcpkg/Conan were not evaluated as a class-wide package manager.

## 7. Recommended minimal stack and key algorithms (synthesis)

### Takeaway
Minimal permissive stack: keep the current deps (nlohmann/json, earcut.hpp, stb, libcurl, glm). Add **Manifold** (solid union + slicing), **Clipper2** (2D cleanup/kerf), **meshoptimizer** (decimation), **lib3mf** (colored 3MF), and **cgltf + tinyobjloader + happly + laz-perf** (input formats). Hand-write STL/OBJ/SVG/DXF/PNG writers. Every addition is MIT/BSD/Apache/BSL/ISC; GDAL/PROJ are optional MIT add-ons. Avoid GPL/AGPL/non-commercial libraries: CGAL PMP, VCGlib, MeshFix, libdxfrw/dxflib, PrusaSlicer code, City4CFD, MeshLib.

### Cited Findings
- License and version summary of the recommended picks:

| Library | License | Latest version | Source |
|---|---|---|---|
| Manifold | Apache-2.0 | v3.5.4 | [GitHub](https://github.com/elalish/manifold) |
| Clipper2 | BSL-1.0 | 2.0.1, now at PolyClipping | [GitHub](https://github.com/PolyClipping/Clipper2) |
| meshoptimizer | MIT | v1.3 | [GitHub](https://github.com/zeux/meshoptimizer) |
| lib3mf | BSD-2 | v2.5.0 | [GitHub](https://github.com/3MFConsortium/lib3mf) |
| cgltf | MIT | v1.15 | [GitHub](https://github.com/jkuhlmann/cgltf) |
| tinyobjloader | MIT | v2.0.0rc13 | [GitHub](https://github.com/tinyobjloader/tinyobjloader) |
| happly | MIT | v1.1.0 | [GitHub](https://github.com/nmwsharp/happly) |
| laz-perf | Apache-2.0 | 3.4.0 | [GitHub](https://github.com/hobuinc/laz-perf) |
| copc-lib | BSD | v2.6.3 | [GitHub](https://github.com/RockRobotic/copc-lib) |
| earcut.hpp | ISC | v3.2.4 | [GitHub](https://github.com/mapbox/earcut.hpp) |
| GDAL (optional) | MIT | v3.13.3 | [GitHub](https://github.com/OSGeo/gdal) |
| PROJ (optional) | MIT | 9.9.0 | [Homebrew](https://formulae.brew.sh/formula/proj) |

- Libraries to avoid, and why:

| Library | Issue | Source |
|---|---|---|
| CGAL algorithms | GPL-3.0+ | [CGAL](https://www.cgal.org/license.html) |
| VCGlib | GPL-3.0 | [GitHub](https://github.com/cnr-isti-vclab/vcglib) |
| MeshFix | GPL-3 / commercial | [GitHub](https://github.com/MarcoAttene/MeshFix-V2.1) |
| libdxfrw | GPL-2.0 | [GitHub](https://github.com/LibreCAD/libdxfrw) |
| dxflib | GPLv2+ / commercial | [QCAD](https://qcad.org/en/dxflib-documentation) |
| PrusaSlicer | AGPL-3.0 | [GitHub](https://github.com/prusa3d/PrusaSlicer) |
| City4CFD | AGPL-3.0 | [GitHub](https://github.com/tudelft3d/City4CFD) |
| Untwine | GPL-3.0 | [GitHub](https://github.com/hobuinc/untwine) |
| MeshLib | non-commercial/education license | [GitHub](https://github.com/MeshInspector/MeshLib) |
| cesium-native | heavy vcpkg build, unstable pre-1.0 API | [README](https://github.com/CesiumGS/cesium-native) |

- Key algorithm references:
  - Minetto et al. 2017 O(n log k + k + m) slicing with hash-table contour building. — [rminetto/slicing](https://github.com/rminetto/slicing)
  - PrusaSlicer's topological (vertex/edge-ID) intersection bookkeeping and facet case enumeration. — [TriangleMeshSlicer.cpp](https://github.com/prusa3d/PrusaSlicer/blob/master/src/libslic3r/src/libslic3r/TriangleMeshSlicer.cpp)
  - CGAL slicer's closed-polyline convention and its omission of coplanar shared edges. — [CGAL docs](https://doc.cgal.org/latest/Polygon_mesh_processing/classCGAL_1_1Polygon__mesh__slicer.html)
  - Manifold's guaranteed-manifold Boolean. — [Manifold wiki link in README](https://github.com/elalish/manifold)
  - meshoptimizer's error-bounded, attribute-aware simplification. — [meshoptimizer README](https://github.com/zeux/meshoptimizer)
  - gdal_contour polygon bands for heightfield layering. — [gdal_contour](https://gdal.org/en/stable/programs/gdal_contour.html)

### Inferences
- **Suggested end-to-end export pipeline:**
  1. Adapters produce a `HeightGrid` and `BuildingMesh[]` in local meters.
  2. Apply `FabricationFrame` scaling to mm.
  3. Decimate imported meshes (meshoptimizer).
  4. Build the closed terrain slab and building prisms or meshes, with the building bases sunk into the slab.
  5. Run Manifold `BatchBoolean(Add)` and check `Status()`.
  6. Export 3MF (lib3mf, colors via ColorGroup or imagery via Texture2DGroup), STL (hand-written) and OBJ+MTL+JPG (hand-written).
  7. For each layer z_i: `Slice(z_i)` (or the heightfield threshold), Clipper2 union + simplify, kerf offset, then write SVG/DXF.
  8. Render or rasterize the band [z_i, z_top] top-down with the same frame and write the PNG.
- **Implementation order for a sprint plan:**
  - Lowest risk and value-first: hand-written STL/OBJ; the slab construction; the heightfield slicer + SVG.
  - Then: Manifold union, 3MF with color, and the PNG renderer.
  - New data sources (CityJSON, glTF, LAZ) last, since each is an independent adapter.
- **Optional-but-useful:** Manifold's `Project()` gives a building/terrain silhouette for a base plate outline. `CrossSection::Offset` can replace Clipper2 for kerf if the team wants one fewer dependency, subject to the unresolved question of Clipper2 inside Manifold.

### Gaps
- No end-to-end open-source C++ "GIS scene → 3MF + laser layers" project was found to validate this stack against.
- Build time and binary size impact of Manifold + lib3mf on the student machines was not measured.
- Per-vertex color interpolation behavior in Manifold booleans should be tested empirically before relying on it for imagery-colored terrain.
