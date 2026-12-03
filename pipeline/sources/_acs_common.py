"""Shared parsing for the ACS table-based summary files (used by census_acs1 and census_acs5)."""
from ..core import cache, util


def _load(sid, fname):
    """-> {geo_id: {col: value}} with ACS jam values (negative sentinels) turned into None."""
    p = cache.source_dir(sid) / fname
    lines = p.read_text(encoding="latin-1").splitlines()
    header = lines[0].split("|")
    out = {}
    for ln in lines[1:]:
        if not ln:
            continue
        parts = ln.split("|")
        rec = {}
        for h, v in zip(header[1:], parts[1:]):
            if "_E" not in h:
                continue
            x = util.num(v)
            if x is not None and x < 0:  # -666666666 etc. = not available
                x = None
            rec[h] = x
        out[parts[0]] = rec
    return out


def _e(rec, table, line):
    return rec.get(f"{table.upper()}_E{line:03d}") if rec else None


def _sum(rec, table, lines):
    vals = [_e(rec, table, i) for i in lines]
    if any(v is None for v in vals):
        return None
    return sum(vals)


def _ratio(a, b, scale=100.0):
    if a is None or b in (None, 0):
        return None
    return round(a / b * scale, 2)


def _county_metrics(tab, g):
    R = lambda t: tab[t].get(g)
    pop = _e(R("b01003"), "b01003", 1)
    m = {
        "pop_acs": pop,
        "median_age": _e(R("b01002"), "b01002", 1),
        "median_hh_income": _e(R("b19013"), "b19013", 1),
        "median_rent": _e(R("b25064"), "b25064", 1),
        "median_home_value": _e(R("b25077"), "b25077", 1),
        "bachelors_pct": _ratio(_sum(R("b15003"), "b15003", range(22, 26)), _e(R("b15003"), "b15003", 1)),
        "poverty_pct": _ratio(_e(R("b17001"), "b17001", 2), _e(R("b17001"), "b17001", 1)),
        "broadband_pct": _ratio(_e(R("b28002"), "b28002", 4), _e(R("b28002"), "b28002", 1)),
        "commute_min": _ratio(_e(R("b08013"), "b08013", 1), _e(R("b08303"), "b08303", 1), 1.0),
        "wfh_pct": _ratio(_e(R("b08301"), "b08301", 21), _e(R("b08301"), "b08301", 1)),
        "transit_pct": _ratio(_e(R("b08301"), "b08301", 10), _e(R("b08301"), "b08301", 1)),
        "homeowner_pct": _ratio(_e(R("b25003"), "b25003", 2), _e(R("b25003"), "b25003", 1)),
        "uninsured_pct": _ratio(_sum(R("b27010"), "b27010", (17, 33, 50, 66)), _e(R("b27010"), "b27010", 1)),
        "veterans_pct": _ratio(_e(R("b21001"), "b21001", 2), _e(R("b21001"), "b21001", 1)),
        "armed_forces": _e(R("b23025"), "b23025", 6),
        "armed_forces_per_1k": _ratio(_e(R("b23025"), "b23025", 6), pop, 1000.0),
        "unemployment_pct": _ratio(_e(R("b23025"), "b23025", 5), _e(R("b23025"), "b23025", 3)),
        "foreign_born_pct": _ratio(_e(R("b05002"), "b05002", 13), _e(R("b05002"), "b05002", 1)),
    }
    return m


INDUSTRY_LINES = {  # C24030 male line -> label (female = line + 27)
    4: "Agriculture, forestry, fishing", 5: "Mining, oil & gas", 6: "Construction", 7: "Manufacturing",
    8: "Wholesale trade", 9: "Retail trade", 11: "Transportation & warehousing", 12: "Utilities",
    13: "Information", 15: "Finance & insurance", 16: "Real estate", 18: "Professional, scientific & technical",
    19: "Management of companies", 20: "Administrative & waste services", 22: "Educational services",
    23: "Health care & social assistance", 25: "Arts, entertainment & recreation", 26: "Accommodation & food",
    27: "Other services", 28: "Public administration",
}


def _metro_profile(tab, g):
    R = lambda t: tab[t].get(g)
    c10, a, cm, ed, bp, ind = R("c24010"), R("b01001"), R("b08301"), R("b15003"), R("b05002"), R("c24030")
    if c10 is None:
        return None
    occ = {
        "Management, business, science & arts": _sum(c10, "c24010", (3, 39)),
        "Service": _sum(c10, "c24010", (19, 55)),
        "Sales & office": _sum(c10, "c24010", (27, 63)),
        "Natural resources, construction & maintenance": _sum(c10, "c24010", (30, 66)),
        "Production, transportation & material moving": _sum(c10, "c24010", (34, 70)),
    }
    age = {
        "Under 18": _sum(a, "b01001", list(range(3, 7)) + list(range(27, 31))),
        "18–34": _sum(a, "b01001", list(range(7, 13)) + list(range(31, 37))),
        "35–64": _sum(a, "b01001", list(range(13, 20)) + list(range(37, 44))),
        "65+": _sum(a, "b01001", list(range(20, 26)) + list(range(44, 50))),
    }
    tot = _e(cm, "b08301", 1)
    pt = _e(cm, "b08301", 10)
    commute = {
        "Drove alone": _e(cm, "b08301", 3), "Carpool": _e(cm, "b08301", 4), "Public transit": pt,
        "Walk or bike": _sum(cm, "b08301", (18, 19)),
        "Other (taxi, motorcycle, other)": _sum(cm, "b08301", (16, 17, 20)),
        "Worked from home": _e(cm, "b08301", 21),
    }
    edu = {
        "No high school diploma": _sum(ed, "b15003", range(2, 17)),
        "High school / GED": _sum(ed, "b15003", (17, 18)),
        "Some college / associate": _sum(ed, "b15003", (19, 20, 21)),
        "Bachelor's": _e(ed, "b15003", 22),
        "Graduate or professional": _sum(ed, "b15003", (23, 24, 25)),
    }
    birth = {
        "Born in this state": _e(bp, "b05002", 3), "Born in another state": _e(bp, "b05002", 4),
        "Born in PR / island areas / abroad to U.S. parents": _e(bp, "b05002", 9),
        "Foreign-born": _e(bp, "b05002", 13),
    }
    industry = {lab: _sum(ind, "c24030", (ln, ln + 27)) for ln, lab in INDUSTRY_LINES.items()} if ind else None
    lf = _e(R("b23025"), "b23025", 3)
    return {
        "pop": _e(R("b01003"), "b01003", 1), "median_age": _e(R("b01002"), "b01002", 1),
        "median_hh_income": _e(R("b19013"), "b19013", 1), "median_rent": _e(R("b25064"), "b25064", 1),
        "median_home_value": _e(R("b25077"), "b25077", 1),
        "labor_force": lf, "unemployment_pct": _ratio(_e(R("b23025"), "b23025", 5), lf),
        "employed": _e(c10, "c24010", 1), "workers_commuting_total": tot,
        "groups": {"occupation": occ, "age": age, "commute": commute, "education": edu, "birthplace": birth},
        "industry": industry,
    }
