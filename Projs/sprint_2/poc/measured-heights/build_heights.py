#!/usr/bin/env python3
"""Measure building heights from 2022 USGS lidar: the offline half of Design 1.

For every OSM footprint in a buildings file (written by fetch_footprints.py)
this writes one entry to heights_<S>_<W>_<N>_<E>.json, keyed "way/123" or
"relation/456", with a height measured from the lidar instead of guessed.

Procedure (Writing 5, Design 1):
  1. Footprints become polygons in UTM zone 15N (EPSG:32615, meters), with
     courtyard holes cut out, then shrink 1 m inward so wall points and
     overhanging trees at the edge are not counted. A footprint too small or
     too thin to survive the shrink keeps its full outline ("buffered": false).
  2. Buildings are grouped into tiles. Each tile streams the 2022 lidar
     (USGS 3DEP Entwine Point Tiles, full density) over its buildings plus a
     margin of at least 30 m, so every building has ground around it.
     The raw read is cached as LAZ, so a re-run never downloads it again.
  3. Noise points (classes 7 and 18) are dropped and PDAL's filters.hag_nn
     gives every point its height above the nearest ground (class 2) point.
  4. The vendor did not classify building points, so the footprint selects
     them: every point inside the shrunken footprint that is not ground
     (class 2), ignored ground (class 20, ground near breaklines), noise or
     water (class 9). What is left is unclassified (class 1) and bridge deck
     (class 17). Bridge deck is kept on purpose: for a bridge pier or a
     walkway on a bridge, the deck is the top of the structure. A high
     percentile of the heights (95th by default) is the building height.
     All percentiles are cached per tile, so changing --percentile,
     --min-points or --min-height re-assembles the file from the cache
     without touching the network.
  5. Each entry gets caution flags (osm_footprints.caution_flags): whole
     outline used, a suspect height, a raised structure, a roof only.

Run with the conda env from environment.yml:
  python poc/measured-heights/build_heights.py                    # whole scene -> data/heights_44.966_-93.250_44.979_-93.221.json
  python poc/measured-heights/build_heights.py --bbox 44.9752 -93.2364 44.9753 -93.2362 --out walter.json   # Walter Library only
  python poc/measured-heights/build_heights.py --percentile 98 --offline --out /tmp/heights_p98.json   # from the cache, no network
Without --out, a non-default --percentile, --buffer, --min-points or
--min-height refuses to replace the existing default file (the one
height.py and validate.py read) unless --force is given.
A long run can be stopped (Ctrl-C, or --max-minutes) and re-run: finished
tiles are kept in the cache directory. --offline needs that cache: it works
only after a run that downloaded the lidar. Run one build at a time per cache.
"""

import argparse
import datetime
import glob
import hashlib
import json
import math
import multiprocessing as mp
import os
import signal
import sys
import time

import numpy as np
import shapely
from pyproj import Transformer
from shapely.geometry import Polygon

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import osm_footprints as osm  # noqa: E402

# --- method constants ----------------------------------------------------------

EPT_URL = "https://s3-us-west-2.amazonaws.com/usgs-lidar-public/MN_CentralMissRiver_4_B22/ept.json"
DATASET = "MN_CentralMissRiver_4_B22"
LIDAR_YEAR = 2022
LIDAR_SOURCE = "USGS 3DEP"
EPT_CRS = "EPSG:3857"          # the EPT's horizontal CRS (Web Mercator); Z is meters
WORK_CRS = "EPSG:32615"        # UTM 15N: true meters for buffers, margins and areas
# Ground, low noise, water, high noise, ignored ground (near breaklines).
# Class 17 (bridge deck) stays a candidate on purpose: it is the top of a
# bridge pier or of a walkway on a bridge.
EXCLUDED_CLASSES = (2, 7, 9, 18, 20)
NOISE_EXPRESSION = "Classification != 7 && Classification != 18"
# After height above ground, drop every excluded class (ground was needed only
# as the reference); the remaining points are the candidates for buildings.
CANDIDATE_EXPRESSION = " && ".join("Classification != %d" % c for c in EXCLUDED_CLASSES)
HAG_FILTER = "filters.hag_nn"      # PDAL defaults (nearest ground point)
STAT_PERCENTILES = (50, 90, 95, 98)
HEIGHT_PERCENTILES = (90, 95, 98)  # allowed --percentile values
MIN_MARGIN_M = 30.0
MAX_WORKERS = 4
TILE_ATTEMPTS = 3              # tries per tile in one run (network reads do fail now and then)
TILE_TIMEOUT_S = 15 * 60       # a tile still running after this is killed and retried

# The inward buffer "collapses" when what is left is empty or tiny.
MIN_BUFFERED_AREA_M2 = 5.0
MIN_BUFFERED_FRACTION = 0.2

# Default scene box of the GopherGIS app (apps/ggis/main.cpp): south, west, north, east.
SCENE_BBOX = (44.966115, -93.25005, 44.978866, -93.220805)
DEFAULT_FOOTPRINTS = os.path.join(HERE, "data", osm.bbox_name("buildings", SCENE_BBOX))
DEFAULT_CACHE = os.path.join(HERE, "cache")

# Bump when a change makes cached per-tile results stale (raw LAZ stays valid).
# 2: class 20 (ignored ground) excluded.
RESULT_VERSION = 2

# The method options whose defaults the file in data/ is built with.
DEFAULT_PERCENTILE = 95
DEFAULT_BUFFER_M = 1.0
DEFAULT_MIN_POINTS = 50
DEFAULT_MIN_HEIGHT_M = 2.0


# --- environment ---------------------------------------------------------------

def setup_pdal_env():
    """Environment for PDAL, set before `import pdal` (also in the workers).

    PROJ inside PDAL needs PROJ_DATA to find proj.db when the conda env is
    not activated; pyproj knows where it is. The conda build of PDAL also
    tries to load an HDF5 reader plugin whose library is missing and prints
    "(PDAL Error) Can't load library ..." lines; this pipeline only uses
    stages built into PDAL, so the plugin search is pointed at python-pdal's
    own plugin folder. Set GGIS_PDAL_PLUGINS=1 to keep your PDAL_DRIVER_PATH.
    """
    if not os.environ.get("PROJ_DATA") and not os.environ.get("PROJ_LIB"):
        from pyproj import datadir
        os.environ["PROJ_DATA"] = datadir.get_data_dir()
    if os.environ.get("GGIS_PDAL_PLUGINS") != "1":
        import importlib.util
        spec = importlib.util.find_spec("pdal")
        locs = list(spec.submodule_search_locations or []) if spec else []
        os.environ["PDAL_DRIVER_PATH"] = locs[0] if locs else os.path.join(HERE, "no-pdal-plugins")


# --- footprints to polygons ----------------------------------------------------

def to_work_transformer():
    # always_xy: input is (lon, lat), output (easting, northing).
    return Transformer.from_crs("EPSG:4326", WORK_CRS, always_xy=True)


def ring_xy(ring, tf):
    """osm_footprints ring [(lat, lon), ...] -> [(x, y), ...] in WORK_CRS."""
    lons = [p[1] for p in ring]
    lats = [p[0] for p in ring]
    xs, ys = tf.transform(lons, lats)
    return list(zip(xs, ys))


def polygonal(geom):
    """Only the polygon parts of geom (make_valid may add lines or points)."""
    if geom.is_empty:
        return Polygon()
    if geom.geom_type in ("Polygon", "MultiPolygon"):
        return geom
    if geom.geom_type == "GeometryCollection":
        parts = [polygonal(g) for g in geom.geoms]
        parts = [g for g in parts if not g.is_empty]
        return shapely.union_all(parts) if parts else Polygon()
    return Polygon()


def ring_polygon(xy):
    if len(xy) < 3:
        return Polygon()
    return polygonal(shapely.make_valid(Polygon(xy)))


def footprint_polygon(fp, tf):
    """Footprint -> shapely (Multi)Polygon in WORK_CRS, courtyard holes removed."""
    outer = [ring_polygon(ring_xy(r, tf)) for r in fp.outers]
    outer = [g for g in outer if not g.is_empty]
    if not outer:
        return Polygon()
    geom = shapely.union_all(outer)
    holes = [ring_polygon(ring_xy(r, tf)) for r in fp.inners]
    holes = [g for g in holes if not g.is_empty]
    if holes:
        geom = geom.difference(shapely.union_all(holes))
    return polygonal(geom)


def inward_buffer(geom, buffer_m):
    """(selection polygon, buffered). Falls back to geom itself (buffered=False)
    when the shrunken polygon is empty or tiny: under MIN_BUFFERED_AREA_M2 or
    under MIN_BUFFERED_FRACTION of the footprint's area."""
    if buffer_m <= 0 or geom.is_empty:
        return geom, False
    inner = polygonal(geom.buffer(-buffer_m))
    if inner.is_empty or inner.area < max(MIN_BUFFERED_AREA_M2, MIN_BUFFERED_FRACTION * geom.area):
        return geom, False
    return inner, True


class Building(object):
    """One footprint ready for measuring: polygons in WORK_CRS."""

    def __init__(self, fp, tf, buffer_m):
        self.key = fp.key
        self.name = fp.name if isinstance(fp.name, str) else None
        self.tags = fp.tags if isinstance(fp.tags, dict) else {}
        self.geom = footprint_polygon(fp, tf)
        self.sel, self.buffered = inward_buffer(self.geom, buffer_m)
        pts = np.array([xy for r in fp.outers for xy in ring_xy(r, tf)])
        # Bounds from the outline vertices, so even a degenerate footprint has some.
        self.bounds = (float(pts[:, 0].min()), float(pts[:, 1].min()),
                       float(pts[:, 0].max()), float(pts[:, 1].max()))
        if not self.geom.is_empty:
            rp = self.geom.representative_point()
            self.rep = (rp.x, rp.y)
        else:
            self.rep = (float(pts[:, 0].mean()), float(pts[:, 1].mean()))
        # What the per-tile result depends on (for the cache key).
        self.signature = json.dumps([fp.key, [[(round(a, 7), round(b, 7)) for a, b in r] for r in fp.outers],
                                     [[(round(a, 7), round(b, 7)) for a, b in r] for r in fp.inners]])


def prepare_buildings(footprints, buffer_m):
    tf = to_work_transformer()
    return [Building(fp, tf, buffer_m) for fp in footprints]


# --- tiles -----------------------------------------------------------------------

def group_bounds(group, margin_m):
    return (min(b.bounds[0] for b in group) - margin_m, min(b.bounds[1] for b in group) - margin_m,
            max(b.bounds[2] for b in group) + margin_m, max(b.bounds[3] for b in group) + margin_m)


def rect_area(r):
    return (r[2] - r[0]) * (r[3] - r[1])


def split_group(group, margin_m, max_area_m2):
    """Halve a group along its longer side until each read is small enough
    (or holds a single building, which is read whatever its size)."""
    r = group_bounds(group, margin_m)
    if len(group) == 1 or rect_area(r) <= max_area_m2:
        return [group]
    axis = 0 if (r[2] - r[0]) >= (r[3] - r[1]) else 1
    group = sorted(group, key=lambda b: (b.rep[axis], b.key))
    mid = len(group) // 2
    return split_group(group[:mid], margin_m, max_area_m2) + split_group(group[mid:], margin_m, max_area_m2)


def plan_groups(buildings, tile_size_m, margin_m, max_area_m2):
    """Buildings -> groups. A building goes to the grid cell that holds its
    representative point; each group is read over its buildings' full
    footprints plus margin_m."""
    cells = {}
    for b in buildings:
        c = (math.floor(b.rep[0] / tile_size_m), math.floor(b.rep[1] / tile_size_m))
        cells.setdefault(c, []).append(b)
    groups = []
    for c in sorted(cells):
        groups.extend(split_group(sorted(cells[c], key=lambda b: b.key), margin_m, max_area_m2))
    return groups


def ept_bounds(work_rect):
    """A WORK_CRS rectangle -> integer EPT_CRS bounds that cover it."""
    tf = Transformer.from_crs(WORK_CRS, EPT_CRS, always_xy=True)
    minx, miny, maxx, maxy = tf.transform_bounds(*work_rect, densify_pts=21)
    return (int(math.floor(minx)), int(math.floor(miny)), int(math.ceil(maxx)), int(math.ceil(maxy)))


def plan_tiles(buildings, tile_size_m, margin_m, max_area_m2, buffer_m, cache_dir):
    """Tile specs (plain dicts, sent to the worker processes)."""
    tiles = []
    for i, group in enumerate(plan_groups(buildings, tile_size_m, margin_m, max_area_m2)):
        rect = group_bounds(group, margin_m)
        eb = ept_bounds(rect)
        stem = "%s_%d_%d_%d_%d" % ((DATASET,) + eb)
        h = hashlib.sha1(json.dumps({
            "v": RESULT_VERSION, "ept": EPT_URL, "bounds": eb, "buffer_m": buffer_m,
            "collapse": [MIN_BUFFERED_AREA_M2, MIN_BUFFERED_FRACTION],
            "excluded": list(EXCLUDED_CLASSES), "noise": NOISE_EXPRESSION, "hag": HAG_FILTER,
            "percentiles": list(STAT_PERCENTILES), "work_crs": WORK_CRS,
            "buildings": [b.signature for b in sorted(group, key=lambda b: b.key)],
        }, sort_keys=True).encode("utf-8")).hexdigest()[:12]
        tiles.append({
            "index": i,
            "bounds_3857": eb,
            "area_m2": rect_area(rect),
            "laz": os.path.join(cache_dir, "laz", stem + ".laz"),
            "result": os.path.join(cache_dir, "tiles", "%s-%s.json" % (stem, h)),
            "buildings": [(b.key, shapely.to_wkb(b.sel), b.buffered) for b in group],
        })
    return tiles


# --- measuring -------------------------------------------------------------------

def _r3(v):
    return None if v is None else round(float(v), 3)


def point_stats(hag, ground):
    """Stats of one building's points: hag = heights above ground, ground =
    Z - hag (the ground elevation under each point)."""
    n = int(hag.size)
    if n == 0:
        out = {"n_points": 0}
        out.update({"p%d" % p: None for p in STAT_PERCENTILES})
        out.update({"max": None, "ground_z": None})
        return out
    ps = np.percentile(hag, STAT_PERCENTILES)
    out = {"n_points": n}
    out.update({"p%d" % p: _r3(v) for p, v in zip(STAT_PERCENTILES, ps)})
    out.update({"max": _r3(hag.max()), "ground_z": _r3(np.median(ground))})
    return out


def measure_points(x, y, z, hag, cls, buildings, excluded=EXCLUDED_CLASSES):
    """Per-building stats from one tile's points (all arrays the same length,
    x and y in WORK_CRS). buildings = [(key, selection polygon), ...]."""
    keep = ~np.isin(cls, np.asarray(excluded, dtype=cls.dtype))
    x, y, z, hag = x[keep], y[keep], z[keep], hag[keep]
    order = np.argsort(x, kind="stable")
    xs = x[order]
    out = {}
    for key, geom in buildings:
        if geom.is_empty:
            idx = np.empty(0, dtype=np.intp)
        else:
            minx, miny, maxx, maxy = geom.bounds
            i0 = np.searchsorted(xs, minx, side="left")
            i1 = np.searchsorted(xs, maxx, side="right")
            idx = order[i0:i1]
            yy = y[idx]
            idx = idx[(yy >= miny) & (yy <= maxy)]
            shapely.prepare(geom)
            idx = idx[shapely.contains_xy(geom, x[idx], y[idx])]
        h = hag[idx]
        out[key] = point_stats(h, z[idx] - h)
    return out


def _bounds_option(eb):
    minx, miny, maxx, maxy = eb
    return "([%d, %d], [%d, %d])" % (minx, maxx, miny, maxy)


def stream_tile(eb, laz_path, ept_url=EPT_URL, attempts=3):
    """Read the lidar over eb (EPT_CRS bounds) at full density into laz_path.
    Written to a temporary name first, so an interrupted read leaves no LAZ."""
    import pdal
    os.makedirs(os.path.dirname(laz_path), exist_ok=True)
    tmp = "%s.part-%d.laz" % (laz_path[:-4], os.getpid())
    stages = [
        # No "resolution": a coarser read biases the percentiles.
        {"type": "readers.ept", "filename": ept_url, "bounds": _bounds_option(eb)},
        {"type": "writers.las", "filename": tmp, "compression": "true",
         "minor_version": 4, "dataformat_id": 6,
         "scale_x": 0.01, "scale_y": 0.01, "scale_z": 0.01,
         "offset_x": "auto", "offset_y": "auto", "offset_z": "auto"},
    ]
    for attempt in range(1, attempts + 1):
        try:
            p = pdal.Pipeline(json.dumps(stages))
            # Stream mode passes points through in chunks instead of holding the whole read.
            n = p.execute_streaming(chunk_size=200000) if p.streamable else p.execute()
            del p
            os.replace(tmp, laz_path)
            return n
        except RuntimeError:
            if os.path.exists(tmp):
                os.remove(tmp)
            if attempt == attempts:
                raise
            time.sleep(5 * attempt)


def load_points(laz_path):
    """Cached tile -> (x, y, z, hag, cls, n_read): height above ground from
    filters.hag_nn, then only points not in EXCLUDED_CLASSES, x/y in WORK_CRS."""
    import pdal
    stages = [
        {"type": "readers.las", "filename": laz_path},
        # One expression: chained "Classification![7:7],..." ranges are ORed and keep everything.
        {"type": "filters.expression", "expression": NOISE_EXPRESSION},
        {"type": HAG_FILTER},
        {"type": "filters.expression", "expression": CANDIDATE_EXPRESSION},
        {"type": "filters.reprojection", "in_srs": EPT_CRS, "out_srs": WORK_CRS},
    ]
    p = pdal.Pipeline(json.dumps(stages))
    p.execute()
    n_read = None
    try:
        n_read = int(p.metadata["metadata"]["readers.las"]["count"])
    except (KeyError, TypeError, ValueError):
        pass
    arrays = p.arrays
    del p
    if not arrays:   # nothing left after the filters
        e = np.empty(0)
        return e, e, e, e, np.empty(0, dtype=np.uint8), n_read
    arr = arrays[0]
    del arrays
    cols = (arr["X"].astype(np.float64), arr["Y"].astype(np.float64), arr["Z"].astype(np.float64),
            arr["HeightAboveGround"].astype(np.float64), arr["Classification"].astype(np.uint8))
    del arr
    return cols + (n_read,)


def write_json_atomic(path, doc, indent=2):
    """Write to a temporary file beside path, then rename it over path."""
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    tmp = os.path.join(d, ".%s.tmp-%d" % (os.path.basename(path), os.getpid()))
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(doc, f, indent=indent, ensure_ascii=False, allow_nan=False)
            f.write("\n")
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def process_tile(spec):
    """Worker: stream (unless cached), measure, cache the result. Returns a summary."""
    setup_pdal_env()
    t0 = time.time()
    streamed = None
    if not os.path.exists(spec["laz"]):
        if spec.get("offline"):
            raise RuntimeError("no cached LAZ for tile %d and --offline was given" % spec["index"])
        streamed = stream_tile(spec["bounds_3857"], spec["laz"])
    t1 = time.time()
    x, y, z, hag, cls, n_read = load_points(spec["laz"])
    buildings = [(key, shapely.from_wkb(wkb)) for key, wkb, _ in spec["buildings"]]
    stats = measure_points(x, y, z, hag, cls, buildings)
    for key, _, buffered in spec["buildings"]:
        stats[key]["buffered"] = bool(buffered)
    t2 = time.time()
    try:
        import resource
        peak_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    except ImportError:
        peak_mb = None
    summary = {
        "index": spec["index"], "bounds_3857": list(spec["bounds_3857"]),
        "laz": os.path.basename(spec["laz"]), "laz_bytes": os.path.getsize(spec["laz"]),
        "n_read": n_read if n_read is not None else streamed, "n_kept": int(x.size),
        "streamed": streamed is not None, "stream_s": round(t1 - t0, 1), "measure_s": round(t2 - t1, 1),
        "peak_mb": None if peak_mb is None else round(peak_mb),
    }
    write_json_atomic(spec["result"], {"version": RESULT_VERSION, "tile": summary, "buildings": stats}, indent=1)
    return summary


# --- assembling the heights file ---------------------------------------------------

def _r1(v):
    if v is None:
        return None
    v = round(float(v), 1)
    return 0.0 if v == 0 else v   # no "-0.0"


def classify(stats, percentile, min_points, min_height):
    """(status, height) by the contract's rules. The rule is applied to the
    rounded percentile, so the file can be checked against itself."""
    p = _r1(stats.get("p%d" % percentile))
    if stats["n_points"] < min_points:
        return "too_few_points", None
    if p is None or p < min_height:
        return "not_elevated", None
    return "measured", p


def building_entry(name, stats, percentile, min_points, min_height, tags=None):
    status, height = classify(stats, percentile, min_points, min_height)
    p50 = _r1(stats["p50"])
    buffered = bool(stats["buffered"])
    return {
        "name": name,
        "status": status,
        "height": height,
        "n_points": int(stats["n_points"]),
        "p50": p50,
        "p90": _r1(stats["p90"]),
        "p95": _r1(stats["p95"]),
        "p98": _r1(stats["p98"]),
        "max": _r1(stats["max"]),
        "ground_z": _r1(stats["ground_z"]),
        "buffered": buffered,
        # From the rounded values, so the file can be checked against itself.
        "flags": osm.caution_flags(tags or {}, buffered, height, p50),
    }


def assemble(buildings, stats_by_key, scene_bbox, footprints_file, percentile, buffer_m,
             min_points, min_height, now=None):
    """The heights document. Every building gets an entry, keys sorted."""
    entries = {}
    for b in sorted(buildings, key=lambda b: b.key):
        entries[b.key] = building_entry(b.name, stats_by_key[b.key], percentile, min_points, min_height,
                                        getattr(b, "tags", None))
    counts = {"total": len(entries), "measured": 0, "too_few_points": 0, "not_elevated": 0}
    flag_counts = {f: 0 for f in osm.FLAG_TEXT}
    for e in entries.values():
        counts[e["status"]] += 1
        for f in e["flags"]:
            flag_counts[f] += 1
    now = now or datetime.datetime.now(datetime.timezone.utc)
    return {
        "meta": {
            "generated_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "scene_bbox": [float(v) for v in scene_bbox],
            "footprints_file": footprints_file,
            "lidar": {"dataset": DATASET, "year": LIDAR_YEAR, "source": LIDAR_SOURCE, "ept": EPT_URL},
            "method": {"height_percentile": percentile, "inward_buffer_m": float(buffer_m),
                       "excluded_classes": list(EXCLUDED_CLASSES), "hag_filter": HAG_FILTER,
                       "min_points": min_points, "min_height_m": float(min_height), "work_crs": WORK_CRS},
            "counts": counts,
            "flags": {f: {"buildings": flag_counts[f], "meaning": osm.FLAG_TEXT[f]} for f in osm.FLAG_TEXT},
        },
        "buildings": entries,
    }


# --- running the tiles --------------------------------------------------------------

def _fmt_n(n):
    return "?" if n is None else "{:,}".format(n)


def _tile_child(spec):
    """Entry point of a tile's own process: exit status 0 means the result file is written."""
    try:
        process_tile(spec)
    except KeyboardInterrupt:  # Ctrl-C reaches every process; the parent reports it
        sys.exit(130)
    except Exception as err:   # report briefly; the parent decides whether to retry
        sys.stderr.write("tile %d: %s: %s\n" % (spec["index"], type(err).__name__, err))
        sys.stderr.flush()
        sys.exit(1)


def _tile_summary(spec):
    with open(spec["result"], "r", encoding="utf-8") as f:
        return json.load(f)["tile"]


def run_tiles(todo, workers, deadline, log, attempts=TILE_ATTEMPTS, tile_timeout_s=TILE_TIMEOUT_S):
    """Run tile specs, at most `workers` at a time, each in its own process.

    A process per tile returns each tile's memory to the system and survives
    PDAL aborting the whole process (a failed HTTP read inside readers.ept's
    thread pool calls std::terminate): a tile whose process dies, fails or
    hangs past tile_timeout_s is retried up to `attempts` times in all.
    Returns (done summaries, failed specs, stopped_early)."""
    done, failed = [], []
    ctx = mp.get_context("spawn")
    pending = [(spec, 1) for spec in todo]
    running = []   # (process, spec, attempt, started)
    stopped = False
    total = len(todo)
    try:
        while pending or running:
            while pending and len(running) < workers and not stopped:
                if deadline is not None and time.time() > deadline:
                    stopped = True
                    log("time budget reached: not starting the %d remaining tiles; "
                        "waiting for %d running" % (len(pending), len(running)))
                    break
                spec, attempt = pending.pop(0)
                proc = ctx.Process(target=_tile_child, args=(spec,), daemon=True)
                proc.start()
                running.append((proc, spec, attempt, time.time()))
            if not running:
                break
            time.sleep(0.2)
            still = []
            for proc, spec, attempt, started in running:
                if proc.is_alive():
                    if time.time() - started <= tile_timeout_s:
                        still.append((proc, spec, attempt, started))
                        continue
                    proc.terminate()
                    proc.join(10)
                    why = "no result after %.0f s" % tile_timeout_s
                else:
                    proc.join()
                    if proc.exitcode == 0 and os.path.exists(spec["result"]):
                        s = _tile_summary(spec)
                        done.append(s)
                        how = ("streamed %s pts in %.0f s" % (_fmt_n(s["n_read"]), s["stream_s"]) if s["streamed"]
                               else "cached LAZ, %s pts" % _fmt_n(s["n_read"]))
                        log("[%d/%d] tile %d: %s, %d buildings, measured in %.0f s, %.0f MB LAZ, peak %s MB"
                            % (len(done) + len(failed), total, s["index"], how, len(spec["buildings"]),
                               s["measure_s"], s["laz_bytes"] / 1e6, s["peak_mb"]))
                        continue
                    why = "worker exited with status %s" % proc.exitcode
                if attempt < attempts and not stopped:
                    log("tile %d: %s; retrying (attempt %d of %d)" % (spec["index"], why, attempt + 1, attempts))
                    pending.append((spec, attempt + 1))
                else:
                    failed.append(spec)
                    log("[%d/%d] tile %d FAILED: %s" % (len(done) + len(failed), total, spec["index"], why))
            running = still
    except BaseException:
        for proc, _, _, _ in running:
            proc.terminate()
        for proc, _, _, _ in running:
            proc.join(10)
        raise
    return done, failed, stopped


def dir_size(path):
    total = 0
    for root, _, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return total


def scene_bbox_for(args_bbox, footprints_path, buildings_fps):
    if args_bbox:
        return tuple(args_bbox)
    fb = osm.bbox_from_filename(footprints_path)
    if fb is not None:
        # The file name rounds to 3 decimals; use the exact GopherGIS box when it matches.
        if all(abs(a - b) < 0.0005 + 1e-9 for a, b in zip(SCENE_BBOX, fb)):
            return SCENE_BBOX
        return fb
    return (min(f.bounds[0] for f in buildings_fps), min(f.bounds[1] for f in buildings_fps),
            max(f.bounds[2] for f in buildings_fps), max(f.bounds[3] for f in buildings_fps))


def _raise_interrupt(signum, frame):
    raise KeyboardInterrupt


def non_default_options(args):
    """The method options given with a non-default value, as command-line text."""
    out = []
    if args.percentile != DEFAULT_PERCENTILE:
        out.append("--percentile %d" % args.percentile)
    if args.buffer != DEFAULT_BUFFER_M:
        out.append("--buffer %g" % args.buffer)
    if args.min_points != DEFAULT_MIN_POINTS:
        out.append("--min-points %d" % args.min_points)
    if args.min_height != DEFAULT_MIN_HEIGHT_M:
        out.append("--min-height %g" % args.min_height)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Measure building heights from 2022 USGS lidar into a heights_<bbox>.json file (Design 1).")
    ap.add_argument("--footprints", default=DEFAULT_FOOTPRINTS,
                    help="Overpass buildings file from fetch_footprints.py (default: %(default)s)")
    ap.add_argument("--out", help="output file (default: data/heights_<bbox>.json beside this script, "
                                  "with the footprints file's bbox, or --bbox)")
    ap.add_argument("--bbox", nargs=4, type=float, metavar=("S", "W", "N", "E"),
                    help="only the footprints whose bounds intersect this box (e.g. a quick test area)")
    ap.add_argument("--percentile", type=int, default=DEFAULT_PERCENTILE, choices=HEIGHT_PERCENTILES,
                    help="percentile of the heights above ground used as the building height (default: 95)")
    ap.add_argument("--buffer", type=float, default=DEFAULT_BUFFER_M, help="inward buffer in meters (default: 1.0)")
    ap.add_argument("--min-points", type=int, default=DEFAULT_MIN_POINTS,
                    help="fewer lidar points than this gives status too_few_points (default: 50)")
    ap.add_argument("--min-height", type=float, default=DEFAULT_MIN_HEIGHT_M,
                    help="a percentile below this gives status not_elevated (default: 2.0 m)")
    ap.add_argument("--force", action="store_true",
                    help="without --out, let non-default method options replace the default heights file")
    ap.add_argument("--workers", type=int, default=4, help="parallel tiles, 1 to 4 (default: 4)")
    ap.add_argument("--cache-dir", default=DEFAULT_CACHE, help="raw LAZ and per-tile results (default: %(default)s)")
    ap.add_argument("--tile-size", type=float, default=200.0,
                    help="grid cell that groups buildings into one lidar read, meters (default: 200)")
    ap.add_argument("--tile-margin", type=float, default=35.0,
                    help="lidar read beyond the footprints for ground context, meters, >= 30 (default: 35)")
    ap.add_argument("--max-tile-area", type=float, default=100000.0,
                    help="split a read larger than this, square meters (bounds memory; default: 100000)")
    ap.add_argument("--max-minutes", type=float, default=0.0,
                    help="stop starting new tiles after this many minutes; re-run to resume (default: no limit)")
    ap.add_argument("--offline", action="store_true", help="never download; use only cached lidar")
    ap.add_argument("--plan-only", action="store_true", help="print the tile plan and exit")
    args = ap.parse_args(argv)

    if args.buffer < 0:
        ap.error("--buffer must be >= 0")
    if args.tile_margin < MIN_MARGIN_M:
        ap.error("--tile-margin must be at least %.0f m (ground context for height above ground)" % MIN_MARGIN_M)
    if not 1 <= args.workers <= MAX_WORKERS:
        ap.error("--workers must be 1 to %d" % MAX_WORKERS)
    if args.tile_size <= 0 or args.max_tile_area <= 0:
        ap.error("--tile-size and --max-tile-area must be positive")
    if args.min_points < 0:
        ap.error("--min-points must be >= 0")
    if not os.path.exists(args.footprints):
        ap.error("%s not found (run fetch_footprints.py first)" % args.footprints)

    t_start = time.time()

    def log(msg):
        print("[%5.0fs] %s" % (time.time() - t_start, msg), flush=True)

    fps = osm.load_footprints(args.footprints, tuple(args.bbox) if args.bbox else None)
    if not fps:
        ap.error("no building footprints in %s%s" % (args.footprints, " inside --bbox" if args.bbox else ""))
    scene_bbox = scene_bbox_for(args.bbox, args.footprints, fps)
    out = args.out or os.path.join(HERE, "data", osm.bbox_name("heights", scene_bbox))
    changed = non_default_options(args)
    if not args.out and changed and os.path.exists(out) and not args.force and not args.plan_only:
        ap.error("%s would replace %s, which height.py and validate.py read and which is built with "
                 "the default options; pass --out PATH to write elsewhere (e.g. --out /tmp/%s), "
                 "or --force to replace it" % (" ".join(changed), out, os.path.basename(out)))

    buildings = prepare_buildings(fps, args.buffer)
    n_fallback = sum(1 for b in buildings if not b.buffered)
    log("%d footprints from %s; %d keep their full outline (the %.1f m inward buffer collapsed)"
        % (len(buildings), os.path.basename(args.footprints), n_fallback, args.buffer))

    cache_dir = os.path.abspath(args.cache_dir)
    tiles = plan_tiles(buildings, args.tile_size, args.tile_margin, args.max_tile_area, args.buffer, cache_dir)
    for t in tiles:
        t["offline"] = args.offline
    have_result = [t for t in tiles if os.path.exists(t["result"])]
    have_laz = [t for t in tiles if not os.path.exists(t["result"]) and os.path.exists(t["laz"])]
    todo = [t for t in tiles if not os.path.exists(t["result"])]
    to_stream = [t for t in todo if not os.path.exists(t["laz"])]
    if args.offline and to_stream:
        log("--offline: %d tiles have no cached lidar and are skipped" % len(to_stream))
        todo = [t for t in todo if t not in to_stream]
        to_stream = []
    log("%d tiles (%.0f m cells, %.0f m margin): %d done, %d with cached lidar, %d to stream (%.2f km2)"
        % (len(tiles), args.tile_size, args.tile_margin, len(have_result), len(have_laz), len(to_stream),
           sum(t["area_m2"] for t in to_stream) / 1e6))
    if args.plan_only:
        for t in tiles:
            state = "done" if t in have_result else ("cached" if t in have_laz else "stream")
            log("tile %3d: %3d buildings, %7.0f m2, %-6s %s" % (t["index"], len(t["buildings"]), t["area_m2"],
                                                               state, os.path.basename(t["laz"])))
        return 0

    # Leftovers of interrupted reads.
    for f in glob.glob(os.path.join(cache_dir, "laz", "*.part-*.laz")):
        try:
            os.remove(f)
        except OSError:
            pass

    setup_pdal_env()
    deadline = t_start + args.max_minutes * 60 if args.max_minutes > 0 else None
    old_term = signal.signal(signal.SIGTERM, _raise_interrupt)
    try:
        done, failed, stopped = run_tiles(todo, args.workers, deadline, log)
    except KeyboardInterrupt:
        log("interrupted; finished tiles are cached in %s, re-run to resume" % cache_dir)
        return 130
    finally:
        signal.signal(signal.SIGTERM, old_term)

    missing = [t for t in tiles if not os.path.exists(t["result"])]
    if done:
        log("this run: %d tiles, %s points read, %d downloaded"
            % (len(done), _fmt_n(sum(s["n_read"] or 0 for s in done)), sum(1 for s in done if s["streamed"])))
    if missing:
        if failed:
            log("%d of %d tiles still to do (%d failed); re-run the same command to resume"
                % (len(missing), len(tiles), len(failed)))
            return 1
        if args.offline:
            # Re-running the same command cannot help: --offline never downloads.
            log("%d of %d tiles have no cached lidar, so --offline cannot finish; run once without "
                "--offline to download the lidar into %s, then --offline works" % (len(missing), len(tiles), cache_dir))
            return 1
        log("%d of %d tiles still to do (time budget); re-run the same command to resume" % (len(missing), len(tiles)))
        return 3

    stats_by_key = {}
    for t in tiles:
        with open(t["result"], "r", encoding="utf-8") as f:
            stats_by_key.update(json.load(f)["buildings"])
    doc = assemble(buildings, stats_by_key, scene_bbox, os.path.basename(args.footprints), args.percentile,
                   args.buffer, args.min_points, args.min_height)
    write_json_atomic(out, doc)
    c = doc["meta"]["counts"]
    log("wrote %s" % out)
    log("%d buildings: %d measured, %d too_few_points, %d not_elevated (p%d, >= %d points, >= %.1f m)"
        % (c["total"], c["measured"], c["too_few_points"], c["not_elevated"], args.percentile,
           args.min_points, args.min_height))
    log("cache %s: %.0f MB" % (cache_dir, dir_size(cache_dir) / 1e6))
    return 0


if __name__ == "__main__":
    sys.exit(main())
