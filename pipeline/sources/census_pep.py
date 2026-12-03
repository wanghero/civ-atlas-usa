"""Census Population Estimates Program, Vintage 2025: county, state and CBSA annual population."""
from ..core import cache, util

META = {
    "id": "census_pep", "order": 5,
    "title": "Population Estimates, Vintage 2025 (April 2020 – July 2025): counties, states, CBSAs",
    "publisher": "U.S. Census Bureau, Population Estimates Program", "year": 2025,
    "use": "最新人口、2020→2025 人口增长（县、州、都会区）",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://www.census.gov/programs-surveys/popest.html",
}
URLS = {
    "co-est2025-alldata.csv": "https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/totals/co-est2025-alldata.csv",
    "cbsa-est2025-alldata.csv": "https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/metro/totals/cbsa-est2025-alldata.csv",
}
YEARS = list(range(2020, 2026))


def fetch():
    for f, u in URLS.items():
        cache.download(META["id"], u, f, validate=cache.not_html)


def _series(r):
    return {y: util.num(r.get(f"POPESTIMATE{y}")) for y in YEARS}


def process():
    d = cache.source_dir(META["id"])
    counties, states = {}, {}
    for r in util.read_csv(d / "co-est2025-alldata.csv", encoding="latin-1"):
        s = _series(r)
        rec = {"base2020": util.num(r.get("ESTIMATESBASE2020")), "pop": s,
               "births": util.num(r.get("BIRTHS2025")), "deaths": util.num(r.get("DEATHS2025")),
               "intl_mig": util.num(r.get("INTERNATIONALMIG2025")), "dom_mig": util.num(r.get("DOMESTICMIG2025"))}
        if r["SUMLEV"] == "040":
            states[r["STATE"]] = dict(rec, name=r["STNAME"])
        elif r["SUMLEV"] == "050":
            counties[r["STATE"] + r["COUNTY"]] = dict(rec, name=r["CTYNAME"])
    cbsa = {}
    for r in util.read_csv(d / "cbsa-est2025-alldata.csv", encoding="latin-1"):
        if r.get("LSAD") in ("Metropolitan Statistical Area", "Micropolitan Statistical Area") and not r.get("STCOU"):
            cbsa[r["CBSA"]] = {"name": r["NAME"], "lsad": r["LSAD"], "pop": _series(r),
                               "base2020": util.num(r.get("ESTIMATESBASE2020"))}
    util.write_json(util.interim(META["id"]), {"years": YEARS, "counties": counties, "states": states, "cbsa": cbsa})
