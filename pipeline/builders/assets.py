"""Builder: point assets placed on hexes — resources, infrastructure, military, wonders.

Each asset keeps its real coordinates (plane metres) and the hex it falls in (snapped to the nearest
land hex within 2 rings when a coastal point lands just offshore). Selection thresholds are recorded
as rules.
"""
import math
from collections import defaultdict

from ..core import hexgrid, proj, util

NAME = "assets"
INPUTS = ["interim:_grid", "interim:eia_860m", "interim:eia_coal", "interim:msha_mines", "interim:eia_shale",
          "interim:usace_ports", "interim:faa_airports", "interim:dod_mirta", "interim:dmdc_personnel",
          "interim:oldcc_spending", "interim:nps_units", "interim:nps_visits", "interim:nps_nrhp",
          "interim:nces_ipeds", "interim:nsf_herd", "interim:census_boundaries"]
OUTPUTS = ["web:resources", "web:infrastructure", "web:military", "web:wonders", "interim:_assets_rules"]

RULES = {
    "plant_min_mw": {"value": 50, "desc": "Power plants shown as resources: operating nameplate capacity of at least 50 MW (EIA-860M, Oct 2026)."},
    "mine_status": {"value": ["Active"], "desc": "MSHA mines shown: status 'Active'; metal/non-metal mines need at least 10 employees."},
    "mine_min_employees": {"value": 10, "desc": "Minimum reported employees for an active metal/non-metal mine to appear."},
    "coal_min_tons": {"value": 100000, "desc": "Coal mines shown: 2025 production of at least 100,000 short tons (EIA), located via MSHA ID."},
    "shale_play_hex": {"value": "centre-in-play", "desc": "A hex carries an oil & gas resource if its centre lies inside an EIA tight-oil/shale-gas play boundary."},
    "port_tiers_tons": {"value": [10_000_000, 30_000_000, 100_000_000], "desc": "Port tier 1–4 by CY2023 total tonnage: <10M, 10–30M, 30–100M, ≥100M short tons. All 150 USACE principal ports are shown."},
    "airport_min_enplanements": {"value": 100_000, "desc": "Airports shown: at least 100,000 CY2025 enplanements (FAA commercial-service list)."},
    "airport_tiers": {"value": [1_000_000, 10_000_000, 30_000_000], "desc": "Airport tier 1–4 by CY2025 enplanements: <1M, 1–10M, 10–30M, ≥30M."},
    "base_status": {"value": "all MIRTA sites", "desc": "Every MIRTA site is drawn as a fort; branch from siteReportingComponent. Guard/Reserve sites drawn smaller."},
    "wonder_parks": {"value": 12, "desc": "Park wonders: the 12 National Parks (NPS unit type 'National Parks') with the most 2025 recreation visits."},
    "wonder_universities": {"value": 12, "desc": "University wonders: the 12 institutions with the largest FY2025 total R&D expenditures (NSF HERD)."},
    "wonder_landmarks": {"value": "hand-picked", "desc": "Landmark wonders: a hand-picked list of National Historic Landmarks (NRHP points), chosen for recognisability; listed in DECISIONS.md."},
}
FUEL_LABELS = {"coal": ("Coal plant", "燃煤电厂"), "gas": ("Gas plant", "燃气电厂"), "nuclear": ("Nuclear plant", "核电站"),
               "hydro": ("Hydro dam", "水电站"), "wind": ("Wind farm", "风电场"), "solar": ("Solar farm", "光伏电站"),
               "oil": ("Oil-fired plant", "燃油电厂"), "geothermal": ("Geothermal plant", "地热电站"),
               "biomass": ("Biomass plant", "生物质电厂"), "storage": ("Battery storage", "储能电站"), "other": ("Other plant", "其他电厂"),
               "coal_mine": ("Coal mine", "煤矿"), "metal_mine": ("Metal mine", "金属矿"), "stone": ("Quarry", "采石场"),
               "oil_gas": ("Oil & gas play", "油气区带")}
BRANCH = {"usa": "Army", "usar": "Army Reserve", "armyNationalGuard": "Army National Guard", "usn": "Navy",
          "usnr": "Navy Reserve", "usaf": "Air Force", "afr": "Air Force Reserve", "airNationalGuard": "Air National Guard",
          "usmc": "Marine Corps", "usmcr": "Marine Corps Reserve", "whs": "Defense agencies", "other": "Other"}
# Hand-picked National Historic Landmarks (exact NRHP names searched case-insensitively)
LANDMARKS = [  # chosen among NHLs that the NRHP GIS publishes as points (see DECISIONS.md)
    ("Alamo", "TX"), ("Taos Pueblo", "NM"), ("Pearl Harbor", "HI"), ("Apollo Mission Control Center", "TX"),
    ("Saturn V Space Vehicle", "AL"), ("Fallingwater", "PA"), ("Wright Cycle Company", "OH"),
    ("Sun Record Company", "TN"), ("Hull House", "IL"), ("Chicago Board of Trade Building", "IL"),
    ("National Archives", "DC"), ("San Esteban del Rey Mission", "NM"), ("Hull-Rust-Mahoning Open Pit Iron Mine", "MN"),
    ("Launch Complex 33", "NM"), ("Taliesin House", "WI"),
]


ST_NAMES = {"TX": "Texas", "NM": "New Mexico", "HI": "Hawaii", "AL": "Alabama", "PA": "Pennsylvania", "OH": "Ohio",
            "TN": "Tennessee", "IL": "Illinois", "DC": "District of Columbia", "MN": "Minnesota", "WI": "Wisconsin"}


def _snap(hexset, lon, lat):
    reg = proj.region_of_point(lon, lat)
    if reg is None:
        return None
    x, y = proj.REGIONS[reg].forward(lon, lat)
    h = hexgrid.snap_to(hexset, *hexgrid.locate(x, y), max_ring=2)
    if h is None:
        return None
    return h, round(x), round(y)


def _tier(v, cuts):
    if v is None:
        return None
    return 1 + sum(1 for c in cuts if v >= c)


def _poly_area_km2(polys, A):
    a = 0.0
    for poly in polys:
        ring = [A.forward(x, y) for x, y in poly[0]]
        s = 0.0
        for i in range(len(ring) - 1):
            s += ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1]
        a += abs(s) / 2
    return a / 1e6


def build():
    G = util.read_json(util.interim("_grid"))
    hexset = {(h["q"], h["r"]) for h in G["hexes"]}
    I = lambda n: util.read_json(util.interim(n))
    dropped = defaultdict(int)

    # ---------- resources ----------
    plants = []
    for p in I("eia_860m")["plants"]:
        if p["mw"] < RULES["plant_min_mw"]["value"] or p["lat"] is None:
            continue
        s = _snap(hexset, p["lon"], p["lat"])
        if not s:
            dropped["plants"] += 1
            continue
        (q, r), x, y = s
        plants.append([p["id"], p["name"], p["state"], p["primary"], p["mw"], q, r, x, y])
    by_fuel = {str(p[0]): pp["by_fuel"] for p in plants for pp in [None] if False}
    fuel_map = {p["id"]: p["by_fuel"] for p in I("eia_860m")["plants"]}
    by_fuel = {str(p[0]): fuel_map[p[0]] for p in plants if len(fuel_map[p[0]]) > 1}

    msha = I("msha_mines")["mines"]
    msha_by_id = {m["id"]: m for m in msha}
    mines = []
    for m in msha:
        if m["status"] not in RULES["mine_status"]["value"] or m["kind"] != "M":
            continue
        if (m["employees"] or 0) < RULES["mine_min_employees"]["value"]:
            continue
        s = _snap(hexset, m["lon"], m["lat"])
        if not s:
            dropped["mines"] += 1
            continue
        (q, r), x, y = s
        kind = "stone" if (m.get("canvass") or "").lower() in ("stone", "sand & gravel", "nonmetal") else "metal_mine"
        mines.append([m["id"], m["name"], m["state"], kind, m["commodity"], m["employees"], q, r, x, y])
    coal = []
    for c in I("eia_coal")["mines"]:
        if (c["tons"] or 0) < RULES["coal_min_tons"]["value"]:
            continue
        mid = c["msha_id"].zfill(7)
        m = msha_by_id.get(mid)
        if not m:
            dropped["coal_unlocated"] += 1
            continue
        s = _snap(hexset, m["lon"], m["lat"])
        if not s:
            dropped["coal"] += 1
            continue
        (q, r), x, y = s
        coal.append([mid, c["name"], m["state"], c["tons"], c["employees"], q, r, x, y])

    plays = []
    A = proj.REGIONS["conus"]
    from ..core import geo as g
    for pl in I("eia_shale")["plays"]:
        hexes = set()
        for poly in pl["polys"]:
            rings = [[A.forward(x, y) for x, y in ring] for ring in poly]
            xs = [p[0] for p in rings[0]]
            ys = [p[1] for p in rings[0]]
            q0, r0 = hexgrid.locate(min(xs), min(ys))
            q1, r1 = hexgrid.locate(max(xs), max(ys))
            for r in range(min(r0, r1) - 1, max(r0, r1) + 2):
                for q in range(min(q0, q1) - abs(r1 - r0) - 2, max(q0, q1) + abs(r1 - r0) + 2):
                    if (q, r) not in hexset:
                        continue
                    cx, cy = hexgrid.center(q, r)
                    if g.point_in_poly(cx, cy, rings):
                        hexes.add((q, r))
        if hexes:
            plays.append({"name": pl["name"], "basin": pl["basin"], "hexes": sorted([list(h) for h in hexes])})
    resources = {
        "plants": {"fields": ["id", "name", "state", "primary", "mw", "q", "r", "x", "y"], "rows": plants, "by_fuel": by_fuel},
        "mines": {"fields": ["id", "name", "state", "kind", "commodity", "employees", "q", "r", "x", "y"], "rows": mines},
        "coal": {"fields": ["id", "name", "state", "tons", "employees", "q", "r", "x", "y"], "rows": coal},
        "plays": plays,
        "kinds": {k: {"label": v[0], "label_zh": v[1]} for k, v in FUEL_LABELS.items()},
        "dropped": dict(dropped),
    }
    util.write_json(util.web("resources"), resources)

    # ---------- infrastructure ----------
    ports = []
    for p in I("usace_ports")["ports"]:
        s = _snap(hexset, p["lon"], p["lat"])
        if not s:
            dropped["ports"] += 1
            continue
        (q, r), x, y = s
        ports.append([p["code"], p["name"], p["total_tons"], p["domestic_tons"], p["foreign_tons"],
                      _tier(p["total_tons"], RULES["port_tiers_tons"]["value"]), q, r, x, y])
    airports = []
    for a in I("faa_airports")["airports"]:
        if (a["enplanements"] or 0) < RULES["airport_min_enplanements"]["value"] or a["lon"] is None:
            continue
        s = _snap(hexset, a["lon"], a["lat"])
        if not s:
            dropped["airports"] += 1
            continue
        (q, r), x, y = s
        airports.append([a["locid"], a["name"], a["state"], a["enplanements"], a["cargo_landed_lbs"],
                         _tier(a["enplanements"], RULES["airport_tiers"]["value"]), q, r, x, y])
    util.write_json(util.web("infrastructure"), {
        "ports": {"fields": ["code", "name", "tons", "domestic", "foreign", "tier", "q", "r", "x", "y"], "rows": ports},
        "airports": {"fields": ["locid", "name", "state", "enplanements", "cargo_lbs", "tier", "q", "r", "x", "y"], "rows": airports},
    })

    # ---------- military ----------
    bases = []
    for b in I("dod_mirta")["bases"]:
        pts = [p for poly in b["polys"] for p in poly[0]]
        if not pts:
            continue
        lon = sum(p[0] for p in pts) / len(pts)
        lat = sum(p[1] for p in pts) / len(pts)
        reg = proj.region_of_point(lon, lat)
        s = _snap(hexset, lon, lat)
        if not s or reg is None:
            dropped["bases"] += 1
            continue
        (q, r), x, y = s
        bases.append([b["name"], BRANCH.get(b["component"], b["component"]), b["state"], b["kind"], q, r, x, y,
                      round(_poly_area_km2(b["polys"], proj.REGIONS[reg]), 2)])
    st_names = {s["name"]: s["abbr"] for s in I("census_boundaries")["states"]}
    states = defaultdict(dict)
    for name, v in I("dmdc_personnel")["states"].items():
        ab = st_names.get(name) or st_names.get(name.replace("Of", "of"))
        if ab:
            states[ab]["dmdc"] = v
    for name, v in I("oldcc_spending")["states"].items():
        ab = st_names.get(name)
        if ab:
            states[ab]["oldcc"] = v
    util.write_json(util.web("military"), {
        "bases": {"fields": ["name", "branch", "state", "kind", "q", "r", "x", "y", "area_km2"], "rows": bases},
        "states": states, "as_of": {"dmdc": "2026-09-30", "oldcc": "FY2024"}})

    # ---------- wonders ----------
    wonders = []
    units = {u["code"]: u for u in I("nps_units")["units"]}
    visits = sorted([v for v in I("nps_visits")["units"] if v["visits"] is not None and v["code"] in units
                     and units[v["code"]].get("type") == "National Parks"],
                    key=lambda v: -v["visits"])
    for rank, v in enumerate(visits[:RULES["wonder_parks"]["value"]], 1):
        u = units[v["code"]]
        s = _snap(hexset, u["lon"], u["lat"])
        if not s:
            continue
        (q, r), x, y = s
        wonders.append({"id": f"park:{v['code']}", "kind": "park", "name": u["name"], "subtype": u.get("type"),
                        "value": v["visits"], "unit": "recreation visits (2025)", "rank": rank, "q": q, "r": r,
                        "x": x, "y": y, "state": u.get("state"), "source": ["nps_visits", "nps_units"]})
    ipeds = {i["unitid"]: i for i in I("nces_ipeds")["institutions"]}
    by_name = {((i["name"] or "").lower(), i["state"]): i for i in ipeds.values()}
    herd = sorted([h for h in I("nsf_herd")["institutions"] if h["rd_total_thousands"]], key=lambda h: -h["rd_total_thousands"])
    rank = 0
    for h in herd:
        if rank >= RULES["wonder_universities"]["value"]:
            break
        inst = ipeds.get(str(h["ipeds_unitid"])) or by_name.get(((h["name"] or "").lower(), h["state"]))
        if not inst:
            continue
        s = _snap(hexset, inst["lon"], inst["lat"])
        if not s:
            continue
        rank += 1
        (q, r), x, y = s
        wonders.append({"id": f"univ:{inst['unitid']}", "kind": "university", "name": h["name"],
                        "value": h["rd_total_thousands"] * 1000, "unit": "R&D expenditures, FY2025 (USD)", "rank": rank,
                        "q": q, "r": r, "x": x, "y": y, "state": h["state"],
                        "enrollment_12m": inst.get("enrollment_12m"), "source": ["nsf_herd", "nces_ipeds"]})
    nhl = I("nps_nrhp")["landmarks"]
    for i, (needle, st) in enumerate(LANDMARKS, 1):
        cands = [l for l in nhl if needle.lower() in (l["name"] or "").lower()
                 and ST_NAMES.get(st, st).upper() == (l["state"] or "").upper()]
        if not cands:
            cands = [l for l in nhl if needle.lower() in (l["name"] or "").lower()]
        if not cands:
            dropped["landmark_not_found"] += 1
            continue
        l = sorted(cands, key=lambda l: len(l["name"]))[0]
        s = _snap(hexset, l["lon"], l["lat"])
        if not s:
            continue
        (q, r), x, y = s
        wonders.append({"id": f"nhl:{l['ref']}", "kind": "landmark", "name": l["name"].title() if l["name"].isupper() else l["name"],
                        "value": None, "unit": "National Historic Landmark", "rank": i, "q": q, "r": r, "x": x, "y": y,
                        "state": l["state"], "city": l.get("city"), "source": ["nps_nrhp"]})
    util.write_json(util.web("wonders"), {"wonders": wonders, "rules": {k: RULES[k] for k in RULES if k.startswith("wonder")}})
    util.write_json(util.interim("_assets_rules"), {"rules": RULES, "dropped": dict(dropped)})
