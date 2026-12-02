"""OSM building footprints from an Overpass `out geom` JSON file.

Standard library only, so the lookup command runs on any Python 3.8+.
The parsing follows the Sprint 1 Gopher GIS prototype (src/Buildings.cpp):
the same building filter, the same ring joining for multipolygon relations,
and the same height rule (`old_prototype_height`), so "what the old app would
have drawn" can be shown next to the measured height. The caution flags of
a heights entry (`caution_flags`) are defined here too, so the pipeline and
the lookup command apply one rule.
"""

import json
import math
import os
import re

METERS_PER_LEVEL = 3.0        # config::kMetersPerLevel
DEFAULT_HEIGHT = 8.0          # config::kDefaultBuildingHeight
M_PER_DEG_LAT = 111320.0


# --- tags --------------------------------------------------------------------

def is_building(tags):
    """Same rule as the prototype: a non-empty `building` tag that is not "no"."""
    b = tags.get("building", "") if isinstance(tags, dict) else ""
    return isinstance(b, str) and b != "" and b != "no"


def _first_value(tag):
    """First value of a ";"-separated tag, with "," accepted as a decimal point."""
    return tag.split(";", 1)[0].strip().replace(",", ".")


_NUM = re.compile(r"\s*[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?")


def _strtod(s):
    """Like C strtod for plain decimals: (value, rest) or (None, s)."""
    m = _NUM.match(s)
    if not m:
        return None, s
    return float(m.group(0)), s[m.end():]


def parse_height_tag(text):
    """Meters from an OSM `height` value ("12", "12 m", "40 ft", "40'6\""), else None."""
    v, rest = _strtod(_first_value(text))
    if v is None:
        return None
    unit = rest.strip().lower()
    if unit in ("", "m", "meter", "meters", "metre", "metres"):
        m = v
    elif unit in ("ft", "feet", "'"):
        m = v * 0.3048
    elif unit.startswith("'"):
        inches, tail = _strtod(unit[1:].strip())
        if inches is None or tail.strip() not in ('"', "in", ""):
            return None
        m = v * 0.3048 + inches * 0.0254
    else:
        return None
    if not (0.0 < m < 1000.0):
        return None
    return m


def old_prototype_height(tags):
    """(meters, rule) the Sprint 1 prototype would use: `height` tag, else
    `building:levels` x 3 m, else the 8 m default."""
    h = tags.get("height")
    if isinstance(h, str) and h:
        m = parse_height_tag(h)
        if m is not None:
            return m, "height tag"
    lv = tags.get("building:levels")
    if isinstance(lv, str) and lv:
        v, rest = _strtod(_first_value(lv))
        if v is not None and rest.strip() == "" and 0.0 < v < 300.0:
            return v * METERS_PER_LEVEL, "building:levels x 3 m"
    return DEFAULT_HEIGHT, "8 m default"


# --- caution flags -----------------------------------------------------------
# Shared by build_heights.py (which writes them into the heights file) and
# height.py (which derives them for an older heights file without them).

SUSPECT_SPREAD_M = 10.0       # full outline and height - p50 above this: "suspect_height"

FLAG_TEXT = {
    "full_outline_fallback": "the footprint is too small or narrow for the inward buffer, so its whole "
                             "outline was used; points along the outline (walls, a taller neighbour it "
                             "touches) are counted",
    "suspect_height": "full_outline_fallback, and the height is more than %g m above the median point "
                      "height: probably points of a taller neighbour, so the height is likely too high"
                      % SUSPECT_SPREAD_M,
    "raised": "OSM tags say it does not reach the ground (building:min_level or min_height above 0, "
              "a bridge tag, man_made=bridge or building=bridge); the height is to its top, and a "
              "flat block would fill the space under it",
    "roof_only": "building=roof, a roof without walls; the height is to the roof, and a flat block "
                 "would fill the open space under it",
}

def raised_tags(tags):
    """[(key, value)] of the tags that say the structure does not reach the ground."""
    out = []
    lv = tags.get("building:min_level")
    if isinstance(lv, str) and lv:
        v, _ = _strtod(_first_value(lv))
        if v is not None and v > 0:
            out.append(("building:min_level", lv))
    mh = tags.get("min_height")
    if isinstance(mh, str) and mh and parse_height_tag(mh) is not None:   # None for 0 or less
        out.append(("min_height", mh))
    br = tags.get("bridge")
    if isinstance(br, str) and br not in ("", "no"):
        out.append(("bridge", br))
    if tags.get("man_made") == "bridge":
        out.append(("man_made", "bridge"))
    if tags.get("building") == "bridge":
        out.append(("building", "bridge"))
    return out


def caution_flags(tags, buffered, height, p50):
    """Flags for one heights entry, in a fixed order. buffered: whether the
    inward buffer was applied; height: the measured height or None; p50: the
    median point height or None."""
    tags = tags if isinstance(tags, dict) else {}
    flags = []
    if buffered is False:
        flags.append("full_outline_fallback")
        if height is not None and p50 is not None and height - p50 > SUSPECT_SPREAD_M:
            flags.append("suspect_height")
    if raised_tags(tags):
        flags.append("raised")
    if tags.get("building") == "roof":
        flags.append("roof_only")
    return flags


# --- geometry ----------------------------------------------------------------

def _read_geometry(geometry):
    line = []
    for p in geometry or []:
        if isinstance(p, dict) and isinstance(p.get("lat"), (int, float)) and isinstance(p.get("lon"), (int, float)):
            line.append((float(p["lat"]), float(p["lon"])))
    return line


def join_rings(pieces):
    """Join way pieces end to end into closed rings (without the repeated
    closing point). Returns (rings, broken_count). Port of joinRings()."""
    pieces = [list(p) for p in pieces]
    rings, broken = [], 0
    while pieces:
        ring = pieces.pop()
        if not ring:
            continue
        while ring[0] != ring[-1]:
            joined = False
            for i, l in enumerate(pieces):
                if len(l) < 2:
                    continue
                if l[0] == ring[-1]:
                    ring = ring + l[1:]
                elif l[-1] == ring[-1]:
                    ring = ring + l[-2::-1]
                elif l[-1] == ring[0]:
                    ring = l[:-1] + ring
                elif l[0] == ring[0]:
                    ring = l[:0:-1] + ring
                else:
                    continue
                del pieces[i]
                joined = True
                break
            if not joined:
                break
        if len(ring) >= 4 and ring[0] == ring[-1]:
            rings.append(ring[:-1])
        else:
            broken += 1
    return rings, broken


def inside_ring(lat, lon, ring):
    """Even-odd point-in-polygon test in degrees (fine at city scale)."""
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        yi, xi = ring[i]
        yj, xj = ring[j]
        if (yi > lat) != (yj > lat):
            x = xj + (lat - yj) * (xi - xj) / (yi - yj)
            if lon < x:
                inside = not inside
        j = i
    return inside


def _local_xy(lat, lon, lat0):
    """Equirectangular meters around latitude lat0 (fine for a few km)."""
    return lon * M_PER_DEG_LAT * math.cos(math.radians(lat0)), lat * M_PER_DEG_LAT


def _seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
    qx, qy = ax + t * dx, ay + t * dy
    return math.hypot(px - qx, py - qy)


class Footprint(object):
    """One OSM building: a way, or a multipolygon relation with several
    outlines and courtyard holes. Rings are lists of (lat, lon)."""

    def __init__(self, osm_type, osm_id, tags, outers, inners):
        self.type = osm_type
        self.id = osm_id
        self.key = "%s/%d" % (osm_type, osm_id)
        self.tags = tags
        self.name = tags.get("name")
        self.outers = outers
        self.inners = inners
        lats = [p[0] for r in outers for p in r]
        lons = [p[1] for r in outers for p in r]
        self.bounds = (min(lats), min(lons), max(lats), max(lons))

    def contains(self, lat, lon):
        if not (self.bounds[0] <= lat <= self.bounds[2] and self.bounds[1] <= lon <= self.bounds[3]):
            return False
        if not any(inside_ring(lat, lon, r) for r in self.outers):
            return False
        return not any(inside_ring(lat, lon, r) for r in self.inners)

    def distance_m(self, lat, lon):
        """0 inside, else meters to the nearest edge."""
        if self.contains(lat, lon):
            return 0.0
        px, py = _local_xy(lat, lon, lat)
        best = float("inf")
        for r in self.outers + self.inners:
            pts = [_local_xy(a, b, lat) for a, b in r]
            for i in range(len(pts)):
                ax, ay = pts[i - 1]
                bx, by = pts[i]
                best = min(best, _seg_dist(px, py, ax, ay, bx, by))
        return best

    def area_m2(self):
        lat0 = (self.bounds[0] + self.bounds[2]) / 2.0

        def ring_area(r):
            pts = [_local_xy(a, b, lat0) for a, b in r]
            s = 0.0
            for i in range(len(pts)):
                x1, y1 = pts[i - 1]
                x2, y2 = pts[i]
                s += x1 * y2 - x2 * y1
            return abs(s) / 2.0

        return sum(ring_area(r) for r in self.outers) - sum(ring_area(r) for r in self.inners)

    def center(self):
        """A representative (lat, lon): the bounds center if it is inside,
        else the first outline vertex average."""
        lat = (self.bounds[0] + self.bounds[2]) / 2.0
        lon = (self.bounds[1] + self.bounds[3]) / 2.0
        if self.contains(lat, lon):
            return lat, lon
        r = max(self.outers, key=len)
        return sum(p[0] for p in r) / len(r), sum(p[1] for p in r) / len(r)


def footprints_from_elements(elements):
    """Footprints from Overpass elements. Returns (footprints, skipped)."""
    out, skipped = [], 0
    for e in elements:
        if not isinstance(e, dict):
            continue
        t = e.get("type")
        tags = e.get("tags") if isinstance(e.get("tags"), dict) else {}
        if t not in ("way", "relation") or not is_building(tags):
            continue
        oid = int(e.get("id", 0))
        if t == "way":
            ring = _read_geometry(e.get("geometry"))
            if len(ring) < 4 or ring[0] != ring[-1]:
                skipped += 1
                continue
            out.append(Footprint("way", oid, tags, [ring[:-1]], []))
        else:
            if tags.get("type") != "multipolygon":
                continue
            outer_pieces, inner_pieces = [], []
            for m in e.get("members") or []:
                if not isinstance(m, dict) or m.get("type") != "way" or "geometry" not in m:
                    continue
                piece = _read_geometry(m["geometry"])
                if len(piece) < 2:
                    continue
                (inner_pieces if m.get("role") == "inner" else outer_pieces).append(piece)
            outers, b1 = join_rings(outer_pieces)
            inners, b2 = join_rings(inner_pieces)
            skipped += b1 + b2
            if not outers:
                skipped += 1
                continue
            out.append(Footprint("relation", oid, tags, outers, inners))
    return out, skipped


def load_overpass(path):
    with open(path, "r", encoding="utf-8") as f:
        doc = json.load(f)
    if not isinstance(doc, dict) or not isinstance(doc.get("elements"), list):
        raise ValueError("%s: no \"elements\" list (not an Overpass response?)" % path)
    return doc


def load_footprints(path, bbox=None):
    """Footprints in an Overpass file, optionally only those whose bounds
    intersect bbox = (south, west, north, east)."""
    fps, _ = footprints_from_elements(load_overpass(path)["elements"])
    if bbox is not None:
        s, w, n, e = bbox
        fps = [f for f in fps if f.bounds[0] <= n and f.bounds[2] >= s and f.bounds[1] <= e and f.bounds[3] >= w]
    return fps


_BBOX_NAME = re.compile(r"_(-?\d+(?:\.\d+)?)_(-?\d+(?:\.\d+)?)_(-?\d+(?:\.\d+)?)_(-?\d+(?:\.\d+)?)\.json$")


def bbox_from_filename(path):
    """(south, west, north, east) from a name like buildings_44.966_-93.250_44.979_-93.221.json."""
    m = _BBOX_NAME.search(os.path.basename(path))
    return tuple(float(g) for g in m.groups()) if m else None


def bbox_name(prefix, bbox):
    s, w, n, e = bbox
    return "%s_%.3f_%.3f_%.3f_%.3f.json" % (prefix, s, w, n, e)
