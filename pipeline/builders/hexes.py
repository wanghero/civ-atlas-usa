"""Builder: the per-hex table the map draws (terrain + estimates + ownership + improvements)."""
from ..core import hexgrid, util

NAME = "hexes"
INPUTS = ["interim:_grid", "interim:_terrain", "interim:_economy", "interim:_cities", "web:resources",
          "web:infrastructure", "web:military", "web:geo"]
OUTPUTS = ["web:hexes"]

FIELDS = ["q", "r", "region", "state", "county", "land", "coast", "elev", "relief", "terrain", "relief_class", "feature",
          "snowcap", "lc", "river", "lake", "pop", "gold", "food", "production", "science", "culture", "city", "center",
          "road", "rail", "resource", "improvement"]
RESOURCE_PRIORITY = ["nuclear", "hydro", "coal_mine", "metal_mine", "coal", "gas", "wind", "solar", "oil", "geothermal",
                     "biomass", "storage", "oil_gas", "stone", "other"]


def _line_hexes(lines, keys):
    out = set()
    for ln in lines:
        pts = [(ln[i] * 100, ln[i + 1] * 100) for i in range(0, len(ln), 2)]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            L = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
            n = max(1, int(L / 5000))
            for k in range(n + 1):
                h = hexgrid.locate(ax + (bx - ax) * k / n, ay + (by - ay) * k / n)
                if h in keys:
                    out.add(h)
    return out


def build():
    G = util.read_json(util.interim("_grid"))
    T = util.read_json(util.interim("_terrain"))["hexes"]
    E = util.read_json(util.interim("_economy"))["hexes"]
    C = util.read_json(util.interim("_cities"))
    R = util.read_json(util.web("resources"))
    INF = util.read_json(util.web("infrastructure"))
    MIL = util.read_json(util.web("military"))
    GEO = util.read_json(util.web("geo"))
    keys = {(h["q"], h["r"]) for h in G["hexes"]}

    owner = {}
    for cid, hexes in C["territory"].items():
        for q, r in hexes:
            owner[(q, r)] = cid
    centres = {tuple(h): cid for cid, h in C["centres"].items()}

    roads = _line_hexes([ln for rd in GEO["roads"] for ln in rd["lines"]], keys)
    rail = _line_hexes([ln for rl in GEO["rail"] for ln in rl["lines"]], keys)

    res = {}

    def offer(h, kind, weight):
        cur = res.get(h)
        rank = RESOURCE_PRIORITY.index(kind) if kind in RESOURCE_PRIORITY else 99
        if cur is None or (rank, -weight) < cur[1]:
            res[h] = (kind, (rank, -weight))
    f = R["plants"]["fields"]
    for row in R["plants"]["rows"]:
        offer((row[f.index("q")], row[f.index("r")]), row[f.index("primary")] or "other", row[f.index("mw")])
    f = R["coal"]["fields"]
    for row in R["coal"]["rows"]:
        offer((row[f.index("q")], row[f.index("r")]), "coal_mine", row[f.index("tons")] or 0)
    f = R["mines"]["fields"]
    for row in R["mines"]["rows"]:
        offer((row[f.index("q")], row[f.index("r")]), row[f.index("kind")], row[f.index("employees")] or 0)
    for pl in R["plays"]:
        for q, r in pl["hexes"]:
            offer((q, r), "oil_gas", 0)

    imp = {}
    for tbl, kind in ((MIL["bases"], "fort"), (INF["airports"], "airport"), (INF["ports"], "port")):
        f = tbl["fields"]
        for row in tbl["rows"]:
            imp[(row[f.index("q")], row[f.index("r")])] = kind  # later tables win: port > airport > fort

    rows = []
    for h in G["hexes"]:
        k = (h["q"], h["r"])
        ks = f"{h['q']},{h['r']}"
        t, e = T[ks], E[ks]
        rec = {"q": h["q"], "r": h["r"], "region": h["region"], "state": h["state"], "county": h["county"],
               "land": h["land"], "coast": h["coast"], "elev": t["elev"], "relief": t["relief"], "terrain": t["terrain"],
               "relief_class": t["relief_class"], "feature": t["feature"], "snowcap": t["snowcap"], "lc": t["lc"],
               "river": t["river"], "lake": t["lake"],
               "pop": e["pop"], "gold": e["gold"], "food": e["food"], "production": e["production"],
               "science": e["science"], "culture": e["culture"],
               "city": owner.get(k), "center": int(k in centres),
               "road": int(k in roads), "rail": int(k in rail),
               "resource": res[k][0] if k in res else None, "improvement": imp.get(k)}
        rows.append([rec[f] for f in FIELDS])
    util.write_json(util.web("hexes"), {"fields": FIELDS, "rows": rows,
                                        "meta": {"estimated": ["pop", "gold", "food", "production", "science", "culture"],
                                                 "note": "Hex-level population and yields are county values allocated by 2020 tract population; they are estimates."}})
