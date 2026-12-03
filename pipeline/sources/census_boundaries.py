"""Census cartographic boundary files (1:20,000,000): states and counties."""
from ..core import cache, shp, util

META = {
    "id": "census_boundaries", "order": 1,
    "title": "Cartographic Boundary Files 2025 — States and Counties, 1:20,000,000",
    "publisher": "U.S. Census Bureau", "year": 2025,
    "use": "州界、县界、海岸线（陆地掩膜）、县级透镜的多边形",
    "license": "Public domain (U.S. Government work, 17 U.S.C. §105)",
    "homepage": "https://www.census.gov/geographies/mapping-files/time-series/geo/cartographic-boundary.html",
}
BASE = "https://www2.census.gov/geo/tiger/GENZ2025/shp/"
FILES = {"states": "cb_2025_us_state_20m.zip", "counties": "cb_2025_us_county_20m.zip"}


def fetch():
    for f in FILES.values():
        cache.download(META["id"], BASE + f, f, validate=cache.not_html)


def _rings(geom):
    return [[(round(x, 5), round(y, 5)) for x, y in ring] for ring in geom["parts"]]


def process():
    d = cache.source_dir(META["id"])
    states = []
    for a, g in shp.read(d / FILES["states"]):
        states.append({"statefp": a["STATEFP"], "abbr": a["STUSPS"], "name": a["NAME"],
                       "aland": a["ALAND"], "awater": a["AWATER"], "rings": _rings(g)})
    counties = []
    for a, g in shp.read(d / FILES["counties"]):
        counties.append({"geoid": a["GEOID"], "statefp": a["STATEFP"], "name": a["NAME"],
                         "namelsad": a.get("NAMELSAD"), "state_abbr": a.get("STUSPS"),
                         "aland": a["ALAND"], "awater": a["AWATER"], "rings": _rings(g)})
    util.write_json(util.interim(META["id"]), {"states": states, "counties": counties})
