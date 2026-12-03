"""Builder: county population and the five yields, then allocation to hexes.

County values are published numbers (PEP, BEA, QCEW) except where flagged:
* QCEW cells suppressed for confidentiality are filled from the state residual (state total minus
  disclosed counties), shared by county total employment -> flagged `est`.
* BEA merges some counties (Virginia independent cities, old Connecticut counties, old Alaska census
  areas, Kalawao). The state residual is shared among unmatched counties by QCEW total wages -> `est`.
* Puerto Rico is not in PEP or BEA county GDP: population comes from ACS 5-year, GDP is null.

Hex values are always estimates: each county's value is spread over its hexes in proportion to the
2020 tract population that falls in each hex.
"""
from collections import defaultdict

from ..core import hexgrid, proj, util

NAME = "economy"
INPUTS = ["interim:_grid", "interim:census_cenpop", "interim:census_pep", "interim:bea_gdp", "interim:bls_qcew",
          "interim:census_acs5", "interim:census_boundaries"]
OUTPUTS = ["interim:_economy"]

YIELDS = {
    "food": {"naics": ["11"], "label": "Food", "label_zh": "粮食",
             "desc": "Private employment in agriculture, forestry, fishing & hunting (NAICS 11), QCEW {year} annual average."},
    "production": {"naics": ["21", "23", "31-33"], "label": "Production", "label_zh": "生产",
                   "desc": "Private employment in mining (21), construction (23) and manufacturing (31-33), QCEW {year}."},
    "science": {"naics": ["54", "6112", "6113"], "label": "Science", "label_zh": "科技",
                "desc": "Private professional, scientific & technical services (54) plus junior colleges and universities of all ownerships (6112, 6113), QCEW {year}."},
    "culture": {"naics": ["71", "51"], "label": "Culture", "label_zh": "文化",
                "desc": "Private arts, entertainment & recreation (71) plus information (51: publishing, film, broadcasting, software), QCEW {year}."},
}


def build():
    G = util.read_json(util.interim("_grid"))
    T = util.read_json(util.interim("census_cenpop"))
    P = util.read_json(util.interim("census_pep"))
    BEA = util.read_json(util.interim("bea_gdp"))
    Q = util.read_json(util.interim("bls_qcew"))
    for spec in YIELDS.values():
        spec["desc"] = spec["desc"].replace("{year}", str(Q["year"]))
    ACS = util.read_json(util.interim("census_acs5"))
    B = util.read_json(util.interim("census_boundaries"))

    counties = {c["geoid"]: c for c in B["counties"] if proj.region_of_state(c["statefp"])}
    hexset = {(h["q"], h["r"]): h for h in G["hexes"]}
    county_hexes = defaultdict(list)  # fips -> [(hex, area share of hex)]
    for h in G["hexes"]:
        for f, s in h["shares"].items():
            county_hexes[f].append(((h["q"], h["r"]), s * h["cells"]))

    # ---- tract population into hexes ----
    tract_pop = defaultdict(lambda: defaultdict(float))  # fips -> hex -> pop2020
    county_pop2020 = defaultdict(float)
    unplaced = 0
    for fips, pop, lon, lat in T["rows"]:
        if fips not in counties or pop <= 0:
            continue
        reg = proj.region_of_state(fips[:2])
        x, y = proj.REGIONS[reg].forward(lon, lat)
        h = hexgrid.snap_to(hexset, *hexgrid.locate(x, y), max_ring=3)
        if h is None:
            hs = county_hexes.get(fips)
            if not hs:
                unplaced += 1
                continue
            h = max(hs, key=lambda t: t[1])[0]
        tract_pop[fips][h] += pop
        county_pop2020[fips] += pop

    def weights(fips):
        tp = tract_pop.get(fips)
        if tp:
            tot = sum(tp.values())
            return {h: v / tot for h, v in tp.items()}
        hs = county_hexes.get(fips, [])
        tot = sum(a for _, a in hs) or 1
        return {h: a / tot for h, a in hs}

    # ---- county table ----
    qc = Q["employment"]["county"]
    qs = Q["employment"]["state"]
    carried = Q.get("carried", {}).get("county", {})
    wages = Q["total_wages"]["county"]
    out = {}
    for fips, c in counties.items():
        st = fips[:2]
        rec = {"fips": fips, "state_fips": st, "est": []}
        pep = P["counties"].get(fips)
        if pep:
            rec["pop"] = pep["pop"][str(P["years"][-1])]
            rec["pop2020"] = pep["pop"]["2020"]
            rec["pop_growth_pct"] = round((rec["pop"] - rec["pop2020"]) / rec["pop2020"] * 100, 2) if rec["pop2020"] else None
            rec["pop_source"] = "census_pep"
        else:
            a = ACS["counties"].get(fips, {})
            rec["pop"] = a.get("pop_acs")
            rec["pop2020"] = None
            rec["pop_growth_pct"] = None
            rec["pop_source"] = "census_acs5"
            if rec["pop"] is not None:
                rec["est"].append("pop")
        jobs = qc.get(fips, {})
        rec["jobs_total"] = jobs.get("10")
        out[fips] = rec

    # QCEW yields with state-residual fill for suppressed cells
    for y, spec in YIELDS.items():
        for code in spec["naics"]:
            by_state = defaultdict(list)
            for fips in out:
                by_state[fips[:2]].append(fips)
            for st, fl in by_state.items():
                total = qs.get(st + "000", {}).get(code)
                # absent row = no covered establishments = a true 0; present-but-null = suppressed
                known = [(qc[f].get(code, 0) if f in qc else None) for f in fl]
                disclosed = sum(v for v in known if v is not None)
                missing = [f for f, v in zip(fl, known) if v is None]
                resid = None if total is None else max(total - disclosed, 0)
                wsum = sum((out[f]["jobs_total"] or 0) for f in missing)
                for f, v in zip(fl, known):
                    cur = out[f].setdefault(y, 0)
                    if cur is None:
                        continue
                    if v is not None:
                        out[f][y] = cur + v
                        if code in carried.get(f, ()) and y not in out[f]["est"]:
                            out[f]["est"].append(y)
                    elif resid is not None and wsum > 0 and out[f]["jobs_total"] is not None:
                        out[f][y] = cur + resid * out[f]["jobs_total"] / wsum
                        if y not in out[f]["est"]:
                            out[f]["est"].append(y)
                    else:
                        out[f][y] = None
        for f in out:
            if out[f].get(y) is not None:
                out[f][y] = round(out[f][y])

    # BEA GDP with residual fill for merged areas
    areas = BEA["areas"]
    for st in {f[:2] for f in out}:
        fl = [f for f in out if f[:2] == st]
        state_tot = (areas.get(st + "000") or {}).get("industries", {}).get("total")
        matched = {f: areas[f]["industries"].get("total") for f in fl if f in areas}
        for f, v in matched.items():
            out[f]["gdp"] = v
            out[f]["gdp_prev"] = areas[f].get("total_prev")
            out[f]["gdp_industries"] = areas[f]["industries"]
        unmatched = [f for f in fl if f not in areas]
        if not unmatched:
            continue
        if state_tot is None:
            for f in unmatched:
                out[f]["gdp"] = None
                out[f]["gdp_prev"] = None
                out[f]["gdp_industries"] = None
            continue
        resid = max(state_tot - sum(v for v in matched.values() if v is not None), 0)
        ws = {f: wages.get(f) or 0 for f in unmatched}
        wsum = sum(ws.values())
        for f in unmatched:
            share = ws[f] / wsum if wsum else 1 / len(unmatched)
            out[f]["gdp"] = round(resid * share)
            out[f]["gdp_prev"] = None
            out[f]["gdp_industries"] = None
            out[f]["est"].append("gold")
    for f in out:
        out[f]["gold"] = out[f].get("gdp")

    # ---- allocate to hexes ----
    hx = defaultdict(lambda: {"pop": 0.0, "gold": 0.0, "food": 0.0, "production": 0.0, "science": 0.0, "culture": 0.0,
                              "_null": set()})
    for fips, rec in out.items():
        w = weights(fips)
        for k in ("pop", "gold", "food", "production", "science", "culture"):
            v = rec.get(k)
            for h, s in w.items():
                if v is None:
                    hx[h]["_null"].add(k)
                else:
                    hx[h][k] += v * s
    hexes = {}
    for (q, r) in hexset:
        v = hx.get((q, r))
        if v is None:
            hexes[f"{q},{r}"] = {"pop": 0, "gold": 0, "food": 0, "production": 0, "science": 0, "culture": 0}
            continue
        hexes[f"{q},{r}"] = {k: (None if (k in v["_null"] and v[k] == 0) else round(v[k], 1 if k != "pop" else 0))
                             for k in ("pop", "gold", "food", "production", "science", "culture")}
        if hexes[f"{q},{r}"]["pop"] is not None:
            hexes[f"{q},{r}"]["pop"] = int(hexes[f"{q},{r}"]["pop"])

    for rec in out.values():
        rec.pop("gdp_industries_raw", None)
    # Totals of the mapped area (48 states + DC + Hawaii + Puerto Rico; Alaska is out of scope), summed
    # from the same county values the map shows, so the top bar adds up to what is drawn. The official
    # U.S. totals (50 states + DC) are kept beside them for reference.
    nat = Q["employment"]["nation"]["US"]
    msum = lambda k: round(sum(c[k] for c in out.values() if c.get(k) is not None))
    national = {
        "scope": "48 states + DC + Hawaii + Puerto Rico (Alaska excluded)",
        "pop": msum("pop"), "pop_year": P["years"][-1],
        "gdp": msum("gdp"), "gdp_year": BEA["year"],
        "food": msum("food"), "production": msum("production"), "science": msum("science"), "culture": msum("culture"),
        "official_us": {
            "scope": "50 states + DC",
            "pop": sum(s["pop"][str(P["years"][-1])] for k, s in P["states"].items() if k != "72"),
            "gdp": (areas.get("00000") or {}).get("industries", {}).get("total"),
            **{y: sum(nat.get(c) or 0 for c in YIELDS[y]["naics"]) for y in ("food", "production", "science", "culture")},
        },
    }
    national["gold"] = national["gdp"]
    util.write_json(util.interim("_economy"), {
        "counties": out, "hexes": hexes, "yields": YIELDS, "national": national,
        "gdp_year": BEA["year"], "qcew_year": Q["year"], "pop_year": P["years"][-1],
        "stats": {"unplaced_tracts": unplaced, "tract_counties": len(tract_pop)},
    })
