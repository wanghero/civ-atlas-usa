"""CDC PLACES: model-based county estimates of health measures (age-adjusted prevalence)."""
import json
import urllib.parse

from ..core import cache, util

META = {
    "id": "cdc_places", "order": 20,
    "title": "PLACES: Local Data for Better Health, County Data (2025 release)",
    "publisher": "Centers for Disease Control and Prevention", "year": 2025,
    "use": "健康透镜：肥胖、糖尿病、吸烟、抑郁、缺乏运动、无医保（年龄调整患病率，模型估算）",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://www.cdc.gov/places/",
}
DATASET = "https://data.cdc.gov/resource/swc5-untb.csv"
MEASURES = {"OBESITY": "obesity_pct", "DIABETES": "diabetes_pct", "CSMOKING": "smoking_pct",
            "DEPRESSION": "depression_pct", "LPA": "inactivity_pct", "BPHIGH": "high_bp_pct",
            "GHLTH": "poor_health_pct"}


def fetch():
    where = "datavaluetypeid='AgeAdjPrv' AND measureid in(" + ",".join(f"'{m}'" for m in MEASURES) + ")"
    q = {"$select": "year,locationid,locationname,stateabbr,measureid,data_value,low_confidence_limit,high_confidence_limit",
         "$where": where, "$limit": "50000"}
    cache.download(META["id"], DATASET + "?" + urllib.parse.urlencode(q), "places_county_ageadj.csv",
                   validate=cache.not_html)


def process():
    rows = util.read_csv(cache.source_dir(META["id"]) / "places_county_ageadj.csv")
    out = {}
    years = set()
    for r in rows:
        key = MEASURES.get(r["measureid"])
        if not key:
            continue
        years.add(r["year"])
        out.setdefault(r["locationid"].zfill(5), {})[key] = util.num(r["data_value"])
    util.write_json(util.interim(META["id"]), {"data_years": sorted(years), "measures": MEASURES, "counties": out})
