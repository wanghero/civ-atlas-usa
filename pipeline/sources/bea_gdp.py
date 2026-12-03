"""BEA CAGDP2: GDP by county and industry (current dollars)."""
import csv
import io
import zipfile

from ..core import cache, util

META = {
    "id": "bea_gdp", "order": 10,
    "title": "CAGDP2 — Gross Domestic Product by County and Metropolitan Area, by industry (current dollars)",
    "publisher": "U.S. Bureau of Economic Analysis", "year": 2024,
    "use": "金币 = GDP；城市分行业 GDP（都会区 = 成员县之和）",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://apps.bea.gov/regional/downloadzip.htm",
}
URL = "https://apps.bea.gov/regional/zip/CAGDP2.zip"
# BEA descriptions we keep (top-level industries); thousands of current dollars.
KEEP = {
    "All industry total": "total", "Private industries": "private",
    "Agriculture, forestry, fishing and hunting": "agriculture",
    "Mining, quarrying, and oil and gas extraction": "mining", "Utilities": "utilities",
    "Construction": "construction", "Manufacturing": "manufacturing", "Wholesale trade": "wholesale",
    "Retail trade": "retail", "Transportation and warehousing": "transportation", "Information": "information",
    "Finance, insurance, real estate, rental, and leasing": "finance_real_estate",
    "Professional and business services": "professional_business",
    "Educational services, health care, and social assistance": "education_health",
    "Arts, entertainment, recreation, accommodation, and food services": "arts_food",
    "Other services (except government and government enterprises)": "other_services",
    "Government and government enterprises": "government",
}


def fetch():
    cache.download(META["id"], URL, "CAGDP2.zip", validate=cache.not_html)


def process():
    p = cache.source_dir(META["id"]) / "CAGDP2.zip"
    with zipfile.ZipFile(p) as z:
        name = next(n for n in z.namelist() if "ALL_AREAS" in n and n.endswith(".csv"))
        text = z.read(name).decode("latin-1")
    rows = list(csv.reader(io.StringIO(text)))
    header = [h.strip() for h in rows[0]]
    years = [h for h in header if h.isdigit()]
    latest = years[-1]
    iy = header.index(latest)
    iprev = header.index(years[-2])
    out = {}
    for r in rows[1:]:
        if len(r) < len(header):
            continue
        fips = r[0].strip().strip('"').strip()
        desc = r[header.index("Description")].strip()
        key = KEEP.get(desc.rstrip(" 0123456789/"))
        if key is None:
            continue
        unit = r[header.index("Unit")].strip()
        if "Thousands of dollars" not in unit:
            continue
        v = util.num(r[iy])
        rec = out.setdefault(fips, {"name": r[1].strip(), "industries": {}})
        rec["industries"][key] = v * 1000 if v is not None else None
        if key == "total":
            pv = util.num(r[iprev])
            rec["total_prev"] = pv * 1000 if pv is not None else None
    util.write_json(util.interim(META["id"]), {"year": int(latest), "prev_year": int(years[-2]),
                                               "unit": "current US dollars", "areas": out})
