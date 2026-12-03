"""DMDC: military and DoD civilian personnel by duty state and service (as of Sept 30, 2026)."""
from ..core import cache, util, xlsx

META = {
    "id": "dmdc_personnel", "order": 61,
    "title": "Number of Military and DoD Appropriated Fund Civilian Personnel by Duty Location and Service (Sep 2026)",
    "publisher": "Defense Manpower Data Center (DMDC)", "year": 2026,
    "use": "军事顾问：分州分军种现役、国民警卫队/预备役、文职人数",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://dwp.dmdc.osd.mil/dwp/app/dod-data-reports/workforce-reports",
}
URL = "https://dwp.dmdc.osd.mil/dwp/api/download?fileName=DMDC_Website_Location_Report_2609.xlsx&groupName=milRegionCountry"
ACTIVE = ["Army", "Navy", "Marine Corps", "Air Force", "Space Force", "Coast Guard"]


def fetch():
    cache.download(META["id"], URL, "DMDC_Website_Location_Report_2609.xlsx", validate=cache.not_html)


def process():
    rows = xlsx.read_rows(cache.source_dir(META["id"]) / "DMDC_Website_Location_Report_2609.xlsx", 0)
    out = {}
    for r in rows:
        if len(r) < 18 or r[0] not in ("UNITED STATES", None) or not isinstance(r[1], str):
            continue
        if not isinstance(r[2], (int, float)):
            continue
        name = r[1].strip().title()
        active = {k: util.num(r[2 + i]) for i, k in enumerate(ACTIVE)}
        out[name] = {"active": active, "active_total": util.num(r[8]), "guard_reserve_total": util.num(r[16]),
                     "civilian_total": util.num(r[22]) if len(r) > 22 else None,
                     "total": util.num(r[23]) if len(r) > 23 else None}
    util.write_json(util.interim(META["id"]), {"as_of": "2026-09-30", "states": out})
