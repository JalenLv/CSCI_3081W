# Measured Building Heights from Lidar

*Sprint 2 proof of concept · Qiming Lyu · Team Export to 3D Print (Group 9) · CSCI 3081W, Fall 2026*

This folder measures the height of every building in the default Gopher GIS scene from 2022 USGS lidar[^1] and writes the heights to one JSON file. To try it, run this from the repository root (the folder that holds `poc/`):

```
python3 poc/measured-heights/height.py "Walter Library"
```

## What this proof of concept is

The Sprint 1 prototype draws each building as its OpenStreetMap (OSM) footprint[^2] pushed straight up to one height with a flat roof. 3D city modeling calls this form LOD1.[^3] The height is a guess: the OSM `height` tag, else `building:levels` × 3 m, else 8 m. In the default scene, 334 of the 595 buildings get the 8 m default, and only 7 have a `height` tag.

My Writing 5 ([`../../docs/qiming-lyu/writing-5.md`](../../docs/qiming-lyu/writing-5.md)) designs *measured building geometry*. There, geometry means a building's solid shape: its height, its roof and its massing.[^4] Design 1 keeps the flat block and replaces the guessed height with a measured one. It has two halves:

- **Offline (this PoC).** A script computes each lidar point's height above ground,[^5] collects the points inside each OSM footprint, and takes a high percentile[^6] of their heights as the building's height. It writes one file, `heights_<S>_<W>_<N>_<E>.json`, keyed by OSM type and id (`way/123`, `relation/456`).
- **In the app (not built yet).** A `LidarHeightSource` reads that file. It is the first source in a `HeightResolver`, which falls back to the OSM tags and then to 8 m (Writing 5, Figure 1).

This PoC has no Gopher GIS plugin. The instructors' new GopherGIS framework is released in steps, and it does not have a buildings layer yet, so a height source has nothing to plug into. The heights file is the interface between the two halves. It is named like the buildings file and sits beside it in `poc/measured-heights/data/`. Until the app half exists, `height.py` shows from the command line what a `LidarHeightSource` would answer, next to what the Sprint 1 prototype guessed.

## The lidar

![2022 USGS lidar of campus: Bruininks Hall, Smith Hall and Kolthoff Hall](../../docs/qiming-lyu/lidar-view-1.webp)

**Figure 1.** The 2022 USGS lidar of campus in the official viewer. The oval is Robert H. Bruininks Hall. The square building with a courtyard (upper right) is Smith Hall, and the stepped building below it is Kolthoff Hall. The wing that joins Kolthoff to Smith has no OSM footprint, so it is not measured.

![2022 USGS lidar of campus: Kenneth H Keller Hall and Lind Hall](../../docs/qiming-lyu/lidar-view-2.webp)

**Figure 2.** The same lidar about 250 m to the east. The long wing on the right, with the diagonal arm, is Kenneth H Keller Hall. The building on the left with the hipped roof is Lind Hall.

The lidar has about 63 points per square meter, so every roof is a dense surface of points. That surface is what the PoC measures. The views also show what one flat height per building loses: Smith Hall's sloped roof ring around a lower courtyard roof, and the penthouse on Keller Hall's long wing.

| Building | OSM key | Sprint 1 height | Measured (95th percentile) |
|:--|:--|--:|--:|
| Robert H. Bruininks Hall | `way/255808960` | 15 m (5 levels) | 29.9 m |
| Smith Hall | `way/24039199` | 9 m (3 levels) | 22.8 m |
| Kolthoff Hall | `way/30875878` | 18 m (6 levels) | 26.7 m |
| Kenneth H Keller Hall | `way/29335936` | 18 m (6 levels) | 28.5 m |
| Lind Hall | `way/39187076` | 12 m (4 levels) | 21.7 m |

## How it works

The steps below are what the code does, in order.

1. **Footprints.** `fetch_footprints.py` cuts the default GopherGIS scene box (S 44.966115, W −93.25005, N 44.978866, E −93.220805, from `apps/ggis/main.cpp`) out of the team's Sprint 1 OSM file. It keeps every way or multipolygon relation whose `building` tag is not empty or "no" (the Sprint 1 rule) and whose outline reaches into the box. That gives 595 footprints: 590 ways and 5 relations, with 7 courtyard holes.
2. **Polygons in meters.** `build_heights.py` converts each footprint to UTM zone 15N (EPSG:32615, in meters) and cuts out its courtyards. It then shrinks the outline 1 m inward, so that wall points and tree edges along the outline are not counted. If the shrunken shape is empty, smaller than 5 m², or smaller than 20% of the footprint, the full outline is used, and the entry says `"buffered": false`. That happens for 12 footprints. The fallback depends only on the shape, not on how many points the shrunken outline holds.
3. **Tiles.** Buildings are grouped by a 200 m grid, and a group whose read would cover more than 100,000 m² is split. Each tile reads the lidar over its buildings plus a 35 m margin, so that every building has ground around it. The scene needs 88 tiles.
4. **Streaming the lidar.** Each tile downloads its points from the USGS Entwine Point Tiles[^7] at full density and caches them as a LAZ file (compressed lidar). It never asks for a lower resolution, because that biases the percentiles: in a smoke test (a one-off run, not kept in the repository), Walter Library's 95th percentile was 23.0 m at full density but 27.8 m at a 1 m resolution.
5. **Height above ground.** PDAL[^8] drops the noise points (classes 7 and 18). Then `filters.hag_nn` gives every point its height above the nearest ground point (class 2). After that, ground, ignored ground (class 20, ground points near breaklines), water (class 9) and noise are dropped. What is left is unclassified (class 1), which means roofs, walls and trees, plus bridge deck (class 17). Bridge deck is kept on purpose. In this scene it falls inside six footprints, mostly bridge piers and a walkway on a bridge, and for those the deck is the top of the structure; without it, two piers would have too few points. The vendor did not classify building points, so the footprint does the selecting.
6. **Statistics per building.** The points inside the shrunken footprint, and outside its courtyards, give `n_points`, the 50th, 90th, 95th and 98th percentiles and the maximum of the heights above ground, and `ground_z`, the median ground elevation under them. These are cached per tile.
7. **Status and file.** A building with fewer than 50 of these points is `too_few_points`. One whose 95th percentile is below 2.0 m is `not_elevated` (for example, built after 2022, demolished, or not a raised structure). Every other building is `measured`, and its height is the 95th percentile, rounded to 0.1 m. Every footprint gets an entry in the one JSON file.
8. **Caution flags.** Each entry has a `flags` list, usually empty. A flagged building keeps its status and height; the flag says what to distrust (see Limitations).
   - `full_outline_fallback` (12 footprints): the inward buffer collapsed (step 2), so points along the outline, such as the wall of a taller neighbour, are counted.
   - `suspect_height` (3): on top of that, the height is more than 10 m above the median point height. In this scene this means points of a taller neighbour, so the height is probably too high. A `LidarHeightSource` should skip these.
   - `raised` (9): the OSM tags say the structure does not reach the ground (`building:min_level` or `min_height` above 0, a `bridge` tag, `man_made=bridge` or `building=bridge`).
   - `roof_only` (19): `building=roof`, a roof without walls.

   For `raised` and `roof_only` the height is to the top, and a flat block from the ground would fill the space under it. `height.py` prints a caution for each flag, and `--tallest` marks flagged rows with `*`.

The file looks like this (the real Walter Library entry, with `meta` shortened):

```json
{
  "meta": {
    "scene_bbox": [44.966115, -93.25005, 44.978866, -93.220805],
    "footprints_file": "buildings_44.966_-93.250_44.979_-93.221.json",
    "lidar": {"dataset": "MN_CentralMissRiver_4_B22", "year": 2022, "source": "USGS 3DEP", "ept": "..."},
    "method": {"height_percentile": 95, "inward_buffer_m": 1.0, "excluded_classes": [2, 7, 9, 18, 20],
               "hag_filter": "filters.hag_nn", "min_points": 50, "min_height_m": 2.0, "work_crs": "EPSG:32615"},
    "counts": {"total": 595, "measured": 593, "too_few_points": 2, "not_elevated": 0},
    "flags": {"full_outline_fallback": {"buildings": 12, "meaning": "..."}, "suspect_height": {...}, ...}
  },
  "buildings": {
    "way/23014165": {"name": "Walter Library", "status": "measured", "height": 23.0, "n_points": 179233,
                     "p50": 19.9, "p90": 22.6, "p95": 23.0, "p98": 27.5, "max": 28.1,
                     "ground_z": 257.6, "buffered": true, "flags": []}
  }
}
```

`height` is `null` when the status is not `measured`. A future `LidarHeightSource` would use `height` and treat `null` as "no answer", so the resolver falls back to the OSM tags. It should treat a `suspect_height` flag the same way.

## Setup

`build_heights.py` needs PDAL, which is not packaged in current Debian or Ubuntu. It comes from conda-forge instead:

```
conda env create -f poc/measured-heights/environment.yml     # once
conda activate ggis-heights
```

The environment has Python 3.12, PDAL, python-pdal, numpy, shapely, pyproj and pytest. I tested with PDAL 2.10.2 and python-pdal 3.5.5. Calling the environment's `python` directly also works without activating it, because the script sets `PROJ_DATA` itself.

The other three scripts (`fetch_footprints.py`, `height.py`, `validate.py`) use only the Python standard library, so the demo needs no conda. They are written for Python 3.8 or newer and were tested on 3.12 and 3.13.

## Running it

Run everything from the repository root. The footprints and heights files are already in `poc/measured-heights/data/`, so the lookup and validation commands work without building anything.

```
# 1. OSM footprints of the scene (optional: already done, see below)
python3 poc/measured-heights/fetch_footprints.py --from ../sprint_1/data/osm/buildings_44.939_-93.288_45.009_-93.168.json

# 2. Heights from the lidar (conda env)
python poc/measured-heights/build_heights.py --plan-only        # the 88 tiles and what is cached
python poc/measured-heights/build_heights.py --bbox 44.9752 -93.2364 44.9753 -93.2362 --out /tmp/walter.json   # Walter Library only
python poc/measured-heights/build_heights.py                    # whole scene -> poc/measured-heights/data/heights_44.966_-93.250_44.979_-93.221.json
python poc/measured-heights/build_heights.py --percentile 98 --offline --out /tmp/heights_p98.json   # another percentile, from the cache
python3 poc/measured-heights/height.py --heights /tmp/heights_p98.json "Walter Library"                 # look it up

# 3. Look up and validate (any python3)
python3 poc/measured-heights/height.py "Walter Library"
python3 poc/measured-heights/height.py --help                   # every query form and option
python3 poc/measured-heights/validate.py --markdown

# 4. Tests
python -m pytest poc/measured-heights/tests -q                                 # 104 passed, 1 skipped, about 1 s
python3 -m unittest discover -s poc/measured-heights/tests -p 'test_cli.py'    # 77 tests of height.py and validate.py, no conda needed
GGIS_NETWORK_TESTS=1 python -m pytest poc/measured-heights/tests/test_build.py -k walter   # Walter regression, streams real lidar, about 6 s
```

Step 1 is already done: its output, `poc/measured-heights/data/buildings_44.966_-93.250_44.979_-93.221.json`, is committed. Its source, the team's 40 MB Sprint 1 OSM file, is not in any repository: Sprint 1's `fetch_prototype_data.sh` downloads it from the Overpass API, and Sprint 1 git-ignores it. The committed footprints come from its 2026-10-16 snapshot. Running step 1 on a newer download writes different footprints over the committed file, and they no longer match the committed heights file, so the whole scene has to be rebuilt (every tile's cache key changes). `--overpass` asks the Overpass API for the scene box directly, but it has not been run yet.

A long build can be stopped with Ctrl-C and run again. Finished tiles stay in `poc/measured-heights/cache/`, so the next run picks up where the last one stopped. `--max-minutes N` stops starting new tiles after N minutes, and exit code 3 then means "run again to finish". Run one build at a time per cache.

`--offline` never downloads, so it works only after a full build has filled `poc/measured-heights/cache/` (about 6.5 minutes and 1.8 GiB of downloads for the scene); in a fresh clone it stops and says so. Without `--out`, a non-default `--percentile`, `--buffer`, `--min-points` or `--min-height` refuses to replace the committed heights file, which `height.py` and `validate.py` read, unless `--force` is given.

Measured times, on a 16-CPU machine with 4 worker processes:

| Step | Time | Downloads |
|:--|--:|:--|
| `fetch_footprints.py --from ...` | 0.7 s | none |
| `build_heights.py --plan-only` | 0.4 s | none |
| Walter Library only, empty cache | 5.6 s | 1.15 million points, 6 MB |
| Whole scene, empty cache: first 86 of 88 tiles | 374 s | 394.6 million points over 4.84 km² in all |
| Whole scene, every tile cached | 0.4 s | none |
| Re-measure every tile from the cached LAZ files | 226 s | none |
| Another percentile, `--offline` | 0.4 s | none |
| `height.py` lookup, `validate.py` report | 0.06 s each | none |

The whole-scene build was done in two runs. The first measured 86 tiles in 374 s. Then one worker process crashed on a failed lidar read and the run hung. The runner was changed so that each tile runs in its own process and is retried up to 3 times. The second run measured the last 2 tiles and wrote the file in 17 s. A clean run with the new runner has not been timed from start to end. Its parts add up to about 6.5 minutes. Each worker used at most 1.3 GB of memory.

The cache in `poc/measured-heights/cache/` holds 89 LAZ files (88 scene tiles plus the Walter test) and the per-tile result files: 1,920,775,361 bytes (1.8 GiB). A change to the method writes a new set of per-tile results beside the old ones, which are small (a few KB each) and can be deleted. The cache is git-ignored. Deleting it frees the space, and the next build downloads the lidar again.

## Demo

These are real outputs from the heights file in `poc/measured-heights/data/`. The first two are buildings from the figures above.

```
$ python3 poc/measured-heights/height.py "Robert H. Bruininks Hall"
Robert H. Bruininks Hall
------------------------
  OSM key        way/255808960
  OSM page       https://www.openstreetmap.org/way/255808960
  Also named     Bruininks Hall (short_name); Science Teaching and Student
                 Services (old_name)
  Footprint      2,158 m^2
  Status         measured
  Height         29.9 m   (95th percentile of 174,658 lidar points)
  Percentiles    p50 22.9 | p90 28.8 | p95 29.9 | p98 30.9 | max 31.2 m
  Ground         250.4 m   (median lidar ground elevation under it)
  OSM tags       height=(none), building:levels=5, building=university
  Sprint 1 rule  15.0 m   (building:levels x 3 m)
  Difference     +14.9 m   (measured minus Sprint 1)

Data: heights_44.966_-93.250_44.979_-93.221.json; USGS 3DEP lidar
  MN_CentralMissRiver_4_B22 (2022), OSM footprints (ODbL); built 2026-11-18
```

Keller Hall shows what one flat height loses. Its 98th percentile is 4 m above its 95th, most likely because of the penthouse at the end of the long wing in Figure 2.

```
$ python3 poc/measured-heights/height.py "Kenneth H Keller Hall"
Kenneth H Keller Hall
---------------------
  OSM key        way/29335936
  OSM page       https://www.openstreetmap.org/way/29335936
  Also named     KHKH (short_name); Electrical Engineering and Computer
                 Science (old_name)
  Footprint      4,754 m^2
  Status         measured
  Height         28.5 m   (95th percentile of 183,142 lidar points)
  Percentiles    p50 24.6 | p90 27.5 | p95 28.5 | p98 32.5 | max 34.3 m
  Ground         257.4 m   (median lidar ground elevation under it)
  OSM tags       height=(none), building:levels=6, building=university
  Sprint 1 rule  18.0 m   (building:levels x 3 m)
  Difference     +10.5 m   (measured minus Sprint 1)

Data: heights_44.966_-93.250_44.979_-93.221.json; USGS 3DEP lidar
  MN_CentralMissRiver_4_B22 (2022), OSM footprints (ODbL); built 2026-11-18
```

A point (latitude, longitude) finds the building that contains it. Walter Library is the regression check. Its numbers match an independent smoke test (179,235 points, with the same percentiles to 0.1 m).

```
$ python3 poc/measured-heights/height.py 44.9753,-93.2363
The point 44.975300,-93.236300 is inside Walter Library (way/23014165).

Walter Library
--------------
  OSM key        way/23014165
  OSM page       https://www.openstreetmap.org/way/23014165
  Also named     WaLib (short_name)
  Footprint      3,828 m^2
  Status         measured
  Height         23.0 m   (95th percentile of 179,233 lidar points)
  Percentiles    p50 19.9 | p90 22.6 | p95 23.0 | p98 27.5 | max 28.1 m
  Ground         257.6 m   (median lidar ground elevation under it)
  OSM tags       height=(none), building:levels=(none), building=yes
  Sprint 1 rule  8.0 m   (8 m default)
  Difference     +15.0 m   (measured minus Sprint 1)

Data: heights_44.966_-93.250_44.979_-93.221.json; USGS 3DEP lidar
  MN_CentralMissRiver_4_B22 (2022), OSM footprints (ODbL); built 2026-11-18
```

The tallest buildings show both the gain and a problem. Number 1, Eleven on the River, has no `height` or `building:levels` tag, so Sprint 1 drew it at 8 m. The tower was finished in February 2022, and the GPS times of its lidar points show it was flown on 16 and 24 May 2022, so the lidar saw the finished building. Its 95th and 98th percentiles and its maximum, 163.4, 166.9 and 169.0 m, bracket its published architectural height of 166.7 m (547 ft, from the CTBUH Skyscraper Center; see Data credits). Number 8, marked `*`, is a measuring error that the heights file flags as `suspect_height`. It is an 8 m² raised building part beside Chase House Apartments, too small for the inward buffer, so its full outline picks up points from the tower (see Limitations).

```
$ python3 poc/measured-heights/height.py --tallest 10
Tallest 10 of 593 measured buildings (95th percentile of the lidar points)

   #  height m  Sprint 1 m     diff  key             name
   1    163.4   8.0 default  +155.4  way/1002171819  Eleven on the River
   2    111.2   102.7 tag      +8.5  way/88040107    McKnight Tower Apartments
   3     84.8   78.0 levels    +6.8  way/77458516    The Hub
   4     81.7   51.0 levels   +30.7  way/41424184    Moos Health Sciences Tower
   5     78.5   81.0 tag       -2.5  way/40713535    Riverview Tower
   6     78.4   75.0 levels    +3.4  way/88040006    (unnamed)
   7     77.2   68.9 tag       +8.3  way/88040124    Chase House Apartments
   8     69.5*  9.0 levels    +60.5  way/1509281296  (unnamed)
   9     63.5   8.0 default   +55.5  way/41424185    Phillips-Wangensteen Build…
  10     62.3   56.4 tag       +5.9  way/413378862   Tower D

* flagged in the heights file (whole outline used, raised, or a roof only);
  the building's card says why, e.g. height.py way/1509281296
  Probably too high (suspect_height): way/1509281296.
Sprint 1 rules: tag = height tag, levels = building:levels x 3 m, default = 8 m.
Data: heights_44.966_-93.250_44.979_-93.221.json; USGS 3DEP lidar
  MN_CentralMissRiver_4_B22 (2022), OSM footprints (ODbL); built 2026-11-18
```

Other query forms: `way/23014165`, `w23014165`, `23014165`, and an `openstreetmap.org/way/...` URL. A name that matches several buildings lists them with exit code 2 (try `mayo memorial building`, which OSM maps twice), and a misspelled name gets suggestions with exit code 1 (try `walter libary`). `--summary` prints the counts below and the flags, and `--json` gives the same answers in a form a program can read. `height.py way/1509281296` shows the cautions on a flagged building's card.

## Results

| Status | Buildings | Meaning |
|:--|--:|:--|
| `measured` | 593 (99.7%) | height from the lidar |
| `too_few_points` | 2 (0.3%) | fewer than 50 points other than ground inside the shrunken footprint |
| `not_elevated` | 0 | points there, but the 95th percentile is below 2 m |

- Of the 334 buildings that the Sprint 1 prototype drew at the 8 m default, 332 now have a measured height. The other 2 are the `too_few_points` footprints, so the app would still draw them at 8 m.
- The default was roughly right (6 to 10 m) for 92 of those 332. 76 are lower than 6 m, and 164 are taller than 10 m.
- All three Sprint 1 rules guess low. The median measured height is 2.0 m above the default, 5.0 m above levels × 3 m, and 5.7 m above the `height` tag.
- The two `too_few_points` footprints are both small. `way/125240582` (35 m²) has 1,469 lidar points inside it, and all of them are ground, so nothing stood there in 2022. `way/248678680` (89 m², tagged `building=roof`, a roof without walls) has no lidar points at all inside its shrunken outline, which is a gap in the lidar. Its full outline has 225 points, but the script falls back to the full outline only when the shrunken shape collapses, not when it holds too few points. I left it that way: points along a full outline include walls and neighbours, which is what makes the tiny raised parts in Limitations measure too high, so a fallback here would trade an honest "no answer" for a doubtful height.
- 36 buildings carry at least one flag (step 8), 35 of them measured. Only the 3 `suspect_height` heights are probably wrong; the others are plausible tops of structures that a flat block from the ground shows badly.

## Choosing the percentile

Writing 5 left the percentile open, between the 90th and the 98th. The tables below come from `python3 poc/measured-heights/validate.py --markdown --max-rows 10`, without the per-building rows of (b) and its table by number of levels (run it to see them). They compare the lidar with what OSM says about the same buildings.

Heights file `heights_44.966_-93.250_44.979_-93.221.json`: 595 buildings, 593 measured; the file uses the 95th percentile. Errors are lidar minus OSM, in meters; only measured buildings enter the statistics.

### (a) Buildings with an OSM height tag

7 buildings have a usable `height` tag; 7 measured, none excluded.

| key | name | tag | tag m | p90 | p95 | p98 | points | status |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| way/88040107 | McKnight Tower Apartments | 102.7 | 102.7 | 111.0 | 111.2 | 111.3 | 83,019 | measured |
| way/40713535 | Riverview Tower | 81 | 81.0 | 76.9 | 78.5 | 79.5 | 71,651 | measured |
| way/88040124 | Chase House Apartments | 68.9 | 68.9 | 69.1 | 77.2 | 77.2 | 86,885 | measured |
| way/413378862 | Tower D | 56.4 | 56.4 | 58.0 | 62.3 | 62.4 | 40,298 | measured |
| way/413378866 | Tower E | 53.34 | 53.3 | 39.7 | 59.0 | 59.2 | 59,727 | measured |
| way/413378856 | Tower B | 37.8 | 37.8 | 27.9 | 32.8 | 33.6 | 52,023 | measured |
| way/413378864 | Tower F | 35 | 35.0 | 39.1 | 39.2 | 39.2 | 63,535 | measured |

| percentile | n | mean abs error | median signed | mean signed | worst |
| --- | ---: | ---: | ---: | ---: | ---: |
| p90 | 7 | 5.98 | +0.20 | -1.92 | 13.64 |
| p95 | 7 | 5.72 | +5.66 | +3.58 | 8.50 |
| p98 | 7 | 5.52 | +5.86 | +3.89 | 8.60 |

Lowest mean absolute error: p98 (5.52 m over 7 buildings).

### (b) Buildings with building:levels (rough check)

Rough: levels x 3 m is only an estimate, because storey heights vary and parapets and rooftop equipment add height. 261 buildings have `building:levels`; 261 measured, none excluded.

| percentile | n | mean abs error | median signed | median m per level |
| --- | ---: | ---: | ---: | ---: |
| p90 | 261 | 6.47 | +4.40 | 4.65 |
| p95 | 261 | 6.99 | +5.00 | 4.85 |
| p98 | 261 | 7.64 | +5.80 | 5.08 |

### (c) The Sprint 1 prototype's guesses

334 buildings got the 8 m default; 332 measured, 2 excluded as not measured (2 too_few_points).

|  | min | p25 | median | p75 | max |
| --- | ---: | ---: | ---: | ---: | ---: |
| measured height m (95th percentile) | 2.3 | 6.5 | 10.0 | 14.8 | 163.4 |

Under 6 m: 76. Between 6 and 10 m (the default is roughly right): 92. Over 10 m: 164.

Every rule, measured buildings only (difference = lidar minus the prototype's height):

| rule | buildings | measured | median old | median lidar | median diff | mean \|diff\| |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 m default | 334 | 332 | 8.0 | 10.0 | +2.0 | 6.6 |
| building:levels x 3 m | 254 | 254 | 9.0 | 13.8 | +5.0 | 7.1 |
| height tag | 7 | 7 | 56.4 | 62.3 | +5.7 | 5.7 |

**Why the 95th percentile.** I checked the three candidates in a fixed order: the OSM `height` tags first, the levels second, and Walter Library's roof as a sanity check.

1. **The height tags do not separate them.** The mean absolute errors are 5.5 to 6.0 m, less than 0.5 m apart. The 98th has the lowest mean. Against the 95th it is closer on two towers, by 1.0 m (Riverview Tower) and 0.8 m (Tower B), farther on three, by 0.1 to 0.2 m (McKnight Tower, Towers D and E), and equal on two. The 90th has the worst single error, 13.6 m on Tower E, whose footprint holds parts of different heights (its 90th percentile is 39.7 m and its 95th is 59.0 m). The tags are also an uncertain reference, because a `height` tag may give the roof, the top floor or the architectural top. McKnight Tower's tag, 102.7 m, is about 8 m below its published architectural height of 111.1 m (365 ft, CTBUH), and its 95th percentile, 111.2 m, matches the architectural height. So the largest 95th-percentile error in the table, 8.5 m, is a difference in definitions, not a lidar error. Only 7 buildings have the tag, and all of them are apartment towers, so this test is thin.
2. **The levels cannot decide.** Levels × 3 m is too low for this campus: at the 95th percentile, the median measured height per level is 4.85 m. Against a reference that is too low, a lower percentile always scores better, so the levels rank the 90th, 95th and 98th in that order (mean absolute errors 6.47, 6.99 and 7.64 m) for that reason alone. I do not count them for or against any of the three.
3. **Walter Library's roof.** Its 90th and 95th percentiles, 22.6 and 23.0 m, are both on the main roof. The 98th, 27.5 m, is 4.5 m higher, on something that covers only a few percent of the roof, such as rooftop structures. A flat block at 27.5 m would make the whole library too tall. Across the scene, the 98th is more than 2 m above the 95th for 41 buildings.

No test gives a clear winner. The tags lean slightly toward the 98th, by margins smaller than the differences in how the tags are defined. I kept the 95th, the middle of the range Writing 5 proposed, mainly because of Walter Library's roof: the 98th lifts a flat roof to its rooftop structures. The heights file holds p90, p95 and p98 for every building, so `height.py` and `validate.py` show all three without a rebuild. Once a full build has filled the cache, writing the file with another percentile takes 0.4 s (`--percentile 90` or `98` with `--offline --out PATH`) and does not download the lidar again; in a fresh clone the cache is empty, and `--offline` stops and says so.

## Limitations

- **One height and a flat roof per building.** This is the LOD1 limit from Writing 5. A tower on a wide base becomes one tall block. The Mayo Memorial Building (`relation/1176865`) has a median point height of 19.9 m and a 95th percentile of 51.2 m, so its whole footprint becomes a 51 m block. Its other OSM footprint (`way/77458520`) is a case where the percentile decides between the base and the tower: the 90th is 24.3 m and the 95th is 50.3 m. Whether flat blocks are enough depends on print scale, which is our team's decision (Writing 5, Discussion).
- **Trees over footprints.** The lidar has no building or vegetation classes: points above the ground are "unclassified" (class 1), apart from bridge decks (class 17). Tree points inside a footprint are therefore counted. The 1 m inward buffer removes the edge. A high percentile ignores low trees, but a tree taller than a low building that covers more than 5% of its roof would raise its height. I did not measure how often this happens.
- **Rooftop structures and the percentile.** The 95th percentile skips small things on the roof, but a large penthouse can still lift it, and the maximum catches almost anything. The Hub's maximum is 122.7 m, against a 95th percentile of 84.8 m.
- **Raised structures.** An LOD1 block stands on the ground, so anything that does not reach the ground becomes a solid block down to it. The file flags 9 footprints as `raised` and 19 as `roof_only` (step 8), and `height.py` says so on their cards. The largest is the roof over the Washington Avenue Bridge (`way/287798023`, 5,000 m², `building=roof`), measured at 34.7 m above the river; as a block it would fill the space under the bridge down to the water. The skyways (`way/255808949`, `way/267226722`, `way/1220640468`) measure 10.6 to 12.2 m to their roofs. These tops are plausible; the block under them is what is wrong. The flag only reports the tags, so it also marks Murphy Hall and Vincent Hall, which are tagged `building:min_level=1`. Bridge piers (`bridge:support`) do stand on the ground and are not flagged. Three of the four take most of their points from the bridge deck, so they measure up to the deck (16.5 to 23.4 m).
- **Tiny raised parts.** Four small building parts in Riverside Plaza (8 to 25 m², tagged `building:min_level=2`, so they start above the ground) are too small for the inward buffer. Each one touches a tower, and its full outline picks up the tower's points, so they measure 17.6 to 69.5 m. Three of them have a 95th percentile 18 to 42 m above their median point and are flagged `suspect_height`: their heights are probably too high, and a `LidarHeightSource` should skip them. The fourth (17.6 m, median 16.6 m) is flagged only `full_outline_fallback` and `raised`.
- **Height above the nearest ground on slopes.** `filters.hag_nn` measures each point from the nearest ground point. On the river bluff the ground around one building can differ by more than 10 m, so the height depends on which ground is nearest. Under Robert H. Bruininks Hall, ground points seen inside the footprint lie about 4 m below the ground around it, and its 29.9 m is measured from them. The Sprint 1 app stands each block on the lowest ground under its outline (`Buildings.cpp`), which suits Bruininks. A building set into the slope, whose nearest ground is the uphill side, comes out short instead: the East River Road Garage, Coffman Memorial Union and Ted Mann Concert Hall by roughly 4 to 8 m, depending on how the surrounding ground is taken. In a one-off check (not kept in the repository), the roof elevation minus the median ground 1 to 10 m around each footprint matched the file to within about 0.1 m at the median over 588 buildings, but differed by more than 3 m for 12 buildings, all on sloped sites. Writing the roof elevation into the file too would let the app place the roof on its own ground model.
- **2022 lidar, 2026 OSM.** The lidar was flown in May 2022, four years before the OSM snapshot. A building finished after the flight has only ground or low points inside it, so it comes out as `too_few_points` or `not_elevated`, and the app would keep the OSM guess. In this scene, one small footprint (`way/125240582`) has only ground points.
- **Thin validation.** Only 7 of the 595 buildings have a `height` tag. All are apartment towers, and 6 of them are in one 1973 complex on the West Bank (Riverside Plaza). Levels × 3 m is only a rough reference. Two towers can be checked against published architectural heights from the CTBUH Skyscraper Center: Eleven on the River, 166.7 m, between its 95th and 98th percentiles (163.4 and 166.9 m), and McKnight Tower, 111.1 m, against a 95th percentile of 111.2 m. No campus building was checked against a surveyed height.
- **Duplicate footprints.** OSM maps the Mayo Memorial Building twice, as a way and as a relation. Each gets its own entry, 50.3 and 51.2 m.
- **One scene.** The PoC covers the 595 buildings of the default scene, not the roughly 51,000 buildings of the whole data area. The whole area has not been tried. Scaling the scene's download by area gives roughly 30 GB, which is only an estimate.

## Files

| Path | What it is |
|:--|:--|
| `fetch_footprints.py` | Cuts the scene's building footprints out of an Overpass `out geom` file (`--from`), or asks the Overpass API (`--overpass`, written but not yet run). Standard library only. |
| `build_heights.py` | The lidar pipeline (steps 2 to 8). Needs the conda environment. |
| `osm_footprints.py` | Shared footprint parsing and the Sprint 1 height rule, ported from the prototype's `Buildings.cpp`, and the caution flag rule. Standard library only. |
| `height.py` | The lookup command for the demo. |
| `validate.py` | The percentile comparison above. |
| `environment.yml` | The conda environment. |
| `data/buildings_44.966_-93.250_44.979_-93.221.json` | The 595 footprints (890 KB, OSM data). |
| `data/heights_44.966_-93.250_44.979_-93.221.json` | The result (177 KB). |
| `tests/` | `test_build.py` (28 tests of the pipeline, one of them network-only), `test_cli.py` (77 tests of `height.py` and `validate.py`), and small fixtures with invented numbers. |
| `cache/` | Downloaded lidar and per-tile results (1.8 GiB, git-ignored). |

## Data credits

- **Lidar:** U.S. Geological Survey, 3D Elevation Program (3DEP), dataset MN_CentralMissRiver_4_B22, collected in 2022. It is read from the public Entwine Point Tiles at <https://s3-us-west-2.amazonaws.com/usgs-lidar-public/MN_CentralMissRiver_4_B22/ept.json>. USGS data is in the public domain.
- **Building footprints:** © OpenStreetMap contributors, under the Open Database License (ODbL) 1.0, <https://www.openstreetmap.org/copyright>. The snapshot is from 2026-10-16, taken from our team's Sprint 1 data. Both files in `poc/measured-heights/data/` are derived from OSM data, so they are shared under the ODbL too.
- **Published heights** used as outside checks: CTBUH Skyscraper Center, [Eleven](https://www.skyscrapercenter.com/building/eleven/32593) (166.7 m, completed 2022) and [McKnight Tower Apartments](https://www.skyscrapercenter.com/building/mcknight-tower-apartments/14524) (111.1 m, 1973). The flight dates come from the GPS times of the lidar points inside Eleven on the River's footprint.

[^1]: *Lidar*: laser ranging from an aircraft. It returns a cloud of measured 3D points on the ground, roofs and trees.

[^2]: *Footprint*: the outline of a building on the ground, as seen from directly above.

[^3]: *LOD* (level of detail): the standard scale for 3D building models. LOD1 is a flat-topped block, LOD2 adds the roof shape, and LOD3 adds detail on the walls.

[^4]: *Massing*: the overall arrangement of a building's volumes, such as a tower on a lower base.

[^5]: *Height above ground*: how far a lidar point is above the ground under it. PDAL's `filters.hag_nn` takes the ground elevation from the nearest point classified as ground.

[^6]: *Percentile*: the 95th percentile of a set of heights is the height that 95% of them are at or below. It ignores the top 5%, such as a chimney or an antenna.

[^7]: *Entwine Point Tiles* (EPT): a way of storing lidar on the web so that a program can download only the points inside a box.

[^8]: *PDAL* (Point Data Abstraction Library): an open-source library for reading, filtering and writing lidar point clouds.
