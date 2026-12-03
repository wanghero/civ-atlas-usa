"""Builder: state table (population series, GDP, ACS, defense, billion-dollar disasters)."""
from ..core import proj, util

NAME = "states"
INPUTS = ["interim:census_boundaries", "interim:census_pep", "interim:bea_gdp", "interim:census_acs1", "interim:census_acs5", "interim:_economy",
          "web:military", "interim:ncei_billions", "interim:fema_declarations", "interim:bls_qcew"]
OUTPUTS = ["web:states"]

META = {
    "pop": dict(label="Population (2025)", label_zh="人口（2025）", unit="people", source=["census_pep"], year="2025", format="int"),
    "pop_growth_pct": dict(label="Population growth 2020–2025", label_zh="人口增长", unit="%", source=["census_pep"], year="2020–2025", format="pct"),
    "net_domestic_migration": dict(label="Net domestic migration (2025)", label_zh="国内净迁入（2025）", unit="people", source=["census_pep"], year="2024–2025", format="int"),
    "net_intl_migration": dict(label="Net international migration (2025)", label_zh="国际净迁入（2025）", unit="people", source=["census_pep"], year="2024–2025", format="int"),
    "gdp": dict(label="GDP", label_zh="GDP", unit="USD", source=["bea_gdp"], year="2024", format="usd"),
    "gdp_growth_pct": dict(label="Nominal GDP growth (1 yr)", label_zh="名义 GDP 增长（1 年）", unit="%", source=["bea_gdp"], year="", format="pct"),
    "gdp_per_capita": dict(label="GDP per person", label_zh="人均 GDP", unit="USD", source=["bea_gdp", "census_pep"], year="", format="usd"),
    "food": dict(label="Food jobs", label_zh="粮食就业", unit="jobs", source=["bls_qcew"], year="2024", format="int"),
    "production": dict(label="Production jobs", label_zh="生产就业", unit="jobs", source=["bls_qcew"], year="2024", format="int"),
    "science": dict(label="Science jobs", label_zh="科技就业", unit="jobs", source=["bls_qcew"], year="2024", format="int"),
    "culture": dict(label="Culture jobs", label_zh="文化就业", unit="jobs", source=["bls_qcew"], year="2024", format="int"),
    "median_hh_income": dict(label="Median household income", label_zh="家庭收入中位数", unit="USD", source=["census_acs1"], year="2024 ACS 1-yr", format="usd"),
    "median_home_value": dict(label="Median home value", label_zh="房价中位数", unit="USD", source=["census_acs1"], year="2024 ACS 1-yr", format="usd"),
    "median_rent": dict(label="Median gross rent", label_zh="房租中位数", unit="USD/month", source=["census_acs1"], year="2024 ACS 1-yr", format="usd"),
    "unemployment_pct": dict(label="Unemployment rate", label_zh="失业率", unit="%", source=["census_acs1"], year="2024 ACS 1-yr", format="pct"),
    "bachelors_pct": dict(label="Bachelor's or higher", label_zh="本科及以上", unit="%", source=["census_acs5"], year="2020–2024 ACS 5-yr", format="pct"),
    "poverty_pct": dict(label="Poverty rate", label_zh="贫困率", unit="%", source=["census_acs5"], year="2020–2024 ACS 5-yr", format="pct"),
    "homeowner_pct": dict(label="Homeownership rate", label_zh="住房自有率", unit="%", source=["census_acs5"], year="2020–2024 ACS 5-yr", format="pct"),
    "veterans_pct": dict(label="Veterans", label_zh="退伍军人比例", unit="%", source=["census_acs5"], year="2020–2024 ACS 5-yr", format="pct"),
    "active_duty": dict(label="Active-duty personnel (duty station)", label_zh="现役军人（驻地）", unit="people", source=["dmdc_personnel"], year="Sep 2026", format="int"),
    "guard_reserve": dict(label="Guard & Reserve", label_zh="国民警卫队与预备役", unit="people", source=["dmdc_personnel"], year="Sep 2026", format="int"),
    "dod_civilians": dict(label="DoD civilians", label_zh="国防部文职", unit="people", source=["dmdc_personnel"], year="Sep 2026", format="int"),
    "defense_spending": dict(label="Defense spending in state", label_zh="州内国防支出", unit="USD", source=["oldcc_spending"], year="FY2024", format="usd"),
    "defense_pct_gdp": dict(label="Defense spending, % of state GDP", label_zh="国防支出占州 GDP", unit="%", source=["oldcc_spending"], year="FY2024", format="pct"),
    "billion_disasters": dict(label="Billion-dollar disasters affecting the state (1980–2024)", label_zh="十亿美元级灾害次数（1980–2024）", unit="events", source=["ncei_billions"], year="1980–2024", format="int"),
    "fema_declarations": dict(label="County disaster designations since 2000", label_zh="2000 年以来县级灾害指定次数", unit="designations", source=["fema_declarations"], year="2000–2026", format="int"),
}


SECTOR_LABELS = {
    "11": ["Agriculture, forestry & fishing", "农林渔业"], "21": ["Mining, oil & gas", "采矿与油气"], "22": ["Utilities", "公用事业"],
    "23": ["Construction", "建筑"], "31-33": ["Manufacturing", "制造"], "42": ["Wholesale trade", "批发"], "44-45": ["Retail trade", "零售"],
    "48-49": ["Transportation & warehousing", "运输仓储"], "51": ["Information", "信息"], "52": ["Finance & insurance", "金融保险"],
    "53": ["Real estate", "房地产"], "54": ["Professional & technical services", "专业技术服务"], "55": ["Management of companies", "企业管理"],
    "56": ["Administrative & support", "行政支持"], "61": ["Educational services", "教育服务"], "62": ["Health care & social assistance", "医疗与社会救助"],
    "71": ["Arts & recreation", "文娱"], "72": ["Accommodation & food", "住宿餐饮"], "81": ["Other services", "其他服务"],
}


def build():
    I = lambda n: util.read_json(util.interim(n))
    B, P, BEA, EC, NC, FE = I("census_boundaries"), I("census_pep"), I("bea_gdp"), I("_economy"), I("ncei_billions"), I("fema_declarations")
    A1, A5 = I("census_acs1"), I("census_acs5")
    MIL = util.read_json(util.web("military"))["states"]
    yr = str(P["years"][-1])
    META["gdp"]["year"] = str(BEA["year"])
    Q = I("bls_qcew")
    qy = str(Q["year"])
    sectors = {}
    for m in META.values():  # vintages come from the data, never from constants
        if m.get("source") == ["bls_qcew"]:
            m["year"] = qy
        elif m.get("source") == ["census_acs1"]:
            m["year"] = f"{A1['vintage']} ACS 1-yr"
        elif m.get("source") == ["census_acs5"]:
            m["year"] = f"{A5['vintage'].replace('-', '–')} ACS 5-yr"
    META["gdp_growth_pct"]["year"] = f"{BEA['prev_year']}–{BEA['year']}"
    META["gdp_per_capita"]["year"] = f"{BEA['year']}/{yr}"
    fields = ["fips", "abbr", "name", "region"] + list(META.keys())
    rows = []
    for s in sorted(B["states"], key=lambda s: s["statefp"]):
        st = s["statefp"]
        if proj.region_of_state(st) is None:
            continue
        pep = P["states"].get(st)
        gdp = (BEA["areas"].get(st + "000") or {}).get("industries", {}).get("total")
        gprev = (BEA["areas"].get(st + "000") or {}).get("total_prev")
        a1 = A1["states"].get(st) or {}
        a5 = A5["states"].get(st) or {}
        m = MIL.get(s["abbr"], {})
        dm, ol = m.get("dmdc") or {}, m.get("oldcc") or {}
        cs = [c for f, c in EC["counties"].items() if f[:2] == st]
        pop = pep["pop"][yr] if pep else a5.get("pop_acs")

        def ysum(k):
            vs = [c.get(k) for c in cs]
            return None if not vs or any(v is None for v in vs) else round(sum(vs))
        rec = {
            "fips": st, "abbr": s["abbr"], "name": s["name"], "region": "hi" if st == "15" else "pr" if st == "72" else "conus",
            "pop": pop,
            "pop_growth_pct": round((pep["pop"][yr] - pep["pop"]["2020"]) / pep["pop"]["2020"] * 100, 2) if pep else None,
            "net_domestic_migration": pep.get("dom_mig") if pep else None,
            "net_intl_migration": pep.get("intl_mig") if pep else None,
            "gdp": gdp, "gdp_growth_pct": round((gdp - gprev) / gprev * 100, 2) if gdp and gprev else None,
            "gdp_per_capita": round(gdp / pop) if gdp and pop else None,
            "food": ysum("food"), "production": ysum("production"), "science": ysum("science"), "culture": ysum("culture"),
            "median_hh_income": a1.get("median_hh_income"), "median_home_value": a1.get("median_home_value"),
            "median_rent": a1.get("median_rent"), "unemployment_pct": a1.get("unemployment_pct"),
            "bachelors_pct": a5.get("bachelors_pct"), "poverty_pct": a5.get("poverty_pct"),
            "homeowner_pct": a5.get("homeowner_pct"), "veterans_pct": a5.get("veterans_pct"),
            "active_duty": dm.get("active_total"), "guard_reserve": dm.get("guard_reserve_total"),
            "dod_civilians": dm.get("civilian_total"),
            "defense_spending": ol.get("total"), "defense_pct_gdp": round(ol["pct_gdp"] * 100, 2) if ol.get("pct_gdp") is not None else None,
            "billion_disasters": (NC["states"].get(s["abbr"]) or {}).get("total"),
            "fema_declarations": sum(v["declarations"] for f, v in FE["counties"].items() if f[:2] == st),
        }
        rows.append([rec[f] for f in fields])
        # jobs by NAICS sector (QCEW state rows; a suppressed sector is null, carried-forward values are listed)
        qrow = Q["employment"]["state"].get(st + "000", {})
        sectors[s["abbr"]] = {
            "jobs": {k: qrow.get(k) for k in SECTOR_LABELS},
            "total": qrow.get("10"),
            "est": sorted(k for k in Q.get("carried", {}).get("state", {}).get(st + "000", []) if k in SECTOR_LABELS),
        }
    util.write_json(util.web("states"), {"fields": fields, "rows": rows, "meta": META,
                                         "sectors": {"labels": SECTOR_LABELS, "year": Q["year"], "source": ["bls_qcew"],
                                                     "note": "Private employment by NAICS sector (utilities: all ownerships); public administration and government-owned schools and hospitals are not in these sectors.",
                                                     "states": sectors}})
