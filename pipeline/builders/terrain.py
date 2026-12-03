"""Builder: per-hex elevation, land cover shares, rivers/lakes and the terrain classification rules."""
from collections import defaultdict

from ..core import geo, hexgrid, proj, util

NAME = "terrain"
INPUTS = ["interim:_grid", "interim:noaa_etopo", "interim:mrlc_nlcd", "web:geo"]
OUTPUTS = ["interim:_terrain"]

LC_GROUPS = {
    "forest": (41, 42, 43), "crop": (82,), "pasture": (81,), "grass": (71,), "tundra": (51, 72, 73, 74),
    "shrub": (52,), "wetland": (90, 95), "developed": (21, 22, 23, 24), "barren": (31,), "water": (11,), "ice": (12,),
}
CODE_GROUP = {c: g for g, cs in LC_GROUPS.items() for c in cs}

RULES = {
    "relief_mountains_m": {"value": 900, "desc": "Mountains: elevation range inside the hex (ETOPO1 samples, ~7 km apart) of at least 900 m."},
    "relief_hills_m": {"value": 300, "desc": "Hills: elevation range of at least 300 m (and below the mountain threshold)."},
    "snowcap_m": {"value": {"conus": 3000, "ak": 1500, "hi": 3500, "pr": 9999}, "desc": "Mountain hexes whose highest sample exceeds this elevation are drawn with snow caps."},
    "snow_ice_share": {"value": 0.25, "desc": "Snow terrain: perennial ice/snow (NLCD 12) covers at least 25% of classified pixels."},
    "tundra_share": {"value": 0.35, "desc": "Tundra: Alaska dwarf scrub, sedge, lichen and moss (NLCD 51, 72–74) cover at least 35%."},
    "desert_share": {"value": 0.5, "desc": "Desert: shrub/scrub plus barren land (NLCD 52, 31) cover at least 50%."},
    "plains_share": {"value": 0.3, "desc": "Plains (dry grass/steppe): grassland (71) at least 30%, or shrub+barren at least 30%."},
    "suburb_share": {"value": 0.18, "desc": "Suburb feature: developed land (NLCD 21–24) at least 18%."},
    "wetland_share": {"value": 0.25, "desc": "Wetland feature: woody + emergent wetlands (90, 95) at least 25%."},
    "forest_share": {"value": 0.4, "desc": "Forest feature: deciduous, evergreen and mixed forest (41–43) at least 40%."},
    "farm_share": {"value": 0.35, "desc": "Farmland feature: cultivated crops + pasture/hay (82, 81) at least 35%."},
}


def _v(name):
    return RULES[name]["value"]


def classify(lc, elev_mean, relief, elev_max, region):
    """Return (terrain, relief_class, feature, snowcap). lc = group shares or None."""
    if relief is None:
        rc = "flat"
    elif relief >= _v("relief_mountains_m"):
        rc = "mountains"
    elif relief >= _v("relief_hills_m"):
        rc = "hills"
    else:
        rc = "flat"
    snowcap = bool(rc == "mountains" and elev_max is not None and elev_max >= _v("snowcap_m").get(region, 9999))
    if lc is None:
        return ("tundra" if region == "ak" else "grassland"), rc, None, snowcap
    g = lambda k: lc.get(k) or 0.0
    if g("ice") >= _v("snow_ice_share"):
        t = "snow"
    elif region == "ak" and g("tundra") >= _v("tundra_share"):
        t = "tundra"
    elif g("shrub") + g("barren") >= _v("desert_share"):
        t = "desert"
    elif g("grass") >= _v("plains_share") or g("shrub") + g("barren") >= _v("plains_share"):
        t = "plains"
    else:
        t = "grassland"
    if g("developed") >= _v("suburb_share"):
        f = "suburb"
    elif g("wetland") >= _v("wetland_share"):
        f = "wetland"
    elif g("forest") >= _v("forest_share"):
        f = "forest"
    elif g("crop") + g("pasture") >= _v("farm_share"):
        f = "farm"
    else:
        f = None
    return t, rc, f, snowcap


def _nlcd_counts(N, keys):
    counts = defaultdict(lambda: defaultdict(int))
    for k, ras in N["rasters"].items():
        x0, y0, x1, y1 = ras["bbox"]
        W, H = ras["width"], ras["height"]
        dx, dy = (x1 - x0) / W, (y1 - y0) / H
        if ras["srs"] == "EPSG:5070":
            A = proj.REGIONS["conus"]
            to_plane = lambda x, y: (x + A.dx, y + A.dy)
        elif ras["srs"] == "EPSG:3338":
            A = proj.REGIONS["ak"]
            to_plane = lambda x, y, A=A: (x + A.dx, y + A.dy)
        else:
            reg = k
            A = proj.REGIONS[reg]
            to_plane = lambda x, y, A=A: A.forward(x, y)
        for row, runs in enumerate(ras["rle_rows"]):
            y = y1 - (row + 0.5) * dy
            col = 0
            for i in range(0, len(runs), 2):
                code, n = runs[i], runs[i + 1]
                if code:
                    grp = CODE_GROUP.get(code)
                    if grp:
                        for c in range(col, col + n):
                            px, py = to_plane(x0 + (c + 0.5) * dx, y)
                            h = hexgrid.locate(px, py)
                            if h in keys:
                                counts[h][grp] += 1
                col += n
    return counts


def build():
    G = util.read_json(util.interim("_grid"))
    E = util.read_json(util.interim("noaa_etopo"))
    N = util.read_json(util.interim("mrlc_nlcd"))
    GEO = util.read_json(util.web("geo"))
    keys = {(h["q"], h["r"]): h for h in G["hexes"]}

    # elevation samples
    el = defaultdict(list)
    for box, rows in E["boxes"].items():
        for lon, lat, z in rows:
            reg = proj.region_of_point(lon, lat)
            if reg is None:
                continue
            x, y = proj.REGIONS[reg].forward(lon, lat)
            h = hexgrid.locate(x, y)
            if h in keys:
                el[h].append(z)

    lc_counts = _nlcd_counts(N, keys)

    # rivers: sample every ~4 km along projected NE lines
    river = set()
    unit = 100
    for rv in GEO["rivers"]:
        for ln in rv["lines"]:
            pts = [(ln[i] * unit, ln[i + 1] * unit) for i in range(0, len(ln), 2)]
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                L = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
                n = max(1, int(L / 4000))
                for k in range(n + 1):
                    h = hexgrid.locate(ax + (bx - ax) * k / n, ay + (by - ay) * k / n)
                    if h in keys:
                        river.add(h)
    # lakes: raster at 5 km
    lake_share = defaultdict(int)
    if GEO["lakes"]:
        xs = [p for lk in GEO["lakes"] for poly in lk["polys"] for p in poly[0][0::2]]
        ys = [p for lk in GEO["lakes"] for poly in lk["polys"] for p in poly[0][1::2]]
        ras = geo.Raster(min(xs) * unit - 5000, min(ys) * unit - 5000, max(xs) * unit + 5000, max(ys) * unit + 5000, 5000)
        for lk in GEO["lakes"]:
            for poly in lk["polys"]:
                rings = [[(r[i] * unit, r[i + 1] * unit) for i in range(0, len(r), 2)] for r in poly]
                ras.fill_polygon(rings, 1)
        for row in range(ras.h):
            for col in range(ras.w):
                if ras.data[row * ras.w + col]:
                    h = hexgrid.locate(*ras.cell_center(col, row))
                    if h in keys:
                        lake_share[h] += 1
    full5 = hexgrid.AREA_KM2 / 25.0

    out = {}
    for (q, r), h in keys.items():
        zs = el.get((q, r), [])
        land_z = [z for z in zs if z > -10] or zs
        if land_z:
            mean = round(sum(land_z) / len(land_z))
            zmax, zmin = max(land_z), min(land_z)
            relief = zmax - zmin
        else:
            mean = zmax = relief = None
        c = lc_counts.get((q, r))
        tot = sum(c.values()) if c else 0
        lc = {g: round(c.get(g, 0) / tot, 3) for g in LC_GROUPS} if tot >= 20 else None
        t, rc, f, snow = classify(lc, mean, relief, zmax, h["region"])
        out[f"{q},{r}"] = {"elev": mean, "elev_max": zmax, "relief": relief, "terrain": t, "relief_class": rc,
                           "feature": f, "snowcap": int(snow), "lc": lc,
                           "river": int((q, r) in river),
                           "lake": int(lake_share.get((q, r), 0) / full5 >= 0.08)}
    stats = defaultdict(int)
    for v in out.values():
        stats[v["terrain"]] += 1
        stats["relief:" + v["relief_class"]] += 1
        stats["feature:" + str(v["feature"])] += 1
        if v["lc"] is None:
            stats["no_nlcd"] += 1
        if v["elev"] is None:
            stats["no_elev"] += 1
    util.write_json(util.interim("_terrain"), {"hexes": out, "rules": RULES, "lc_groups": {k: list(v) for k, v in LC_GROUPS.items()},
                                               "stats": dict(stats)})
