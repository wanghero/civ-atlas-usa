"""Census Gazetteer files: names, land area and internal points of CBSAs, counties and places."""
from ..core import cache, util

META = {
    "id": "census_gazetteer", "order": 2,
    "title": "2025 Gazetteer Files — CBSAs, Counties, Places",
    "publisher": "U.S. Census Bureau", "year": 2025,
    "use": "都会区/县/城市的名称、陆地面积和内点坐标（城市定位、搜索）",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://www.census.gov/geographies/reference-files/time-series/geo/gazetteer-files.html",
}
BASE = "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2025_Gazetteer/"
FILES = {"cbsa": "2025_Gaz_cbsa_national.zip", "counties": "2025_Gaz_counties_national.zip",
         "places": "2025_Gaz_place_national.zip"}


def fetch():
    for f in FILES.values():
        cache.download(META["id"], BASE + f, f, validate=cache.not_html)


def _read(fname):
    txt = util.zip_member_text(cache.source_dir(META["id"]) / fname, ".txt", encoding="latin-1")
    # 2024 files were tab-separated; the 2025 release switched to "|"
    delim = "|" if "|" in txt.split("\n", 1)[0] else "\t"
    rows = util.read_csv_text(txt, delimiter=delim)
    return [{k.strip(): (v.strip() if isinstance(v, str) else v) for k, v in r.items()} for r in rows]


def process():
    out = {}
    out["cbsa"] = [{"cbsa": r["GEOID"], "name": r["NAME"], "type": r.get("CBSA_TYPE"),
                    "aland_sqmi": util.num(r["ALAND_SQMI"]), "lat": util.num(r["INTPTLAT"]),
                    "lon": util.num(r["INTPTLONG"])} for r in _read(FILES["cbsa"])]
    out["counties"] = [{"geoid": r["GEOID"], "usps": r["USPS"], "name": r["NAME"],
                        "aland_sqmi": util.num(r["ALAND_SQMI"]), "lat": util.num(r["INTPTLAT"]),
                        "lon": util.num(r["INTPTLONG"])} for r in _read(FILES["counties"])]
    out["places"] = [{"geoid": r["GEOID"], "usps": r["USPS"], "name": r["NAME"],
                      "lat": util.num(r["INTPTLAT"]), "lon": util.num(r["INTPTLONG"]),
                      "aland_sqmi": util.num(r["ALAND_SQMI"])} for r in _read(FILES["places"])]
    util.write_json(util.interim(META["id"]), out)
