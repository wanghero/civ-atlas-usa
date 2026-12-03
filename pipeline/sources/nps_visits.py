"""NPS Visitor Use Statistics (IRMA Stats REST service): annual recreation visits per park unit."""
import json

from ..core import cache, util

META = {
    "id": "nps_visits", "order": 71,
    "title": "NPS Visitor Use Statistics — monthly recreation visits, calendar year 2025",
    "publisher": "National Park Service, Visitor Use Statistics Office (IRMA)", "year": 2025,
    "use": "奇观：访问量最高的国家公园",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://irma.nps.gov/Stats/",
}
API = "https://irmaservices.nps.gov/v3/rest/stats/visitation?unitCodes={codes}&startYear=2025&endYear=2025&format=json"
YEAR = 2025


def fetch():
    units = util.read_json(util.interim("nps_units"))["units"] if util.interim("nps_units").exists() else None
    if units is None:
        from . import nps_units
        nps_units.fetch()
        nps_units.process()
        units = util.read_json(util.interim("nps_units"))["units"]
    codes = sorted({u["code"] for u in units if u.get("code")})
    for i in range(0, len(codes), 40):
        chunk = codes[i:i + 40]
        cache.download(META["id"], API.format(codes=",".join(chunk)), f"visits_{i // 40:03d}.json",
                       validate=lambda b: json.loads(b))


def process():
    totals = {}
    for p in sorted(cache.source_dir(META["id"]).glob("visits_*.json")):
        for r in json.loads(p.read_text()):
            if r.get("Year") != YEAR:
                continue
            t = totals.setdefault(r["UnitCode"], {"code": r["UnitCode"], "name": r.get("UnitName"), "visits": 0, "months": 0})
            v = r.get("RecreationVisitors")
            if v is not None:
                t["visits"] += v
                t["months"] += 1
    for t in totals.values():
        if t["months"] == 0:
            t["visits"] = None
    util.write_json(util.interim(META["id"]), {"year": YEAR, "units": list(totals.values())})
