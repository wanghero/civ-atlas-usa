"""Builder: cities = Core Based Statistical Areas (metro + micro).

Territory = hexes whose dominant county belongs to the CBSA. Centre = hex of the first principal
city. Districts and the city title come from location quotients (LQ) of QCEW employment:
LQ = (area jobs in industry / area total jobs) / (U.S. jobs in industry / U.S. total jobs).
"""
import math
from collections import defaultdict

from ..core import geo, hexgrid, proj, util

NAME = "cities"
INPUTS = ["interim:_grid", "interim:_economy", "interim:census_cbsa", "interim:census_gazetteer", "interim:census_boundaries", "interim:census_pep",
          "interim:census_acs1", "interim:census_acs5", "interim:bls_qcew", "web:resources", "web:infrastructure", "web:military", "web:wonders"]
OUTPUTS = ["web:cities", "interim:_cities"]

TIERS = [(50_000, 1), (150_000, 2), (500_000, 3), (2_000_000, 4), (6_000_000, 5)]
DISTRICTS = {
    "campus": {"name": "Campus", "name_zh": "学院", "naics": ["5417", "6112", "6113"], "desc": "Scientific R&D services + colleges and universities"},
    "commercial_hub": {"name": "Commercial Hub", "name_zh": "商业中心", "naics": ["52", "551"], "desc": "Finance & insurance + management of companies"},
    "industrial_zone": {"name": "Industrial Zone", "name_zh": "工业区", "naics": ["31-33"], "desc": "Manufacturing"},
    "harbor": {"name": "Harbor", "name_zh": "港口", "naics": ["483", "4883"], "desc": "Water transportation + port support; also needs a USACE principal port in the territory", "needs": "port"},
    "theater_square": {"name": "Theater Square", "name_zh": "剧院广场", "naics": ["711", "712", "512"], "desc": "Performing arts & spectator sports, museums, motion pictures & sound"},
    "aerodrome": {"name": "Aerodrome", "name_zh": "航空港", "naics": ["481", "4881"], "desc": "Air transportation + airport support; also needs a ≥100k-enplanement airport", "needs": "airport"},
    "entertainment": {"name": "Entertainment Complex", "name_zh": "娱乐中心", "naics": ["721", "7132"], "desc": "Accommodation + casinos & gambling"},
    "energy": {"name": "Energy Works", "name_zh": "能源区", "naics": ["211", "2211", "3241"], "desc": "Oil & gas extraction, power generation, petroleum refining"},
    "medical": {"name": "Medical Campus", "name_zh": "医疗区", "naics": ["622"], "desc": "Hospitals (all ownerships)"},
    "encampment": {"name": "Encampment", "name_zh": "军营", "naics": [], "desc": "Active-duty armed forces residents (ACS) relative to the U.S. share; needs a MIRTA site", "needs": "base"},
}
TITLES = [
    {"id": "casino", "name": "Casino City", "name_zh": "赌城", "naics": ["7132"], "min_lq": 8, "min_jobs": 3000},
    {"id": "motor", "name": "Motor City", "name_zh": "汽车城", "naics": ["3361", "3362", "3363"], "min_lq": 3, "min_jobs": 3000},
    {"id": "aerospace", "name": "Aerospace City", "name_zh": "航天城", "naics": ["3364"], "min_lq": 3, "min_jobs": 3000},
    {"id": "oil", "name": "Oil City", "name_zh": "石油城", "naics": ["211", "3241"], "min_lq": 4, "min_jobs": 1500},
    {"id": "mining", "name": "Mining Town", "name_zh": "矿业城", "naics": ["212"], "min_lq": 6, "min_jobs": 500},
    {"id": "film", "name": "Film City", "name_zh": "影视城", "naics": ["512"], "min_lq": 2.5, "min_jobs": 5000},
    {"id": "tech", "name": "Tech City", "name_zh": "科技城", "naics": ["5132", "518", "334", "5415"], "min_lq": 1.8, "min_jobs": 10000},
    {"id": "finance", "name": "Finance City", "name_zh": "金融城", "naics": ["523", "524"], "min_lq": 1.7, "min_jobs": 10000},
    {"id": "college", "name": "College Town", "name_zh": "大学城", "naics": ["6112", "6113"], "min_lq": 3, "min_jobs": 3000},
    {"id": "resort", "name": "Resort Town", "name_zh": "度假城", "naics": ["721"], "min_lq": 3, "min_jobs": 2000},
    {"id": "port", "name": "Port City", "name_zh": "港口城", "naics": ["483", "4883"], "min_lq": 4, "min_jobs": 1500},
    {"id": "logistics", "name": "Logistics Hub", "name_zh": "物流城", "naics": ["492", "493"], "min_lq": 2, "min_jobs": 8000},
    {"id": "chemical", "name": "Chemical City", "name_zh": "化工城", "naics": ["325"], "min_lq": 3, "min_jobs": 3000},
    {"id": "steel", "name": "Steel City", "name_zh": "钢铁城", "naics": ["331"], "min_lq": 4, "min_jobs": 2000},
    {"id": "food", "name": "Food-Processing Town", "name_zh": "食品城", "naics": ["311"], "min_lq": 4, "min_jobs": 2000},
    {"id": "farm", "name": "Farm Town", "name_zh": "农业城", "naics": ["11"], "min_lq": 6, "min_jobs": 1000},
    {"id": "medical", "name": "Medical City", "name_zh": "医疗城", "naics": ["622"], "min_lq": 1.6, "min_jobs": 10000},
    {"id": "garrison", "name": "Garrison City", "name_zh": "军城", "naics": [], "min_lq": 8, "min_jobs": 3000},
]
SECTORS = ["11", "21", "22", "23", "31-33", "42", "44-45", "48-49", "51", "52", "53", "54", "55", "56", "61", "62", "71", "72", "81"]
# State capitals (and the national capital), fixed by law; matched to a city by the capital's Gazetteer
# coordinates -> hex -> county -> CBSA. Alaska (Juneau) is out of scope.
CAPITALS = {
    "AL": "Montgomery", "AZ": "Phoenix", "AR": "Little Rock", "CA": "Sacramento", "CO": "Denver", "CT": "Hartford",
    "DE": "Dover", "DC": "Washington", "FL": "Tallahassee", "GA": "Atlanta", "HI": "Urban Honolulu", "ID": "Boise City",
    "IL": "Springfield", "IN": "Indianapolis", "IA": "Des Moines", "KS": "Topeka", "KY": "Frankfort", "LA": "Baton Rouge",
    "ME": "Augusta", "MD": "Annapolis", "MA": "Boston", "MI": "Lansing", "MN": "St. Paul", "MS": "Jackson",
    "MO": "Jefferson City", "MT": "Helena", "NE": "Lincoln", "NV": "Carson City", "NH": "Concord", "NJ": "Trenton",
    "NM": "Santa Fe", "NY": "Albany", "NC": "Raleigh", "ND": "Bismarck", "OH": "Columbus", "OK": "Oklahoma City",
    "OR": "Salem", "PA": "Harrisburg", "RI": "Providence", "SC": "Columbia", "SD": "Pierre", "TN": "Nashville",
    "TX": "Austin", "UT": "Salt Lake City", "VT": "Montpelier", "VA": "Richmond", "WA": "Olympia", "WV": "Charleston",
    "WI": "Madison", "WY": "Cheyenne", "PR": "San Juan",
}

RULES = {
    "city_definition": {"value": "CBSA 2023", "desc": "Every metropolitan and micropolitan statistical area (OMB July 2023 delineation) with at least one county on the map is a city."},
    "city_tiers": {"value": [t[0] for t in TIERS], "desc": "City size tier 1–6 by 2025 population: <50k village, <150k town, <500k city, <2M large city, <6M metropolis, ≥6M megalopolis."},
    "city_rescue": {"value": "largest county share", "desc": "A metro or micro area whose counties never cover most of a hex still gets one: the hex where its counties cover the largest share (taken from the neighbouring city that owns it). Statistics stay with the counties; only city ownership of that hex changes."},
    "capitals": {"value": "50 capitals (Alaska excluded) + Washington, DC", "desc": "A city carries a capital star if its territory contains the state capital (fixed list, located by the Census Gazetteer place point); Washington, DC is the national capital."},
    "district_min_lq": {"value": 1.25, "desc": "A district is built when the city's location quotient for its industries is at least 1.25 …"},
    "district_min_jobs": {"value": 500, "desc": "… and those industries employ at least 500 people (QCEW annual average)."},
    "district_slots": {"value": "tier + 1", "desc": "A city keeps at most (tier + 1) districts, highest LQ first (village 2 … megalopolis 7)."},
    "encampment_min_lq": {"value": 2.0, "desc": "Encampment: armed-forces residents per capita at least 2× the U.S. rate and ≥500 service members, plus at least one MIRTA site in the territory."},
    "title_rule": {"value": "max LQ/min_lq", "desc": "City title: among titles whose LQ and job thresholds are met, the one with the largest LQ ÷ threshold. Otherwise 'Diversified City'."},
    "similar_cities": {"value": 5, "desc": "Similar cities: the 5 nearest by cosine similarity of log sector LQs (19 NAICS sectors), same size class ±1 tier."},
    "lq_source": {"value": "QCEW MSA rows where published, otherwise member-county sums", "desc": "The 2025 QCEW file publishes MSA totals but no MSA industry detail, so industry jobs are member-county sums (suppressed county cells filled as described in qcew_suppression_fill and flagged). Metros use QCEW's own MSA totals; a suppressed MSA cell is replaced by the sum of the member counties' disclosed values (a lower bound, flagged partial). Micropolitan areas sum their counties. Within a multi-industry group, suppressed industries are left out of both the city share and the U.S. base."},
}


def tier_of(pop):
    if pop is None:
        return 1
    for cut, t in TIERS:
        if pop < cut:
            return t
    return 6


def short_name(title):
    first = title.split(",")[0]
    return first.split("-")[0].strip()


def build():
    I = lambda n: util.read_json(util.interim(n))
    G = I("_grid")
    EC = I("_economy")
    CB = I("census_cbsa")
    GZ = I("census_gazetteer")
    P = I("census_pep")
    ACS1 = I("census_acs1")
    ACS5 = I("census_acs5")
    Q = I("bls_qcew")
    W = lambda n: util.read_json(util.web(n))
    RES, INF, MIL, WON = W("resources"), W("infrastructure"), W("military"), W("wonders")

    hexes = {(h["q"], h["r"]): h for h in G["hexes"]}
    members = defaultdict(list)
    titles = {}
    kinds = {}
    for m in CB["members"]:
        if m["county"] in EC["counties"]:
            members[m["cbsa"]].append(m["county"])
            titles[m["cbsa"]] = m["title"]
            kinds[m["cbsa"]] = "metro" if m["kind"].startswith("Metro") else "micro"
    county_city = {c: k for k, cs in members.items() for c in cs}
    territory = defaultdict(list)
    for (q, r), h in hexes.items():
        k = county_city.get(h["county"])
        if k:
            territory[k].append((q, r))
    # a metro/micro whose counties never cover most of a hex would vanish; give it the hex where its counties
    # cover the largest share, taken from the neighbour city that owns it (if that city keeps at least one hex)
    owner = {hk: k for k, hs in territory.items() for hk in hs}
    rescued = []
    for k in sorted(members, key=lambda k: -sum((EC["counties"][c].get("pop") or 0) for c in members[k])):
        if territory.get(k):
            continue
        cs = set(members[k])
        best, bs = None, 0.0
        for hk, h in hexes.items():
            s = sum(v for c, v in h.get("shares", {}).items() if c in cs)
            prev = owner.get(hk)
            if s > bs and (prev is None or len(territory[prev]) > 1):
                best, bs = hk, s
        if best is None:
            continue
        prev = owner.get(best)
        if prev:
            territory[prev].remove(best)
        territory[k].append(best)
        owner[best] = k
        rescued.append(k)
    places = {p["geoid"]: p for p in GZ["places"]}
    boundaries = I("census_boundaries")["counties"]
    capital_of = {}
    for st, name in CAPITALS.items():
        cands = [p for p in GZ["places"] if p["usps"] == st and (p["name"] == name or p["name"].startswith(name + " ")
                 or p["name"].startswith(name.replace("St. ", "Saint ") + " ") or p["name"].startswith(name + "-"))]
        if not cands:
            continue
        p = max(cands, key=lambda p: p.get("aland_sqmi") or 0)
        k = None
        for c in boundaries:  # the county polygon that contains the capital's point
            if c["statefp"] == p["geoid"][:2] and sum(geo.point_in_ring(p["lon"], p["lat"], r) for r in c["rings"]) % 2:
                k = county_city.get(c["geoid"])
                break
        if k:
            capital_of[k] = "national" if st == "DC" else "state"
    principal = defaultdict(list)
    for pc in CB["principal_cities"]:
        principal[pc["cbsa"]].append(pc)

    nat = Q["employment"]["nation"]["US"]
    nat_total = nat["10"]
    acs_c = ACS5["counties"]
    us_af = sum((a.get("armed_forces") or 0) for a in acs_c.values())
    us_pop = sum((a.get("pop_acs") or 0) for a in acs_c.values())

    def county_sum(cbsa):
        agg = defaultdict(float)
        nulls = set()
        for c in members[cbsa]:
            row = Q["employment"]["county"].get(c)
            if row is None:
                continue
            for k, v in row.items():
                if v is None:
                    nulls.add(k)
                else:
                    agg[k] += v
        return {k: (None if (k in nulls and agg.get(k, 0) == 0) else round(agg.get(k, 0))) for k in set(agg) | nulls}, nulls

    def emp_for(cbsa):
        """{naics: jobs or None}, source tag and the set of codes that are lower bounds or estimates.

        The 2025 QCEW single file carries MSA totals only (no industry detail), so industry jobs are the sums
        of the member counties; the MSA's own row is used wherever it has a value (its total, or detail in
        years that publish it)."""
        csum, cnulls = county_sum(cbsa)
        carried_c = {k for c in members[cbsa] for k in Q.get("carried", {}).get("county", {}).get(c, ())}
        partial = {k for k in cnulls if csum.get(k)} | {k for k in carried_c if csum.get(k) is not None}
        msa = Q["employment"]["msa"].get(cbsa) if kinds[cbsa] == "metro" else None
        if not msa:
            return csum, "county_sum", partial
        emp = dict(csum)
        detail = False
        for k, v in msa.items():
            if v is not None:
                emp[k] = v
                partial.discard(k)
                detail = detail or k != "10"
        return emp, ("msa" if detail else "msa_total+county_sum"), partial

    def lq(emp, codes):
        """LQ over the disclosed codes of a group (suppressed codes are left out of both numerator and base)."""
        total = emp.get("10")
        if not total or not codes:
            return None, None
        jobs = 0
        base = 0
        used = 0
        for c in codes:
            v = emp.get(c, 0)
            if v is None:
                continue
            jobs += v
            base += nat.get(c) or 0
            used += 1
        if used == 0 or base == 0:
            return None, None
        return round((jobs / total) / (base / nat_total), 3), jobs

    # asset counts per city
    def by_city(table, val=None):
        out = defaultdict(lambda: [0, 0.0])
        f = table["fields"]
        iq, ir = f.index("q"), f.index("r")
        iv = f.index(val) if val else None
        for row in table["rows"]:
            h = hexes.get((row[iq], row[ir]))
            k = county_city.get(h["county"]) if h else None
            if k:
                out[k][0] += 1
                if iv is not None and row[iv] is not None:
                    out[k][1] += row[iv]
        return out
    plants = by_city(RES["plants"], "mw")
    mines = by_city(RES["mines"])
    coal = by_city(RES["coal"], "tons")
    ports = by_city(INF["ports"], "tons")
    air = by_city(INF["airports"], "enplanements")
    bases = by_city(MIL["bases"])
    wonders_by = defaultdict(list)
    for w in WON["wonders"]:
        h = hexes.get((w["q"], w["r"]))
        k = county_city.get(h["county"]) if h else None
        if k:
            wonders_by[k].append(w["id"])

    cities = []
    vectors = {}
    for cbsa, cs in members.items():
        terr = territory.get(cbsa)
        if not terr:
            continue
        pep = P["cbsa"].get(cbsa)
        pop = pep["pop"][str(P["years"][-1])] if pep else sum((EC["counties"][c]["pop"] or 0) for c in cs)
        pop20 = pep["pop"]["2020"] if pep else None
        # centre: first principal city with a gazetteer point inside the territory, else most populous hex
        centre = None
        for pc in principal.get(cbsa, []):
            p = places.get(pc["place"])
            if not p:
                continue
            reg = proj.region_of_point(p["lon"], p["lat"])
            if reg is None:
                continue
            x, y = proj.REGIONS[reg].forward(p["lon"], p["lat"])
            h = hexgrid.locate(x, y)
            if h in terr:
                centre = h
                break
            h2 = min(terr, key=lambda t: hexgrid.distance(t, h))
            if hexgrid.distance(h2, h) <= 1:
                centre = h2
                break
        if centre is None:
            centre = max(terr, key=lambda t: (EC["hexes"][f"{t[0]},{t[1]}"]["pop"] or 0))
        cx, cy = hexgrid.center(*centre)
        tier = tier_of(pop)

        y = {}
        yest = set()
        for k in ("gold", "food", "production", "science", "culture"):
            vals = [EC["counties"][c].get(k) for c in cs]
            if any(v is None for v in vals):
                y[k] = None if all(v is None for v in vals) else round(sum(v for v in vals if v is not None))
                yest.add(k)
            else:
                y[k] = round(sum(vals))
            if any(k in EC["counties"][c]["est"] for c in cs):
                yest.add(k)
        gdp_ind = None
        inds = [EC["counties"][c].get("gdp_industries") for c in cs]
        if all(inds):
            gdp_ind = {}
            for k in inds[0]:
                vs = [d.get(k) for d in inds]
                gdp_ind[k] = None if any(v is None for v in vs) else sum(vs)

        emp, emp_src, emp_partial = emp_for(cbsa)
        af = sum((acs_c.get(c, {}).get("armed_forces") or 0) for c in cs)
        apop = sum((acs_c.get(c, {}).get("pop_acs") or 0) for c in cs)
        af_lq = round((af / apop) / (us_af / us_pop), 3) if apop and us_af else None

        dists = []
        for did, d in DISTRICTS.items():
            if did == "encampment":
                if bases[cbsa][0] >= 1 and af_lq is not None and af_lq >= RULES["encampment_min_lq"]["value"] and af >= 500:
                    dists.append({"type": did, "lq": af_lq, "jobs": af})
                continue
            l, jobs = lq(emp, d["naics"])
            if l is None or jobs is None:
                continue
            if d.get("needs") == "port" and ports[cbsa][0] == 0:
                continue
            if d.get("needs") == "airport" and air[cbsa][0] == 0:
                continue
            if l >= RULES["district_min_lq"]["value"] and jobs >= RULES["district_min_jobs"]["value"]:
                dists.append({"type": did, "lq": l, "jobs": jobs,
                              "partial": any(c in emp_partial or emp.get(c, 0) is None for c in d["naics"])})
        dists.sort(key=lambda d: -d["lq"])
        dists = dists[:tier + 1]

        best = None
        for t in TITLES:
            if t["id"] == "garrison":
                l, jobs = af_lq, af
            else:
                l, jobs = lq(emp, t["naics"])
            if l is None or jobs is None or l < t["min_lq"] or jobs < t["min_jobs"]:
                continue
            score = l / t["min_lq"]
            if best is None or score > best[0]:
                best = (score, t, l, jobs)
        title = ({"id": best[1]["id"], "name": best[1]["name"], "name_zh": best[1]["name_zh"], "lq": best[2],
                  "jobs": best[3], "basis": "NAICS " + ", ".join(best[1]["naics"]) if best[1]["naics"] else "ACS armed forces"}
                 if best else {"id": "diversified", "name": "Diversified City", "name_zh": "综合城市", "lq": None, "jobs": None, "basis": "no title threshold met"})

        prof = ACS1["metros"].get(cbsa)
        src = "acs1"
        if prof is None:
            prof = ACS5["metros"].get(cbsa)
            src = "acs5"
        citizens = workforce = income = None
        if prof:
            citizens = {"source": src, "vintage": ACS1["vintage"] if src == "acs1" else ACS5["vintage"].replace("-", "–"), "groups": prof["groups"]}
            workforce = {"labor_force": prof["labor_force"], "employed": prof["employed"],
                         "unemployment_pct": prof["unemployment_pct"], "industry": prof["industry"], "source": src}
            income = {"median_hh_income": prof["median_hh_income"], "median_rent": prof["median_rent"],
                      "median_home_value": prof["median_home_value"], "median_age": prof["median_age"], "source": src}

        sect = []
        for s in SECTORS:
            l, _ = lq(emp, [s])
            sect.append(math.log(l) if l and l > 0 else 0.0)
        vectors[cbsa] = sect

        cities.append({
            "id": cbsa, "name": titles[cbsa], "short": short_name(titles[cbsa]),
            "state": titles[cbsa].split(", ")[-1].split("-")[0].strip() if ", " in titles[cbsa] else None,
            "kind": kinds[cbsa], "pop": pop, "pop_year": P["years"][-1],
            "pop_growth_pct": round((pop - pop20) / pop20 * 100, 2) if pop20 else None,
            "hex": list(centre), "x": round(cx), "y": round(cy), "tier": tier, "territory": len(terr), "counties": cs,
            "yields": y, "yields_est": sorted(yest), "gdp_by_industry": gdp_ind,
            "districts": dists, "title": title, "lq_source": emp_src, "capital": capital_of.get(cbsa),
            "lq_partial_codes": sorted(c for c in emp_partial),
            "workforce": workforce, "citizens": citizens, "income": income,
            "resources": {"plants": plants[cbsa][0], "plants_mw": round(plants[cbsa][1]), "mines": mines[cbsa][0],
                          "coal_mines": coal[cbsa][0], "coal_tons": round(coal[cbsa][1])},
            "infrastructure": {"ports": ports[cbsa][0], "port_tons": round(ports[cbsa][1]) if ports[cbsa][0] else None,
                               "airports": air[cbsa][0], "enplanements": round(air[cbsa][1]) if air[cbsa][0] else None},
            "military": {"bases": bases[cbsa][0], "armed_forces_residents": af},
            "wonders": wonders_by.get(cbsa, []),
        })

    # similar cities: cosine similarity on log-LQ sector vectors within ±1 tier
    for c in cities:
        v = vectors[c["id"]]
        nv = math.sqrt(sum(a * a for a in v)) or 1
        scored = []
        for o in cities:
            if o["id"] == c["id"] or abs(o["tier"] - c["tier"]) > 1:
                continue
            w = vectors[o["id"]]
            nw = math.sqrt(sum(a * a for a in w)) or 1
            scored.append((sum(a * b for a, b in zip(v, w)) / (nv * nw), o["id"]))
        scored.sort(reverse=True)
        c["similar"] = [i for _, i in scored[:RULES["similar_cities"]["value"]]]
    cities.sort(key=lambda c: -(c["pop"] or 0))
    util.write_json(util.web("cities"), {"district_types": DISTRICTS, "title_rules": TITLES, "sectors": SECTORS, "cities": cities})
    util.write_json(util.interim("_cities"), {"rules": RULES,
                                              "territory": {c["id"]: [list(h) for h in territory[c["id"]]] for c in cities},
                                              "centres": {c["id"]: c["hex"] for c in cities}})
