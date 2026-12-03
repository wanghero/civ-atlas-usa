"""EIA mine-level coal production (with MSHA mine IDs, joined to MSHA coordinates in the builder)."""
from ..core import cache, util, xlsx

META = {
    "id": "eia_coal", "order": 41,
    "title": "Historical Coal Production Data: 2025 (mine level)",
    "publisher": "U.S. Energy Information Administration", "year": 2025,
    "use": "资源：煤矿（产量，按 MSHA ID 关联 MSHA 坐标）",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://www.eia.gov/coal/data.php",
}
URL = "https://www.eia.gov/coal/data/public/xls/coalpublic2025.xlsx"


def fetch():
    cache.download(META["id"], URL, "coalpublic2025.xlsx", validate=cache.not_html)


def process():
    p = cache.source_dir(META["id"]) / "coalpublic2025.xlsx"
    recs = xlsx.records(xlsx.read_rows(p, 0), must_have=("MSHA ID", "Production (short tons)"))
    out = []
    for r in recs:
        tons = util.num(r.get("Production (short tons)"))
        out.append({"msha_id": str(r["MSHA ID"]).strip(), "name": r.get("Mine Name"), "state": r.get("Mine State"),
                    "county": r.get("Mine County"), "status": r.get("Mine Status"), "type": r.get("Mine Type"),
                    "tons": tons, "employees": util.num(r.get("Average Employees"))})
    util.write_json(util.interim(META["id"]), {"year": 2025, "mines": out})
