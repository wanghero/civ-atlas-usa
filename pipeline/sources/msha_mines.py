"""MSHA Mines data set: every mine under MSHA jurisdiction, with location and commodity."""
from ..core import cache, util

META = {
    "id": "msha_mines", "order": 42,
    "title": "MSHA Open Government Data — Mines",
    "publisher": "U.S. Department of Labor, Mine Safety and Health Administration", "year": 2026,
    "use": "资源：矿山位置、金属矿/非金属矿分类；煤矿坐标",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://arlweb.msha.gov/OpenGovernmentData/OGIMSHA.asp",
}
URL = "https://arlweb.msha.gov/OpenGovernmentData/DataSets/Mines.zip"


def fetch():
    cache.download(META["id"], URL, "Mines.zip", validate=cache.not_html)


def process():
    text = util.zip_member_text(cache.source_dir(META["id"]) / "Mines.zip", ".txt", encoding="latin-1")
    rows = util.read_csv_text(text, delimiter="|")
    out = []
    for r in rows:
        r = {k.strip(): (v.strip() if isinstance(v, str) else v) for k, v in r.items() if k}
        lat, lon = util.num(r.get("LATITUDE")), util.num(r.get("LONGITUDE"))
        if lat is None or lon is None:
            continue
        if lon > 0:  # MSHA often stores west longitudes as positive
            lon = -lon
        out.append({"id": r.get("MINE_ID"), "name": r.get("CURRENT_MINE_NAME"), "status": r.get("CURRENT_MINE_STATUS"),
                    "kind": r.get("COAL_METAL_IND"), "type": r.get("CURRENT_MINE_TYPE"),
                    "commodity": r.get("PRIMARY_SIC"), "canvass": r.get("PRIMARY_CANVASS"),
                    "state": r.get("STATE"), "employees": util.num(r.get("NO_EMPLOYEES")),
                    "lat": lat, "lon": lon})
    util.write_json(util.interim(META["id"]), {"mines": out})
