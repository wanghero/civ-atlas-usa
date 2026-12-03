"""Builder: trade routes = largest FAF5 domestic freight flows between metropolitan FAF zones."""
import re

from ..core import proj, util

NAME = "trade"
INPUTS = ["interim:faf5", "web:cities"]
OUTPUTS = ["web:trade"]

TOP = 40
RULES = {
    "trade_routes": {"value": TOP, "desc": "Trade routes: the 40 largest domestic freight flows (both directions combined, thousand tons, FAF5.7.1, 2024) between two metropolitan FAF zones. 'Remainder of state' and whole-state zones are excluded."},
    "trade_zone_city": {"value": 150_000, "desc": "A FAF zone is drawn at the metro whose CBSA title starts with the zone's name (nearest if several); otherwise at the nearest city centre within 150 km. Flows between two parts of the same metro are dropped."},
}


def _is_metro(code, name):
    n = (name or "").lower()
    return not (code.endswith("9") or code.endswith("0") or "remainder" in n or "rest of" in n)


def build():
    F = util.read_json(util.interim("faf5"))
    C = util.read_json(util.web("cities"))["cities"]
    zones = {}
    for code, z in F["zones"].items():
        code = code.zfill(3)
        if z["lat"] is None:
            continue
        reg = proj.region_of_point(z["lon"], z["lat"])
        if reg is None:
            continue
        x, y = proj.REGIONS[reg].forward(z["lon"], z["lat"])
        label = (z["name"] or "").replace("CFS Area", "").replace("  ", " ").strip()
        head = re.split(r"\s[A-Z]{2}(?:-[A-Z]{2})*\b", label)[0].strip().lower()
        best = None
        named = [c for c in C if c["kind"] == "metro" and c["name"].lower().startswith(head)]
        if named:
            best = min(named, key=lambda c: (c["x"] - x) ** 2 + (c["y"] - y) ** 2)
        else:
            for c in C:
                d = ((c["x"] - x) ** 2 + (c["y"] - y) ** 2) ** 0.5
                if d <= RULES["trade_zone_city"]["value"] and (best is None or d < ((best["x"] - x) ** 2 + (best["y"] - y) ** 2) ** 0.5):
                    best = c
        zones[code] = {"zone": code, "name": label, "x": best["x"] if best else round(x), "y": best["y"] if best else round(y),
                       "city": best["id"] if best else None, "city_name": best["short"] if best else None,
                       "metro": _is_metro(code, z["name"])}
    pairs = {}
    for o, d, kt, mu in F["flows"]:
        o, d = o.zfill(3), d.zfill(3)
        if o not in zones or d not in zones or not (zones[o]["metro"] and zones[d]["metro"]):
            continue
        if zones[o]["city"] is not None and zones[o]["city"] == zones[d]["city"]:
            continue  # two parts of the same metro (e.g. NY part / NJ part) are not a route
        key = tuple(sorted((o, d)))
        p = pairs.setdefault(key, {"ktons": 0.0, "musd": 0.0, "ab": 0.0, "ba": 0.0})
        p["ktons"] += kt
        p["musd"] += mu
        if (o, d) == key:
            p["ab"] += kt
        else:
            p["ba"] += kt
    top = sorted(pairs.items(), key=lambda kv: -kv[1]["ktons"])[:TOP]
    routes = []
    for rank, ((a, b), p) in enumerate(top, 1):
        routes.append({"rank": rank, "from": zones[a], "to": zones[b], "ktons": round(p["ktons"], 1),
                       "musd": round(p["musd"], 1), "ktons_ab": round(p["ab"], 1), "ktons_ba": round(p["ba"], 1)})
    util.write_json(util.web("trade"), {"year": F["year"], "units": {"ktons": "thousand short tons", "musd": "million 2017 USD"},
                                        "routes": routes, "rules": RULES})
