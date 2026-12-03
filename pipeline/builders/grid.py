"""Builder: equal-area hex grid + projected base geometry.

* Rasterises every county (2.5 km cells) on the shared plane and counts cells per hex, giving each
  hex its land share and county shares.
* Writes the projected, simplified, quantised geometry the map draws (states, counties, neighbours,
  lakes, rivers, art roads/rail).
"""
from collections import defaultdict

from ..core import geo, hexgrid, proj, util

NAME = "grid"
INPUTS = ["interim:census_boundaries", "interim:ne_50m", "interim:ne_10m"]
OUTPUTS = ["interim:_grid", "web:geo"]

CELL = 2500.0          # raster cell size, m
MIN_LAND = 0.30        # keep a hex if >= 30 % of it is U.S. county land ...
GEOM_UNIT = 100        # geometry quantum, m
SIMPLIFY = {"states": 400, "counties": 500, "neighbors": 2500, "lakes": 600, "rivers": 900, "roads": 1500, "rail": 1500}


def rules():
    return {
        "hex_radius_m": {"value": hexgrid.R, "desc": "Hex centre-to-corner distance; each hex covers 1,623.8 km² on an equal-area (Albers) plane."},
        "hex_min_land_share": {"value": MIN_LAND, "desc": "A hex is U.S. land if at least 30% of its area is land of a U.S. county (2.5 km raster), or if it holds the largest piece of a county that would otherwise vanish. Coasts are drawn as hex edges, so a lower share would push every coastline out to sea."},
        "raster_cell_m": {"value": CELL, "desc": "County shares per hex are counted on a 2.5 km raster."},
    }


def _proj_ring(ring, region):
    A = proj.REGIONS[region]
    return [A.forward(x, y) for x, y in ring]


def _q(pts, tol, closed=True):
    s = geo.simplify(pts, tol) if tol else pts
    if closed and len(s) < 4:
        return None
    flat = []
    lx = ly = None
    for x, y in s:
        qx, qy = int(round(x / GEOM_UNIT)), int(round(y / GEOM_UNIT))
        if qx == lx and qy == ly:
            continue
        flat += [qx, qy]
        lx, ly = qx, qy
    if closed and len(flat) < 6:
        return None
    if not closed and len(flat) < 4:
        return None
    return flat


def _polys(rings_xy, tol):
    out = []
    for poly in geo_group(rings_xy):
        qp = [_q(r, tol) for r in poly]
        if qp[0] is None:
            continue
        out.append([r for r in qp if r is not None])
    return out


def geo_group(rings):
    """Group projected rings into polygons by orientation (outer rings clockwise in shapefiles)."""
    polys = []
    for ring in rings:
        if len(ring) < 3:
            continue
        a = geo.ring_area(ring)
        if a <= 0 or not polys:
            polys.append([ring])
        else:
            polys[-1].append(ring)
    return polys


def clip_rect(ring, x0, y0, x1, y1):
    """Sutherland-Hodgman clip of a lon/lat ring to a rectangle."""
    def clip(pts, inside, inter):
        out = []
        n = len(pts)
        for i in range(n):
            cur, prev = pts[i], pts[i - 1]
            if inside(cur):
                if not inside(prev):
                    out.append(inter(prev, cur))
                out.append(cur)
            elif inside(prev):
                out.append(inter(prev, cur))
        return out

    def ix(a, b, x):
        t = (x - a[0]) / (b[0] - a[0])
        return (x, a[1] + t * (b[1] - a[1]))

    def iy(a, b, y):
        t = (y - a[1]) / (b[1] - a[1])
        return (a[0] + t * (b[0] - a[0]), y)
    pts = list(ring)
    for inside, inter in (
        (lambda p: p[0] >= x0, lambda a, b: ix(a, b, x0)), (lambda p: p[0] <= x1, lambda a, b: ix(a, b, x1)),
        (lambda p: p[1] >= y0, lambda a, b: iy(a, b, y0)), (lambda p: p[1] <= y1, lambda a, b: iy(a, b, y1)),
    ):
        if not pts:
            break
        pts = clip(pts, inside, inter)
    return pts


NEIGHBOR_WINDOWS = {"conus": (-135, 14, -50, 58)}


def build():
    B = util.read_json(util.interim("census_boundaries"))
    NE = util.read_json(util.interim("ne_50m"))
    NE.update(util.read_json(util.interim("ne_10m")))
    abbr = {s["statefp"]: s["abbr"] for s in B["states"]}

    counties = []
    for c in B["counties"]:
        region = proj.region_of_state(c["statefp"])
        if region is None:
            continue
        counties.append((c, region, [_proj_ring(r, region) for r in c["rings"]]))

    xs = [x for _, _, rings in counties for r in rings for x, _ in r]
    ys = [y for _, _, rings in counties for r in rings for _, y in r]
    pad = 60_000
    ras = geo.Raster(min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad, CELL)
    for i, (c, region, rings) in enumerate(counties):
        ras.fill_polygon(rings, i + 1)

    counts = defaultdict(lambda: defaultdict(int))
    county_cells = defaultdict(int)
    d, w = ras.data, ras.w
    x0, y0, cell = ras.x0, ras.y0, ras.cell
    for row in range(ras.h):
        base = row * w
        yc = y0 + (row + 0.5) * cell
        for col in range(w):
            lab = d[base + col]
            if lab:
                h = hexgrid.locate(x0 + (col + 0.5) * cell, yc)
                counts[h][lab - 1] += 1
                county_cells[lab - 1] += 1

    full = hexgrid.AREA_KM2 * 1e6 / (CELL * CELL)
    keep = {h for h, cs in counts.items() if sum(cs.values()) / full >= MIN_LAND}
    # rescue counties that would vanish: keep the hex holding their largest piece
    covered = set()
    for h in keep:
        covered.update(counts[h].keys())
    rescued = 0
    for ci in range(len(counties)):
        if ci in covered or county_cells[ci] == 0:
            continue
        best = max((h for h in counts if ci in counts[h]), key=lambda h: counts[h][ci])
        keep.add(best)
        rescued += 1

    hexes = []
    for (q, r) in sorted(keep, key=lambda h: (h[1], h[0])):
        cs = counts[(q, r)]
        tot = sum(cs.values())
        dom = max(cs, key=cs.get)
        c, region, _ = counties[dom]
        shares = {counties[ci][0]["geoid"]: round(n / tot, 4) for ci, n in cs.items()}
        coast = int(any(nb not in keep for nb in hexgrid.neighbors(q, r)))
        hexes.append({"q": q, "r": r, "region": region, "state": abbr.get(c["statefp"]), "county": c["geoid"],
                      "land": round(min(tot / full, 1.0), 3), "coast": coast, "shares": shares,
                      "cells": tot})
    # share of each county's area that falls in each hex (for area-based allocation fallbacks)
    county_area_cells = {counties[ci][0]["geoid"]: n for ci, n in county_cells.items()}

    frames = {}
    for h in hexes:
        cx, cy = hexgrid.center(h["q"], h["r"])
        f = frames.setdefault(h["region"], [cx, cy, cx, cy])
        f[0], f[1], f[2], f[3] = min(f[0], cx), min(f[1], cy), max(f[2], cx), max(f[3], cy)
    for k, f in frames.items():
        m = 90_000
        frames[k] = [round(f[0] - m), round(f[1] - m), round(f[2] + m), round(f[3] + m)]

    util.write_json(util.interim("_grid"), {
        "R": hexgrid.R, "hexes": hexes, "county_cells": county_area_cells, "frames": frames,
        "rules": rules(), "stats": {"hexes": len(hexes), "rescued_counties": rescued, "cell_m": CELL},
    })

    # ---- web geometry ----
    out = {"states": [], "counties": [], "neighbors": [], "lakes": [], "rivers": [], "roads": [], "rail": []}
    for s in B["states"]:
        region = proj.region_of_state(s["statefp"])
        if region is None:
            continue
        rings = [_proj_ring(r, region) for r in s["rings"]]
        out["states"].append({"fips": s["statefp"], "abbr": s["abbr"], "name": s["name"], "region": region,
                              "polys": _polys(rings, SIMPLIFY["states"])})
    for c, region, rings in counties:
        out["counties"].append({"fips": c["geoid"], "name": c["name"], "state": abbr.get(c["statefp"]),
                                "polys": _polys(rings, SIMPLIFY["counties"])})
    for region, (lx0, ly0, lx1, ly1) in NEIGHBOR_WINDOWS.items():
        A = proj.REGIONS[region]
        for n in NE["countries"]:
            if region == "ak" and n["iso"] not in ("CAN", "RUS"):
                continue
            polys = []
            for ring in n["rings"]:
                if region == "ak" and n["iso"] == "RUS":
                    ring = [(x - 360 if x > 0 else x, y) for x, y in ring]
                cr = clip_rect(ring, lx0, ly0, lx1, ly1)
                if len(cr) < 3:
                    continue
                q = _q([A.forward(x, y) for x, y in cr], SIMPLIFY["neighbors"])
                if q:
                    polys.append([q])
            if polys:
                out["neighbors"].append({"iso": n["iso"], "name": n["name"], "region": region, "polys": polys})

    def proj_line(line):
        pts = []
        for x, y in line:
            reg = proj.region_of_point(x, y)
            if reg is None:
                continue
            pts.append(proj.REGIONS[reg].forward(x, y))
        return pts

    for lk in NE["lakes"]:
        reg = proj.region_of_point(*lk["rings"][0][0])
        if reg is None:
            continue
        A = proj.REGIONS[reg]
        polys = _polys([[A.forward(x, y) for x, y in r] for r in lk["rings"]], SIMPLIFY["lakes"])
        if polys:
            out["lakes"].append({"name": lk["name"], "polys": polys})
    for key, items in (("rivers", NE["rivers"]), ("roads", NE["roads"]), ("rail", NE["rail"])):
        for it in items:
            lines = []
            for ln in it["lines"]:
                q = _q(proj_line(ln), SIMPLIFY[key], closed=False)
                if q:
                    lines.append(q)
            if lines:
                rec = {"lines": lines}
                if key == "rivers":
                    rec.update(name=it.get("name"), rank=it.get("rank"))
                if key == "roads":
                    rec["type"] = it.get("type")
                out[key].append(rec)
    util.write_json(util.web("geo"), out)
