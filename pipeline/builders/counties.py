"""Builder: the county table behind every lens, plus lens definitions."""
from collections import defaultdict

from ..core import hexgrid, util

NAME = "counties"
INPUTS = ["interim:_grid", "interim:_terrain", "interim:_economy", "interim:census_acs5", "interim:cdc_places",
          "interim:asarb_religion", "interim:fema_declarations", "interim:census_boundaries", "interim:census_cbsa"]
OUTPUTS = ["web:counties", "web:lenses"]

ACS5 = "2020–2024 ACS 5-year"
F = {  # field -> FieldMeta
    "pop": dict(label="Population", label_zh="人口", unit="people", source=["census_pep", "census_acs5"], year="2025", format="int",
                desc="Census PEP Vintage 2025 (July 1, 2025). Puerto Rico: ACS 5-year (estimated)."),
    "pop_growth_pct": dict(label="Population growth 2020–2025", label_zh="人口增长 2020–2025", unit="%", source=["census_pep"], year="2020–2025", format="pct",
                           desc="(July 2025 − July 2020) / July 2020."),
    "density": dict(label="Population density", label_zh="人口密度", unit="people/km²", source=["census_pep", "census_boundaries"], year="2025", format="float",
                    desc="Population / Census land area."),
    "gdp": dict(label="GDP", label_zh="GDP（金币）", unit="USD", source=["bea_gdp"], year="2024", format="usd",
                desc="BEA CAGDP2 all-industry GDP, current dollars."),
    "gdp_per_capita": dict(label="GDP per person", label_zh="人均 GDP", unit="USD", source=["bea_gdp", "census_pep"], year="2024/2025", format="usd",
                           desc="BEA county GDP / PEP population. Commuter-heavy job centres look high, bedroom counties low."),
    "jobs_total": dict(label="Covered jobs", label_zh="就业人数", unit="jobs", source=["bls_qcew"], year="2024", format="int",
                       desc="QCEW annual average employment, all ownerships."),
    "food": dict(label="Food (agriculture jobs)", label_zh="粮食（农林渔就业）", unit="jobs", source=["bls_qcew"], year="2024", format="int"),
    "production": dict(label="Production (mining, construction, manufacturing jobs)", label_zh="生产（采矿/建筑/制造就业）", unit="jobs", source=["bls_qcew"], year="2024", format="int"),
    "science": dict(label="Science (professional & scientific services, universities)", label_zh="科技（专业科技服务/高校就业）", unit="jobs", source=["bls_qcew"], year="2024", format="int"),
    "culture": dict(label="Culture (arts, entertainment, information jobs)", label_zh="文化（文娱/信息业就业）", unit="jobs", source=["bls_qcew"], year="2024", format="int"),
    "production_share": dict(label="Production share of jobs", label_zh="生产类就业占比", unit="%", source=["bls_qcew"], year="2024", format="pct"),
    "median_hh_income": dict(label="Median household income", label_zh="家庭收入中位数", unit="USD", source=["census_acs5"], year=ACS5, format="usd"),
    "poverty_pct": dict(label="Poverty rate", label_zh="贫困率", unit="%", source=["census_acs5"], year=ACS5, format="pct"),
    "unemployment_pct": dict(label="Unemployment rate", label_zh="失业率", unit="%", source=["census_acs5"], year=ACS5, format="pct"),
    "median_age": dict(label="Median age", label_zh="年龄中位数", unit="years", source=["census_acs5"], year=ACS5, format="float"),
    "bachelors_pct": dict(label="Bachelor's degree or higher (25+)", label_zh="本科及以上学历（25 岁以上）", unit="%", source=["census_acs5"], year=ACS5, format="pct"),
    "broadband_pct": dict(label="Households with broadband", label_zh="宽带覆盖（家庭）", unit="%", source=["census_acs5"], year=ACS5, format="pct"),
    "homeowner_pct": dict(label="Homeownership rate", label_zh="住房自有率", unit="%", source=["census_acs5"], year=ACS5, format="pct"),
    "median_home_value": dict(label="Median home value", label_zh="房价中位数", unit="USD", source=["census_acs5"], year=ACS5, format="usd"),
    "median_rent": dict(label="Median gross rent", label_zh="房租中位数", unit="USD/month", source=["census_acs5"], year=ACS5, format="usd"),
    "commute_min": dict(label="Mean commute time", label_zh="平均通勤时间", unit="minutes", source=["census_acs5"], year=ACS5, format="float"),
    "wfh_pct": dict(label="Worked from home", label_zh="居家办公比例", unit="%", source=["census_acs5"], year=ACS5, format="pct"),
    "transit_pct": dict(label="Commute by public transit", label_zh="公共交通通勤比例", unit="%", source=["census_acs5"], year=ACS5, format="pct"),
    "foreign_born_pct": dict(label="Foreign-born", label_zh="外国出生人口比例", unit="%", source=["census_acs5"], year=ACS5, format="pct"),
    "uninsured_pct": dict(label="No health insurance", label_zh="无医保比例", unit="%", source=["census_acs5"], year=ACS5, format="pct"),
    "veterans_pct": dict(label="Veterans (civilians 18+)", label_zh="退伍军人比例（18 岁以上平民）", unit="%", source=["census_acs5"], year=ACS5, format="pct"),
    "armed_forces_per_1k": dict(label="Active-duty armed forces per 1,000 residents", label_zh="现役军人（每千人）", unit="per 1,000", source=["census_acs5"], year=ACS5, format="float",
                                desc="ACS B23025 'In Armed Forces' (16+), by place of residence."),
    "obesity_pct": dict(label="Adult obesity", label_zh="成人肥胖率", unit="%", source=["cdc_places"], year="2023 BRFSS (PLACES 2025)", format="pct", estimated=True,
                        desc="Model-based small-area estimate, age-adjusted."),
    "diabetes_pct": dict(label="Diagnosed diabetes", label_zh="糖尿病患病率", unit="%", source=["cdc_places"], year="2023 BRFSS (PLACES 2025)", format="pct", estimated=True),
    "smoking_pct": dict(label="Current smoking", label_zh="吸烟率", unit="%", source=["cdc_places"], year="2023 BRFSS (PLACES 2025)", format="pct", estimated=True),
    "depression_pct": dict(label="Depression", label_zh="抑郁症患病率", unit="%", source=["cdc_places"], year="2023 BRFSS (PLACES 2025)", format="pct", estimated=True),
    "inactivity_pct": dict(label="No leisure-time physical activity", label_zh="缺乏运动比例", unit="%", source=["cdc_places"], year="2023 BRFSS (PLACES 2025)", format="pct", estimated=True),
    "adherents_rate": dict(label="Religious adherents per 1,000 residents", label_zh="宗教信众（每千人）", unit="per 1,000", source=["asarb_religion"], year="2020", format="float",
                           desc="Adherents of 372 participating groups / 2020 population × 1000. Groups that did not participate are missing."),
    "largest_group": dict(label="Largest religious body", label_zh="最大宗教团体", unit="category", source=["asarb_religion"], year="2020", format="cat"),
    "disasters": dict(label="Federal disaster declarations since 2000", label_zh="2000 年以来联邦灾害声明次数", unit="declarations", source=["fema_declarations"], year="2000–2026", format="int",
                      desc="Distinct disaster numbers designating the county; COVID-19 (Biological) excluded."),
    "disaster_top": dict(label="Most frequent declared hazard", label_zh="最常见灾害类型", unit="category", source=["fema_declarations"], year="2000–2026", format="cat"),
    "forest_pct": dict(label="Forest cover", label_zh="森林覆盖率", unit="%", source=["mrlc_nlcd"], year="2021 (L48)", format="pct", estimated=True,
                       desc="Approximated from the land-cover shares of the hexes overlapping the county (area-weighted)."),
    "cropland_pct": dict(label="Cropland and pasture", label_zh="农田与牧草地占比", unit="%", source=["mrlc_nlcd"], year="2021 (L48)", format="pct", estimated=True,
                         desc="Approximated from hex land-cover shares (area-weighted)."),
    "landcover": dict(label="Dominant land cover", label_zh="主要土地覆盖", unit="category", source=["mrlc_nlcd"], year="2021 (L48)", format="cat", estimated=True),
    "cbsa": dict(label="Metro / micro area", label_zh="所属都会区", unit="code", source=["census_cbsa"], year="2023", format="cat"),
}

LENSES = [
    ("income", "median_hh_income", "economy", "seq", "gold"),
    ("poverty", "poverty_pct", "economy", "seq", "ember"),
    ("unemployment", "unemployment_pct", "economy", "seq", "ember"),
    ("gdp_pc", "gdp_per_capita", "economy", "seq", "gold"),
    ("production_share", "production_share", "economy", "seq", "iron"),
    ("density", "density", "people", "seq", "dusk"),
    ("growth", "pop_growth_pct", "people", "div", "growth"),
    ("age", "median_age", "people", "seq", "dusk"),
    ("foreign_born", "foreign_born_pct", "people", "seq", "teal"),
    ("education", "bachelors_pct", "knowledge", "seq", "science"),
    ("broadband", "broadband_pct", "knowledge", "seq", "science"),
    ("homeownership", "homeowner_pct", "housing", "seq", "teal"),
    ("home_value", "median_home_value", "housing", "seq", "gold"),
    ("rent", "median_rent", "housing", "seq", "gold"),
    ("commute", "commute_min", "housing", "seq", "dusk"),
    ("wfh", "wfh_pct", "housing", "seq", "teal"),
    ("obesity", "obesity_pct", "health", "seq", "ember"),
    ("diabetes", "diabetes_pct", "health", "seq", "ember"),
    ("uninsured", "uninsured_pct", "health", "seq", "ember"),
    ("depression", "depression_pct", "health", "seq", "ember"),
    ("veterans", "veterans_pct", "military", "seq", "iron"),
    ("armed_forces", "armed_forces_per_1k", "military", "seq", "iron"),
    ("religion", "adherents_rate", "culture", "seq", "faith"),
    ("religion_group", "largest_group", "culture", "cat", None),
    ("disasters", "disasters", "hazard", "seq", "ember"),
    ("disaster_type", "disaster_top", "hazard", "cat", None),
    ("forest", "forest_pct", "land", "seq", "forest"),
    ("landcover", "landcover", "land", "cat", None),
]
LOG_FIELDS = {"density", "median_home_value", "gdp_per_capita"}
CAVEATS = {
    "gdp_pc": ("GDP is measured where work happens, population where people live.", "GDP 按工作地统计、人口按居住地统计：通勤中心偏高、卧城偏低。"),
    "religion": ("Not a government statistic; non-participating groups (incl. many historically Black denominations) are under-counted.", "非政府统计；未参与普查的团体（包括多个传统黑人教会）被低估。"),
    "religion_group": ("Largest participating body by adherents; 'Catholic Church' is one body while Protestants are split across many.", "按信众人数最多的单一参与团体；天主教为单一团体而新教分为许多团体。"),
    "disasters": ("Declarations reflect politics and administrative practice as well as hazards.", "灾害声明数量也受政治与行政惯例影响，并非纯粹的灾害强度。"),
    "obesity": ("Model-based estimates (BRFSS + demographics), not direct county measurements.", "基于模型的小区域估算，不是县级直接测量。"),
    "diabetes": ("Model-based estimates (BRFSS + demographics).", "基于模型的小区域估算。"),
    "depression": ("Model-based estimates (BRFSS + demographics).", "基于模型的小区域估算。"),
    "forest": ("Approximated from 25 km hexes; NLCD years differ by region (L48 2021, HI/PR 2001).", "由 25 公里六边形近似；各地区 NLCD 年份不同（本土 2021、夏威夷/波多黎各 2001）。"),
    "landcover": ("Approximated from 25 km hexes.", "由 25 公里六边形近似。"),
    "armed_forces": ("Counted where service members live, from a 5-year sample; small counties are noisy.", "按居住地统计的 5 年样本，小县误差大。"),
    "growth": ("Puerto Rico has no county estimates in PEP Vintage 2025.", "PEP 2025 年版无波多黎各市镇数据。"),
}
LC_LABELS = {"forest": "Forest", "crop": "Cropland", "pasture": "Pasture/hay", "grass": "Grassland",
             "shrub": "Shrubland", "wetland": "Wetland", "developed": "Developed", "barren": "Barren", "water": "Water", "ice": "Ice/snow"}


def build():
    G = util.read_json(util.interim("_grid"))
    TR = util.read_json(util.interim("_terrain"))["hexes"]
    EC = util.read_json(util.interim("_economy"))
    ACS = util.read_json(util.interim("census_acs5"))["counties"]
    PL = util.read_json(util.interim("cdc_places"))["counties"]
    RE = util.read_json(util.interim("asarb_religion"))["counties"]
    FE = util.read_json(util.interim("fema_declarations"))["counties"]
    B = util.read_json(util.interim("census_boundaries"))
    CB = util.read_json(util.interim("census_cbsa"))
    cbsa_of = {m["county"]: m["cbsa"] for m in CB["members"]}
    names = {c["geoid"]: c for c in B["counties"]}

    # label points + approximate land cover per county from hexes
    acc = defaultdict(lambda: [0.0, 0.0, 0.0])
    lc_acc = defaultdict(lambda: defaultdict(float))
    for h in G["hexes"]:
        cx, cy = hexgrid.center(h["q"], h["r"])
        lc = TR[f"{h['q']},{h['r']}"]["lc"]
        for f, s in h["shares"].items():
            w = s * h["cells"]
            a = acc[f]
            a[0] += cx * w
            a[1] += cy * w
            a[2] += w
            if lc:
                for k, v in lc.items():
                    lc_acc[f][k] += v * w
                lc_acc[f]["_w"] += w

    fields = ["fips", "name", "state", "x", "y"] + list(F.keys()) + ["est"]
    rows = []
    for fips, e in EC["counties"].items():
        c = names[fips]
        a = ACS.get(fips, {})
        pl = PL.get(fips, {})
        re = RE.get(fips, {})
        fe = FE.get(fips)
        x, y, w = acc.get(fips, (0, 0, 0))
        lca = lc_acc.get(fips)
        est = list(e["est"])
        rec = {"fips": fips, "name": c["name"], "state": c["state_abbr"],
               "x": round(x / w) if w else None, "y": round(y / w) if w else None}
        area_km2 = (c["aland"] or 0) / 1e6
        pop = e["pop"]
        rec["pop"] = pop
        rec["pop_growth_pct"] = e["pop_growth_pct"]
        rec["density"] = round(pop / area_km2, 2) if pop is not None and area_km2 > 0 else None
        rec["gdp"] = e["gdp"]
        rec["gdp_per_capita"] = round(e["gdp"] / pop) if e["gdp"] is not None and pop else None
        if "gold" in est:
            est.append("gdp")
            est.append("gdp_per_capita")
        rec["jobs_total"] = e["jobs_total"]
        for k in ("food", "production", "science", "culture"):
            rec[k] = e.get(k)
        rec["production_share"] = (round(e["production"] / e["jobs_total"] * 100, 2)
                                   if e.get("production") is not None and e["jobs_total"] else None)
        for k in ("median_hh_income", "poverty_pct", "unemployment_pct", "median_age", "bachelors_pct", "broadband_pct",
                  "homeowner_pct", "median_home_value", "median_rent", "commute_min", "wfh_pct", "transit_pct",
                  "foreign_born_pct", "uninsured_pct", "veterans_pct", "armed_forces_per_1k"):
            rec[k] = a.get(k)
        for k in ("obesity_pct", "diabetes_pct", "smoking_pct", "depression_pct", "inactivity_pct"):
            rec[k] = pl.get(k)
        rate = re.get("adherents_rate")
        if rate is None and re.get("adherents") is not None and e.get("pop2020"):
            rate = round(re["adherents"] / e["pop2020"] * 1000, 1)
        rec["adherents_rate"] = rate
        rec["largest_group"] = re.get("largest_group")
        rec["disasters"] = fe["declarations"] if fe else (0 if fips[:2] != "72" or FE else None)
        rec["disaster_top"] = fe["top_type"] if fe else None
        if lca and lca["_w"] > 0:
            sh = {k: v / lca["_w"] for k, v in lca.items() if k != "_w"}
            rec["forest_pct"] = round(sh.get("forest", 0) * 100, 1)
            rec["cropland_pct"] = round((sh.get("crop", 0) + sh.get("pasture", 0)) * 100, 1)
            land = {k: v for k, v in sh.items() if k != "water"}
            rec["landcover"] = LC_LABELS[max(land, key=land.get)] if land else None
        else:
            rec["forest_pct"] = rec["cropland_pct"] = rec["landcover"] = None
        rec["cbsa"] = cbsa_of.get(fips)
        rec["est"] = sorted(set(est)) or None
        rows.append(rec)
    rows.sort(key=lambda r: r["fips"])
    meta = {k: dict(v, estimated=v.get("estimated", False)) for k, v in F.items()}
    meta["gdp_per_capita"]["year"] = f"{EC['gdp_year']}/{EC['pop_year']}"
    meta["gdp"]["year"] = str(EC["gdp_year"])
    for m in meta.values():  # vintages come from the data, never from constants
        if m.get("source") == ["bls_qcew"]:
            m["year"] = str(EC["qcew_year"])
    util.write_json(util.web("counties"), {"fields": fields, "rows": [[r.get(f) for f in fields] for r in rows], "meta": meta})

    lenses = []
    for lid, field, group, scale, pal in LENSES:
        m = F[field]
        vals = sorted(r[field] for r in rows if isinstance(r.get(field), (int, float)))
        lens = {"id": lid, "title": m["label"], "title_zh": m["label_zh"], "field": field, "group": group,
                "scale": scale, "palette": pal, "unit": m["unit"], "format": m["format"], "source": m["source"],
                "year": m["year"], "log": field in LOG_FIELDS, "estimated": bool(m.get("estimated")),
                "desc": m.get("desc", "")}
        if scale in ("seq", "div") and vals:
            lo, hi = util.quantile(vals, 0.02), util.quantile(vals, 0.98)
            if scale == "div":
                mx = max(abs(lo), abs(hi))
                lo, hi = -mx, mx
            lens["domain"] = [round(lo, 3), round(hi, 3)]
            lens["coverage"] = {"with_data": len(vals), "null": len(rows) - len(vals)}
        if scale == "cat":
            counts = defaultdict(int)
            for r in rows:
                if r.get(field):
                    counts[r[field]] += 1
            top = sorted(counts, key=counts.get, reverse=True)
            lens["categories"] = top[:11]
            lens["other_label"] = "Other"
            lens["coverage"] = {"with_data": sum(counts.values()), "null": len(rows) - sum(counts.values())}
        cv = CAVEATS.get(lid)
        lens["caveat"], lens["caveat_zh"] = cv if cv else ("", "")
        lenses.append(lens)
    util.write_json(util.web("lenses"), lenses)
