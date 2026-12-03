"""OpenFEMA Disaster Declarations Summaries (v2): county-level declarations since 2000, pandemic excluded."""
import json
import urllib.parse

from ..core import cache, util

META = {
    "id": "fema_declarations", "order": 90,
    "title": "OpenFEMA Disaster Declarations Summaries v2 (2000-01-01 to present)",
    "publisher": "Federal Emergency Management Agency", "year": 2026,
    "use": "灾害透镜：县级联邦灾害声明次数（按事件去重，剔除 COVID-19 / Biological）",
    "license": "Public domain (U.S. Government work); FEMA asks users not to imply endorsement",
    "homepage": "https://www.fema.gov/openfema-data-page/disaster-declarations-summaries-v2",
}
API = "https://www.fema.gov/api/open/v2/DisasterDeclarationsSummaries"
FIELDS = "disasterNumber,declarationDate,incidentType,declarationType,fipsStateCode,fipsCountyCode,state,designatedArea"


def fetch():
    skip = 0
    i = 0
    while True:
        q = {"$filter": "declarationDate ge '2000-01-01T00:00:00.000Z'", "$select": FIELDS,
             "$orderby": "id", "$top": "10000", "$skip": str(skip), "$format": "json"}
        p = cache.download(META["id"], API + "?" + urllib.parse.urlencode(q), f"decl_{i:03d}.json",
                           validate=lambda b: json.loads(b))
        n = len(json.loads(p.read_text()).get("DisasterDeclarationsSummaries", []))
        if n < 10000:
            break
        skip += n
        i += 1


def process():
    counties = {}
    by_type = {}
    for p in sorted(cache.source_dir(META["id"]).glob("decl_*.json")):
        for r in json.loads(p.read_text())["DisasterDeclarationsSummaries"]:
            if r.get("incidentType") in ("Biological",):
                continue
            st, co = r.get("fipsStateCode"), r.get("fipsCountyCode")
            if not st or co in (None, "000"):
                continue  # statewide declarations are not attributed to counties
            fips = f"{int(st):02d}{int(co):03d}"
            c = counties.setdefault(fips, {"events": set(), "types": {}})
            if r["disasterNumber"] in c["events"]:
                continue
            c["events"].add(r["disasterNumber"])
            t = r.get("incidentType") or "Other"
            c["types"][t] = c["types"].get(t, 0) + 1
            by_type[t] = by_type.get(t, 0) + 1
    out = {f: {"declarations": len(c["events"]), "types": c["types"],
               "top_type": max(c["types"], key=c["types"].get)} for f, c in counties.items()}
    util.write_json(util.interim(META["id"]), {"since": "2000-01-01", "counties": out, "national_by_type": by_type})
