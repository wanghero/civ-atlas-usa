"""FAA passenger boardings (enplanements) and all-cargo landed weight, CY2025, with NASR airport coordinates (BTS NTAD)."""
import json

from ..core import cache, net, util, xlsx

META = {
    "id": "faa_airports", "order": 51,
    "title": "CY2025 Commercial Service Enplanements and All-Cargo Data; NASR airport locations (NTAD Aviation Facilities)",
    "publisher": "Federal Aviation Administration (via BTS NTAD for coordinates)", "year": 2025,
    "use": "地块设施：机场（按旅客登机量分级）、航空港城区",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://www.faa.gov/airports/planning_capacity/passenger_allcargo_stats/passenger",
}
B = "https://www.faa.gov/airports/planning_capacity/passenger_allcargo_stats/passenger/"
ENPL = B + "arp-cy2025-commercial-service-enplanements.xlsx"
CARGO = B + "arp-CY2025-all-cargo-airports.xlsx"
NASR = "https://services.arcgis.com/xOi1kZaI0eWDREZv/arcgis/rest/services/NTAD_Aviation_Facilities/FeatureServer/0"


def fetch():
    cache.download(META["id"], ENPL, "cy2025_enplanements.xlsx", validate=cache.not_html)
    cache.download(META["id"], CARGO, "cy2025_all_cargo.xlsx", validate=cache.not_html)
    net.arcgis_query_all(META["id"], NASR, "nasr", where="SITE_TYPE_CODE='A'",
                         out_fields="ARPT_ID,ICAO_ID,ARPT_NAME,STATE_CODE,LAT_DECIMAL,LONG_DECIMAL,FACILITY_USE_CODE",
                         geometry=False)


def process():
    d = cache.source_dir(META["id"])
    loc = {}
    for p in sorted(d.glob("nasr_p*.json")):
        for f in json.loads(p.read_text())["features"]:
            a = f["properties"]
            loc[a["ARPT_ID"]] = (util.num(a.get("LONG_DECIMAL")), util.num(a.get("LAT_DECIMAL")))
    enpl = xlsx.records(xlsx.read_rows(d / "cy2025_enplanements.xlsx", 0), must_have=("Locid",))
    cargo_rows = xlsx.read_rows(d / "cy2025_all_cargo.xlsx", 0)
    cargo = {}
    try:
        crecs = xlsx.records(cargo_rows, must_have=("Locid",))
        wcol = next(k for k in crecs[0] if "landed" in k.lower() or "weight" in k.lower() or "cy 25" in k.lower())
        for r in crecs:
            cargo[str(r["Locid"]).strip()] = util.num(r.get(wcol))
    except (ValueError, StopIteration, IndexError):
        pass
    out = []
    missing = []
    for r in enpl:
        lid = str(r.get("Locid") or "").strip()
        if not lid:
            continue
        lon, lat = loc.get(lid, (None, None))
        if lon is None:
            missing.append(lid)
        out.append({"locid": lid, "name": r.get("Airport Name"), "city": r.get("City"), "state": r.get("ST"),
                    "hub": r.get("Hub"), "enplanements": util.num(r.get("CY 25 Enplanements")),
                    "enplanements_prev": util.num(r.get("CY 24 Enplanements")),
                    "cargo_landed_lbs": cargo.get(lid), "lon": lon, "lat": lat})
    util.write_json(util.interim(META["id"]), {"year": 2025, "airports": out, "unlocated": missing})
