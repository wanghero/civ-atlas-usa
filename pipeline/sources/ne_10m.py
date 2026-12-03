"""Natural Earth 1:10m roads and railroads — drawn as map art only, never used in statistics."""
from ..core import cache, shp, util
from .ne_50m import _inside, _r

META = {
    "id": "ne_10m", "order": 33,
    "title": "Natural Earth 1:10m — roads and railroads",
    "publisher": "Natural Earth (public domain map data, NACIS)", "year": 2023,
    "use": "公路与铁路线条（仅作地图美术，不参与统计）",
    "license": "Public domain (Natural Earth terms of use)",
    "homepage": "https://www.naturalearthdata.com/",
    "official": False,
}
BASE = "https://naciscdn.org/naturalearth/10m/cultural/"


def fetch():
    for f in ("ne_10m_roads.zip", "ne_10m_railroads.zip"):
        cache.download(META["id"], BASE + f, f, validate=cache.not_html)


def process():
    d = cache.source_dir(META["id"])
    out = {"roads": [], "rail": []}
    for a, g in shp.read(d / "ne_10m_roads.zip", encoding="utf-8"):
        if g and a.get("sov_a3") == "USA" and a.get("type") in ("Major Highway", "Secondary Highway"):
            out["roads"].append({"type": a.get("type"), "name": a.get("name"), "lines": _r(g["parts"], 3)})
    for a, g in shp.read(d / "ne_10m_railroads.zip", encoding="utf-8"):
        if g and _inside(g["parts"]):
            out["rail"].append({"lines": _r(g["parts"], 3)})
    util.write_json(util.interim(META["id"]), out)
