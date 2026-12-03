"""EIA-860M Preliminary Monthly Electric Generator Inventory: operating generators with coordinates."""
from ..core import cache, util, xlsx

META = {
    "id": "eia_860m", "order": 40,
    "title": "Form EIA-860M Monthly Generator Inventory (October 2026), Operating sheets",
    "publisher": "U.S. Energy Information Administration", "year": 2026,
    "use": "资源：电厂（按厂合并机组，按主要能源归类：煤、天然气、核、水、风、光、石油、地热、生物质、储能）",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://www.eia.gov/electricity/data/eia860m/",
}
URL = "https://www.eia.gov/electricity/data/eia860m/xls/october_generator2026.xlsx"
FUEL = {  # Energy Source Code -> resource
    "BIT": "coal", "SUB": "coal", "LIG": "coal", "RC": "coal", "WC": "coal", "ANT": "coal", "SGC": "coal",
    "NG": "gas", "OG": "gas", "BFG": "gas", "PG": "gas", "SG": "gas",
    "NUC": "nuclear", "WAT": "hydro", "WND": "wind", "SUN": "solar", "GEO": "geothermal",
    "DFO": "oil", "RFO": "oil", "JF": "oil", "KER": "oil", "PC": "oil", "WO": "oil",
    "MWH": "storage",
    "WDS": "biomass", "WDL": "biomass", "BLQ": "biomass", "AB": "biomass", "MSW": "biomass", "OBS": "biomass",
    "OBL": "biomass", "LFG": "biomass", "OBG": "biomass", "SLW": "biomass",
}


def fetch():
    cache.download(META["id"], URL, "october_generator2026.xlsx", validate=cache.not_html)


def process():
    p = cache.source_dir(META["id"]) / "october_generator2026.xlsx"
    plants = {}
    for sheet in ("Operating", "Operating_PR"):
        recs = xlsx.records(xlsx.read_rows(p, sheet), must_have=("Plant ID", "Nameplate Capacity (MW)"))
        for r in recs:
            pid = r.get("Plant ID")
            if pid in (None, ""):
                continue
            mw = util.num(r.get("Nameplate Capacity (MW)"))
            lat, lon = util.num(r.get("Latitude")), util.num(r.get("Longitude"))
            fuel = FUEL.get(str(r.get("Energy Source Code")).strip(), "other")
            pl = plants.setdefault(pid, {"id": pid, "name": r.get("Plant Name"), "state": r.get("Plant State"),
                                         "county": r.get("County"), "lat": lat, "lon": lon, "mw": 0.0,
                                         "by_fuel": {}, "generators": 0})
            pl["generators"] += 1
            if mw is not None:
                pl["mw"] += mw
                pl["by_fuel"][fuel] = pl["by_fuel"].get(fuel, 0) + mw
    out = []
    for pl in plants.values():
        pl["mw"] = round(pl["mw"], 1)
        pl["by_fuel"] = {k: round(v, 1) for k, v in pl["by_fuel"].items()}
        pl["primary"] = max(pl["by_fuel"], key=pl["by_fuel"].get) if pl["by_fuel"] else None
        out.append(pl)
    util.write_json(util.interim(META["id"]), {"as_of": "2026-10", "plants": out})
