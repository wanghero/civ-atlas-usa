"""NCES IPEDS institutional directory (HD2024) and 12-month enrollment (EFFY2024)."""
from ..core import cache, util

META = {
    "id": "nces_ipeds", "order": 80,
    "title": "IPEDS Institutional Characteristics HD2024 and 12-Month Enrollment EFFY2024",
    "publisher": "U.S. Department of Education, National Center for Education Statistics", "year": 2024,
    "use": "大学位置、类型（Carnegie）、12 个月注册人数；与 HERD 关联",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://nces.ed.gov/ipeds/datacenter/DataFiles.aspx",
}
BASE = "https://nces.ed.gov/ipeds/datacenter/data/"


def fetch():
    cache.download(META["id"], BASE + "HD2024.zip", "HD2024.zip", validate=cache.not_html)
    cache.download(META["id"], BASE + "EFFY2024.zip", "EFFY2024.zip", validate=cache.not_html)


def process():
    d = cache.source_dir(META["id"])
    hd = util.read_csv_text(util.zip_member_text(d / "HD2024.zip", ".csv", encoding="latin-1"))
    effy = util.read_csv_text(util.zip_member_text(d / "EFFY2024.zip", ".csv", encoding="latin-1"))
    enroll = {}
    for r in effy:
        r = {k.replace("\ufeff", "").replace("ï»¿", "").strip().upper(): v for k, v in r.items()}
        # EFFYLEV 1 = all students total
        if r.get("EFFYALEV") in ("1",) or (r.get("EFFYLEV") == "1" and "EFFYALEV" not in r):
            enroll[r["UNITID"]] = util.num(r.get("EFYTOTLT"))
    out = []
    for r in hd:
        r = {k.replace("\ufeff", "").replace("ï»¿", "").strip().upper(): v for k, v in r.items()}
        lat, lon = util.num(r.get("LATITUDE")), util.num(r.get("LONGITUD"))
        if lat is None or lon is None:
            continue
        out.append({"unitid": r["UNITID"], "name": r.get("INSTNM"), "city": r.get("CITY"), "state": r.get("STABBR"),
                    "county_fips": (r.get("COUNTYCD") or "").zfill(5) if r.get("COUNTYCD") not in (None, "", "-2") else None,
                    "carnegie": util.num(r.get("C21BASIC")), "control": util.num(r.get("CONTROL")),
                    "level": util.num(r.get("ICLEVEL")), "enrollment_12m": enroll.get(r["UNITID"]),
                    "lon": lon, "lat": lat})
    util.write_json(util.interim(META["id"]), {"year": 2024, "institutions": out})
