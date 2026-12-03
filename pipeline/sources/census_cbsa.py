"""OMB/Census CBSA delineation files: county membership and principal cities of each metro/micro area."""
from ..core import cache, util, xlsx

META = {
    "id": "census_cbsa", "order": 3,
    "title": "Core Based Statistical Area Delineation Files (July 2023, Lists 1 and 2)",
    "publisher": "U.S. Census Bureau / Office of Management and Budget", "year": 2023,
    "use": "都会区成员县（城市领土）与主要城市",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://www.census.gov/geographies/reference-files/time-series/demo/metro-micro/delineation-files.html",
}
BASE = "https://www2.census.gov/programs-surveys/metro-micro/geographies/reference-files/2023/delineation-files/"


def fetch():
    cache.download(META["id"], BASE + "list1_2023.xlsx", "list1_2023.xlsx")
    cache.download(META["id"], BASE + "list2_2023.xlsx", "list2_2023.xlsx")


def process():
    d = cache.source_dir(META["id"])
    recs = xlsx.records(xlsx.read_rows(d / "list1_2023.xlsx"), must_have=("CBSA Code", "CBSA Title"))
    members = []
    for r in recs:
        if not r.get("CBSA Code") or not r.get("FIPS State Code"):
            continue
        members.append({
            "cbsa": str(r["CBSA Code"]).strip(), "title": r["CBSA Title"],
            "kind": r["Metropolitan/Micropolitan Statistical Area"],
            "csa": (str(r.get("CSA Code")).strip() if r.get("CSA Code") else None), "csa_title": r.get("CSA Title"),
            "county": f"{int(r['FIPS State Code']):02d}{int(r['FIPS County Code']):03d}",
            "central": r.get("Central/Outlying County"),
        })
    recs2 = xlsx.records(xlsx.read_rows(d / "list2_2023.xlsx"), must_have=("CBSA Code", "Principal City Name"))
    principal = [{"cbsa": str(r["CBSA Code"]).strip(), "city": r["Principal City Name"],
                  "place": f"{int(r['FIPS State Code']):02d}{int(r['FIPS Place Code']):05d}"}
                 for r in recs2 if r.get("CBSA Code") and r.get("FIPS Place Code")]
    util.write_json(util.interim(META["id"]), {"members": members, "principal_cities": principal})
