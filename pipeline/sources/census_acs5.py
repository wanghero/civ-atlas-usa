"""American Community Survey 5-year (2020–2024), table-based summary files: states, counties, CBSAs.

The Census API now requires a key, so we read the official bulk table-based summary files on
www2.census.gov. Each 5-year table file holds every tract and block group (up to 250 MB); we only
need states, counties and CBSAs, so we fetch just those byte ranges with HTTP Range requests located
by binary search on the sorted GEO_ID column (see core/net.py). The manifest records each extract.
"""
from ..core import cache, net, util
from ._acs_common import _county_metrics, _load, _metro_profile

META = {
    "id": "census_acs5", "order": 7,
    "title": "American Community Survey 2020–2024 5-year estimates, table-based summary files (state, county and CBSA rows)",
    "publisher": "U.S. Census Bureau", "year": 2024,
    "use": "县级透镜：收入、房价、房租、学历、年龄、贫困、宽带、通勤、住房自有率、医保、退伍军人、现役军人、外国出生；小都会区的市民构成",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://www.census.gov/programs-surveys/acs/data/summary-file.html",
}
B5 = "https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/acsdt5y2024-{t}.dat"
SHELLS = "https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/documentation/ACS20245YR_Table_Shells.txt"
T5 = ["b01003", "b01002", "b19013", "b25064", "b25077", "b15003", "b17001", "b28002", "b08013", "b08303",
      "b08301", "b25003", "b27010", "b21001", "b23025", "b05002"]
T5M = ["b01003", "b01002", "b01001", "b19013", "b25064", "b25077", "b23025", "c24030", "c24010", "b08301",
       "b15003", "b05002"]


def fetch():
    sid = META["id"]
    cache.download(sid, SHELLS, "table_shells_5yr.txt")
    for t in T5:
        name = f"acsdt5y2024-{t}_state_county.dat"
        if not cache.is_cached(sid, name):
            url = B5.format(t=t)
            cache.save_bytes(sid, name, net.sorted_prefix_extract(url, ["0400000US", "0500000US"]), url,
                             note="HTTP Range extract: header + rows whose GEO_ID starts with 0400000US (states) or 0500000US (counties)")
    for t in T5M:
        name = f"acsdt5y2024-{t}_cbsa.dat"
        if not cache.is_cached(sid, name):
            url = B5.format(t=t)
            cache.save_bytes(sid, name, net.sorted_prefix_extract(url, ["310M700US"]), url,
                             note="HTTP Range extract: header + rows whose GEO_ID starts with 310M700US (CBSAs)")


def process():
    sid = META["id"]
    t5 = {t: _load(sid, f"acsdt5y2024-{t}_state_county.dat") for t in T5}
    counties, states5 = {}, {}
    for g in t5["b01003"]:
        if g.startswith("0500000US"):
            counties[g[9:]] = _county_metrics(t5, g)
        elif g.startswith("0400000US"):
            states5[g[9:]] = _county_metrics(t5, g)
    t5m = {t: _load(sid, f"acsdt5y2024-{t}_cbsa.dat") for t in T5M}
    metros5 = {}
    for g in t5m["c24010"]:
        p = _metro_profile(t5m, g)
        if p:
            metros5[g.split("US", 1)[1]] = p
    util.write_json(util.interim(sid), {"vintage": "2020-2024", "counties": counties, "states": states5, "metros": metros5})
