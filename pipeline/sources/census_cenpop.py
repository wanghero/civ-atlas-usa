"""2020 Census tract centers of population: places population on the hex grid."""
from ..core import cache, util

META = {
    "id": "census_cenpop", "order": 4,
    "title": "2020 Centers of Population by Census Tract",
    "publisher": "U.S. Census Bureau", "year": 2020,
    "use": "把县级人口、就业、GDP 按人口分布分配到六边形（约 8.5 万个普查区）",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://www.census.gov/geographies/reference-files/time-series/geo/centers-population.html",
}
URL = "https://www2.census.gov/geo/docs/reference/cenpop2020/tract/CenPop2020_Mean_TR.txt"


def fetch():
    cache.download(META["id"], URL, validate=cache.not_html)


def process():
    rows = util.read_csv(cache.source_dir(META["id"]) / "CenPop2020_Mean_TR.txt")
    out = []
    for r in rows:
        out.append([f"{r['STATEFP']}{r['COUNTYFP']}", int(r["POPULATION"]),
                    round(float(r["LONGITUDE"]), 5), round(float(r["LATITUDE"]), 5)])
    util.write_json(util.interim(META["id"]), {"fields": ["county", "pop2020", "lon", "lat"], "rows": out})
