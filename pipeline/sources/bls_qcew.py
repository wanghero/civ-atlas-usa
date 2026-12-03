"""BLS Quarterly Census of Employment and Wages, 2025 annual averages (county, MSA, state, nation).

2025 is the headline year. The 2025 file suppresses far more cells than 2024 (e.g. private construction is
suppressed at state level in 18 states), so a cell suppressed in 2025 but disclosed in 2024 is carried forward:
2024 value x (area total employment 2025 / 2024). Those cells are listed in `carried` and flagged as estimates
downstream. A row absent in 2025 stays a true 0; nothing absent is filled."""
import csv
import io
import zipfile

from ..core import cache, util

META = {
    "id": "bls_qcew", "order": 11,
    "title": "QCEW 2025 Annual Averages (single file, all areas); 2024 used only to carry forward cells suppressed in 2025",
    "publisher": "U.S. Bureau of Labor Statistics", "year": 2025,
    "use": "粮食/生产/科技/文化 = 对应行业就业人数；城区区位商与城市称号（约 40 个行业）",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://www.bls.gov/cew/downloadable-data-files.htm",
}
YEAR, PREV = 2025, 2024
URL = "https://data.bls.gov/cew/data/files/{y}/csv/{y}_annual_singlefile.zip"

# industry_code -> ownership filter ("5" private, "0" all ownerships total, "*" sum of 1,2,3,5)
INDUSTRIES = {
    "10": "0",
    "11": "5", "21": "5", "22": "*", "23": "5", "31-33": "5", "42": "5", "44-45": "5", "48-49": "5",
    "51": "5", "52": "5", "53": "5", "54": "5", "55": "5", "56": "5", "61": "5", "62": "5", "71": "5",
    "72": "5", "81": "5",
    "211": "5", "212": "5", "2211": "*", "311": "5", "3241": "5", "325": "5", "3254": "5", "331": "5",
    "333": "5", "334": "5", "336": "5", "3361": "5", "3362": "5", "3363": "5", "3364": "5", "483": "5",
    "4883": "5", "481": "5", "4881": "5", "492": "5", "493": "5", "512": "5", "5132": "5", "518": "5",
    "5415": "5", "5417": "5", "522": "5", "523": "5", "524": "5", "551": "5", "711": "5", "712": "5",
    "7132": "5", "721": "5", "622": "*", "6112": "*", "6113": "*",
}
AREA_LEVELS = {"county", "msa", "state", "nation"}


def fetch():
    for y in (YEAR, PREV):
        cache.download(META["id"], URL.format(y=y), f"{y}_annual_singlefile.zip", validate=cache.not_html)


def _area_kind(fips):
    if fips == "US000":
        return "nation"
    if fips.startswith("C") and fips[1:].isdigit():
        return "msa"
    if fips.isdigit() and len(fips) == 5:
        return "state" if fips.endswith("000") else "county"
    return None


def _parse(year):
    p = cache.source_dir(META["id"]) / f"{year}_annual_singlefile.zip"
    out = {"nation": {}, "state": {}, "msa": {}, "county": {}}
    wages = {"nation": {}, "state": {}, "msa": {}, "county": {}}
    with zipfile.ZipFile(p) as z:
        name = next(n for n in z.namelist() if n.endswith(".csv"))
        with z.open(name) as fb:
            f = io.TextIOWrapper(fb, encoding="latin-1", newline="")
            rd = csv.reader(f)
            header = next(rd)
            ix = {h: i for i, h in enumerate(header)}
            ia, io_, ii, idc, iemp, iwg, isz = (ix["area_fips"], ix["own_code"], ix["industry_code"],
                                               ix["disclosure_code"], ix["annual_avg_emplvl"],
                                               ix["total_annual_wages"], ix["size_code"])
            for r in rd:
                ind = r[ii]
                rule = INDUSTRIES.get(ind)
                if rule is None or r[isz] != "0":
                    continue
                own = r[io_]
                if rule == "*":
                    if own not in ("1", "2", "3", "5"):
                        continue
                elif own != rule:
                    continue
                kind = _area_kind(r[ia])
                if kind is None:
                    continue
                area = r[ia]
                if kind == "county" or kind == "state":
                    key = area
                elif kind == "msa":
                    key = area[1:] + "0"  # QCEW 'C1242' -> CBSA '12420'
                else:
                    key = "US"
                suppressed = r[idc] == "N"
                emp = None if suppressed else util.num(r[iemp])
                d = out[kind].setdefault(key, {})
                if rule == "*":
                    # sum across ownerships; a suppressed component makes the sum a lower bound
                    cur = d.get(ind, {"v": 0, "partial": False})
                    if emp is None:
                        cur["partial"] = True
                    else:
                        cur["v"] += emp
                    d[ind] = cur
                else:
                    d[ind] = {"v": emp, "partial": False}
                    if ind == "10" and not suppressed:
                        wages[kind][key] = util.num(r[iwg])
    # flatten {"v","partial"}: fully suppressed -> None, partial sums flagged
    flat = {}
    flags = {}
    for kind, areas in out.items():
        flat[kind] = {}
        for a, inds in areas.items():
            row = {}
            for ind, cell in inds.items():
                v = cell["v"]
                if cell["partial"] and v == 0:
                    v = None
                row[ind] = v
                if cell["partial"] and v is not None:
                    flags.setdefault(kind, {}).setdefault(a, []).append(ind)
            flat[kind][a] = row
    return flat, flags, wages


def process():
    flat, flags, wages = _parse(YEAR)
    prev, _, _ = _parse(PREV)
    carried = {}
    for kind, areas in flat.items():
        for a, row in areas.items():
            old = prev.get(kind, {}).get(a)
            if not old:
                continue
            t_new, t_old = row.get("10"), old.get("10")
            if not t_new or not t_old:
                continue
            for ind, v in row.items():
                if v is None and old.get(ind) is not None:
                    row[ind] = round(old[ind] * t_new / t_old)
                    carried.setdefault(kind, {}).setdefault(a, []).append(ind)
    util.write_json(util.interim(META["id"]), {
        "year": YEAR, "carry_year": PREV, "industries": INDUSTRIES, "employment": flat, "lower_bound": flags,
        "carried": carried, "total_wages": wages,
        "notes": f"Annual average employment covered by unemployment insurance. Cells suppressed in {YEAR} but disclosed in {PREV} "
                 f"are carried forward ({PREV} value x area total-employment change) and listed in `carried`; other suppressed cells are null.",
    })
