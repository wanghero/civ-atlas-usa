"""Builder: the hexes around the U.S. land hexes, so the whole map is drawn as hexes.

The drawn world is one rectangle around the Lower 48 (200 km of margin) plus the Hawaii and Puerto Rico inset
frames. Every hex in it that is not U.S. land (see grid.py) is classified, from 7.5 km rasters of Natural Earth
1:50m countries and lakes and from ETOPO1 depths:

  foreign  neighbouring-country land (Canada, Mexico, Cuba, the Bahamas, ...), drawn muted, carries no statistics
  lake     inland water (the Great Lakes, Lake Winnipeg, ...)
  coast    sea next to land, or shallower than 200 m
  ocean    sea 200–3,000 m deep
  deep     sea deeper than 3,000 m

These hexes carry no statistics; they are scenery with documented rules.
"""
from collections import defaultdict

from ..core import geo, hexgrid, proj, util
from . import terrain

NAME = "world"
INPUTS = ["interim:_grid", "interim:noaa_etopo", "interim:ne_50m"]
OUTPUTS = ["web:surround", "interim:_world"]

CELL = 7500.0             # raster cell for neighbour land / lakes, m (~29 cells per hex)
CONUS_MARGIN = 200_000    # sea and neighbour land drawn around the Lower 48, m
INSET_PAD = 60_000        # extra margin around an inset's own frame, m
GUTTER = 50_000           # empty band between an inset frame and the Lower-48 hexes around it, m
FOREIGN_MIN = 0.30        # same threshold as U.S. land
LAKE_SHELF_M = -200       # sea shallower than this is "coast"
DEEP_M = -3000
NOT_FOREIGN = {"USA", "PRI", "VIR"}  # U.S. land comes from county polygons only


def rules():
    return {
        "world_margin_m": {"value": CONUS_MARGIN, "desc": "The map shows 200 km of sea and neighbouring land around the Lower 48; Hawaii and Puerto Rico sit in inset frames with 60 km around their hexes."},
        "foreign_min_share": {"value": FOREIGN_MIN, "desc": "A non-U.S. hex is neighbouring-country land if at least 30% of it is a Natural Earth 1:50m country, or if that land plus U.S. land covers at least half of it. Neighbouring land is scenery only (no statistics)."},
        "lake_rule": {"value": "lake share >= half the water", "desc": "A water hex is a lake if Natural Earth 1:50m lakes cover at least half of its water; otherwise it is sea."},
        "sea_depth_classes_m": {"value": [LAKE_SHELF_M, DEEP_M], "desc": "Sea hexes: 'coast' if next to land or the ETOPO1 mean is shallower than 200 m; 'deep' below 3,000 m; 'ocean' in between."},
    }


def _rect(f, pad):
    return [f[0] - pad, f[1] - pad, f[2] + pad, f[3] + pad]


def _inside(rect, x, y):
    return rect[0] <= x <= rect[2] and rect[1] <= y <= rect[3]


def _hexes_in(rect):
    """Axial coordinates of every hex whose centre lies in rect."""
    r0 = int(rect[1] // (1.5 * hexgrid.R)) - 1
    r1 = int(rect[3] // (1.5 * hexgrid.R)) + 1
    W = hexgrid.R * 3 ** 0.5
    for r in range(r0, r1 + 1):
        q0 = int(rect[0] // W - r / 2) - 1
        q1 = int(rect[2] // W - r / 2) + 1
        for q in range(q0, q1 + 1):
            x, y = hexgrid.center(q, r)
            if _inside(rect, x, y):
                yield q, r


def _shares(rect, polys_xy, cell=CELL):
    """{hex: {label: share}} from a raster of labelled polygons (label = index + 1)."""
    ras = geo.Raster(rect[0] - hexgrid.R, rect[1] - hexgrid.R, rect[2] + hexgrid.R, rect[3] + hexgrid.R, cell)
    for i, rings in enumerate(polys_xy):
        ras.fill_polygon(rings, i + 1)
    full = hexgrid.AREA_KM2 * 1e6 / (cell * cell)
    counts = defaultdict(lambda: defaultdict(int))
    d, w = ras.data, ras.w
    for row in range(ras.h):
        base = row * w
        yc = ras.y0 + (row + 0.5) * cell
        for col in range(w):
            lab = d[base + col]
            if lab:
                counts[hexgrid.locate(ras.x0 + (col + 0.5) * cell, yc)][lab - 1] += 1
    return {h: {k: n / full for k, n in cs.items()} for h, cs in counts.items()}


def build():
    G = util.read_json(util.interim("_grid"))
    E = util.read_json(util.interim("noaa_etopo"))
    NE = util.read_json(util.interim("ne_50m"))
    us = {(h["q"], h["r"]): h for h in G["hexes"]}
    us_land = {k: h["land"] for k, h in us.items()}

    insets = {k: _rect(G["frames"][k], INSET_PAD) for k in ("hi", "pr") if G["frames"].get(k)}
    conus_rect = _rect(G["frames"]["conus"], CONUS_MARGIN - 90_000)  # frames already carry 90 km
    rects = {"conus": conus_rect, **insets}
    # one outer rectangle so the world reads as one board
    outer = [min(r[0] for r in rects.values()), min(r[1] for r in rects.values()),
             max(r[2] for r in rects.values()), max(r[3] for r in rects.values())]
    rects["conus"] = outer

    # ETOPO samples per hex (sea depth, neighbour relief); each box projected with the region it serves
    box_region = {"wide": "conus", "hi_wide": "hi", "pr_wide": "pr"}
    samples = defaultdict(list)
    for box, rows in E["boxes"].items():
        reg = box_region.get(box)
        if reg is None:
            continue
        A = proj.REGIONS[reg]
        rect = rects[reg]
        for lon, lat, z in rows:
            x, y = A.forward(lon, lat)
            if reg == "conus" and any(_inside(_rect(r, GUTTER), x, y) for r in insets.values()):
                continue
            if _inside(rect, x, y):
                samples[(reg, *hexgrid.locate(x, y))].append(z)

    rows = []
    stats = defaultdict(int)
    for reg, rect in rects.items():
        A = proj.REGIONS[reg]
        lon_wrap = (lambda ring: ring)
        countries = [n for n in NE["countries"] if n["iso"] not in NOT_FOREIGN]
        fpolys, fiso = [], []
        for n in countries:
            rings = [[A.forward(x, y) for x, y in lon_wrap(r)] for r in n["rings"]]
            for poly in _group(rings):
                fpolys.append(poly)
                fiso.append(n["iso"])
        lpolys = []
        for lk in NE["lakes"]:
            rings = [[A.forward(x, y) for x, y in r] for r in lk["rings"]]
            lpolys.extend(_group(rings))
        fsh = _shares(rect, fpolys)
        lsh = _shares(rect, lpolys)

        cells = []
        for q, r in _hexes_in(rect):
            if (q, r) in us:
                continue
            x, y = hexgrid.center(q, r)
            if reg == "conus" and any(_inside(_rect(ir, GUTTER), x, y) for ir in insets.values()):
                continue
            ul = us_land.get((q, r), 0.0)
            by_iso = defaultdict(float)
            for i, s in fsh.get((q, r), {}).items():
                by_iso[fiso[i]] += s
            fs = min(1.0, sum(by_iso.values()))
            ls = min(1.0, sum(lsh.get((q, r), {}).values()))
            zs = samples.get((reg, q, r), [])
            if fs >= FOREIGN_MIN or (fs > 0.05 and fs + ul >= 0.5):
                kind = "foreign"
            else:
                water = max(1e-9, 1.0 - fs - ul)
                kind = "lake" if ls >= 0.5 * water else "sea"
            cells.append([q, r, kind, max(by_iso, key=by_iso.get) if by_iso and kind == "foreign" else None, zs])

        land = set(us) | {(c[0], c[1]) for c in cells if c[2] == "foreign"}
        for q, r, kind, iso, zs in cells:
            depth = elev = relief = None
            rc, snow = None, False
            if zs:
                mean = sum(zs) / len(zs)
                if kind == "foreign":
                    land_z = [z for z in zs if z > 0] or zs
                    elev = round(sum(land_z) / len(land_z))
                    relief = max(land_z) - min(land_z)
                    _, rc, _, snow = terrain.classify(None, elev, relief, max(land_z), "conus")
                else:
                    depth = round(mean)
            if kind == "sea":
                near_land = any(nb in land for nb in hexgrid.neighbors(q, r))
                if near_land or depth is None or depth > LAKE_SHELF_M:
                    kind = "coast"
                elif depth < DEEP_M:
                    kind = "deep"
                else:
                    kind = "ocean"
            stats[f"{reg}:{kind}"] += 1
            rows.append([q, r, reg, kind, iso, depth, elev, rc, int(bool(snow))])

    util.write_json(util.web("surround"), {
        "fields": ["q", "r", "region", "kind", "iso", "depth", "elev", "relief_class", "snowcap"],
        "rows": rows,
        "rects": {k: [round(v) for v in r] for k, r in rects.items()},
    })
    util.write_json(util.interim("_world"), {"rects": rects, "rules": rules(), "stats": dict(stats)})


def _group(rings):
    """Rings (lon/lat order preserved) grouped into polygons by orientation, as in grid.geo_group."""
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
