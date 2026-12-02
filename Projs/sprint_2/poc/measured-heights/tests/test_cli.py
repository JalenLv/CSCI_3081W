"""Tests for height.py (the demo lookup) and validate.py, on hand-made fixtures.

Run either way (from the sprint_2 folder):
    python3 -m unittest discover -s poc/measured-heights/tests -p 'test_cli.py'
    python -m pytest poc/measured-heights/tests/test_cli.py

Fixtures (tests/fixtures/, invented numbers, scene box S 44.970 W -93.240
N 44.975 E -93.230):
    way/1001       Gopher Tower: height "120 ft", official/alt names, measured 35.9
    relation/2001  Courtyard Hall: outer ring split across two member ways
                   (one reversed) and an inner courtyard, short_name "CH"
    way/1002/1003  two buildings named "West Building"
    way/1004       Stadium Village Lofts: not_elevated (height tag "18")
    way/1005       Ticket Booth: too_few_points (12 points, unbuffered), flag
                   full_outline_fallback
    way/1006       unnamed shed: too_few_points with 0 points (all nulls) inside
                   the shrunken outline
    way/1007-1013  more measured buildings; way/1012 straddles the north edge;
                   way/1011 (building=bridge, unbuffered) has the flags
                   full_outline_fallback and raised
    way/1999       building=no, which the loader must skip
"""

import copy
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout

TESTS = os.path.dirname(os.path.abspath(__file__))
HEIGHTS_DIR = os.path.dirname(TESTS)
FIX = os.path.join(TESTS, "fixtures")
if HEIGHTS_DIR not in sys.path:
    sys.path.insert(0, HEIGHTS_DIR)

import height  # noqa: E402
import validate  # noqa: E402

SUFFIX = "_44.970_-93.240_44.975_-93.230.json"
HEIGHTS = os.path.join(FIX, "heights" + SUFFIX)
FOOTPRINTS = os.path.join(FIX, "buildings" + SUFFIX)
HEIGHT_PY = os.path.join(HEIGHTS_DIR, "height.py")
VALIDATE_PY = os.path.join(HEIGHTS_DIR, "validate.py")

# points in the fixture scene
IN_TOWER = ("44.9712", "-93.2387")           # inside Gopher Tower (way/1001)
IN_COURTYARD = ("44.9725", "-93.23725")      # courtyard of Courtyard Hall
IN_HALL = ("44.9721", "-93.2370")            # inside Courtyard Hall, outside the courtyard
NEAR_TOWER = ("44.9712", "-93.23815")        # about 20 m east of Gopher Tower
NOWHERE = ("44.9703", "-93.2390")            # nothing within 30 m
OUTSIDE_SCENE = ("44.9752", "-93.2357")      # inside Boundary House, north of the scene box


def run_main(module, *args):
    """Run module.main(args) in-process; returns (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            code = module.main(list(args))
        except SystemExit as e:
            code = e.code
    return code, out.getvalue(), err.getvalue()


def flat(text):
    """Text with line wrapping undone, so assertions do not depend on wrap points."""
    return " ".join(text.split())


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path, doc):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f)


class Base(unittest.TestCase):
    def run_height(self, *args):
        return run_main(height, "--heights", HEIGHTS, "--footprints", FOOTPRINTS, *args)

    def lookup(self, *args):
        """(exit code, parsed JSON) of a --json lookup."""
        code, out, err = self.run_height("--json", *args)
        self.assertTrue(out.strip(), "no JSON output; stderr: %s" % err)
        res = json.loads(out)
        self.assertEqual(res["exit_code"], code)
        return code, res

    def assertFound(self, args, key):
        code, res = self.lookup(*args)
        self.assertEqual((code, res["result"]), (0, "found"), res)
        self.assertEqual(res["building"]["key"], key)
        return res


# --- query parsing -------------------------------------------------------------

class TestParsing(unittest.TestCase):
    def test_parse_query_kinds(self):
        P = height.parse_query
        self.assertEqual(P(["way/123"])["type"], "way")
        self.assertEqual(P(["R456"])["type"], "relation")
        self.assertEqual(P(["https://www.openstreetmap.org/relation/9#map=19/44.9/-93.2"])["id"], 9)
        self.assertEqual(P(["123"])["kind"], "int")
        self.assertEqual(P(["44.9753,-93.2363"])["kind"], "coords")
        self.assertEqual(P(["44.9753", "-93.2363"])["kind"], "coords")
        self.assertEqual(P(["44.9753,", "-93.2363"])["kind"], "coords")
        self.assertEqual(P(["Walter", "Library"]), {"kind": "name", "text": "Walter Library"})
        self.assertEqual(P(["  "])["kind"], "empty")

    def test_normalize(self):
        N = height.normalize
        self.assertEqual(N("Al's  Breakfast!"), "als breakfast")
        self.assertEqual(N("CAFÉ ’Olé’"), "cafe ole")
        self.assertEqual(N("Fulton & Oak"), "fulton and oak")

    def test_resolve_coords(self):
        bbox = (44.97, -93.24, 44.975, -93.23)
        self.assertEqual(height.resolve_coords(44.97, -93.23, bbox)[:2], (44.97, -93.23))
        lat, lon, notes = height.resolve_coords(-93.23, 44.97, bbox)
        self.assertEqual((lat, lon), (44.97, -93.23))
        self.assertIn("longitude,latitude", notes[0])
        with self.assertRaises(ValueError):
            height.resolve_coords(123.0, 456.0, bbox)
        # both orders valid, but only the swapped one is in the scene
        lat, lon, notes = height.resolve_coords(10.0, 20.0, (19.0, 9.0, 21.0, 11.0))
        self.assertEqual((lat, lon), (20.0, 10.0))
        self.assertTrue(notes)

    def test_ordinal(self):
        self.assertEqual([height.ordinal(n) for n in (90, 91, 92, 93, 95, 98, 11, 12)],
                         ["90th", "91st", "92nd", "93rd", "95th", "98th", "11th", "12th"])

    def test_fixture_footprints(self):
        ds = height.Dataset(HEIGHTS, FOOTPRINTS)
        self.assertEqual(len(ds.footprints), 14)          # way/1999 (building=no) skipped
        hall = ds.buildings["relation/2001"].footprint
        self.assertEqual((len(hall.outers), len(hall.inners)), (1, 1))
        self.assertEqual(len(ds.scene_buildings()), 14)


# --- key, id and URL lookups -------------------------------------------------------

class TestKeys(Base):
    def test_key_forms(self):
        for args in (["way/1001"], ["w1001"], ["W1001"], ["way", "1001"], ["way:1001"],
                     ["https://www.openstreetmap.org/way/1001"],
                     ["openstreetmap.org/way/1001#map=19/44.9712/-93.2387"]):
            self.assertFound(args, "way/1001")

    def test_relation_forms(self):
        for args in (["relation/2001"], ["r2001"], ["rel/2001"],
                     ["https://www.openstreetmap.org/relation/2001"]):
            self.assertFound(args, "relation/2001")

    def test_bare_integer_tries_way_then_relation(self):
        self.assertFound(["1001"], "way/1001")
        self.assertFound(["2001"], "relation/2001")

    def test_bare_integer_prefers_way_when_both_exist(self):
        with tempfile.TemporaryDirectory() as tmp:
            b = load_json(FOOTPRINTS)
            w = copy.deepcopy([e for e in b["elements"] if e.get("id") == 1013][0])
            w["id"] = 2001
            w["tags"] = {"building": "garage", "name": "Twin Garage"}
            b["elements"].append(w)
            h = load_json(HEIGHTS)
            h["buildings"]["way/2001"] = dict(h["buildings"]["way/1013"], name="Twin Garage")
            write_json(os.path.join(tmp, "buildings" + SUFFIX), b)
            write_json(os.path.join(tmp, "heights" + SUFFIX), h)
            code, out, _ = run_main(height, "--data-dir", tmp, "--json", "2001")
            res = json.loads(out)
            self.assertEqual(res["building"]["key"], "way/2001")
            self.assertTrue(any("relation/2001" in n for n in res["notes"]))

    def test_key_not_found(self):
        code, res = self.lookup("way/424242")
        self.assertEqual((code, res["result"]), (1, "not_found"))
        code, out, _ = self.run_height("424242")
        self.assertEqual(code, 1)
        self.assertIn("way/424242 or relation/424242", out)

    def test_node_is_not_a_building(self):
        code, out, _ = self.run_height("node/5")
        self.assertEqual(code, 1)
        self.assertIn("not a building outline", out)

    def test_non_building_way_is_skipped(self):
        code, _ = self.lookup("way/1999")
        self.assertEqual(code, 1)


# --- building card -------------------------------------------------------------------

class TestCard(Base):
    def test_measured_card_text(self):
        code, out, _ = self.run_height("way/1001")
        self.assertEqual(code, 0)
        for text in ("Gopher Tower", "way/1001", "https://www.openstreetmap.org/way/1001",
                     "measured", "35.9 m", "95th percentile of 112,000 lidar points",
                     "p50 33.0 | p90 35.1 | p95 35.9 | p98 36.8 | max 38.0 m",
                     "252.1 m", "height=120 ft", "building:levels=10",
                     "36.6 m", "(height tag)", "-0.7 m", "Gopher Memorial Tower (official_name)",
                     "MN_CentralMissRiver_4_B22"):
            self.assertIn(text, out)
        self.assertTrue(all(len(line) <= 80 for line in out.splitlines()), out)

    def test_height_tag_in_feet_vs_measured(self):
        res = self.assertFound(["way/1001"], "way/1001")["building"]
        self.assertAlmostEqual(res["old_height"], 36.58, places=2)   # 120 ft
        self.assertEqual(res["old_rule"], "height tag")
        self.assertEqual(res["difference"], -0.7)
        self.assertEqual(res["height"], 35.9)
        self.assertEqual(res["height_percentile"], 95)
        self.assertEqual(res["n_points"], 112000)

    def test_levels_and_default_rules(self):
        hall = self.assertFound(["relation/2001"], "relation/2001")["building"]
        self.assertEqual((hall["old_height"], hall["old_rule"]), (12.0, "building:levels x 3 m"))
        self.assertEqual(hall["difference"], 6.2)
        self.assertEqual((hall["outlines"], hall["courtyards"]), (1, 1))
        west = self.assertFound(["way/1003"], "way/1003")["building"]
        self.assertEqual((west["old_height"], west["old_rule"]), (8.0, "8 m default"))
        self.assertEqual(west["difference"], -0.1)

    def test_not_elevated(self):
        code, out, _ = self.run_height("Stadium Village Lofts")
        out = flat(out)
        self.assertEqual(code, 0)
        self.assertIn("not_elevated", out)
        self.assertIn("newer than the 2022 lidar", out)
        self.assertIn("fall back to the Sprint 1 height, 18.0 m", out)
        b = self.assertFound(["way/1004"], "way/1004")["building"]
        self.assertIsNone(b["height"])
        self.assertIsNone(b["difference"])
        self.assertEqual(b["p95"], 0.6)
        self.assertIn("2022", b["explanation"])

    def test_too_few_points(self):
        code, out, _ = self.run_height("ticket booth")
        out = flat(out)
        self.assertEqual(code, 0)
        self.assertIn("too_few_points", out)
        self.assertIn("Only 12 lidar points", out)
        self.assertIn("at least 50", out)
        self.assertIn("inside the footprint (at least", out)  # buffered: false, so not "shrunk"
        self.assertIn("whole outline was used", out)

    def test_zero_points_and_unnamed(self):
        code, out, _ = self.run_height("w1006")
        out = flat(out)
        self.assertEqual(code, 0)
        self.assertIn("(unnamed building)", out)
        self.assertIn("No lidar points", out)
        # buffered: true, so the points were counted in the shrunken outline
        self.assertIn("fell inside the footprint shrunk 1.0 m inward", out)
        self.assertIn("none (no lidar points other than ground in the footprint shrunk 1.0 m inward)", out)
        b = self.assertFound(["w1006"], "way/1006")["building"]
        self.assertIsNone(b["name"])
        self.assertIsNone(b["p50"])
        self.assertIsNone(b["ground_z"])


# --- names -----------------------------------------------------------------------------

class TestNames(Base):
    def test_exact_name_any_case_and_punctuation(self):
        for args in (["Gopher Tower"], ["gopher", "TOWER"], ["  gopher   tower!  "]):
            self.assertFound(args, "way/1001")
        for args in (["Al's Breakfast"], ["als breakfast"], ["AL’S", "BREAKFAST"]):
            self.assertFound(args, "way/1013")

    def test_other_name_fields(self):
        res = self.assertFound(["gopher memorial tower"], "way/1001")
        self.assertEqual(res["matched_field"], "official_name")
        self.assertFound(["the tower"], "way/1001")                   # second alt_name value
        self.assertFound(["big tower"], "way/1001")
        self.assertFound(["CH"], "relation/2001")                     # short_name
        res = self.assertFound(["old main annex"], "way/1009")        # old_name
        self.assertEqual(res["matched_field"], "old_name")
        code, out, _ = self.run_height("old main annex")
        self.assertIn("Matched old_name", out)

    def test_all_words_and_prefix(self):
        self.assertFound(["pillsbury"], "way/1007")
        self.assertFound(["hall", "pillsbury"], "way/1007")
        self.assertFound(["pills"], "way/1007")
        self.assertFound(["wash", "skyway"], "way/1011")

    def test_options_between_query_words(self):
        code, out, _ = run_main(height, "--heights", HEIGHTS, "pillsbury", "--json",
                                "hall", "--footprints", FOOTPRINTS)
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["building"]["key"], "way/1007")

    def test_duplicate_name_is_ambiguous(self):
        code, out, _ = self.run_height("West Building")
        self.assertEqual(code, 2)
        self.assertIn("way/1002", out)
        self.assertIn("way/1003", out)
        self.assertIn("12.4 m", out)
        code, res = self.lookup("west", "building")
        self.assertEqual((code, res["result"]), (2, "ambiguous"))
        self.assertEqual([c["key"] for c in res["candidates"]], ["way/1002", "way/1003"])
        self.assertEqual(res["candidates"][0]["height"], 12.4)

    def test_long_candidate_list_is_capped(self):
        code, res = self.lookup("a")                    # prefix of many words
        self.assertEqual(code, 2)
        old = height.MAX_CANDIDATES
        try:
            height.MAX_CANDIDATES = 2
            code, out, _ = self.run_height("a")
        finally:
            height.MAX_CANDIDATES = old
        self.assertIn("and %d more" % (len(res["candidates"]) - 2), out)

    def test_word_match_is_ambiguous(self):
        code, res = self.lookup("hall")
        self.assertEqual(code, 2)
        self.assertEqual(sorted(c["key"] for c in res["candidates"]),
                         ["relation/2001", "way/1007", "way/1008"])

    def test_not_found_suggests(self):
        code, out, _ = self.run_height("Pilsbury", "Hal")
        self.assertEqual(code, 1)
        self.assertIn("Did you mean", out)
        self.assertIn("Pillsbury Hall", out)
        code, res = self.lookup("Gofer Tower")
        self.assertEqual(code, 1)
        self.assertIn("way/1001", [s["key"] for s in res["suggestions"]])

    def test_nothing_close(self):
        code, res = self.lookup("zzzzqqqq")
        self.assertEqual((code, res["result"], res["suggestions"]), (1, "not_found", []))


# --- coordinates -------------------------------------------------------------------------

class TestCoordinates(Base):
    def test_one_and_two_argument_forms(self):
        for args in ([",".join(IN_TOWER)], list(IN_TOWER), [IN_TOWER[0] + ",", IN_TOWER[1]],
                     [IN_TOWER[0] + ", " + IN_TOWER[1]]):
            res = self.assertFound(args, "way/1001")
            self.assertEqual(res["match"], "inside")
            self.assertEqual(res["notes"], [])

    def test_inside_multipolygon(self):
        res = self.assertFound(list(IN_HALL), "relation/2001")
        self.assertEqual(res["match"], "inside")

    def test_courtyard(self):
        res = self.assertFound(list(IN_COURTYARD), "relation/2001")
        self.assertEqual(res["match"], "courtyard")
        code, out, _ = self.run_height(*IN_COURTYARD)
        self.assertEqual(code, 0)
        self.assertIn("in a hole in the OSM outline of Courtyard Hall (relation/2001), usually a courtyard",
                      flat(out))

    def test_nearest_within_30_m(self):
        res = self.assertFound(list(NEAR_TOWER), "way/1001")
        self.assertEqual(res["match"], "nearest")
        self.assertTrue(15.0 < res["distance_m"] < 25.0, res["distance_m"])
        code, out, _ = self.run_height(*NEAR_TOWER)
        self.assertIn("m away", flat(out))

    def test_no_building_at_point(self):
        code, out, _ = self.run_height(*NOWHERE)
        out = flat(out)
        self.assertEqual(code, 1)
        self.assertIn("No building at that point", out)
        code, res = self.lookup(*NOWHERE)
        self.assertEqual(res["result"], "not_found")

    def test_swapped_pair(self):
        for args in ([IN_TOWER[1] + "," + IN_TOWER[0]], [IN_TOWER[1], IN_TOWER[0]]):
            res = self.assertFound(args, "way/1001")
            self.assertTrue(any("longitude,latitude" in n for n in res["notes"]), res["notes"])
        code, out, _ = self.run_height(IN_TOWER[1], IN_TOWER[0])
        self.assertIn("longitude,latitude", flat(out))

    def test_invalid_coordinates(self):
        code, out, err = self.run_height("123.5,456.5")
        self.assertEqual(code, 3)
        self.assertIn("not coordinates", err)

    def test_outside_scene_warning(self):
        res = self.assertFound(list(OUTSIDE_SCENE), "way/1012")
        self.assertTrue(any("outside the scene" in n for n in res["notes"]))
        code, out, _ = self.run_height(*OUTSIDE_SCENE)
        self.assertIn("outside the scene", flat(out))

    def test_inside_scene_has_no_warning(self):
        res = self.assertFound(list(IN_HALL), "relation/2001")
        self.assertFalse(any("outside" in n for n in res["notes"]))


# --- modes ---------------------------------------------------------------------------------

class TestModes(Base):
    def test_tallest(self):
        code, out, _ = self.run_height("--tallest", "3")
        self.assertEqual(code, 0)
        self.assertLess(out.index("River Tower"), out.index("Gopher Tower"))
        self.assertLess(out.index("Gopher Tower"), out.index("Mayo Annex"))
        code, out, _ = self.run_height("--tallest", "3", "--json")
        res = json.loads(out)
        self.assertEqual([b["key"] for b in res["buildings"]], ["way/1010", "way/1001", "way/1009"])
        self.assertEqual(res["measured_total"], 11)

    def test_tallest_more_than_measured(self):
        code, out, _ = self.run_height("--json", "--tallest", "100")
        res = json.loads(out)
        self.assertEqual(len(res["buildings"]), 11)
        self.assertTrue(all(b["status"] == "measured" for b in res["buildings"]))

    def test_tallest_needs_positive_n(self):
        self.assertEqual(self.run_height("--tallest", "0")[0], 3)

    def test_summary(self):
        code, out, _ = self.run_height("--summary")
        out = flat(out)
        self.assertEqual(code, 0)
        for text in ("measured", "not_elevated", "too_few_points", "8 m default",
                     "The 5 buildings the prototype drew at the 8 m default"):
            self.assertIn(text, out)
        code, out, _ = self.run_height("--summary", "--json")
        res = json.loads(out)
        self.assertEqual(res["total"], 14)
        self.assertEqual(res["counts"], {"measured": 11, "not_elevated": 1, "too_few_points": 2})
        d = res["default_8m"]
        self.assertEqual((d["buildings"], d["measured"], d["not_measured"]), (5, 3, 2))
        self.assertEqual((d["min"], d["median"], d["max"]), (6.1, 7.9, 8.3))
        rules = {r["rule"]: r for r in res["by_old_rule"]}
        self.assertEqual(rules["height tag"]["buildings"], 4)
        self.assertEqual(rules["building:levels x 3 m"]["measured"], 5)
        self.assertEqual(res["notes"], [])

    def test_query_and_mode_conflict(self):
        self.assertEqual(self.run_height("--summary", "way/1001")[0], 3)
        self.assertEqual(self.run_height("--summary", "--tallest", "2")[0], 3)

    def test_no_arguments(self):
        code, _, err = self.run_height()
        self.assertEqual(code, 3)
        self.assertIn("usage", err)

    def test_help(self):
        code, out, _ = run_main(height, "--help")
        self.assertEqual(code, 0)
        self.assertIn("exit codes", out)


# --- locating data ---------------------------------------------------------------------------

class TestData(unittest.TestCase):
    def test_auto_locate_in_data_dir(self):
        code, out, err = run_main(height, "--data-dir", FIX, "--json", "way/1001")
        self.assertEqual(code, 0, err)
        res = json.loads(out)
        self.assertEqual(os.path.basename(res["footprints_file"]), "buildings" + SUFFIX)

    def test_missing_heights_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, err = run_main(height, "--data-dir", tmp, "way/1001")
            self.assertEqual(code, 3)
            self.assertIn("No heights file", err)
            self.assertIn("build_heights.py", err)
            code, _, err = run_main(height, "--heights", os.path.join(tmp, "nope.json"), "w1")
            self.assertEqual(code, 3)
            self.assertIn("not found", err)

    def test_missing_footprints_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copy(HEIGHTS, tmp)
            code, _, err = run_main(height, "--data-dir", tmp, "way/1001")
            self.assertEqual(code, 3)
            self.assertIn("buildings" + SUFFIX, err)
            self.assertIn("--footprints", err)

    def test_footprints_by_suffix_without_meta(self):
        with tempfile.TemporaryDirectory() as tmp:
            h = load_json(HEIGHTS)
            del h["meta"]["footprints_file"]
            write_json(os.path.join(tmp, "heights" + SUFFIX), h)
            shutil.copy(FOOTPRINTS, tmp)
            code, _, err = run_main(height, "--data-dir", tmp, "way/1001")
            self.assertEqual(code, 0, err)

    def test_newest_of_several_heights_files(self):
        """Both files have a matching buildings file, so only the time decides.
        The newer one also has the name that sorts first, so a sort by name
        alone would pick the other."""
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copy(HEIGHTS, tmp)
            shutil.copy(FOOTPRINTS, tmp)
            older = os.path.join(tmp, "heights" + SUFFIX)
            os.utime(older, (time.time() - 3600, time.time() - 3600))
            newer = os.path.join(tmp, "heights_1.000_2.000_3.000_4.000.json")
            shutil.copy(HEIGHTS, newer)
            shutil.copy(FOOTPRINTS, os.path.join(tmp, "buildings_1.000_2.000_3.000_4.000.json"))
            code, out, _ = run_main(height, "--data-dir", tmp, "--json", "way/1001")
            res = json.loads(out)
            self.assertEqual(os.path.basename(res["heights_file"]), os.path.basename(newer))
            self.assertTrue(any("2 heights files" in n and "the newest with a matching buildings file" in n
                                for n in res["notes"]))

    def test_scene_file_beats_newer_partial_run(self):
        """A newer heights file from a small --bbox test run (no buildings file
        with its suffix) must not hide the whole-scene file."""
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copy(HEIGHTS, tmp)
            shutil.copy(FOOTPRINTS, tmp)
            scene = os.path.join(tmp, "heights" + SUFFIX)
            os.utime(scene, (time.time() - 3600, time.time() - 3600))
            h = load_json(HEIGHTS)
            h["buildings"] = {"way/1001": h["buildings"]["way/1001"]}
            write_json(os.path.join(tmp, "heights_44.971_-93.239_44.972_-93.238.json"), h)
            code, out, _ = run_main(height, "--data-dir", tmp, "--json", "--summary")
            res = json.loads(out)
            self.assertEqual(os.path.basename(res["heights_file"]), "heights" + SUFFIX)
            self.assertEqual(res["total"], 14)

    def test_footprint_without_heights_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            h = load_json(HEIGHTS)
            del h["buildings"]["way/1013"]
            write_json(os.path.join(tmp, "heights" + SUFFIX), h)
            shutil.copy(FOOTPRINTS, tmp)
            code, out, _ = run_main(height, "--data-dir", tmp, "--json", "way/1013")
            b = json.loads(out)["building"]
            self.assertEqual((code, b["status"]), (0, "missing"))
            self.assertIn("no entry in the heights file", b["explanation"])
            code, out, _ = run_main(height, "--data-dir", tmp, "--summary", "--json")
            res = json.loads(out)
            self.assertEqual(res["total"], 13)
            self.assertTrue(any("no heights entry" in n for n in res["notes"]))
            self.assertTrue(any("meta.counts" in n for n in res["notes"]))

    def test_malformed_entries_do_not_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            h = load_json(HEIGHTS)
            del h["buildings"]["way/1004"]["status"]                 # no status
            h["buildings"]["way/1007"]["height"] = None              # measured, null height
            h["buildings"]["way/1008"] = "garbage"                   # not an object
            h["buildings"]["way/77"] = {"name": "Ghost", "status": "measured",
                                        "height": 12.0, "n_points": 500}   # no footprint
            del h["meta"]["method"]
            write_json(os.path.join(tmp, "heights" + SUFFIX), h)
            shutil.copy(FOOTPRINTS, tmp)
            for args in (["w1004"], ["w1007"], ["w1008"], ["ghost"], ["--summary"],
                         ["--tallest", "20"], ["--json", "w77"]):
                code, out, err = run_main(height, "--data-dir", tmp, *args)
                self.assertNotIn("Traceback", err)
                self.assertIn(code, (0, 1), (args, err))
            code, out, _ = run_main(height, "--data-dir", tmp, "w1004")
            self.assertIn("no recognized status", flat(out))
            code, out, _ = run_main(height, "--data-dir", tmp, "w77")
            self.assertIn("no footprint with this key", flat(out))
            code, out, err = run_main(validate, "--data-dir", tmp)
            self.assertEqual(code, 0, err)

    def test_not_a_heights_file(self):
        code, _, err = run_main(height, "--heights", FOOTPRINTS, "--footprints", FOOTPRINTS, "w1")
        self.assertEqual(code, 3)
        self.assertIn("not a heights file", err)


# --- the real command line, from another directory ---------------------------------------------

class TestSubprocess(unittest.TestCase):
    def run_script(self, script, *args):
        with tempfile.TemporaryDirectory() as tmp:
            p = subprocess.run([sys.executable, script, "--data-dir", FIX] + list(args),
                               cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               universal_newlines=True, timeout=60)
        return p.returncode, p.stdout, p.stderr

    def test_two_coordinate_args_from_other_cwd(self):
        code, out, err = self.run_script(HEIGHT_PY, IN_TOWER[0], IN_TOWER[1])
        self.assertEqual(code, 0, err)
        self.assertIn("Gopher Tower", out)

    def test_swapped_single_arg_starting_with_minus(self):
        code, out, err = self.run_script(HEIGHT_PY, IN_TOWER[1] + "," + IN_TOWER[0])
        self.assertEqual(code, 0, err)
        self.assertIn("longitude,latitude", flat(out))

    def test_exit_codes(self):
        self.assertEqual(self.run_script(HEIGHT_PY, "West Building")[0], 2)
        self.assertEqual(self.run_script(HEIGHT_PY, "no such place")[0], 1)

    def test_validate_runs(self):
        code, out, err = self.run_script(VALIDATE_PY)
        self.assertEqual(code, 0, err)
        self.assertIn("(a) Buildings with an OSM height tag", out)


# --- validate.py ---------------------------------------------------------------------------------

class TestValidate(unittest.TestCase):
    def run_validate(self, *args):
        return run_main(validate, "--heights", HEIGHTS, "--footprints", FOOTPRINTS, *args)

    def test_json_numbers(self):
        code, out, err = self.run_validate("--json")
        self.assertEqual(code, 0, err)
        res = json.loads(out)
        self.assertEqual((res["total"], res["measured"], res["chosen_percentile"]), (14, 11, 95))

        a = res["height_tag"]
        self.assertEqual((a["buildings"], a["measured"], a["excluded"]), (4, 3, 1))
        self.assertEqual(a["excluded_by_status"], {"not_elevated": 1})
        st = {s["percentile"]: s for s in a["stats"]}
        # p95 errors: 35.9 - 36.576, 26.3 - 25, 40.2 - 41
        self.assertAlmostEqual(st["p95"]["mae"], (0.676 + 1.3 + 0.8) / 3, places=2)
        self.assertAlmostEqual(st["p95"]["median_signed"], -0.68, places=2)
        self.assertEqual(st["p95"]["n"], 3)
        self.assertEqual(a["lowest_mae"], "p95")

        b = res["levels"]
        self.assertEqual((b["buildings"], b["measured"], b["excluded"]), (9, 8, 1))
        st = {s["percentile"]: s for s in b["stats"]}
        self.assertEqual(st["p95"]["n"], 8)
        self.assertGreater(st["p95"]["median_signed"], 0)       # the fixture's buildings beat 3 m/level
        self.assertAlmostEqual(st["p95"]["median_m_per_level"], 4.47, places=2)
        self.assertEqual([g["levels"] for g in b["by_levels"]], [1, 2, 3, 4, 6, 10, 12])

        c = res["old_prototype"]["default_8m"]
        self.assertEqual((c["buildings"], c["measured"], c["not_measured"]), (5, 3, 2))
        self.assertEqual((c["min"], c["median"], c["max"]), (6.1, 7.9, 8.3))
        self.assertEqual(c["excluded_by_status"], {"too_few_points": 2})

    def test_text_report(self):
        code, out, _ = self.run_validate()
        out = flat(out)
        self.assertEqual(code, 0)
        for text in ("(a) Buildings with an OSM height tag", "(b) Buildings with building:levels",
                     "rough", "(c) The Sprint 1 prototype's guesses", "1 excluded as not measured",
                     "Lowest mean absolute error: p95", "5 buildings got the 8 m default"):
            self.assertIn(text, out)

    def test_markdown(self):
        code, out, _ = self.run_validate("--markdown")
        self.assertEqual(code, 0)
        lines = out.splitlines()
        self.assertTrue(lines[0].startswith("## "))
        self.assertIn("### (a) Buildings with an OSM height tag", lines)
        self.assertTrue(any(l.startswith("| key | name | tag |") for l in lines))
        self.assertTrue(any(l.startswith("| --- | --- |") for l in lines))
        self.assertIn("| p95 | 3 | 0.93 | -0.68 |", out)
        self.assertIn("mean \\|diff\\|", out)                  # pipes escaped inside cells

    def test_max_rows(self):
        _, out, _ = self.run_validate("--max-rows", "2")
        self.assertIn("more (use --max-rows 0", out)
        _, out, _ = self.run_validate("--max-rows", "0")
        self.assertNotIn("more (use --max-rows 0", out)
        self.assertIn("Stadium Village Lofts", out)

    def test_missing_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _, err = run_main(validate, "--data-dir", tmp)
            self.assertEqual(code, 3)
            self.assertIn("build_heights.py", err)


# --- edited copies of the fixtures -------------------------------------------------------------------

def edited_data(tmp, heights=None, footprints=None):
    """Write the fixtures into tmp after heights(doc) / footprints(doc, by_id)
    edit them in place; returns tmp (for --data-dir)."""
    h = load_json(HEIGHTS)
    b = load_json(FOOTPRINTS)
    if heights:
        heights(h)
    if footprints:
        footprints(b, {e["id"]: e for e in b["elements"]})
    write_json(os.path.join(tmp, "heights" + SUFFIX), h)
    write_json(os.path.join(tmp, "buildings" + SUFFIX), b)
    return tmp


def make_suspect(h):
    """way/1013 becomes a tiny part whose whole outline caught a tower's points."""
    e = h["buildings"]["way/1013"]
    e.update(height=25.0, p95=25.0, p98=30.0, max=31.0, buffered=False,
             flags=["full_outline_fallback", "suspect_height", "raised"])


def raise_1013(b, by_id):
    by_id[1013]["tags"]["building:min_level"] = "2"


def many_buildings(b, by_id, h, n=400):
    """n copies of way/1013, so the JSON output is far larger than a pipe buffer."""
    for i in range(n):
        e = copy.deepcopy(by_id[1013])
        e["id"] = 60000 + i
        e["tags"] = dict(e["tags"], name="Copy %d" % i)
        b["elements"].append(e)
        h["buildings"]["way/%d" % (60000 + i)] = dict(h["buildings"]["way/1013"], name="Copy %d" % i)


# --- caution flags ------------------------------------------------------------------------------------

class TestFlags(Base):
    def test_raised_full_outline_card(self):
        code, out, _ = self.run_height("way/1011")
        self.assertEqual(code, 0)
        text = flat(out)
        self.assertIn("Caution Too small or narrow for the 1.0 m inward buffer, so the whole outline was used", text)
        self.assertIn("may be too high", text)
        self.assertIn("OSM says it does not reach the ground (building=bridge)", text)
        self.assertNotIn("Probably too high", text)
        self.assertTrue(all(len(line) <= 80 for line in out.splitlines()), out)
        b = self.assertFound(["way/1011"], "way/1011")["building"]
        self.assertEqual(b["flags"], ["full_outline_fallback", "raised"])
        self.assertEqual(self.assertFound(["way/1001"], "way/1001")["building"]["flags"], [])

    def test_suspect_height_card_and_tallest(self):
        with tempfile.TemporaryDirectory() as tmp:
            edited_data(tmp, make_suspect, raise_1013)
            code, out, _ = run_main(height, "--data-dir", tmp, "way/1013")
            text = flat(out)
            self.assertIn("Caution Probably too high", text)
            self.assertIn("the 95th percentile is 20.6 m above the median point (p50)", text)
            self.assertIn("building:min_level=2", text)                 # in the cautions and the tags row
            self.assertIn("OSM tags height=(none), building:levels=1, building=commercial, "
                          "building:min_level=2", text)
            code, out, _ = run_main(height, "--data-dir", tmp, "--tallest", "11")
            rows = [l for l in out.splitlines() if "way/1013" in l and "Breakfast" in l]
            self.assertEqual(len(rows), 1)
            self.assertIn("25.0*", rows[0])
            self.assertIn("40.2 ", [l for l in out.splitlines() if "way/1010" in l][0])  # unflagged: no mark
            self.assertIn("* flagged in the heights file", out)
            self.assertIn("height.py way/1013", flat(out))
            self.assertTrue(all(len(line) <= 80 for line in out.splitlines()), out)

    def test_tallest_without_flags_has_no_footnote(self):
        code, out, _ = self.run_height("--tallest", "3")
        self.assertNotIn("flagged", out)
        self.assertNotIn("*", out)

    def test_flags_derived_for_a_file_without_them(self):
        def strip(h):
            for e in h["buildings"].values():
                del e["flags"]
        with tempfile.TemporaryDirectory() as tmp:
            edited_data(tmp, strip)
            code, out, _ = run_main(height, "--data-dir", tmp, "--json", "way/1011")
            self.assertEqual(json.loads(out)["building"]["flags"], ["full_outline_fallback", "raised"])
            code, out, _ = run_main(height, "--data-dir", tmp, "--json", "way/1002")
            self.assertEqual(json.loads(out)["building"]["flags"], [])

    def test_summary_counts_flags(self):
        code, out, _ = self.run_height("--summary", "--json")
        self.assertEqual(json.loads(out)["flags"], {"full_outline_fallback": 2, "raised": 1})
        code, out, _ = self.run_height("--summary")
        self.assertIn("Flagged", out)
        self.assertIn("full_outline_fallback", out)
        self.assertIn("a 95th percentile of at least 2.0 m", flat(out))
        self.assertIn("Sprint 1 rules: tag = height tag", out)
        self.assertTrue(all(len(line) <= 80 for line in out.splitlines()), out)


# --- query edge cases ---------------------------------------------------------------------------------

class TestQueryEdges(Base):
    def test_query_without_letters_or_digits_is_bad_input(self):
        for q in ("!!!", ",", "?", "'"):
            code, out, err = self.run_height(q)
            self.assertEqual(code, 3, q)
            self.assertIn("no letters or digits", err)
            self.assertNotIn("Did you mean", out)
        code, res = self.lookup("!!!")
        self.assertEqual((res["result"], res["suggestions"]), ("error", []))

    def test_number_that_is_an_alias(self):
        def alias(b, by_id):
            by_id[1007]["tags"]["alt_name"] = "1601"
        with tempfile.TemporaryDirectory() as tmp:
            edited_data(tmp, footprints=alias)
            code, out, _ = run_main(height, "--data-dir", tmp, "1601")
            self.assertEqual(code, 0)
            self.assertIn("Matched alt_name '1601'.", out)
            self.assertNotIn("None", out)
            code, out, _ = run_main(height, "--data-dir", tmp, "--json", "1601")
            res = json.loads(out)
            self.assertEqual((res["building"]["key"], res["matched_name"], res["name_tier"]),
                             ("way/1007", "1601", "exact"))

    def test_alias_equal_to_name_is_not_repeated(self):
        def same(b, by_id):
            by_id[1001]["tags"]["official_name"] = "Gopher Tower"
            by_id[1001]["tags"]["short_name"] = "Big Tower"            # also an alt_name value
        with tempfile.TemporaryDirectory() as tmp:
            edited_data(tmp, footprints=same)
            code, out, _ = run_main(height, "--data-dir", tmp, "--json", "way/1001")
            names = [o["value"] for o in json.loads(out)["building"]["other_names"]]
            self.assertEqual(names, ["Big Tower", "The Tower"])
            code, out, _ = run_main(height, "--data-dir", tmp, "way/1001")
            self.assertNotIn("Gopher Tower (official_name)", flat(out))

    def test_suggestion_shares_a_distinctive_word(self):
        # Character similarity alone prefers "West Building"; the shared word "mayo" finds Mayo Annex.
        code, res = self.lookup("Mayo Clinic Building")
        self.assertEqual(code, 1)
        keys = [s["key"] for s in res["suggestions"]]
        self.assertEqual(keys[0], "way/1009")
        # A plain typo still gets its one close answer.
        code, res = self.lookup("Pilsbury Hal")
        self.assertEqual([s["key"] for s in res["suggestions"]][0], "way/1007")

    def test_ambiguous_row_shows_the_alias_that_matched(self):
        def alias(b, by_id):
            by_id[1007]["tags"]["alt_name"] = "West Annex"
        with tempfile.TemporaryDirectory() as tmp:
            edited_data(tmp, footprints=alias)
            code, out, _ = run_main(height, "--data-dir", tmp, "west")
            self.assertEqual(code, 2)
            self.assertIn("Pillsbury Hall (West Annex)", out)
            self.assertNotIn("West Building (West Building)", out)


# --- output helpers -----------------------------------------------------------------------------------

class TestOutput(unittest.TestCase):
    def test_table_fit_clips_with_an_ellipsis(self):
        rows = [["way/1", "x" * 100, "12.0"], ["way/2", "short", "3.0"]]
        lines = height.format_table(["key", "name", "m"], rows, "llr", fit=1)
        self.assertTrue(all(len(l) <= height.MAX_LINE for l in lines), lines)
        self.assertIn("\u2026", lines[1])
        self.assertIn("short", lines[2])
        md = height.format_table(["key", "name", "m"], rows, "llr", markdown=True, fit=1)
        self.assertIn("x" * 100, md[2])                                  # Markdown is never clipped
        self.assertEqual(height.clip("Phillips-Wangensteen Building", 20), "Phillips-Wangenstee\u2026")
        self.assertEqual(height.clip("short", 20), "short")

    def test_wrap_keeps_a_number_with_its_unit(self):
        text = "a" * 70 + " Over 10 m: 164. Footprint 2,158 m^2 here."
        lines = height.wrap(text, "")
        self.assertTrue(any("10 m:" in l for l in lines), lines)
        self.assertFalse(any(l.endswith(" 10") for l in lines), lines)
        self.assertTrue(all(len(l) <= height.WIDTH for l in lines))
        self.assertNotIn("\u00a0", "".join(lines))

    def test_heights_file_elsewhere_finds_footprints_in_the_data_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            p98 = os.path.join(tmp, "heights_p98.json")
            shutil.copy(HEIGHTS, p98)
            code, out, err = run_main(height, "--heights", p98, "--data-dir", FIX, "--json", "way/1001")
            self.assertEqual(code, 0, err)
            res = json.loads(out)
            self.assertEqual(res["footprints_file"], os.path.join(FIX, "buildings" + SUFFIX))
            self.assertTrue(any("No footprints file beside" in n for n in res["notes"]), res["notes"])
            # Without the data folder holding it, the error names both places.
            code, _, err = run_main(height, "--heights", p98, "--data-dir", tmp, "way/1001")
            self.assertEqual(code, 3)
            self.assertIn("--footprints", err)

    def test_validate_text_tables_fit_80_columns(self):
        def long_names(b, by_id):
            for e in b["elements"]:
                if e.get("tags", {}).get("name"):
                    e["tags"]["name"] += " of the University of Minnesota Twin Cities"
        with tempfile.TemporaryDirectory() as tmp:
            edited_data(tmp, footprints=long_names)
            code, out, err = run_main(validate, "--data-dir", tmp, "--max-rows", "0")
            self.assertEqual(code, 0, err)
            self.assertTrue(all(len(l) <= 80 for l in out.splitlines()),
                            [l for l in out.splitlines() if len(l) > 80])
            self.assertIn("\u2026", out)
            self.assertIn("not_elevated", out)            # the excluded column names the status
            code, out, _ = run_main(height, "--data-dir", tmp, "--tallest", "11")
            self.assertTrue(all(len(l) <= 80 for l in out.splitlines()), out)
            code, out, _ = run_main(height, "--data-dir", tmp, "tower")
            self.assertEqual(code, 2)
            self.assertTrue(all(len(l) <= 80 for l in out.splitlines()), out)

    def test_validate_json_and_markdown_are_exclusive(self):
        code, _, err = run_main(validate, "--heights", HEIGHTS, "--footprints", FOOTPRINTS, "--json", "--markdown")
        self.assertEqual(code, 3)
        self.assertIn("not allowed with", err)

    def test_reader_that_quits_early_gets_no_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            h = load_json(HEIGHTS)
            b = load_json(FOOTPRINTS)
            many_buildings(b, {e["id"]: e for e in b["elements"]}, h)
            write_json(os.path.join(tmp, "heights" + SUFFIX), h)
            write_json(os.path.join(tmp, "buildings" + SUFFIX), b)
            for cmd in ([HEIGHT_PY, "--json", "--tallest", "400"], [VALIDATE_PY, "--json"]):
                p = subprocess.Popen([sys.executable] + cmd + ["--data-dir", tmp], cwd=tmp,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                first = p.stdout.readline()               # like `| head -1`
                p.stdout.close()
                err = p.stderr.read().decode("utf-8", "replace")
                p.stderr.close()
                p.wait(timeout=60)
                self.assertEqual(first.strip(), b"{")
                self.assertNotIn("Traceback", err, cmd)
                self.assertNotIn("BrokenPipe", err, cmd)


if __name__ == "__main__":
    unittest.main()
