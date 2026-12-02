#!/usr/bin/env python3
"""Look up a building's height measured from 2022 USGS lidar.

The demo command for the Sprint 2 proof of concept (Design 1, offline half).
It reads the heights file written by build_heights.py and the OSM buildings
file it was built from, and prints what a future LidarHeightSource would
answer next to what the Sprint 1 prototype guessed.

Standard library only (Python 3.8+), so it runs with any python3.

Examples:
  python3 poc/measured-heights/height.py "Walter Library"
  python3 poc/measured-heights/height.py way/23014165
  python3 poc/measured-heights/height.py https://www.openstreetmap.org/way/23014165
  python3 poc/measured-heights/height.py 44.9753,-93.2363
  python3 poc/measured-heights/height.py 44.9753 -93.2363
  python3 poc/measured-heights/height.py --tallest 10
  python3 poc/measured-heights/height.py --summary
  python3 poc/measured-heights/height.py --json mayo memorial

Exit codes: 0 found, 1 not found, 2 ambiguous (several matches),
3 bad input or missing data.
"""

import argparse
import difflib
import glob
import io
import json
import math
import os
import re
import statistics
import sys
import textwrap
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import osm_footprints as osm  # noqa: E402

EXIT_FOUND, EXIT_NOT_FOUND, EXIT_AMBIGUOUS, EXIT_ERROR = 0, 1, 2, 3

NEAREST_MAX_M = 30.0          # coordinate lookups: nearest outline within this distance
MAX_CANDIDATES = 15           # ambiguous names: rows listed in text mode (--json lists all)
HINT_MAX_M = 500.0            # "nearest building is ... m away" hint when nothing is within 30 m
NAME_FIELDS = ("name", "official_name", "alt_name", "short_name", "old_name")
STATUSES = ("measured", "not_elevated", "too_few_points")
PCT_FIELDS = ("p50", "p90", "p95", "p98", "max")
RULE_SHORT = {"height tag": "tag", "building:levels x 3 m": "levels", "8 m default": "default"}
RULE_LEGEND = "Sprint 1 rules: tag = height tag, levels = building:levels x 3 m, default = 8 m."
# OSM tags shown on a building card: the Sprint 1 rule's, then the ones that
# say a structure does not reach the ground (osm_footprints.raised_tags).
TAG_KEYS = ("height", "building:levels", "building", "building:min_level", "min_height", "bridge", "man_made")
FLAG_MARK = "*"               # marks a flagged building in --tallest
# Generic words that do not identify a building, left out when suggesting
# names that share a word with the query.
COMMON_WORDS = frozenset("""
    a an and at for in of on the
    apartments apartment building buildings center centre hall house library office offices
    garage parking plaza ramp street avenue tower university minnesota
""".split())
WIDTH = 78
MAX_LINE = 80                 # tables are clipped to fit this many columns
LABEL = 17                    # width of the label column in a building card

BUILD_HINT = (
    "Build it first (see poc/measured-heights/README.md):\n"
    "    python3 poc/measured-heights/fetch_footprints.py     # OSM footprints of the scene\n"
    "    conda activate ggis-heights\n"
    "    python poc/measured-heights/build_heights.py         # heights from the lidar (PDAL)\n"
    "or pass --heights PATH and --footprints PATH.")


class DataError(Exception):
    """Missing or unreadable data files (exit code 3)."""


# --- small helpers -----------------------------------------------------------

def ordinal(n):
    if float(n) != int(n):
        return "%gth" % n
    n = int(n)
    if 10 <= n % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return "%d%s" % (n, suffix)


def num(v):
    """A finite float from a JSON value, else None."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    v = float(v)
    return v if v == v and v not in (float("inf"), float("-inf")) else None


def fmt_m(v, unit=""):
    v = num(v)
    return "-" if v is None else "%.1f%s" % (v, unit)


def fmt_diff(v, unit=""):
    v = num(v)
    return "-" if v is None else "%+.1f%s" % (v, unit)


def fmt_int(v):
    return "-" if num(v) is None else "{:,}".format(int(v))


def rnd(v, nd=1):
    v = num(v)
    return None if v is None else round(v, nd)


def median(values):
    values = [v for v in values if v is not None]
    return statistics.median(values) if values else None


def quantile(values, q):
    """Linear-interpolation quantile (numpy's default), q in [0, 1]."""
    v = sorted(x for x in values if x is not None)
    if not v:
        return None
    pos = (len(v) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (pos - lo)


_NBSP = "\u00a0"
# A number and its unit ("10 m", "2,158 m^2") are kept on one line when wrapping.
_UNIT = re.compile(r"(\d) (?=(?:m\^2|m|km2|ft|s|MB|GB)(?:$|[\s,.;:)]))")


def wrap(text, first, rest=None, width=WIDTH):
    text = _UNIT.sub("\\1" + _NBSP, text)
    lines = textwrap.wrap(text, width=width, initial_indent=first,
                          subsequent_indent=rest if rest is not None else " " * len(first),
                          break_on_hyphens=False, break_long_words=False) or [first.rstrip()]
    return [line.replace(_NBSP, " ") for line in lines]


def short_path(path):
    """path relative to the working directory when it is inside it, else absolute."""
    path = os.path.abspath(path)
    try:
        rel = os.path.relpath(path)
    except ValueError:            # another drive on Windows
        return path
    return path if rel.startswith("..") else rel


def clip(text, n):
    """text cut to at most n characters, with an ellipsis when cut."""
    text = "" if text is None else str(text)
    if len(text) <= n:
        return text
    return text[:max(0, n - 1)].rstrip() + "\u2026"


def format_table(headers, rows, align=None, markdown=False, indent="  ", fit=None, min_fit=12):
    """Plain-text (aligned columns) or Markdown pipe table. align: 'l'/'r' per
    column. fit: in plain text, the index of a column (a name) that is clipped
    so every line fits in MAX_LINE columns, but not below min_fit."""
    rows = [["" if c is None else str(c) for c in r] for r in rows]
    align = align or "l" * len(headers)
    if markdown:
        def cell(s):
            return s.replace("|", "\\|")
        out = ["| " + " | ".join(cell(h) for h in headers) + " |",
               "|" + "|".join(" ---: " if a == "r" else " --- " for a in align) + "|"]
        out += ["| " + " | ".join(cell(c) for c in r) + " |" for r in rows]
        return out
    widths = [max([len(h)] + [len(r[i]) for r in rows]) for i, h in enumerate(headers)]
    if fit is not None:
        total = len(indent) + sum(widths) + 2 * (len(widths) - 1)
        if total > MAX_LINE:
            room = max(min_fit, len(headers[fit]), widths[fit] - (total - MAX_LINE))
            for r in rows:
                r[fit] = clip(r[fit], room)
            widths[fit] = max([len(headers[fit])] + [len(r[fit]) for r in rows])

    def line(cells):
        parts = [c.rjust(w) if a == "r" else c.ljust(w) for c, w, a in zip(cells, widths, align)]
        return (indent + "  ".join(parts)).rstrip()

    return [line(headers)] + [line(r) for r in rows]


def osm_url(key):
    return "https://www.openstreetmap.org/" + key


def split_key(key):
    t, _, i = key.partition("/")
    return t, int(i) if i.isdigit() else None


def in_bbox(lat, lon, bbox):
    s, w, n, e = bbox
    return s <= lat <= n and w <= lon <= e


def fnum(v):
    """A coordinate without float noise or %g rounding: 44.966115, -93.25."""
    return ("%.7f" % v).rstrip("0").rstrip(".")


def bbox_text(bbox):
    return "S %s, W %s, N %s, E %s" % tuple(fnum(v) for v in bbox)


# --- locating and loading the data -------------------------------------------

def default_data_dir():
    return os.path.join(HERE, "data")


def find_heights_file(data_dir):
    """(path, notes) of the heights_<S>_<W>_<N>_<E>.json file in data_dir."""
    files = [p for p in glob.glob(os.path.join(data_dir, "heights_*.json"))
             if osm.bbox_from_filename(p) is not None]
    if not files:
        raise DataError("No heights file (heights_<S>_<W>_<N>_<E>.json) in %s.\n%s"
                        % (data_dir, BUILD_HINT))
    def has_buildings(p):
        return os.path.isfile(os.path.join(data_dir, "buildings" + os.path.basename(p)[len("heights"):]))

    # A whole-scene file sits beside a buildings file with the same box; a
    # test run on a smaller --bbox does not, so it loses to the scene file.
    files.sort(key=lambda p: (has_buildings(p), os.path.getmtime(p), p), reverse=True)
    notes = []
    if len(files) > 1:
        notes.append("%d heights files in %s; using %s, the newest%s (choose with --heights)."
                     % (len(files), data_dir, os.path.basename(files[0]),
                        " with a matching buildings file" if has_buildings(files[0]) else ""))
    return files[0], notes


def find_footprints_file(heights_path, meta, data_dir=None):
    """(path, notes): the buildings file the heights file was built from,
    beside it, else the one with that name in data_dir (default: the data
    folder beside this script), e.g. for a heights file written to /tmp."""
    d = os.path.dirname(os.path.abspath(heights_path))
    names = []
    ff = meta.get("footprints_file") if isinstance(meta, dict) else None
    if isinstance(ff, str) and ff:
        names.append(os.path.basename(ff))
    m = re.match(r"heights(_.*\.json)$", os.path.basename(heights_path))
    if m and "buildings" + m.group(1) not in names:
        names.append("buildings" + m.group(1))
    for name in names:
        if os.path.isfile(os.path.join(d, name)):
            return os.path.join(d, name), []
    other = os.path.abspath(data_dir or default_data_dir())
    if other != d:
        for name in names:
            c = os.path.join(other, name)
            if os.path.isfile(c):
                return c, ["No footprints file beside %s; using %s (choose with --footprints)."
                           % (short_path(heights_path), short_path(c))]
    want = names[0] if names else "buildings_<S>_<W>_<N>_<E>.json"
    where = "beside %s" % heights_path if other == d else "beside %s or in %s" % (heights_path, other)
    raise DataError("No footprints file %s %s.\nThe heights file is built from it; "
                    "write it with python3 poc/measured-heights/fetch_footprints.py (see poc/measured-heights/README.md), "
                    "or pass --footprints PATH." % (want, where))


def load_heights(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, ValueError) as e:
        raise DataError("Cannot read heights file %s: %s" % (path, e))
    if not isinstance(doc, dict) or not isinstance(doc.get("buildings"), dict):
        raise DataError("%s is not a heights file (no \"buildings\" object)." % path)
    meta = doc.get("meta") if isinstance(doc.get("meta"), dict) else {}
    entries = {k: v for k, v in doc["buildings"].items() if isinstance(v, dict)}
    return meta, entries


class Building(object):
    """One building: its OSM footprint (geometry, tags) joined with its
    heights-file entry. Either half may be missing."""

    def __init__(self, key, footprint, entry):
        self.key = key
        self.footprint = footprint
        self.entry = entry or {}
        self.tags = footprint.tags if footprint is not None else {}
        name = self.tags.get("name") if footprint is not None else self.entry.get("name")
        self.name = name if isinstance(name, str) and name else None
        if entry is None:
            self.status = "missing"
        else:
            st = self.entry.get("status")
            self.status = st if isinstance(st, str) and st else "unknown"
        self.height = num(self.entry.get("height")) if self.status == "measured" else None
        fl = self.entry.get("flags")
        if isinstance(fl, list):
            self.flags = [f for f in fl if isinstance(f, str)]
        elif entry is not None:
            # A heights file from before the flags were added: apply the same rule.
            buffered = self.entry.get("buffered")
            self.flags = osm.caution_flags(self.tags, buffered if isinstance(buffered, bool) else None,
                                           self.height, num(self.entry.get("p50")))
        else:
            self.flags = []

    def old(self):
        """(meters, rule) of the Sprint 1 prototype, or (None, None) without tags."""
        if self.footprint is None:
            return None, None
        return osm.old_prototype_height(self.tags)

    def all_names(self):
        """[(field, value)] over NAME_FIELDS, ";"-separated values split."""
        out = []
        if self.footprint is None:
            if self.name:
                out.append(("name", self.name))
            return out
        for field in NAME_FIELDS:
            v = self.tags.get(field)
            if isinstance(v, str):
                for part in v.split(";"):
                    part = part.strip()
                    if part and (field, part) not in out:
                        out.append((field, part))
        return out


class Dataset(object):
    def __init__(self, heights_path, footprints_path, notes=None):
        self.heights_path = heights_path
        self.footprints_path = footprints_path
        self.notes = list(notes or [])
        self.meta, self.entries = load_heights(heights_path)
        method = self.meta.get("method") if isinstance(self.meta.get("method"), dict) else {}
        self.method = method
        pct = num(method.get("height_percentile")) or 95.0
        self.percentile = int(pct) if pct.is_integer() else pct
        self.min_points = num(method.get("min_points"))
        self.min_height = num(method.get("min_height_m"))
        self.buffer_m = num(method.get("inward_buffer_m"))
        sb = self.meta.get("scene_bbox")
        if isinstance(sb, list) and len(sb) == 4 and all(num(v) is not None for v in sb):
            self.scene_bbox = tuple(float(v) for v in sb)
        else:
            self.scene_bbox = osm.bbox_from_filename(heights_path)
        try:
            fps = osm.load_footprints(footprints_path)
        except (OSError, ValueError) as e:
            raise DataError("Cannot read footprints file %s: %s" % (footprints_path, e))
        self.footprints = fps
        by_key = {f.key: f for f in fps}
        self.buildings = {}
        for key, entry in self.entries.items():
            self.buildings[key] = Building(key, by_key.get(key), entry)
        for f in fps:
            if f.key not in self.buildings:
                self.buildings[f.key] = Building(f.key, f, None)
        self._name_index = None

    @classmethod
    def open(cls, heights=None, footprints=None, data_dir=None):
        notes = []
        if heights:
            if not os.path.isfile(heights):
                raise DataError("Heights file not found: %s\n%s" % (heights, BUILD_HINT))
        else:
            heights, notes = find_heights_file(data_dir or default_data_dir())
        if footprints:
            if not os.path.isfile(footprints):
                raise DataError("Footprints file not found: %s" % footprints)
        else:
            meta, _ = load_heights(heights)
            footprints, more = find_footprints_file(heights, meta, data_dir)
            notes.extend(more)
        return cls(heights, footprints, notes)

    # buildings that are part of the heights file (the scene)
    def scene_buildings(self):
        return [b for b in self.buildings.values() if b.status != "missing"]

    def pct_label(self):
        return "%s percentile" % ordinal(self.percentile)

    def source_lines(self):
        lidar = self.meta.get("lidar") if isinstance(self.meta.get("lidar"), dict) else {}
        parts = []
        if lidar:
            parts.append("%s lidar %s (%s)" % (lidar.get("source", "USGS 3DEP"),
                                               lidar.get("dataset", "?"), lidar.get("year", "?")))
        parts.append("OSM footprints (ODbL)")
        gen = self.meta.get("generated_utc")
        text = "Data: %s; %s" % (os.path.basename(self.heights_path), ", ".join(parts))
        if gen:
            text += "; built %s" % str(gen)[:10]
        return wrap(text, "", "  ")

    # --- name search -------------------------------------------------------

    def name_index(self):
        if self._name_index is None:
            idx = []
            for b in self.buildings.values():
                for field, value in b.all_names():
                    norm = normalize(value)
                    if norm:
                        idx.append((norm, norm.split(), field, value, b))
            self._name_index = idx
        return self._name_index

    def match_name(self, query):
        """(matches, tier): matches is [(building, field, value)], one per
        building. Tiers: exact, words (all query words), prefix (all query
        words start a word of the name)."""
        q = normalize(query)
        qt = q.split()
        if not qt:
            return [], None
        idx = self.name_index()
        tiers = (
            ("exact", lambda norm, toks: norm == q),
            ("words", lambda norm, toks: all(t in toks for t in qt)),
            ("prefix", lambda norm, toks: all(any(w.startswith(t) for w in toks) for t in qt)),
        )
        for tier, test in tiers:
            seen = {}
            for norm, toks, field, value, b in idx:
                if test(norm, toks) and b.key not in seen:
                    seen[b.key] = (b, field, value)
            if seen:
                return sorted(seen.values(), key=lambda m: sort_key(m[0])), tier
        return [], None

    def suggest(self, query, n=5):
        q = normalize(query)
        if not q:
            return []
        by_norm = {}
        for norm, _, field, value, b in self.name_index():
            by_norm.setdefault(norm, []).append((b, value))
        k = len(q.split())
        # Names that share a distinctive query word exactly ("Tate Hall" ->
        # "Tate Laboratory of Physics") come first, most shared words first.
        words = {w for w in q.split() if len(w) >= 3 and w not in COMMON_WORDS}
        shared = {}
        for norm in by_norm:
            hits = len(words & set(norm.split()))
            if hits:
                shared[norm] = hits

        def score(norm):
            """Best ratio of the query against the whole name or against any
            run of as many words as the query has ("pillsbery" vs "pillsbury")."""
            toks = norm.split()
            parts = {norm} | {" ".join(toks[i:i + k]) for i in range(max(1, len(toks) - k + 1))}
            best = 0.0
            for part in parts:
                sm = difflib.SequenceMatcher(None, q, part)
                if sm.real_quick_ratio() > best and sm.quick_ratio() > best:
                    best = max(best, sm.ratio())
            return best

        scored = sorted(((score(norm), norm) for norm in by_norm), key=lambda t: (-t[0], t[1]))
        # keep names nearly as close as the best one, so a clear typo gets
        # one answer and a vague query gets a few
        best = scored[0][0] if scored else 0.0
        close = [norm for r, norm in scored if r >= 0.45 and r >= best - 0.12][:n]
        ratio = dict((norm, r) for r, norm in scored)
        first = sorted(shared, key=lambda norm: (-shared[norm], -ratio[norm], norm))
        out, seen = [], set()
        for norm in first + [c for c in close if c not in shared]:
            for b, value in by_norm[norm]:
                if b.key not in seen:
                    seen.add(b.key)
                    out.append((b, value))
        return out[:n]

    # --- point search ------------------------------------------------------

    def at_point(self, lat, lon):
        """('inside'|'courtyard'|'nearest'|'none', building, distance_m, extra)."""
        inside = [f for f in self.footprints if f.contains(lat, lon)]
        if inside:
            inside.sort(key=lambda f: f.area_m2())
            others = [self.buildings[f.key] for f in inside[1:]]
            return "inside", self.buildings[inside[0].key], 0.0, others
        for f in self.footprints:
            b0, b1, b2, b3 = f.bounds
            if f.inners and b0 <= lat <= b2 and b1 <= lon <= b3 and \
                    any(osm.inside_ring(lat, lon, r) for r in f.outers):
                return "courtyard", self.buildings[f.key], 0.0, []
        best, best_d = None, None
        for f in self.footprints:
            if not near_bounds(f, lat, lon, HINT_MAX_M):
                continue
            d = f.distance_m(lat, lon)
            if best_d is None or d < best_d:
                best, best_d = f, d
        if best is not None and best_d <= NEAREST_MAX_M:
            return "nearest", self.buildings[best.key], best_d, []
        return "none", (self.buildings[best.key] if best else None), best_d, []


def near_bounds(f, lat, lon, meters):
    dlat = meters / osm.M_PER_DEG_LAT
    dlon = meters / (osm.M_PER_DEG_LAT * max(0.01, math.cos(math.radians(lat))))
    b0, b1, b2, b3 = f.bounds
    return b0 - dlat <= lat <= b2 + dlat and b1 - dlon <= lon <= b3 + dlon


def sort_key(b):
    """Measured first, tallest first, then by key."""
    return (b.height is None, -(b.height or 0.0), b.key)


def normalize(text):
    """Case-, accent-, punctuation- and whitespace-insensitive form of a name."""
    s = unicodedata.normalize("NFKD", str(text))
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = s.replace("&", " and ")
    s = re.sub(r"['‘’`´]", "", s)      # John's -> johns
    s = re.sub(r"[\W_]+", " ", s)
    return " ".join(s.split())


# --- query parsing -----------------------------------------------------------

_URL = re.compile(r"(?:openstreetmap\.org|osm\.org)/(?:browse/)?(node|way|relation)/(\d+)", re.I)
_KEY = re.compile(r"^(way|w|relation|rel|r|node|n)\s*[/:]?\s*(\d+)$", re.I)
_INT = re.compile(r"^\d+$")
_FLOAT = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)"
_COORDS = re.compile(r"^(%s)\s*(?:,\s*|\s+)(%s)$" % (_FLOAT, _FLOAT))
_TYPES = {"w": "way", "way": "way", "r": "relation", "rel": "relation", "relation": "relation",
          "n": "node", "node": "node"}


def parse_query(words):
    """Classify the query words. Returns a dict with "kind" one of
    key, int, coords, name, empty."""
    text = " ".join(w.strip() for w in words).strip()
    if not text:
        return {"kind": "empty", "text": text}
    m = _URL.search(text)
    if m:
        return {"kind": "key", "text": text, "type": m.group(1).lower(), "id": int(m.group(2))}
    m = _KEY.match(text)
    if m:
        return {"kind": "key", "text": text, "type": _TYPES[m.group(1).lower()], "id": int(m.group(2))}
    if _INT.match(text):
        return {"kind": "int", "text": text, "id": int(text)}
    m = _COORDS.match(text)
    if m:
        return {"kind": "coords", "text": text, "a": float(m.group(1)), "b": float(m.group(2))}
    return {"kind": "name", "text": text}


def resolve_coords(a, b, scene_bbox):
    """(lat, lon, notes) or raise ValueError. Swaps a lon,lat pair with a note."""
    def valid(lat, lon):
        return -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0

    if valid(a, b):
        if scene_bbox and not in_bbox(a, b, scene_bbox) and valid(b, a) and in_bbox(b, a, scene_bbox):
            return b, a, ["%s,%s looks like longitude,latitude (it is in the scene only that way "
                          "round); reading it as %s,%s." % (fnum(a), fnum(b), fnum(b), fnum(a))]
        return a, b, []
    if valid(b, a):
        return b, a, ["%s is not a valid latitude, so %s,%s looks like longitude,latitude; "
                      "reading it as %s,%s." % (fnum(a), fnum(a), fnum(b), fnum(b), fnum(a))]
    raise ValueError("%s,%s are not coordinates: latitude must be within -90..90 and "
                     "longitude within -180..180 (e.g. 44.9753,-93.2363)." % (fnum(a), fnum(b)))


# --- building details ----------------------------------------------------------

def buffer_text(ds):
    return fmt_m(ds.buffer_m if ds.buffer_m is not None else 1.0, " m")


def where_counted(entry, ds):
    """Where the points were counted: the footprint shrunk inward, or all of it."""
    if entry.get("buffered") is True:
        return "the footprint shrunk %s inward" % buffer_text(ds)
    return "the footprint"


def cautions(info, ds):
    """One sentence per caution flag of a building card, most serious first."""
    flags = info.get("flags") or []
    out = []
    pct = ordinal(info["height_percentile"])
    if "suspect_height" in flags:
        spread = (info["height"] - info["p50"]) if info["height"] is not None and info["p50"] is not None else None
        out.append("Probably too high. Too small or narrow for the %s inward buffer, so the whole outline "
                   "was used, and the %s percentile is %s above the median point (p50): most likely points "
                   "of a taller neighbour along the outline." % (buffer_text(ds), pct, fmt_m(spread, " m")))
    elif "full_outline_fallback" in flags:
        out.append("Too small or narrow for the %s inward buffer, so the whole outline was used. Points "
                   "along the outline, such as the wall of a taller neighbour it touches, are counted, so "
                   "the height may be too high." % buffer_text(ds))
    if "raised" in flags:
        why = ", ".join("%s=%s" % kv for kv in osm.raised_tags(info["tags"])) or "its tags"
        text = "OSM says it does not reach the ground (%s)." % why
        if info["height"] is not None:
            text += " The height is to its top; a flat block from the ground would fill the space under it."
        out.append(text)
    if "roof_only" in flags:
        text = "Tagged building=roof, a roof without walls."
        if info["height"] is not None:
            text += " The height is to the roof; a flat block from the ground would fill the open space under it."
        out.append(text)
    known = ("suspect_height", "full_outline_fallback", "raised", "roof_only")
    for f in flags:
        if f not in known:
            out.append("Flagged %s in the heights file." % f)
    return out


def explanation(b, ds):
    """One-sentence meaning of a non-measured status, else None."""
    e = b.entry
    n = num(e.get("n_points"))
    if b.status == "not_elevated":
        return ("Lidar points cover the footprint but stand less than %s above the ground: "
                "the building may be newer than the 2022 lidar, demolished since, or not a "
                "raised structure." % fmt_m(ds.min_height if ds.min_height is not None else 2.0, " m"))
    if b.status == "too_few_points":
        need = "at least %d" % ds.min_points if ds.min_points is not None else "more"
        got = "No lidar points" if not n else "Only %s lidar points" % fmt_int(n)
        # n counts points that are not ground (or noise/water): a footprint
        # with only ground returns under it has n = 0 too.
        return ("%s other than ground fell inside %s (%s needed): it is too "
                "small or narrow to measure, nothing stood there when the lidar was flown, "
                "or the lidar has a gap here." % (got, where_counted(e, ds), need))
    if b.status == "missing":
        return ("This footprint has no entry in the heights file, probably because it lies "
                "outside the scene the file was built for. Rebuild the heights file to include it.")
    if b.status not in STATUSES:
        raw = b.entry.get("status")
        return ("The heights file gives no recognized status for this building (%s), so "
                "its numbers are shown as they are." % ("status %r" % raw if raw else "no status"))
    return None


def building_info(b, ds):
    """JSON-ready description of one building."""
    t, i = split_key(b.key)
    e = b.entry
    old_m, old_rule = b.old()
    others, seen = [], {b.name}
    for f, v in b.all_names():
        if v not in seen:          # an alias equal to the name (or to another alias) adds nothing
            seen.add(v)
            others.append({"field": f, "value": v})
    info = {
        "key": b.key, "osm_type": t, "osm_id": i, "name": b.name,
        "other_names": others,
        "osm_url": osm_url(b.key),
        "status": b.status,
        "explanation": explanation(b, ds),
        "height": rnd(b.height),
        "height_percentile": ds.percentile,
        "n_points": int(e["n_points"]) if num(e.get("n_points")) is not None else None,
    }
    for f in PCT_FIELDS + ("ground_z",):
        info[f] = rnd(e.get(f))
    info["buffered"] = e.get("buffered") if isinstance(e.get("buffered"), bool) else None
    info["flags"] = list(b.flags)
    info["tags"] = {k: b.tags.get(k) for k in TAG_KEYS if k in b.tags}
    info["old_height"] = rnd(old_m, 2)
    info["old_rule"] = old_rule
    info["difference"] = rnd(b.height - old_m) if (b.height is not None and old_m is not None) else None
    if b.footprint is not None:
        info["area_m2"] = round(b.footprint.area_m2(), 1)
        info["outlines"] = len(b.footprint.outers)
        info["courtyards"] = len(b.footprint.inners)
        lat, lon = b.footprint.center()
        info["center"] = [round(lat, 6), round(lon, 6)]
    return info


def render_building(info, ds):
    lines = []
    title = info["name"] or "(unnamed building)"
    lines.append(title)
    lines.append("-" * min(len(title), WIDTH))

    def row(label, text):
        lines.extend(wrap(text, "  " + label.ljust(LABEL - 2), " " * LABEL))

    row("OSM key", info["key"])
    row("OSM page", info["osm_url"])
    if info["other_names"]:
        groups = []
        for o in info["other_names"]:
            groups.append("%s (%s)" % (o["value"], o["field"]))
        row("Also named", "; ".join(groups))
    if "area_m2" in info:
        a = info["area_m2"]
        shape = ("%.1f m^2" % a) if a < 100 else ("%s m^2" % "{:,}".format(int(round(a))))
        if info["outlines"] > 1:
            shape += ", %d outlines" % info["outlines"]
        if info["courtyards"]:
            shape += ", %d courtyard%s" % (info["courtyards"], "s" if info["courtyards"] > 1 else "")
        row("Footprint", shape)
    row("Status", info["status"])
    if info["explanation"]:
        lines.extend(wrap(info["explanation"], " " * LABEL))
    n = info["n_points"]
    pct = ordinal(info["height_percentile"])
    if info["status"] == "measured":
        row("Height", "%s m   (%s percentile of %s lidar points)" % (fmt_m(info["height"]), pct, fmt_int(n)))
    elif info["status"] == "missing":
        row("Height", "none (not in the heights file)")
    elif not n:
        row("Height", "none (no lidar points other than ground in %s)"
            % where_counted({"buffered": info["buffered"]}, ds))
    elif info["status"] == "not_elevated":
        p = info.get("p%d" % int(info["height_percentile"]))
        row("Height", "none (%s percentile of %s points is only %s m)" % (pct, fmt_int(n), fmt_m(p)))
    elif info["status"] == "too_few_points":
        row("Height", "none (only %s lidar points)" % fmt_int(n))
    else:
        row("Height", "none")
    if n:
        row("Percentiles", "p50 %s | p90 %s | p95 %s | p98 %s | max %s m" %
            tuple(fmt_m(info[f]) for f in PCT_FIELDS))
        row("Ground", "%s m   (median lidar ground elevation under it)" % fmt_m(info["ground_z"]))
    notes = cautions(info, ds)
    if info["buffered"] is False and not ({"full_outline_fallback", "suspect_height"} & set(info["flags"])):
        notes.insert(0, "Too small or narrow for the %s inward buffer, so the whole outline was used."
                     % buffer_text(ds))
    for i, text in enumerate(notes):
        row("Caution" if i == 0 else "", text)
    tags = info["tags"]
    if "area_m2" not in info:
        row("OSM tags", "unknown: no footprint with this key in the buildings file")
    else:
        shown = ["%s=%s" % (k, tags.get(k, "(none)")) for k in ("height", "building:levels", "building")]
        shown += ["%s=%s" % (k, tags[k]) for k in TAG_KEYS[3:] if k in tags]
        row("OSM tags", ", ".join(shown))
    if info["old_height"] is not None:
        row("Sprint 1 rule", "%s m   (%s)" % (fmt_m(info["old_height"]), info["old_rule"]))
        if info["difference"] is not None:
            row("Difference", "%s m   (measured minus Sprint 1)" % fmt_diff(info["difference"]))
        elif info["status"] != "measured":
            row("Difference", "n/a; the app would fall back to the Sprint 1 height, %s m"
                % fmt_m(info["old_height"]))
    return lines


# --- modes -------------------------------------------------------------------

def lookup(ds, words):
    """Result dict for a query; result is found / ambiguous / not_found / error."""
    q = parse_query(words)
    res = {"mode": "lookup", "query": q["text"], "kind": q["kind"], "notes": [],
           "result": "not_found", "match": None, "building": None,
           "candidates": [], "suggestions": [], "message": None}

    def found(b, match, **extra):
        res["result"] = "found"
        res["match"] = match
        res["building"] = building_info(b, ds)
        res.update(extra)
        return res

    if q["kind"] == "empty":
        res["result"] = "error"
        res["message"] = "Empty query."
        return res

    if q["kind"] in ("key", "int"):
        types = [q["type"]] if q["kind"] == "key" else ["way", "relation"]
        if types == ["node"]:
            res["message"] = ("node/%d is a point, not a building outline; buildings are OSM "
                              "ways or relations." % q["id"])
            return res
        hits = [ds.buildings["%s/%d" % (t, q["id"])] for t in types
                if "%s/%d" % (t, q["id"]) in ds.buildings]
        if hits:
            if len(hits) > 1:
                res["notes"].append("Both way/%d and relation/%d exist; showing the way "
                                    "(ask for relation/%d to see the other)." % ((q["id"],) * 3))
            return found(hits[0], "key")
        keys = " or ".join("%s/%d" % (t, q["id"]) for t in types)
        res["message"] = "No building %s in the heights or footprints file." % keys
        if q["kind"] == "int":           # a building may be named like a number
            matches, tier = ds.match_name(q["text"])
            if len(matches) == 1 and tier == "exact":
                res["notes"].append(res["message"] + " A building is named %r." % q["text"])
                res["message"] = None
                return found(matches[0][0], "name", matched_field=matches[0][1],
                             matched_name=matches[0][2], name_tier=tier)
        return res

    if q["kind"] == "coords":
        try:
            lat, lon, notes = resolve_coords(q["a"], q["b"], ds.scene_bbox)
        except ValueError as e:
            res["result"] = "error"
            res["message"] = str(e)
            return res
        res["notes"].extend(notes)
        res["point"] = [lat, lon]
        if ds.scene_bbox and not in_bbox(lat, lon, ds.scene_bbox):
            res["notes"].append("%.6f,%.6f is outside the scene box (%s); only buildings "
                                "that reach into the scene have heights."
                                % (lat, lon, bbox_text(ds.scene_bbox)))
        how, b, d, others = ds.at_point(lat, lon)
        if how == "inside":
            return found(b, "inside", distance_m=0.0, also_inside=[
                {"key": o.key, "name": o.name} for o in others])
        if how == "courtyard":
            return found(b, "courtyard", distance_m=0.0)
        if how == "nearest":
            return found(b, "nearest", distance_m=round(d, 1))
        res["message"] = "No building at that point (none within %d m)." % NEAREST_MAX_M
        if b is not None:
            res["message"] += " The nearest is %s (%s), %.0f m away." % (b.name or "unnamed", b.key, d)
        return res

    # a name
    if not normalize(q["text"]):
        res["result"] = "error"
        res["message"] = ("%r has no letters or digits, so it cannot be a building name "
                          "(see --help for the query forms)." % q["text"])
        return res
    matches, tier = ds.match_name(q["text"])
    if len(matches) == 1:
        b, field, value = matches[0]
        return found(b, "name", matched_field=field, matched_name=value, name_tier=tier)
    if matches:
        res["result"] = "ambiguous"
        res["name_tier"] = tier
        res["message"] = "%r matches %d buildings." % (q["text"], len(matches))
        for b, field, value in matches:
            c = {"key": b.key, "name": b.name, "matched": value, "status": b.status,
                 "height": rnd(b.height)}
            if b.footprint is not None:
                ctr = b.footprint.center()
                c["center"] = [round(ctr[0], 5), round(ctr[1], 5)]
                c["area_m2"] = round(b.footprint.area_m2(), 1)
                c["courtyards"] = len(b.footprint.inners)
            res["candidates"].append(c)
        return res
    res["message"] = "No building named %r." % q["text"]
    for b, value in ds.suggest(q["text"]):
        res["suggestions"].append({"key": b.key, "name": value, "status": b.status,
                                   "height": rnd(b.height)})
    return res


def render_lookup(res, ds):
    lines = []
    for note in res["notes"]:
        lines.extend(wrap(note, "Note: ", "      "))
    if lines:
        lines.append("")
    if res["result"] == "found":
        info = res["building"]
        label = "%s (%s)" % (info["name"] or "an unnamed building", info["key"])
        m = res["match"]
        if m == "inside":
            text = "The point %.6f,%.6f is inside %s." % (res["point"][0], res["point"][1], label)
            if res.get("also_inside"):
                text += " It is also inside the overlapping outline%s %s; this one is the smallest." % (
                    "s" if len(res["also_inside"]) > 1 else "",
                    ", ".join("%s (%s)" % (o["name"] or "unnamed", o["key"]) for o in res["also_inside"]))
            lines.extend(wrap(text, ""))
        elif m == "courtyard":
            lines.extend(wrap("The point %.6f,%.6f is in a hole in the OSM outline of %s, usually a "
                              "courtyard, so it is not part of the measured footprint."
                              % (res["point"][0], res["point"][1], label), ""))
        elif m == "nearest":
            lines.extend(wrap("No building contains %.6f,%.6f; the nearest is %s, %.1f m away."
                              % (res["point"][0], res["point"][1], label, res["distance_m"]), ""))
        elif m == "name" and res.get("matched_field") not in (None, "name"):
            lines.append("Matched %s %r." % (res["matched_field"], res.get("matched_name")))
        if len(lines) and lines[-1] != "":
            lines.append("")
        lines.extend(render_building(info, ds))
    elif res["result"] == "ambiguous":
        lines.append(res["message"])
        rows = []
        for c in res["candidates"][:MAX_CANDIDATES]:
            h = "%s m" % fmt_m(c["height"]) if c["height"] is not None else c["status"]
            where = "%.5f,%.5f" % tuple(c["center"]) if c.get("center") else ""
            area = "{:,}".format(int(round(c["area_m2"]))) if c.get("area_m2") is not None else ""
            name = c["name"] or c["matched"] or ""
            if c["name"] and c["matched"] and normalize(c["matched"]) != normalize(c["name"]):
                name = "%s (%s)" % (c["name"], c["matched"])     # the alias that matched
            rows.append([c["key"], name, h, area, where])
        lines.extend(format_table(["key", "name", "height", "m^2", "near"], rows, "llrrl", fit=1))
        extra = len(res["candidates"]) - MAX_CANDIDATES
        if extra > 0:
            lines.append("  ... and %d more; add a word to narrow it down (--json lists all)." % extra)
        lines.append("Run again with one of the keys, e.g.  height.py %s" % res["candidates"][0]["key"])
    else:
        lines.extend(wrap(res["message"] or "Not found.", ""))
        if res["suggestions"]:
            lines.append("Did you mean:")
            for s in res["suggestions"]:
                lines.append("  %s  (%s)" % (s["name"], s["key"]))
    lines.append("")
    lines.extend(ds.source_lines())
    return lines


def tallest(ds, n):
    measured = sorted((b for b in ds.scene_buildings() if b.height is not None), key=sort_key)
    return {"mode": "tallest", "percentile": ds.percentile, "requested": n,
            "measured_total": len(measured),
            "buildings": [building_info(b, ds) for b in measured[:n]]}


def render_tallest(res, ds):
    lines = []
    for note in res["notes"]:
        lines.extend(wrap(note, "Note: ", "      "))
    lines += ["Tallest %d of %d measured buildings (%s of the lidar points)"
             % (len(res["buildings"]), res["measured_total"], ds.pct_label()), ""]
    rows = []
    flagged = [info["key"] for info in res["buildings"] if info["flags"]]
    for i, info in enumerate(res["buildings"], 1):
        old = "-" if info["old_height"] is None else "%s %s" % (
            fmt_m(info["old_height"]), RULE_SHORT.get(info["old_rule"], info["old_rule"]))
        # a space after unflagged heights keeps the decimal points aligned
        mark = FLAG_MARK if info["flags"] else (" " if flagged else "")
        rows.append([i, fmt_m(info["height"]) + mark, old, fmt_diff(info["difference"]),
                     info["key"], info["name"] or "(unnamed)"])
    lines.extend(format_table(["#", "height m", "Sprint 1 m", "diff", "key", "name"], rows, "rrlrll", fit=5))
    lines.append("")
    if flagged:
        lines.extend(wrap("%s flagged in the heights file (whole outline used, raised, or a roof only); "
                          "the building's card says why, e.g. height.py %s" % (FLAG_MARK, flagged[0]), "", "  "))
        suspect = [info["key"] for info in res["buildings"] if "suspect_height" in info["flags"]]
        if suspect:
            lines.extend(wrap("Probably too high (suspect_height): %s." % ", ".join(suspect), "  "))
    lines.append(RULE_LEGEND)
    lines.extend(ds.source_lines())
    return lines


def summary(ds):
    blds = ds.scene_buildings()
    counts = {s: 0 for s in STATUSES}
    other = 0
    for b in blds:
        if b.status in counts:
            counts[b.status] += 1
        else:
            other += 1
    res = {"mode": "summary", "heights_file": ds.heights_path, "footprints_file": ds.footprints_path,
           "generated_utc": ds.meta.get("generated_utc"), "scene_bbox": ds.scene_bbox,
           "lidar": ds.meta.get("lidar"), "method": ds.method, "total": len(blds),
           "counts": counts, "notes": []}
    if other:
        res["counts"]["other"] = other
    meta_counts = ds.meta.get("counts")
    if isinstance(meta_counts, dict):
        expect = dict(counts, total=len(blds))
        bad = [k for k in expect if k in meta_counts and meta_counts[k] != expect[k]]
        if bad:
            res["notes"].append("meta.counts disagrees with the entries for: %s." % ", ".join(bad))
    no_fp = [b.key for b in blds if b.footprint is None]
    if no_fp:
        res["notes"].append("%d heights entries have no footprint in %s."
                            % (len(no_fp), os.path.basename(ds.footprints_path)))
    if ds.scene_bbox:
        s, w, n, e = ds.scene_bbox
        missing = [b for b in ds.buildings.values() if b.status == "missing" and
                   b.footprint.bounds[0] <= n and b.footprint.bounds[2] >= s and
                   b.footprint.bounds[1] <= e and b.footprint.bounds[3] >= w]
        if missing:
            res["notes"].append("%d footprints that reach into the scene have no heights entry; "
                                "rebuild the heights file." % len(missing))
    rules = []
    for rule in ("8 m default", "building:levels x 3 m", "height tag"):
        group = [b for b in blds if b.old()[1] == rule]
        meas = [b for b in group if b.height is not None]
        diffs = [b.height - b.old()[0] for b in meas]
        rules.append({
            "rule": rule, "buildings": len(group), "measured": len(meas),
            "median_old": rnd(median([b.old()[0] for b in meas])),
            "median_measured": rnd(median([b.height for b in meas])),
            "median_difference": rnd(median(diffs)),
            "mean_abs_difference": rnd(sum(abs(d) for d in diffs) / len(diffs)) if diffs else None,
        })
    res["by_old_rule"] = rules
    flags = {}
    for b in blds:
        for f in b.flags:
            flags[f] = flags.get(f, 0) + 1
    res["flags"] = {f: flags[f] for f in sorted(flags, key=lambda f: (-flags[f], f))}
    dflt = [b for b in blds if b.old()[1] == "8 m default"]
    hs = [b.height for b in dflt if b.height is not None]
    res["default_8m"] = {
        "buildings": len(dflt), "measured": len(hs), "not_measured": len(dflt) - len(hs),
        "min": rnd(min(hs)) if hs else None, "p25": rnd(quantile(hs, 0.25)),
        "median": rnd(median(hs)), "p75": rnd(quantile(hs, 0.75)),
        "max": rnd(max(hs)) if hs else None,
        "under_6m": sum(1 for h in hs if h < 6.0),
        "6_to_10m": sum(1 for h in hs if 6.0 <= h <= 10.0),
        "over_10m": sum(1 for h in hs if h > 10.0),
    }
    return res


def rule_table(rules, markdown):
    """(headers, rows, align) of the Sprint 1 rule comparison. Plain text uses
    short rule names and headers so the table fits in 80 columns."""
    rows = []
    for r in rules:
        rows.append([r["rule"] if markdown else RULE_SHORT.get(r["rule"], r["rule"]),
                     r["buildings"], r["measured"], fmt_m(r["median_old"]), fmt_m(r["median_measured"]),
                     fmt_diff(r["median_difference"]), fmt_m(r["mean_abs_difference"])])
    headers = ["rule", "buildings" if markdown else "count", "measured", "median old", "median lidar",
               "median diff", "mean |diff|"]
    return headers, rows, "lrrrrrr", markdown


def render_summary(res, ds):
    m = ds.method
    lines = ["Heights file   %s" % os.path.basename(res["heights_file"]),
             "Footprints     %s" % os.path.basename(res["footprints_file"])]
    lidar = res["lidar"] or {}
    if lidar:
        lines.append("Lidar          %s %s (%s)" % (lidar.get("source", ""), lidar.get("dataset", ""),
                                                    lidar.get("year", "")))
    if res["scene_bbox"]:
        lines.append("Scene box      %s" % bbox_text(res["scene_bbox"]))
    if res["generated_utc"]:
        lines.append("Built          %s" % res["generated_utc"])
    method = "%s of the points inside each footprint" % ds.pct_label()
    if ds.buffer_m is not None:
        method += ", %s inward buffer" % fmt_m(ds.buffer_m, " m")
    if isinstance(m.get("excluded_classes"), list):
        method += ", lidar classes %s left out" % "/".join(str(c) for c in m["excluded_classes"])
    if ds.min_points is not None and ds.min_height is not None:
        method += ("; measured needs at least %d points and a %s of at least %s"
                   % (ds.min_points, ds.pct_label(), fmt_m(ds.min_height, " m")))
    lines.extend(wrap(method, "Method         ", " " * 15))
    lines.append("")
    total = res["total"]
    lines.append("Buildings in the scene: %d" % total)
    meaning = {"measured": "height from the lidar",
               "not_elevated": "points there, but under the minimum height",
               "too_few_points": "too few lidar points inside the footprint",
               "other": "unrecognized status"}
    for s, c in res["counts"].items():
        share = " (%.1f%%)" % (100.0 * c / total) if total else ""
        lines.append("  %-15s %5d%-9s %s" % (s, c, share, meaning.get(s, "")))
    if res["flags"]:
        lines += ["", "Flagged (a building can have several flags; see a building's card):"]
        for f, c in res["flags"].items():
            lines.append("  %-22s %4d" % (f, c))
    lines += ["", "Sprint 1 prototype rule vs measured height (measured buildings only):"]
    lines.extend(format_table(*rule_table(res["by_old_rule"], markdown=False)))
    lines.append(RULE_LEGEND)
    d = res["default_8m"]
    lines += ["", "The %d buildings the prototype drew at the 8 m default:" % d["buildings"]]
    lines.append("  %d measured, %d not measured" % (d["measured"], d["not_measured"]))
    if d["measured"]:
        lines.append("  measured height: min %s, p25 %s, median %s, p75 %s, max %s m"
                     % tuple(fmt_m(d[k]) for k in ("min", "p25", "median", "p75", "max")))
        lines.append("  under 6 m: %d   6 to 10 m (roughly right): %d   over 10 m: %d"
                     % (d["under_6m"], d["6_to_10m"], d["over_10m"]))
    for note in res["notes"]:
        lines.extend(wrap(note, "Note: ", "      "))
    lines.append("")
    lines.extend(ds.source_lines())
    return lines


# --- command line --------------------------------------------------------------

class _Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        sys.stderr.write("%s: error: %s\n" % (self.prog, message))
        raise SystemExit(EXIT_ERROR)


def build_parser():
    p = _Parser(
        prog="height.py",
        description="Look up a building's height measured from 2022 USGS lidar "
                    "(Sprint 2 proof of concept).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""\
            query forms:
              "Walter Library"                 a name (also official/alt/short/old names)
              way/23014165  w23014165  r456    an OSM key (relation/456 too)
              https://www.openstreetmap.org/way/23014165
              23014165                         a bare id: way first, then relation
              44.9753,-93.2363  or  44.9753 -93.2363   a point (latitude, longitude)

            exit codes: 0 found, 1 not found, 2 ambiguous, 3 bad input or missing data
            """))
    p.add_argument("query", nargs="*", help="building name, OSM key or URL, id, or coordinates")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--tallest", type=int, metavar="N", help="list the N tallest measured buildings")
    mode.add_argument("--summary", action="store_true", help="counts by status and the comparison "
                      "with the Sprint 1 prototype's heights")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    add_data_options(p)
    return p


def add_data_options(p):
    """--heights, --footprints and --data-dir (shared with validate.py)."""
    p.add_argument("--heights", metavar="PATH", help="heights_<S>_<W>_<N>_<E>.json "
                   "(default: the newest one in the data folder)")
    p.add_argument("--footprints", metavar="PATH", help="buildings_<S>_<W>_<N>_<E>.json "
                   "(default: the one beside the heights file, else in the data folder)")
    p.add_argument("--data-dir", metavar="DIR", help="the data folder "
                   "(default: data beside this script, %s)" % os.path.join("heights", "data"))


def write_stdout(text):
    """Write text to stdout. A reader that quits early (| head) is not an
    error: the rest of the output goes to the null device, without a traceback."""
    try:
        sys.stdout.write(text)
        sys.stdout.flush()
    except BrokenPipeError:
        try:
            devnull = os.open(os.devnull, os.O_WRONLY)
            os.dup2(devnull, sys.stdout.fileno())
        except (OSError, ValueError, AttributeError, io.UnsupportedOperation):
            pass


def _protect_negative(argv):
    """A leading space keeps argparse from reading -93.2,44.9 as an option."""
    return [" " + a if re.match(r"^-\.?\d", a) else a for a in argv]


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(errors="replace")
        except (ValueError, OSError):
            pass
    parser = build_parser()
    args = parser.parse_intermixed_args(_protect_negative(sys.argv[1:] if argv is None else list(argv)))
    words = [w.strip() for w in args.query if w.strip()]
    if args.tallest is not None and args.tallest < 1:
        parser.error("--tallest needs a positive number")
    if words and (args.tallest is not None or args.summary):
        parser.error("give a query or --tallest/--summary, not both")
    if not words and args.tallest is None and not args.summary:
        parser.print_help(sys.stderr)
        return EXIT_ERROR

    try:
        ds = Dataset.open(args.heights, args.footprints, args.data_dir)
    except DataError as e:
        sys.stderr.write("error: %s\n" % e)
        return EXIT_ERROR

    if args.summary:
        res, render, code = summary(ds), render_summary, EXIT_FOUND
    elif args.tallest is not None:
        res, render = tallest(ds, args.tallest), render_tallest
        code = EXIT_FOUND if res["buildings"] else EXIT_NOT_FOUND
    else:
        res, render = lookup(ds, words), render_lookup
        code = {"found": EXIT_FOUND, "ambiguous": EXIT_AMBIGUOUS,
                "error": EXIT_ERROR}.get(res["result"], EXIT_NOT_FOUND)
    res["notes"] = ds.notes + res.get("notes", [])

    if args.json:
        res["exit_code"] = code
        res["heights_file"] = ds.heights_path
        res["footprints_file"] = ds.footprints_path
        write_stdout(json.dumps(res, indent=2) + "\n")
    elif res.get("result") == "error":
        sys.stderr.write("error: %s\n" % res["message"])
    else:
        write_stdout("\n".join(render(res, ds)) + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
