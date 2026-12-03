"""Natural Earth 1:50m: neighbouring countries, lakes, rivers."""
from ..core import cache, shp, util

META = {
    "id": "ne_50m", "order": 32,
    "title": "Natural Earth 1:50m — admin-0 countries, lakes, rivers & lake centerlines",
    "publisher": "Natural Earth (public domain map data, NACIS)", "year": 2023,
    "use": "邻国轮廓、湖泊、河流",
    "license": "Public domain (Natural Earth terms of use)",
    "homepage": "https://www.naturalearthdata.com/",
    "official": False,
}
BASE = "https://naciscdn.org/naturalearth/"
FILES = {
    "countries": "50m/cultural/ne_50m_admin_0_countries.zip",
    "lakes": "50m/physical/ne_50m_lakes.zip",
    "rivers": "50m/physical/ne_50m_rivers_lake_centerlines.zip",
}
# bounding box of everything we draw (covers AK incl. Aleutians, HI, PR)
BBOX = (-180, 15, -60, 73)


def fetch():
    for path in FILES.values():
        cache.download(META["id"], BASE + path, path.split("/")[-1], validate=cache.not_html)


def _inside(parts):
    for ring in parts:
        for x, y in ring:
            if (BBOX[0] <= x <= BBOX[2] and BBOX[1] <= y <= BBOX[3]) or (x > 170 and y > 50):
                return True
    return False


def _r(parts, nd=4):
    return [[(round(x, nd), round(y, nd)) for x, y in ring] for ring in parts]


def process():
    d = cache.source_dir(META["id"])
    out = {"countries": [], "lakes": [], "rivers": []}
    for a, g in shp.read(d / "ne_50m_admin_0_countries.zip", encoding="utf-8"):
        if a.get("ADM0_A3") in ("CAN", "MEX", "CUB", "BHS", "RUS", "DOM", "HTI", "JAM", "GTM", "BLZ") and g:
            out["countries"].append({"iso": a["ADM0_A3"], "name": a["NAME"], "rings": _r(g["parts"], 3)})
    for a, g in shp.read(d / "ne_50m_lakes.zip", encoding="utf-8"):
        if g and _inside(g["parts"]):
            out["lakes"].append({"name": a.get("name"), "rings": _r(g["parts"])})
    for a, g in shp.read(d / "ne_50m_rivers_lake_centerlines.zip", encoding="utf-8"):
        if g and _inside(g["parts"]):
            out["rivers"].append({"name": a.get("name"), "rank": a.get("scalerank"), "lines": _r(g["parts"])})
    util.write_json(util.interim(META["id"]), out)
