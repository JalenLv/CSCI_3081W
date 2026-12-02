#!/usr/bin/env python3
"""Evidence for choosing the height percentile.

Compares the lidar percentiles in the heights file with what OpenStreetMap
says about the same buildings:

  (a) buildings with a `height` tag: tag vs p90 / p95 / p98,
  (b) buildings with `building:levels`: levels x 3 m vs p90 / p95 / p98
      (a rough check: storey heights vary and parapets add height),
  (c) the Sprint 1 prototype's guesses, above all the 8 m default.

Only buildings with status "measured" enter the error statistics; the
others are counted and reported as excluded.

Standard library only (Python 3.8+).

Examples:
  python3 poc/measured-heights/validate.py
  python3 poc/measured-heights/validate.py --markdown > /tmp/validation.md
  python3 poc/measured-heights/validate.py --json
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import osm_footprints as osm  # noqa: E402
import height as H  # noqa: E402

PCTS = ("p90", "p95", "p98")


# --- tag parsing (the prototype's own rules) ---------------------------------

def height_tag_m(tags):
    h = tags.get("height")
    return osm.parse_height_tag(h) if isinstance(h, str) and h else None


def levels_of(tags):
    """building:levels as a number, parsed exactly as the prototype does."""
    lv = tags.get("building:levels")
    if not isinstance(lv, str) or not lv:
        return None
    m, rule = osm.old_prototype_height({"building:levels": lv})
    return m / osm.METERS_PER_LEVEL if rule == "building:levels x 3 m" else None


# --- statistics ----------------------------------------------------------------

def error_stats(rows, ref):
    """Per percentile: n, mean absolute error, median and mean signed error
    (lidar minus reference), worst absolute error. Measured rows only."""
    out = []
    for p in PCTS:
        errs = [r[p] - r[ref] for r in rows if r["measured"] and r[p] is not None]
        out.append({
            "percentile": p, "n": len(errs),
            "mae": H.rnd(sum(abs(e) for e in errs) / len(errs), 2) if errs else None,
            "median_signed": H.rnd(H.median(errs), 2),
            "mean_signed": H.rnd(sum(errs) / len(errs), 2) if errs else None,
            "max_abs": H.rnd(max(abs(e) for e in errs), 2) if errs else None,
        })
    return out


def best_of(stats):
    have = [s for s in stats if s["mae"] is not None]
    return min(have, key=lambda s: s["mae"])["percentile"] if have else None


def excluded_by_status(rows):
    out = {}
    for r in rows:
        if not r["measured"]:
            key = str(r["status"])
            out[key] = out.get(key, 0) + 1
    return out


def base_row(b):
    e = b.entry
    row = {"key": b.key, "name": b.name, "status": b.status, "measured": b.status == "measured",
           "n_points": int(e["n_points"]) if H.num(e.get("n_points")) is not None else None,
           "height": b.height}
    for p in PCTS:
        row[p] = H.num(e.get(p))
    return row


def analyze(ds):
    blds = sorted(ds.scene_buildings(), key=lambda b: b.key)
    res = {"heights_file": ds.heights_path, "footprints_file": ds.footprints_path,
           "chosen_percentile": ds.percentile, "total": len(blds),
           "measured": sum(1 for b in blds if b.status == "measured"),
           "no_footprint": sum(1 for b in blds if b.footprint is None)}

    # (a) height tag
    rows = []
    for b in blds:
        tag = height_tag_m(b.tags)
        if tag is None:
            continue
        r = base_row(b)
        r.update(tag=b.tags.get("height"), tag_m=tag)
        rows.append(r)
    rows.sort(key=lambda r: (-r["tag_m"], r["key"]))
    stats = error_stats(rows, "tag_m")
    res["height_tag"] = {
        "buildings": len(rows), "measured": sum(r["measured"] for r in rows),
        "excluded": sum(not r["measured"] for r in rows), "excluded_by_status": excluded_by_status(rows),
        "rows": rows, "stats": stats, "lowest_mae": best_of(stats)}

    # (b) building:levels
    rows = []
    for b in blds:
        lv = levels_of(b.tags)
        if lv is None:
            continue
        r = base_row(b)
        r.update(levels=lv, levels_m=lv * osm.METERS_PER_LEVEL,
                 m_per_level={p: (r[p] / lv if r[p] is not None else None) for p in PCTS})
        rows.append(r)
    rows.sort(key=lambda r: (-r["levels"], r["key"]))
    stats = error_stats(rows, "levels_m")
    for s in stats:
        s["median_m_per_level"] = H.rnd(H.median(
            [r["m_per_level"][s["percentile"]] for r in rows if r["measured"]]), 2)
    groups = {}
    for r in rows:
        if r["measured"] and r["height"] is not None:
            groups.setdefault(r["levels"], []).append(r)
    by_levels = []
    for lv in sorted(groups):
        g = groups[lv]
        by_levels.append({"levels": lv, "buildings": len(g),
                          "median_height": H.rnd(H.median([r["height"] for r in g])),
                          "median_m_per_level": H.rnd(H.median([r["height"] / lv for r in g]), 2)})
    res["levels"] = {
        "buildings": len(rows), "measured": sum(r["measured"] for r in rows),
        "excluded": sum(not r["measured"] for r in rows), "excluded_by_status": excluded_by_status(rows),
        "rows": rows, "stats": stats, "lowest_mae": best_of(stats), "by_levels": by_levels}

    # (c) the prototype's rules, above all the 8 m default
    summ = H.summary(ds)
    dflt = [b for b in blds if b.old()[1] == "8 m default"]
    res["old_prototype"] = {
        "default_8m": dict(summ["default_8m"], excluded_by_status=excluded_by_status(
            [{"measured": b.status == "measured", "status": b.status} for b in dflt])),
        "by_old_rule": summ["by_old_rule"]}
    return res


# --- output --------------------------------------------------------------------

def f2(v):
    return "-" if v is None else "%.2f" % v


def fs2(v):
    return "-" if v is None else "%+.2f" % v


def excluded_text(sec):
    if not sec["excluded"]:
        return "none excluded"
    parts = ", ".join("%d %s" % (n, s) for s, n in sorted(sec["excluded_by_status"].items()))
    return "%d excluded as not measured (%s)" % (sec["excluded"], parts)


def excluded_cell(row):
    """Text tables: empty for a measured building, else its status."""
    return "" if row["measured"] else str(row["status"])


def limited(rows, max_rows):
    if max_rows and len(rows) > max_rows:
        return rows[:max_rows], len(rows) - max_rows
    return rows, 0


def render(res, ds, md=False, max_rows=20):
    out = []

    def blank():
        if out and out[-1] != "":
            out.append("")

    def heading(text):
        blank()
        out.extend(["### " + text, ""] if md else [text, "-" * len(text)])

    def code(text):
        return "`%s`" % text if md else text

    def para(text):
        out.extend([text] if md else H.wrap(text, ""))
        blank()

    def table(headers, rows, align, fit=None):
        out.extend(H.format_table(headers, rows, align, markdown=md, fit=fit))
        blank()

    def more(n):
        if n:
            para("... and %d more (use --max-rows 0 to list all)." % n)

    pct_name = ds.pct_label()
    title = "Lidar heights vs OSM tags: choosing the percentile"
    out.extend(["## " + title, ""] if md else [title, "=" * len(title), ""])
    para("Heights file %s: %d buildings, %d measured; the file uses the %s. Errors are lidar "
         "minus OSM, in meters; only measured buildings enter the statistics."
         % (code(os.path.basename(res["heights_file"])), res["total"], res["measured"], pct_name))
    if res["no_footprint"]:
        para("%d heights entries have no footprint (no tags), so they are left out." % res["no_footprint"])

    # (a)
    sec = res["height_tag"]
    heading("(a) Buildings with an OSM height tag")
    para("%d buildings have a usable %s tag; %d measured, %s."
         % (sec["buildings"], code("height"), sec["measured"], excluded_text(sec)))
    if sec["rows"]:
        rows, rest = limited(sec["rows"], max_rows)
        if md:
            table(["key", "name", "tag", "tag m", "p90", "p95", "p98", "points", "status"],
                  [[r["key"], H.clip(r["name"], 28), r["tag"], H.fmt_m(r["tag_m"]), H.fmt_m(r["p90"]),
                    H.fmt_m(r["p95"]), H.fmt_m(r["p98"]), H.fmt_int(r["n_points"]), r["status"]]
                   for r in rows], "llrrrrrrl")
        else:   # fewer columns, so the table fits in 80 columns
            table(["key", "name", "tag m", "p90", "p95", "p98", "excluded"],
                  [[r["key"], r["name"], H.fmt_m(r["tag_m"]), H.fmt_m(r["p90"]), H.fmt_m(r["p95"]),
                    H.fmt_m(r["p98"]), excluded_cell(r)] for r in rows], "llrrrrl", fit=1)
        more(rest)
        table(["percentile", "n", "mean abs error", "median signed", "mean signed", "worst"],
              [[s["percentile"], s["n"], f2(s["mae"]), fs2(s["median_signed"]), fs2(s["mean_signed"]),
                f2(s["max_abs"])] for s in sec["stats"]], "lrrrrr")
        if sec["lowest_mae"]:
            best = [s for s in sec["stats"] if s["percentile"] == sec["lowest_mae"]][0]
            para("Lowest mean absolute error: %s (%s m over %d buildings)."
                 % (sec["lowest_mae"], f2(best["mae"]), best["n"]))

    # (b)
    sec = res["levels"]
    heading("(b) Buildings with building:levels (rough check)")
    para("Rough: levels x 3 m is only an estimate, because storey heights vary and parapets "
         "and rooftop equipment add height. %d buildings have %s; %d measured, %s."
         % (sec["buildings"], code("building:levels"), sec["measured"], excluded_text(sec)))
    if sec["rows"]:
        rows, rest = limited(sec["rows"], max_rows)
        per_level = "%s/level" % ("p%g" % ds.percentile if ds.percentile in (90, 95, 98) else "m")
        if md:
            table(["key", "name", "levels", "x 3 m", "p90", "p95", "p98", per_level, "status"],
                  [[r["key"], H.clip(r["name"], 28), "%g" % r["levels"], H.fmt_m(r["levels_m"]),
                    H.fmt_m(r["p90"]), H.fmt_m(r["p95"]), H.fmt_m(r["p98"]),
                    f2(r["height"] / r["levels"]) if r["height"] is not None else "-", r["status"]]
                   for r in rows], "llrrrrrrl")
        else:
            table(["key", "name", "levels", "p90", "p95", "p98", "excluded"],
                  [[r["key"], r["name"], "%g" % r["levels"], H.fmt_m(r["p90"]), H.fmt_m(r["p95"]),
                    H.fmt_m(r["p98"]), excluded_cell(r)] for r in rows], "llrrrrl", fit=1)
        more(rest)
        table(["percentile", "n", "mean abs error", "median signed", "median m per level"],
              [[s["percentile"], s["n"], f2(s["mae"]), fs2(s["median_signed"]),
                f2(s["median_m_per_level"])] for s in sec["stats"]], "lrrrr")
        if sec["by_levels"]:
            para("By number of levels (%s, measured buildings):" % pct_name)
            table(["levels", "buildings", "median height m", "median m per level"],
                  [["%g" % g["levels"], g["buildings"], H.fmt_m(g["median_height"]),
                    f2(g["median_m_per_level"])] for g in sec["by_levels"]], "rrrr")

    # (c)
    sec = res["old_prototype"]
    d = sec["default_8m"]
    heading("(c) The Sprint 1 prototype's guesses")
    para("%d buildings got the 8 m default; %d measured, %d excluded as not measured%s."
         % (d["buildings"], d["measured"], d["not_measured"],
            (" (%s)" % ", ".join("%d %s" % (n, s) for s, n in sorted(d["excluded_by_status"].items())))
            if d["not_measured"] else ""))
    if d["measured"]:
        table(["", "min", "p25", "median", "p75", "max"],
              [["measured height m (%s)" % pct_name] +
               [H.fmt_m(d[k]) for k in ("min", "p25", "median", "p75", "max")]], "lrrrrr")
        para("Under 6 m: %d. Between 6 and 10 m (the default is roughly right): %d. Over 10 m: %d."
             % (d["under_6m"], d["6_to_10m"], d["over_10m"]))
    para("Every rule, measured buildings only (difference = lidar minus the prototype's height):")
    headers, rows, align, _ = H.rule_table(sec["by_old_rule"], markdown=md)
    table(headers, rows, align)
    if not md:
        para(H.RULE_LEGEND)
    while out and out[-1] == "":
        out.pop()
    return out


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(errors="replace")
        except (ValueError, OSError):
            pass
    p = H._Parser(prog="validate.py", description="Compare lidar percentiles with OSM height and "
                  "building:levels tags, to choose the height percentile.")
    form = p.add_mutually_exclusive_group()
    form.add_argument("--markdown", action="store_true", help="print README-ready Markdown tables")
    form.add_argument("--json", action="store_true", help="machine-readable output")
    p.add_argument("--max-rows", type=int, default=20, metavar="N",
                   help="per-building rows to list in each table (0 = all; default 20)")
    H.add_data_options(p)
    args = p.parse_args(argv)
    if args.max_rows < 0:
        p.error("--max-rows must be 0 or more")
    try:
        ds = H.Dataset.open(args.heights, args.footprints, args.data_dir)
    except H.DataError as e:
        sys.stderr.write("error: %s\n" % e)
        return H.EXIT_ERROR
    res = analyze(ds)
    for note in ds.notes:
        sys.stderr.write("note: %s\n" % note)
    if args.json:
        H.write_stdout(json.dumps(res, indent=2) + "\n")
    else:
        H.write_stdout("\n".join(render(res, ds, md=args.markdown, max_rows=args.max_rows)) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
