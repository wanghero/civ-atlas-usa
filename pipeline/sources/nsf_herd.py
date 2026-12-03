"""NSF NCSES Higher Education Research and Development (HERD) Survey, FY2025 short-form microdata."""
from ..core import cache, util

META = {
    "id": "nsf_herd", "order": 81,
    "title": "Higher Education Research and Development Survey, FY2025 (public microdata, standard form)",
    "publisher": "National Science Foundation, National Center for Science and Engineering Statistics", "year": 2025,
    "use": "奇观：研发经费最高的研究型大学；城市科技指标",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://ncses.nsf.gov/surveys/higher-education-research-development",
}
URL = "https://ncses.nsf.gov/821/assets/0/files/higher_education_r_and_d_{y}.zip"
YEAR = 2025


def fetch():
    cache.download(META["id"], URL.format(y=YEAR), f"herd_{YEAR}.zip", validate=cache.not_html)


def process():
    text = util.zip_member_text(cache.source_dir(META["id"]) / f"herd_{YEAR}.zip", ".csv", encoding="latin-1")
    rows = util.read_csv_text(text)
    inst = {}
    for r in rows:
        iid = r["inst_id"]
        rec = inst.setdefault(iid, {"inst_id": iid, "ipeds_unitid": r.get("ipeds_unitid"), "name": r.get("inst_name_long"),
                                    "city": r.get("inst_city"), "state": r.get("inst_state_code"),
                                    "rd_total_thousands": None, "rd_federal_thousands": None, "has_med_school": r.get("med_sch_flag")})
        q = (r.get("questionnaire_no") or "").strip()
        row = (r.get("row") or "").strip().lower()
        col = (r.get("column") or "").strip().lower()
        val = util.num(r.get("data"))
        # Question 1 "Source": 01.g = total R&D expenditures, 01.a = federally financed
        if q == "01.g":
            rec["rd_total_thousands"] = val
        elif q == "01.a":
            rec["rd_federal_thousands"] = val
    util.write_json(util.interim(META["id"]), {"fiscal_year": YEAR, "unit": "thousands of current dollars",
                                               "institutions": list(inst.values())})
