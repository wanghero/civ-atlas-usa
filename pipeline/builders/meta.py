"""Builder: meta.json (grid, regions, yields, every rule, layer caveats) and provenance.json."""
import importlib
import pkgutil
from datetime import datetime, timezone

from ..core import cache, hexgrid, proj, util

NAME = "meta"


def _source_modules():
    from .. import sources as pkg
    mods = []
    for m in pkgutil.iter_modules(pkg.__path__):
        if not m.name.startswith("_"):
            mod = importlib.import_module(f"{pkg.__name__}.{m.name}")
            if hasattr(mod, "META"):
                mods.append(mod)
    return sorted(mods, key=lambda m: m.META.get("order", 50))


INPUTS = [f"interim:{m.META['id']}" for m in _source_modules()] + [
    "interim:_grid", "interim:_world", "interim:_terrain", "interim:_economy", "interim:_cities", "interim:_assets_rules",
    "web:trade", "web:hexes", "web:states", "web:counties", "web:cities"]
OUTPUTS = ["web:meta", "web:provenance"]
VERSION = "1.0.3"

LAYERS = {
    "terrain": {"title": "Terrain", "title_zh": "地形", "sources": ["noaa_etopo", "mrlc_nlcd"],
                "caveat": "Each 25 km hex gets one terrain and one feature by fixed thresholds (see rules); mixed landscapes are simplified. NLCD years differ: Lower 48 2024 (Annual NLCD), Hawaii and Puerto Rico 2001. ETOPO1 sampled every ~7 km.",
                "caveat_zh": "每个 25 公里六边形按固定阈值只取一种地形和一种地貌，混合地貌被简化。NLCD 年份不同：本土 2024（年度 NLCD）、夏威夷与波多黎各 2001。ETOPO1 约每 7 公里取样。"},
    "world": {"title": "Sea and neighbouring land", "title_zh": "海洋与邻国", "sources": ["noaa_etopo", "ne_50m"],
              "caveat": "Hexes around the U.S. are scenery: sea depth classes from ETOPO1, lakes and neighbouring countries from Natural Earth 1:50m. They carry no statistics. Coastlines follow hex edges, so small islands and narrow peninsulas below the 30% land rule are not shown.",
              "caveat_zh": "美国以外的六边形只是背景：海深分级来自 ETOPO1，湖泊和邻国来自 Natural Earth 1:50m，不带任何统计。海岸沿六边形边走，陆地不足 30% 的小岛和窄半岛不显示。"},
    "water": {"title": "Rivers and lakes", "title_zh": "河流湖泊", "sources": ["ne_50m"],
              "caveat": "Natural Earth 1:50m shows only major rivers and lakes; it is cartographic, not hydrologic, data.",
              "caveat_zh": "Natural Earth 1:50m 只含主要河流湖泊，是制图数据而非水文数据。"},
    "roads_rail": {"title": "Roads and railroads (art)", "title_zh": "公路与铁路（美术）", "sources": ["ne_10m"],
                   "caveat": "Natural Earth 1:10m lines, drawn for atmosphere only. They are not used in any statistic.",
                   "caveat_zh": "Natural Earth 1:10m 线条，仅作地图美术，不参与任何统计。"},
    "hex_yields": {"title": "Hex yields and population", "title_zh": "格子产出与人口", "sources": ["census_pep", "census_cenpop", "bea_gdp", "bls_qcew"], "estimated": True,
                   "caveat": "County numbers spread over hexes by where people lived in 2020 (tract centres). Jobs and GDP are counted where people work, so this spreading is an approximation.",
                   "caveat_zh": "县级数值按 2020 年普查区人口分布摊到六边形；就业与 GDP 本按工作地统计，所以这是近似。"},
    "cities": {"title": "Cities", "title_zh": "城市", "sources": ["census_cbsa", "census_pep", "census_gazetteer", "bls_qcew", "bea_gdp", "census_acs1", "census_acs5"],
               "caveat": "A city is a whole metro/micro area (CBSA), so its territory includes suburbs and rural counties. QCEW suppression hides some industries; districts and titles can be missing for that reason.",
               "caveat_zh": "城市 = 整个都会/微都会区（CBSA），领土含郊区与乡村县。QCEW 保密抑制会隐藏部分行业，城区与称号可能因此缺失。"},
    "resources": {"title": "Resources", "title_zh": "资源", "sources": ["eia_860m", "eia_coal", "msha_mines", "eia_shale"],
                  "caveat": "Plants by nameplate capacity, not generation. Oil & gas plays are geological boundaries, not production.",
                  "caveat_zh": "电厂按铭牌容量而非发电量；油气区带是地质边界而非产量。"},
    "improvements": {"title": "Ports and airports", "title_zh": "港口与机场", "sources": ["usace_ports", "faa_airports"],
                     "caveat": "Port tonnage CY2023 (USACE); airport enplanements CY2025 (FAA).", "caveat_zh": "港口吞吐量为 2023 年（USACE）；机场登机量为 2025 年（FAA）。"},
    "trade": {"title": "Trade routes", "title_zh": "贸易路线", "sources": ["faf5"],
              "caveat": "FAF5 is a modelled estimate combining surveys; flows are between FAF zones, which approximate metros.",
              "caveat_zh": "FAF5 是融合多项调查的模型估算；流量在 FAF 分区之间，分区近似都会区。"},
    "military": {"title": "Military", "title_zh": "军事", "sources": ["dod_mirta", "dmdc_personnel", "oldcc_spending", "census_acs5"],
                 "caveat": "MIRTA lists sites, not their size or mission. Personnel are by duty station (DMDC), residents by home (ACS).",
                 "caveat_zh": "MIRTA 只列设施，不反映规模或任务。人员按驻地（DMDC），居民按住址（ACS）。"},
    "wonders": {"title": "Wonders", "title_zh": "奇观", "sources": ["nps_visits", "nps_units", "nsf_herd", "nces_ipeds", "nps_nrhp"],
                "caveat": "Parks ranked by recreation visits, universities by R&D spending; landmarks are a hand-picked list.",
                "caveat_zh": "公园按游憩访问量、大学按研发经费排名；地标为手选。"},
    "lenses": {"title": "Lenses", "title_zh": "透镜", "sources": ["census_acs5", "cdc_places", "asarb_religion", "fema_declarations", "mrlc_nlcd", "census_pep", "bea_gdp", "bls_qcew"],
               "caveat": "County choropleths: big empty counties dominate the eye. ACS 5-year values are period averages with sampling error.",
               "caveat_zh": "县级着色图：面积大的空旷县在视觉上占主导。ACS 5 年数据是期间平均且有抽样误差。"},
}


def build():
    I = lambda n: util.read_json(util.interim(n))
    G, T, E, C, A = I("_grid"), I("_terrain"), I("_economy"), I("_cities"), I("_assets_rules")
    TR = util.read_json(util.web("trade"))
    from . import economy
    rules = {}
    rules.update(G["rules"])
    rules.update(I("_world")["rules"])
    rules.update(T["rules"])
    rules.update(C["rules"])
    rules.update(A["rules"])
    rules.update(TR["rules"])
    rules["qcew_suppression_fill"] = {"value": "state residual", "desc": "A county industry cell suppressed by QCEW 2025 but published in 2024 is carried forward (2024 value x the county's change in total jobs); any cell still suppressed is filled with (state total − disclosed counties) shared by county total employment. Both are flagged as estimates."}
    rules["bea_merged_counties"] = {"value": "state residual by wages", "desc": "Counties that BEA reports only inside a merged area (Virginia independent cities, old Connecticut counties, Kalawao) get the state residual GDP shared by QCEW total wages, flagged as an estimate."}
    regions = {}
    for k, A_ in proj.REGIONS.items():
        regions[k] = {"label": proj.REGION_LABEL[k], "albers": A_.params, "frame": G["frames"].get(k)}
    fr = [f for f in G["frames"].values() if f]
    extent = [min(f[0] for f in fr), min(f[1] for f in fr), max(f[2] for f in fr), max(f[3] for f in fr)]
    nat = E["national"]
    yields = {}
    yields["gold"] = {"label": "Gold (GDP)", "label_zh": "金币（GDP）", "unit": "USD", "source": ["bea_gdp"], "year": str(E["gdp_year"]),
                      "desc": "Gross domestic product, current dollars (BEA CAGDP2), summed over mapped counties (Alaska excluded; Puerto Rico has no county GDP).", "total": nat["gold"], "format": "usd"}
    for k, spec in economy.YIELDS.items():
        yields[k] = {"label": spec["label"], "label_zh": spec["label_zh"], "unit": "jobs", "source": ["bls_qcew"],
                     "year": str(E["qcew_year"]), "desc": spec["desc"], "naics": spec["naics"], "total": nat[k], "format": "int"}
    cities = util.read_json(util.web("cities"))["cities"]
    meta = {
        "contract": "1.0", "version": VERSION,
        "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "title": "United States — a hex atlas from open data", "title_zh": "美利坚 · 开放数据六边形地图",
        "grid": {"R": hexgrid.R, "orientation": "pointy", "area_km2": round(hexgrid.AREA_KM2, 1), "geom_unit": 100,
                 "hex_count": len(G["hexes"])},
        "extent": extent, "regions": regions, "yields": yields, "rules": rules, "layers": LAYERS,
        "national": {"scope": nat["scope"], "official_us": nat["official_us"],
                     "pop": nat["pop"], "pop_year": nat["pop_year"], "gdp": nat["gdp"], "gdp_year": nat["gdp_year"],
                     "counties": len(E["counties"]), "cities": len(cities),
                     "metros": sum(1 for c in cities if c["kind"] == "metro")},
    }
    util.write_json(util.web("meta"), meta, compact=False)

    srcs = []
    for m in _source_modules():
        M = m.META
        man = cache.load_manifest(M["id"])
        files = sorted(man["files"].values(), key=lambda f: f["file"])
        srcs.append({"id": M["id"], "title": M["title"], "publisher": M["publisher"], "year": M["year"], "use": M["use"],
                     "license": M["license"], "homepage": M["homepage"], "official": M.get("official", True),
                     "files": files, "total_bytes": sum(f["bytes"] for f in files)})
    util.write_json(util.web("provenance"), {"generated_at": meta["built_at"], "sources": srcs})
