# Problem description: realistic 3D buildings for Gopher GIS export

## Context

- **Project:** Gopher GIS prototype (MapViewer). Team extension: *Export to 3D Print*,
  which exports a 3D volume as matching stacks of slice images and cutting-plane images
  for a sliced physical model.
- **Observation:** the 3D view shows untextured blocks for buildings, while the real
  campus buildings have brick, stone cornices, glass curtain walls, window grids,
  setbacks, rooftop penthouses and overhangs.
- **First idea considered:** buy an off-the-shelf 3D scanner. Rejected: no budget.

## Claims checked against the code and data

### 1. Buildings are untextured blocks: true

- Each building is its 2D outline extruded straight up into a prism with a flat roof
  (`extrudeFootprint`, `src/Buildings.cpp:357`). In GIS terms this is an **LOD1 block
  model**.
- The prism stands on the lowest ground point under its outline
  (`src/Buildings.cpp:381-386`).
- The color is not real data. `buildingColor()` (`src/Buildings.cpp:156`) hashes the
  building ID into a blue-grey shade "so neighbors are easy to tell apart."
- **Correction:** the *ground* is textured. The terrain shader samples Esri World
  Imagery draped on the DEM (`src/Graphics.cpp:73-84`). The stadium field looks right
  only because the satellite photo shows through the hole in the stadium's multipolygon
  outline. Roofs do not get the imagery.

### 2. Data comes from Overpass/OSM, and height is inferred from tags: true, but there is almost nothing to infer from

- Overpass is a read-only query service over OpenStreetMap data. Footprints come from
  closed ways and multipolygon relations, with coordinates included inline (`out geom`).
- Height rule (`buildingHeight`, `src/Buildings.cpp:195`):
  1. the `height` tag if present;
  2. else `building:levels` × 3 m (`config::kMetersPerLevel`);
  3. else 8 m (`config::kDefaultBuildingHeight`).

Measured tag coverage in the downloaded file
`data/osm/buildings_44.939_-93.288_45.009_-93.168.json`:

| Area | Buildings | `height` tag | `building:levels` only | Default 8 m |
|---|---|---|---|---|
| Whole download area (S 44.939, W -93.288, N 45.009, E -93.168) | 50,754 | 90 (0.2%) | 4,300 (8.5%) | 46,364 (91.4%) |
| Campus 3D scene in the screenshot (S 44.97257, W -93.23273, N 44.98034, E -93.21899) | 109 | **0** | 44 | 65 (60%) |

Other OSM 3D and appearance tags across the whole area are nearly empty:

| Tag | Count | Share |
|---|---|---|
| `roof:shape` | 2,277 | 4.5% |
| `building:material` | 380 | 0.7% |
| `roof:material` | 92 | 0.2% |
| `building:colour` | 30 | 0.1% |
| `building:min_level` | 21 | <0.1% |
| `roof:colour` | 13 | <0.1% |
| `min_height`, `roof:height` | 1 each | <0.1% |

- **Correction:** OSM's schema *can* describe roof shapes, multi-height building parts
  (`building:part` + `min_height`), colors and materials. The app ignores them all.
- The Overpass query selects only `building=*`, so separate `building:part` features
  are never downloaded.
- OSM holds no facade imagery by design.

### 3. A 3D scanner would work: only partly

- Handheld and consumer scanners are designed for objects within arm's reach.
  Building-scale capture is a different class of equipment.
- **Budget is not the only blocker; scale is.** There are ~50,000 buildings in the
  area and 109 in one campus view.

## The problem

Gopher GIS's internal world model has two parts:

1. **Terrain:** a 2.5D heightfield, the USGS 10 m bare-earth DEM with a satellite
   photo draped on top. A heightfield stores one height per (x, y), so it cannot
   represent overhangs, bridges or underpasses.
2. **Buildings:** LOD1 prisms, each a footprint × one height (mostly guessed), with
   a flat roof and a made-up color.

A realistic model, for rendering or for fabrication, needs three things this one lacks.

- **Geometry:** true heights, roof shapes, setbacks and parts of different heights,
  rooftop penthouses, recessed or cantilevered ground floors, bridges.
- **Appearance:** facade color, material and texture (brick, stone, glass, window
  grids). The satellite photo is top-down only, so it never sees walls, and roofs are
  not textured either.
- **Alignment:** appearance must be registered to geometry in the same coordinate
  frame. The extension's slice-image stack needs, for slice *k*, the wall color at
  height *k*.

**Why this matters for the extension specifically:** every horizontal slice of a prism
is the same footprint. With LOD1 buildings, the slice stack carries no information
beyond footprint and height. Slicing only becomes meaningful once the geometry is real.

## Constraints

- **Budget:** $0.
- **Scale:** the whole area holds tens of thousands of buildings.
- **Licensing:** any data used must allow derived models, export, physical
  fabrication and sharing. Google Street View and Google 3D Tiles, among others, do
  not allow this.
- **Integration:** must fit the app's C++ fetch → cache → parse → mesh pipeline.
- **Timeline:** Sprints 2-5, through mid-December 2026.

## Scope decisions from the team member (2026-11-01)

- **Print scale is undecided** by the team, instructor and TAs. Cover both:
  - **(a) one or a few buildings in high detail.** About 1:500 puts a 100 m building
    on a 200 mm bed, where one 3 m floor is 6 mm, so windows are visible.
  - **(b) the whole area at low detail.** About 1:21,500 puts the 4.3 × 3.5 km scene
    on a 200 mm bed, where one 3 m floor is 0.14 mm, so facade texture is invisible.
- **Output** can be 3D printing, laser cutting (stacked paper or wood layers), or both.
  Keep the team free to do either. Prefer one "universal" format or pipeline that feeds
  both.

## Reproducing the measurements

Run from the root of this repository (`python3 -I` keeps local files from shadowing imports):

```python
# whole-area tag coverage
import json, collections
els = json.load(open("data/osm/buildings_44.939_-93.288_45.009_-93.168.json"))["elements"]
c = collections.Counter()
for e in els:
    t = e.get("tags", {}); h, l = "height" in t, "building:levels" in t
    c["height"] += h; c["levels_only"] += l and not h; c["neither"] += not h and not l
print(len(els), dict(c))
```

```python
# campus-scene coverage (building centroid inside the screenshot's scene bounds)
import json
S, N, W, E = 44.97257, 44.98034, -93.23273, -93.21899
n = h = l = 0
for e in json.load(open("data/osm/buildings_44.939_-93.288_45.009_-93.168.json"))["elements"]:
    g = e.get("geometry") or [p for m in e.get("members", []) for p in (m.get("geometry") or [])]
    if not g: continue
    lat = sum(p["lat"] for p in g) / len(g); lon = sum(p["lon"] for p in g) / len(g)
    if S <= lat <= N and W <= lon <= E:
        t = e.get("tags", {}); n += 1; h += "height" in t; l += "building:levels" in t and "height" not in t
print(n, h, l, n - h - l)
```
