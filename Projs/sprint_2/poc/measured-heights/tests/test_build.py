"""Tests for the offline height pipeline (build_heights.py, fetch_footprints.py).

None of these need the network:
  python -m pytest poc/measured-heights/tests/test_build.py
The Walter Library regression streams real lidar and runs only when asked:
  GGIS_NETWORK_TESTS=1 python -m pytest poc/measured-heights/tests/test_build.py -k walter
"""

import json
import math
import os
import sys

import numpy as np
import pytest
import shapely
from pyproj import Transformer

HEIGHTS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HEIGHTS)

import build_heights as bh  # noqa: E402
import fetch_footprints as ff  # noqa: E402
import osm_footprints as osm  # noqa: E402

# A spot on campus (Walter Library), in UTM 15N meters.
X0, Y0 = 481368.0, 4980234.0
TO_LONLAT = Transformer.from_crs(bh.WORK_CRS, "EPSG:4326", always_xy=True)


def ring_from_utm(xy):
    """UTM (x, y) corners -> osm_footprints ring [(lat, lon), ...] (not closed)."""
    lons, lats = TO_LONLAT.transform([p[0] for p in xy], [p[1] for p in xy])
    return list(zip(lats, lons))


def square(cx, cy, w, h=None):
    h = w if h is None else h
    return [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]


def footprint(outers, inners=(), osm_type="way", osm_id=1, tags=None):
    tags = {"building": "yes"} if tags is None else tags
    return osm.Footprint(osm_type, osm_id, tags, [ring_from_utm(r) for r in outers],
                         [ring_from_utm(r) for r in inners])


def overpass_geometry(ring):
    """Closed Overpass "geometry" list from a (lat, lon) ring."""
    pts = [{"lat": a, "lon": b} for a, b in ring]
    return pts + [pts[0]]


def stats(n, **pcts):
    s = {"n_points": n, "p50": None, "p90": None, "p95": None, "p98": None, "max": None,
         "ground_z": None, "buffered": True}
    s.update(pcts)
    return s


# --- polygon preparation ---------------------------------------------------------

def test_lon_lat_order_gives_utm_meters():
    # Walter Library: lon -93.2363, lat 44.9753. A swapped (lat, lon) pair
    # would land nowhere near zone 15N's easting/northing.
    tf = bh.to_work_transformer()
    fp = osm.Footprint("way", 23014165, {"building": "yes"},
                       [[(44.9752, -93.2364), (44.9752, -93.2362), (44.9754, -93.2362), (44.9754, -93.2364)]], [])
    geom = bh.footprint_polygon(fp, tf)
    c = geom.centroid
    assert 481000 < c.x < 481800
    assert 4979800 < c.y < 4980600
    # 0.0002 deg lon x 0.0002 deg lat at 45 N is about 15.7 m x 22.2 m.
    assert geom.area == pytest.approx(15.74 * 22.24, rel=0.02)


def test_relation_with_courtyard_hole():
    outer = square(X0, Y0, 40)
    hole = square(X0, Y0, 10)
    el = {"type": "relation", "id": 77, "tags": {"building": "yes", "type": "multipolygon", "name": "Courtyard Hall"},
          "members": [
              # The outline comes in two pieces that must be joined end to end.
              {"type": "way", "ref": 1, "role": "outer", "geometry": overpass_geometry(ring_from_utm(outer))[:3]},
              {"type": "way", "ref": 2, "role": "outer", "geometry": overpass_geometry(ring_from_utm(outer))[2:]},
              {"type": "way", "ref": 3, "role": "inner", "geometry": overpass_geometry(ring_from_utm(hole))},
          ]}
    fps, skipped = osm.footprints_from_elements([el])
    assert skipped == 0 and len(fps) == 1 and fps[0].key == "relation/77"
    b = bh.Building(fps[0], bh.to_work_transformer(), 1.0)
    assert b.name == "Courtyard Hall"
    assert b.geom.area == pytest.approx(40 * 40 - 10 * 10, rel=1e-4)
    assert not b.geom.contains(shapely.Point(X0, Y0))          # in the courtyard
    assert b.geom.contains(shapely.Point(X0 + 15, Y0))         # in the wing
    # The 1 m inward buffer shrinks the outline and grows the hole.
    assert b.buffered
    assert b.sel.area == pytest.approx(38 * 38 - 12 * 12, rel=0.01)
    assert not b.sel.contains(shapely.Point(X0 + 5.5, Y0))     # within 1 m of the hole
    assert not b.sel.contains(shapely.Point(X0 + 19.5, Y0))    # within 1 m of the outer wall


def test_relation_with_two_outlines():
    fp = footprint([square(X0, Y0, 20), square(X0 + 50, Y0, 10)], osm_type="relation", osm_id=5)
    geom = bh.footprint_polygon(fp, bh.to_work_transformer())
    assert geom.geom_type == "MultiPolygon"
    assert geom.area == pytest.approx(400 + 100, rel=1e-4)


def test_inward_buffer_keeps_a_normal_building():
    geom = bh.footprint_polygon(footprint([square(X0, Y0, 20)]), bh.to_work_transformer())
    sel, buffered = bh.inward_buffer(geom, 1.0)
    assert buffered
    assert sel.area == pytest.approx(18 * 18, rel=0.01)


@pytest.mark.parametrize("w,h", [
    (1.5, 10.0),   # thinner than 2 m: the buffer leaves nothing
    (2.5, 20.0),   # leaves a 0.5 m strip, under 20% of the footprint
    (3.0, 3.0),    # leaves 1 m2, under the 5 m2 minimum
])
def test_inward_buffer_collapse_falls_back_to_the_full_outline(w, h):
    geom = bh.footprint_polygon(footprint([square(X0, Y0, w, h)]), bh.to_work_transformer())
    sel, buffered = bh.inward_buffer(geom, 1.0)
    assert not buffered
    assert sel.equals(geom)
    b = bh.Building(footprint([square(X0, Y0, w, h)]), bh.to_work_transformer(), 1.0)
    assert not b.buffered and b.sel.area == pytest.approx(w * h, rel=1e-3)


def test_zero_buffer_is_reported_as_not_buffered():
    geom = bh.footprint_polygon(footprint([square(X0, Y0, 20)]), bh.to_work_transformer())
    sel, buffered = bh.inward_buffer(geom, 0.0)
    assert sel.equals(geom) and not buffered


def test_self_intersecting_outline_is_repaired():
    bowtie = [(X0, Y0), (X0 + 10, Y0 + 10), (X0 + 10, Y0), (X0, Y0 + 10)]
    geom = bh.footprint_polygon(footprint([bowtie]), bh.to_work_transformer())
    assert geom.is_valid and geom.area == pytest.approx(50, rel=1e-3)


# --- stats and status rules ------------------------------------------------------

def test_point_stats_on_known_values():
    hag = np.arange(101, dtype=float)          # 0, 1, ..., 100
    ground = np.full(101, 250.0)
    ground[:10] = 240.0
    s = bh.point_stats(hag, ground)
    assert s["n_points"] == 101
    assert (s["p50"], s["p90"], s["p95"], s["p98"], s["max"]) == (50.0, 90.0, 95.0, 98.0, 100.0)
    assert s["ground_z"] == 250.0              # the median, not the mean


def test_point_stats_without_points():
    s = bh.point_stats(np.empty(0), np.empty(0))
    assert s["n_points"] == 0
    assert all(s[k] is None for k in ("p50", "p90", "p95", "p98", "max", "ground_z"))


def test_measure_points_selects_by_footprint_hole_and_class():
    # 20 m square with a 6 m courtyard, buffered 1 m: the outline shrinks to
    # |dx|, |dy| < 9 and the courtyard grows to everything within 1 m of it.
    fp = footprint([square(X0, Y0, 20)], [square(X0, Y0, 6)])
    b = bh.Building(fp, bh.to_work_transformer(), 1.0)
    g = np.arange(-15.25, 15.26, 0.5)          # a 0.5 m grid that never falls on an edge
    dx, dy = [a.ravel() for a in np.meshgrid(g, g)]
    x, y = X0 + dx, Y0 + dy
    to_courtyard = np.hypot(np.maximum(np.abs(dx) - 3, 0), np.maximum(np.abs(dy) - 3, 0))
    inside = (np.abs(dx) < 9) & (np.abs(dy) < 9) & (to_courtyard > 1)
    hag = np.where(inside, 10.0, 40.0)          # anything outside the selection is a "neighbor"
    z = 255.0 + hag
    cls = np.ones(x.size, dtype=np.uint8)
    # Excluded classes inside the building must not count, whatever their height:
    # ground, low noise, water, high noise and ignored ground (20).
    marked = np.flatnonzero(inside)[:5]
    cls[marked] = [2, 7, 9, 18, 20]
    hag[marked] = 99.0
    # Bridge deck (17) is kept on purpose.
    deck = np.flatnonzero(inside)[5]
    cls[deck] = 17
    out = bh.measure_points(x, y, z, hag, cls, [(b.key, b.sel)])
    s = out[b.key]
    assert s["n_points"] == int(inside.sum()) - 5
    assert s["p50"] == s["p98"] == s["max"] == 10.0
    assert s["ground_z"] == 255.0
    assert 17 not in bh.EXCLUDED_CLASSES and 20 in bh.EXCLUDED_CLASSES
    assert bh.CANDIDATE_EXPRESSION.endswith("Classification != 20")


def test_measure_points_with_empty_polygon():
    out = bh.measure_points(np.array([X0]), np.array([Y0]), np.array([260.0]), np.array([5.0]),
                            np.array([1], dtype=np.uint8), [("way/9", shapely.Polygon())])
    assert out["way/9"]["n_points"] == 0


def test_status_rules():
    assert bh.classify(stats(49, p95=30.0), 95, 50, 2.0) == ("too_few_points", None)
    assert bh.classify(stats(0), 95, 50, 2.0) == ("too_few_points", None)
    assert bh.classify(stats(500, p95=1.2), 95, 50, 2.0) == ("not_elevated", None)
    assert bh.classify(stats(50, p95=2.0), 95, 50, 2.0) == ("measured", 2.0)
    # The rule uses the rounded value, so the file agrees with itself.
    assert bh.classify(stats(500, p95=1.96), 95, 50, 2.0) == ("measured", 2.0)
    assert bh.classify(stats(500, p95=1.94), 95, 50, 2.0) == ("not_elevated", None)
    # --percentile picks the field.
    s = stats(500, p90=12.04, p95=13.0, p98=14.06)
    assert bh.classify(s, 90, 50, 2.0) == ("measured", 12.0)
    assert bh.classify(s, 98, 50, 2.0) == ("measured", 14.1)


def test_building_entry_rounds_and_has_contract_fields():
    s = stats(179235, p50=19.94, p90=22.64, p95=23.02, p98=27.53, max=28.08, ground_z=257.595)
    e = bh.building_entry("Walter Library", s, 95, 50, 2.0)
    assert list(e) == ["name", "status", "height", "n_points", "p50", "p90", "p95", "p98", "max", "ground_z",
                       "buffered", "flags"]
    assert e == {"name": "Walter Library", "status": "measured", "height": 23.0, "n_points": 179235,
                 "p50": 19.9, "p90": 22.6, "p95": 23.0, "p98": 27.5, "max": 28.1, "ground_z": 257.6,
                 "buffered": True, "flags": []}
    neg = bh.building_entry(None, stats(60, p50=-0.04, p90=-0.01, p95=0.01, p98=0.02, max=0.3, ground_z=250.0),
                            95, 50, 2.0)
    assert neg["p50"] == 0.0 and math.copysign(1, neg["p50"]) == 1   # no "-0.0"


# --- contract shape ----------------------------------------------------------------

class FakeBuilding(object):
    def __init__(self, key, name, tags=None):
        self.key, self.name = key, name
        if tags is not None:
            self.tags = tags


def test_heights_document_follows_the_contract(tmp_path):
    buildings = [FakeBuilding("way/23014165", "Walter Library"), FakeBuilding("relation/456", None),
                 FakeBuilding("way/100", None), FakeBuilding("way/7", "Shed")]
    by_key = {
        "way/23014165": stats(179235, p50=19.9, p90=22.6, p95=23.0, p98=27.5, max=28.1, ground_z=257.6),
        "relation/456": stats(10, p50=3.0, p90=4.0, p95=4.0, p98=4.0, max=4.0, ground_z=250.0),
        "way/100": stats(0),
        "way/7": dict(stats(80, p50=0.4, p90=0.9, p95=1.1, p98=1.3, max=1.5, ground_z=251.0), buffered=False),
    }
    doc = bh.assemble(buildings, by_key, bh.SCENE_BBOX, "buildings_44.966_-93.250_44.979_-93.221.json",
                      95, 1.0, 50, 2.0)
    meta = doc["meta"]
    assert list(doc) == ["meta", "buildings"]
    assert set(meta) == {"generated_utc", "scene_bbox", "footprints_file", "lidar", "method", "counts", "flags"}
    assert meta["generated_utc"].endswith("Z") and "T" in meta["generated_utc"]
    assert meta["scene_bbox"] == [44.966115, -93.25005, 44.978866, -93.220805]
    assert meta["lidar"] == {"dataset": "MN_CentralMissRiver_4_B22", "year": 2022, "source": "USGS 3DEP",
                             "ept": bh.EPT_URL}
    assert meta["method"] == {"height_percentile": 95, "inward_buffer_m": 1.0, "excluded_classes": [2, 7, 9, 18, 20],
                              "hag_filter": "filters.hag_nn", "min_points": 50, "min_height_m": 2.0,
                              "work_crs": "EPSG:32615"}
    assert meta["counts"] == {"total": 4, "measured": 1, "too_few_points": 2, "not_elevated": 1}
    keys = list(doc["buildings"])
    assert keys == sorted(keys) == ["relation/456", "way/100", "way/23014165", "way/7"]
    for e in doc["buildings"].values():
        assert (e["height"] is not None) == (e["status"] == "measured")
    assert doc["buildings"]["way/100"]["p95"] is None and doc["buildings"]["way/100"]["ground_z"] is None
    assert doc["buildings"]["way/7"]["status"] == "not_elevated" and doc["buildings"]["way/7"]["buffered"] is False
    assert doc["buildings"]["way/7"]["flags"] == ["full_outline_fallback"]
    assert all(doc["buildings"][k]["flags"] == [] for k in ("way/23014165", "relation/456", "way/100"))
    assert meta["flags"]["full_outline_fallback"]["buildings"] == 1
    assert set(meta["flags"]) == {"full_outline_fallback", "suspect_height", "raised", "roof_only"}
    assert all(v["meaning"] for v in meta["flags"].values())

    out = tmp_path / "data" / "heights_44.966_-93.250_44.979_-93.221.json"
    bh.write_json_atomic(str(out), doc)
    assert json.loads(out.read_text()) == doc
    assert os.listdir(out.parent) == [out.name]      # no temporary file left behind


def test_caution_flags():
    F = osm.caution_flags
    assert F({"building": "yes"}, True, 20.0, 15.0) == []
    # The known Riverside Plaza case: a raised 8 m2 part whose whole outline caught a tower's points.
    assert F({"building": "yes", "building:min_level": "2"}, False, 69.5, 34.6) == \
        ["full_outline_fallback", "suspect_height", "raised"]
    # A small shed: whole outline, but the height is close to the median, so not suspect.
    assert F({"building": "shed"}, False, 3.0, 2.6) == ["full_outline_fallback"]
    assert F({"building": "yes"}, False, None, None) == ["full_outline_fallback"]    # not measured
    for tags in ({"building": "bridge"}, {"building": "yes", "bridge": "yes"},
                 {"building": "yes", "man_made": "bridge"}, {"building": "yes", "min_height": "6"},
                 {"building": "yes", "building:min_level": "1;2"}):
        assert F(tags, True, 10.0, 9.0) == ["raised"], tags
    for tags in ({"building": "yes", "building:min_level": "0"}, {"building": "yes", "min_height": "0"},
                 {"building": "yes", "bridge": "no"}, {"building": "yes", "bridge:support": "pier"}):
        assert F(tags, True, 10.0, 9.0) == [], tags
    assert F({"building": "roof", "layer": "3"}, True, 34.7, 27.0) == ["roof_only"]
    assert osm.raised_tags({"building": "bridge", "building:min_level": "4", "bridge": "yes"}) == \
        [("building:min_level", "4"), ("bridge", "yes"), ("building", "bridge")]


def test_assemble_flags_from_footprint_tags():
    buildings = [FakeBuilding("way/1", "Part", {"building": "yes", "building:min_level": "2"}),
                 FakeBuilding("way/2", None, {"building": "roof"}),
                 FakeBuilding("way/3", "Hall", {"building": "university"})]
    by_key = {"way/1": dict(stats(717, p50=34.6, p90=60.0, p95=69.5, p98=70.0, max=71.0, ground_z=250.0),
                            buffered=False),
              "way/2": stats(5000, p50=27.0, p90=34.3, p95=34.7, p98=34.9, max=35.0, ground_z=230.0),
              "way/3": stats(9000, p50=20.0, p90=22.0, p95=23.0, p98=24.0, max=25.0, ground_z=250.0)}
    doc = bh.assemble(buildings, by_key, bh.SCENE_BBOX, "b.json", 95, 1.0, 50, 2.0)
    b = doc["buildings"]
    assert b["way/1"]["flags"] == ["full_outline_fallback", "suspect_height", "raised"]
    assert b["way/1"]["status"] == "measured" and b["way/1"]["height"] == 69.5    # flagged, not hidden
    assert b["way/2"]["flags"] == ["roof_only"]
    assert b["way/3"]["flags"] == []
    counts = {f: v["buildings"] for f, v in doc["meta"]["flags"].items()}
    assert counts == {"full_outline_fallback": 1, "suspect_height": 1, "raised": 1, "roof_only": 1}
    # The flag follows the chosen percentile: here the 90th, still more than 10 m above p50.
    doc = bh.assemble(buildings, by_key, bh.SCENE_BBOX, "b.json", 90, 1.0, 50, 2.0)
    assert doc["buildings"]["way/1"]["flags"] == ["full_outline_fallback", "suspect_height", "raised"]


def test_write_json_atomic_refuses_nan(tmp_path):
    out = tmp_path / "x.json"
    with pytest.raises(ValueError):
        bh.write_json_atomic(str(out), {"v": float("nan")})
    assert not out.exists() and os.listdir(tmp_path) == []


# --- tiles -------------------------------------------------------------------------

def test_tiles_cover_every_building_with_margin(tmp_path):
    tf = bh.to_work_transformer()
    fps = [footprint([square(X0 + 37.0 * i, Y0 + 23.0 * (i % 5), 15)], osm_id=i) for i in range(40)]
    fps.append(footprint([square(X0 + 600, Y0, 200, 120)], osm_id=999))     # one big building
    buildings = [bh.Building(fp, tf, 1.0) for fp in fps]
    margin = 35.0
    tiles = bh.plan_tiles(buildings, 200.0, margin, 60000.0, 1.0, str(tmp_path))
    assigned = [key for t in tiles for key, _, _ in t["buildings"]]
    assert sorted(assigned) == sorted(b.key for b in buildings)          # each building exactly once
    to_3857 = Transformer.from_crs(bh.WORK_CRS, bh.EPT_CRS, always_xy=True)
    by_key = {b.key: b for b in buildings}
    for t in tiles:
        minx, miny, maxx, maxy = t["bounds_3857"]
        for key, _, _ in t["buildings"]:
            bx0, by0, bx1, by1 = by_key[key].bounds
            # Corners and edge midpoints of the footprint bounds grown by the margin.
            xs = [bx0 - margin, (bx0 + bx1) / 2, bx1 + margin]
            ys = [by0 - margin, (by0 + by1) / 2, by1 + margin]
            px, py = to_3857.transform([x for x in xs for _ in ys], [y for _ in xs for y in ys])
            assert all(minx <= v <= maxx for v in px) and all(miny <= v <= maxy for v in py)
        if len(t["buildings"]) > 1:
            assert t["area_m2"] <= 60000.0
        assert t["laz"].endswith(".laz") and "_%d_%d_%d_%d.laz" % tuple(t["bounds_3857"]) in t["laz"]
    # Same input, same plan (the cache depends on it).
    again = bh.plan_tiles(buildings, 200.0, margin, 60000.0, 1.0, str(tmp_path))
    assert [t["result"] for t in again] == [t["result"] for t in tiles]
    # A different buffer gives different per-tile results but the same raw lidar.
    other = bh.plan_tiles(buildings, 200.0, margin, 60000.0, 0.5, str(tmp_path))
    assert [t["laz"] for t in other] == [t["laz"] for t in tiles]
    assert all(a["result"] != b["result"] for a, b in zip(other, tiles))


def test_failed_tile_is_retried_then_reported(tmp_path):
    # --offline with no cached LAZ makes the tile's process fail without touching the network.
    spec = {"index": 0, "bounds_3857": (0, 0, 1, 1), "area_m2": 1.0, "buildings": [], "offline": True,
            "laz": str(tmp_path / "laz" / "t.laz"), "result": str(tmp_path / "tiles" / "t.json")}
    logs = []
    done, failed, stopped = bh.run_tiles([spec], 1, None, logs.append, attempts=2)
    assert done == [] and [s["index"] for s in failed] == [0] and not stopped
    assert any("retrying (attempt 2 of 2)" in m for m in logs)
    assert any("FAILED" in m for m in logs)
    assert not os.path.exists(spec["result"])


def test_command_line_rejects_bad_options(capsys):
    for bad in (["--percentile", "97"], ["--tile-margin", "20"], ["--workers", "5"], ["--buffer", "-1"]):
        with pytest.raises(SystemExit) as exc:
            bh.main(bad)
        assert exc.value.code == 2


def _write_overpass(path, elements):
    doc = {"version": 0.6, "generator": "test", "osm3s": {"timestamp_osm_base": "2026-10-16T22:49:50Z"},
           "elements": elements}
    path.write_text(json.dumps(doc))


def _cached_scene(tmp_path, name="buildings_44.975_-93.237_44.976_-93.236.json"):
    """A two-building footprints file and per-tile results in a cache, as if
    the lidar had been measured: (footprints file, cache dir)."""
    elements = [
        {"type": "way", "id": 11, "tags": {"building": "yes", "name": "Tall"},
         "geometry": overpass_geometry(ring_from_utm(square(X0, Y0, 30)))},
        {"type": "way", "id": 12, "tags": {"building": "garage"},
         "geometry": overpass_geometry(ring_from_utm(square(X0 + 60, Y0, 8)))},
    ]
    fp_file = tmp_path / name
    _write_overpass(fp_file, elements)
    cache = tmp_path / "cache"
    buildings = bh.prepare_buildings(osm.load_footprints(str(fp_file)), 1.0)
    tiles = bh.plan_tiles(buildings, 200.0, 35.0, 100000.0, 1.0, str(cache))
    fake = {"way/11": stats(5000, p50=20.0, p90=24.0, p95=25.0, p98=27.04),
            "way/12": stats(900, p50=2.5, p90=2.9, p95=3.1, p98=3.3)}
    for t in tiles:
        bh.write_json_atomic(t["result"], {"version": bh.RESULT_VERSION, "tile": {},
                                           "buildings": {k: fake[k] for k, _, _ in t["buildings"]}})
    return fp_file, cache


def _no_network(monkeypatch):
    def no_network(*a, **k):
        raise AssertionError("must not stream lidar")
    monkeypatch.setattr(bh, "stream_tile", no_network)
    monkeypatch.setattr(bh, "process_tile", no_network)


def test_reassembling_with_another_percentile_uses_only_the_cache(tmp_path, monkeypatch):
    fp_file, cache = _cached_scene(tmp_path)
    _no_network(monkeypatch)
    out = tmp_path / "heights.json"
    rc = bh.main(["--footprints", str(fp_file), "--cache-dir", str(cache), "--out", str(out),
                  "--percentile", "98"])
    assert rc == 0
    doc = json.loads(out.read_text())
    assert doc["meta"]["method"]["height_percentile"] == 98
    assert doc["meta"]["scene_bbox"] == [44.975, -93.237, 44.976, -93.236]
    assert doc["meta"]["footprints_file"] == fp_file.name
    assert doc["buildings"]["way/11"]["height"] == 27.0 and doc["buildings"]["way/11"]["name"] == "Tall"
    assert doc["buildings"]["way/12"]["height"] == 3.3
    assert not os.path.exists(cache / "laz")


def test_other_options_do_not_replace_the_default_file(tmp_path, monkeypatch, capsys):
    fp_file, cache = _cached_scene(tmp_path)
    _no_network(monkeypatch)
    monkeypatch.setattr(bh, "HERE", str(tmp_path))          # the default output goes to tmp_path/data
    default = tmp_path / "data" / "heights_44.975_-93.237_44.976_-93.236.json"
    base = ["--footprints", str(fp_file), "--cache-dir", str(cache)]
    assert bh.main(base) == 0                                # default options: writes the default file
    assert json.loads(default.read_text())["meta"]["method"]["height_percentile"] == 95
    before = default.read_text()
    with pytest.raises(SystemExit) as exc:
        bh.main(base + ["--percentile", "98", "--offline"])
    assert exc.value.code == 2
    err = capsys.readouterr().err
    assert "--percentile 98 would replace" in err and "--out" in err and "--force" in err
    assert default.read_text() == before                     # untouched
    out = tmp_path / "p98.json"
    assert bh.main(base + ["--percentile", "98", "--offline", "--out", str(out)]) == 0
    assert json.loads(out.read_text())["meta"]["method"]["height_percentile"] == 98
    assert bh.main(base + ["--percentile", "98", "--force"]) == 0
    assert json.loads(default.read_text())["meta"]["method"]["height_percentile"] == 98
    assert bh.main(base) == 0                                # the default options may always restore it
    assert json.loads(default.read_text())["meta"]["method"]["height_percentile"] == 95


def test_offline_without_a_cache_says_to_download_first(tmp_path, capsys):
    fp_file, _ = _cached_scene(tmp_path)
    out = tmp_path / "heights.json"
    rc = bh.main(["--footprints", str(fp_file), "--cache-dir", str(tmp_path / "empty"), "--offline",
                  "--out", str(out)])
    assert rc == 1 and not out.exists()
    log = capsys.readouterr().out
    assert "--offline cannot finish; run once without --offline" in log
    assert "re-run the same command" not in log


# --- fetch_footprints ----------------------------------------------------------------

def test_fetch_footprints_keeps_header_and_buildings_in_the_box(tmp_path):
    inside = ring_from_utm(square(X0, Y0, 20))
    outside = ring_from_utm(square(X0 + 5000, Y0, 20))
    elements = [
        {"type": "way", "id": 1, "tags": {"building": "yes"}, "geometry": overpass_geometry(inside)},
        {"type": "way", "id": 2, "tags": {"building": "yes"}, "geometry": overpass_geometry(outside)},
        {"type": "way", "id": 3, "tags": {"highway": "path"}, "geometry": overpass_geometry(inside)},
        {"type": "way", "id": 4, "tags": {"building": "no"}, "geometry": overpass_geometry(inside)},
        {"type": "relation", "id": 5, "tags": {"building": "yes", "type": "multipolygon"},
         "members": [{"type": "way", "ref": 9, "role": "outer", "geometry": overpass_geometry(inside)}]},
        {"type": "node", "id": 6, "lat": inside[0][0], "lon": inside[0][1], "tags": {"building": "yes"}},
    ]
    src = tmp_path / "big.json"
    _write_overpass(src, elements)
    lats = [p[0] for p in inside]
    lons = [p[1] for p in inside]
    box = (min(lats) - 0.001, min(lons) - 0.001, max(lats) + 0.001, max(lons) + 0.001)
    out = tmp_path / "data" / "buildings_test.json"
    assert ff.main(["--from", str(src), "--bbox"] + [str(v) for v in box] + ["--out", str(out)]) == 0
    doc = json.loads(out.read_text())
    assert doc["version"] == 0.6 and doc["generator"] == "test" and "osm3s" in doc
    assert [(e["type"], e["id"]) for e in doc["elements"]] == [("way", 1), ("relation", 5)]


def test_overpass_query_text():
    q = ff.overpass_query(ff.SCENE_BBOX)
    assert q.startswith("[out:json][timeout:120];")
    assert 'way["building"](44.9661150,-93.2500500,44.9788660,-93.2208050);' in q
    assert 'relation["building"](44.9661150,-93.2500500,44.9788660,-93.2208050);' in q
    assert q.endswith("out geom;")


# --- network: Walter Library regression --------------------------------------------------

@pytest.mark.skipif(os.environ.get("GGIS_NETWORK_TESTS") != "1",
                    reason="streams lidar; set GGIS_NETWORK_TESTS=1 to run")
def test_walter_library_regression(tmp_path):
    fps = [f for f in osm.load_footprints(bh.DEFAULT_FOOTPRINTS) if f.key == "way/23014165"]
    assert fps, "run fetch_footprints.py first"
    buildings = bh.prepare_buildings(fps, 1.0)
    (tile,) = bh.plan_tiles(buildings, 200.0, 35.0, 100000.0, 1.0, str(tmp_path))
    bh.process_tile(tile)
    with open(tile["result"]) as f:
        s = json.load(f)["buildings"]["way/23014165"]
    assert s["n_points"] == pytest.approx(179235, rel=0.05)
    for k, want in (("p50", 19.9), ("p90", 22.6), ("p95", 23.0), ("p98", 27.5), ("max", 28.1)):
        assert s[k] == pytest.approx(want, abs=0.3), k
    assert s["buffered"] is True
