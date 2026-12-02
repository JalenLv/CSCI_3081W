#!/usr/bin/env python3
"""Write the OSM building footprints of one scene box as an Overpass file.

The output, data/buildings_<S>_<W>_<N>_<E>.json, is in the same Overpass
`out geom` JSON format the Gopher GIS app reads: the source header fields
(version, generator, osm3s) plus "elements", here only the building ways and
multipolygon relations whose outline bounds intersect the box. What counts as
a building is decided by osm_footprints, the same rule as the Sprint 1
prototype, so build_heights.py sees exactly these footprints.

Two sources:
  --from FILE   cut the box out of an Overpass file already on disk (no network)
  --overpass    ask the Overpass API (https://overpass-api.de) for the box

Standard library only.

Examples:
  python3 poc/measured-heights/fetch_footprints.py --from ../sprint_1/data/osm/buildings_44.939_-93.288_45.009_-93.168.json
  python3 poc/measured-heights/fetch_footprints.py --overpass --bbox 44.966115 -93.25005 44.978866 -93.220805
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import osm_footprints as osm  # noqa: E402

# Default scene box of the GopherGIS app (apps/ggis/main.cpp): south, west, north, east.
SCENE_BBOX = (44.966115, -93.25005, 44.978866, -93.220805)

# Default --from file: the team's Sprint 1 data, if it sits beside this repo.
SPRINT1_BUILDINGS = os.path.normpath(os.path.join(
    HERE, "..", "..", "..", "sprint_1", "data", "osm", "buildings_44.939_-93.288_45.009_-93.168.json"))

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
USER_AGENT = "ggis-heights-poc"
HEADER_FIELDS = ("version", "generator", "osm3s")


def overpass_query(bbox, timeout_s=120):
    s, w, n, e = bbox
    b = "%.7f,%.7f,%.7f,%.7f" % (s, w, n, e)
    return ('[out:json][timeout:%d];(way["building"](%s);relation["building"](%s););out geom;'
            % (timeout_s, b, b))


def fetch_overpass(bbox, url=OVERPASS_URL, timeout_s=120):
    """POST the building query for bbox; returns the parsed Overpass JSON."""
    body = urllib.parse.urlencode({"data": overpass_query(bbox, timeout_s)}).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "User-Agent": USER_AGENT,
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json",
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout_s + 60) as resp:
            doc = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        raise SystemExit("Overpass API error %d %s (busy? try again in a minute)" % (err.code, err.reason))
    except urllib.error.URLError as err:
        raise SystemExit("cannot reach the Overpass API: %s" % err.reason)
    if not isinstance(doc, dict) or not isinstance(doc.get("elements"), list):
        raise SystemExit("unexpected Overpass response (no \"elements\" list)")
    if doc.get("remark"):
        # Overpass reports timeouts and memory limits here, with a partial result.
        raise SystemExit("Overpass API remark: %s" % doc["remark"])
    return doc


def intersects(bounds, bbox):
    """bounds = (minlat, minlon, maxlat, maxlon), bbox = (south, west, north, east)."""
    s, w, n, e = bbox
    return bounds[0] <= n and bounds[2] >= s and bounds[1] <= e and bounds[3] >= w


def _element_bounds(el):
    b = el.get("bounds") if isinstance(el, dict) else None
    try:
        return (b["minlat"], b["minlon"], b["maxlat"], b["maxlon"])
    except (TypeError, KeyError):
        return None


def select_buildings(doc, bbox):
    """A new Overpass document with doc's header fields and only the building
    elements whose footprint bounds intersect bbox. Returns (doc, skipped),
    skipped = broken outlines or ring pieces of buildings in the box."""
    kept, skipped = [], 0
    for el in doc["elements"]:
        fps, bad = osm.footprints_from_elements([el])
        if fps and intersects(fps[0].bounds, bbox):
            kept.append(el)
            skipped += bad
        elif bad and not fps:
            eb = _element_bounds(el)
            if eb is not None and intersects(eb, bbox):
                skipped += bad
    out = {k: doc[k] for k in HEADER_FIELDS if k in doc}
    out["elements"] = kept
    return out, skipped


def write_json_atomic(path, doc):
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    tmp = "%s.tmp-%d" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Write the OSM building footprints of a scene box (Overpass 'out geom' JSON).")
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--from", dest="src", metavar="FILE",
                     help="existing Overpass JSON file to cut the box from, no network "
                          "(default: %s)" % os.path.relpath(SPRINT1_BUILDINGS))
    src.add_argument("--overpass", action="store_true",
                     help="query the Overpass API instead of reading a file")
    ap.add_argument("--bbox", nargs=4, type=float, metavar=("S", "W", "N", "E"), default=SCENE_BBOX,
                    help="scene box in degrees (default: the GopherGIS default scene %s)" % (SCENE_BBOX,))
    ap.add_argument("--out", help="output file (default: data/buildings_<S>_<W>_<N>_<E>.json beside this script)")
    ap.add_argument("--overpass-url", default=OVERPASS_URL, help=argparse.SUPPRESS)
    args = ap.parse_args(argv)

    bbox = tuple(args.bbox)
    s, w, n, e = bbox
    if not (-90 <= s < n <= 90 and -180 <= w < e <= 180):
        ap.error("--bbox must be south west north east with south < north and west < east")
    out = args.out or os.path.join(HERE, "data", osm.bbox_name("buildings", bbox))

    if args.overpass:
        print("querying %s for buildings in %s ..." % (args.overpass_url, bbox), flush=True)
        doc = fetch_overpass(bbox, args.overpass_url)
        source = "Overpass API"
    else:
        path = args.src or SPRINT1_BUILDINGS
        if not os.path.exists(path):
            ap.error("%s not found; pass --from FILE or --overpass" % path)
        doc = osm.load_overpass(path)
        source = os.path.basename(path)

    sel, skipped = select_buildings(doc, bbox)
    fps, _ = osm.footprints_from_elements(sel["elements"])
    n_way = sum(1 for f in fps if f.type == "way")
    n_rel = len(fps) - n_way
    n_holes = sum(len(f.inners) for f in fps)
    write_json_atomic(out, sel)

    stamp = sel.get("osm3s", {}).get("timestamp_osm_base", "unknown")
    print("%d building footprints (%d ways, %d multipolygon relations, %d courtyard holes) from %s"
          % (len(fps), n_way, n_rel, n_holes, source))
    if skipped:
        print("skipped %d broken outlines or ring pieces" % skipped)
    print("OSM snapshot %s, (c) OpenStreetMap contributors, ODbL" % stamp)
    print("wrote %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
