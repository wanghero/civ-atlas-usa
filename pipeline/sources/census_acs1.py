"""American Community Survey 1-year (2024), table-based summary files: nation, states, metro/micro areas.

Used for city citizens (occupation, age, commute, education, birthplace), industry mix (C24030),
incomes, rents, home values and unemployment. Areas under 65,000 people are not published in the
1-year file; those cities fall back to census_acs5.
"""
from ..core import cache, util
from ._acs_common import _load, _metro_profile

META = {
    "id": "census_acs1", "order": 6,
    "title": "American Community Survey 2024 1-year estimates, table-based summary files",
    "publisher": "U.S. Census Bureau", "year": 2024,
    "use": "全国/州/都会区：市民构成（职业 C24010、年龄 B01001/B01002、通勤 B08301、学历 B15003、出生地 B05002）、分行业就业 C24030、收入、房租、房价、失业",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://www.census.gov/programs-surveys/acs/data/summary-file.html",
}
B1 = "https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/1YRData/acsdt1y2024-{t}.dat"
T1 = ["b01003", "b01002", "b01001", "b19013", "b25064", "b25077", "b23025", "c24030", "c24010", "b08301", "b15003", "b05002"]


def fetch():
    for t in T1:
        cache.download(META["id"], B1.format(t=t), f"acsdt1y2024-{t}.dat", validate=cache.not_html)


def process():
    t1 = {t: _load(META["id"], f"acsdt1y2024-{t}.dat") for t in T1}
    metros, states1, nation = {}, {}, None
    for g in t1["c24010"]:
        if g.startswith("310M"):
            p = _metro_profile(t1, g)
            if p:
                metros[g.split("US", 1)[1]] = p
        elif g.startswith("0400000US"):
            states1[g[9:]] = _metro_profile(t1, g)
        elif g == "0100000US":
            nation = _metro_profile(t1, g)
    util.write_json(util.interim(META["id"]), {"vintage": "2024", "metros": metros, "states": states1, "nation": nation})
