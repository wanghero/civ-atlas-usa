"""2020 U.S. Religion Census (ASARB): county adherence rates.

Not a government source: the U.S. Census Bureau does not ask about religion. The Association of
Statisticians of American Religious Bodies publishes this county file free of charge; it is
used only for the religion lens and credited as its terms require.
"""
from ..core import cache, util, xlsx

META = {
    "id": "asarb_religion", "order": 21,
    "title": "2020 U.S. Religion Census — Religious Congregations & Adherents Study, county summaries",
    "publisher": "Association of Statisticians of American Religious Bodies (ASARB), via usreligioncensus.org / ARDA",
    "year": 2020,
    "use": "宗教透镜：县内信众占人口比例、最大宗教团体（非政府来源，按条款署名）",
    "license": "Free use with attribution: Grammich et al., 2020 U.S. Religion Census, ASARB (2023)",
    "homepage": "https://www.usreligioncensus.org/",
    "official": False,
}
URL = "https://www.usreligioncensus.org/sites/default/files/2023-06/2020_USRC_Summaries.xlsx"
URL_GROUPS = "https://www.usreligioncensus.org/sites/default/files/2023-06/2020_USRC_Group_Detail.xlsx"


def fetch():
    cache.download(META["id"], URL, "2020_USRC_Summaries.xlsx", validate=cache.not_html)
    cache.download(META["id"], URL_GROUPS, "2020_USRC_Group_Detail.xlsx", validate=cache.not_html)


def _find_sheet(path, needle):
    for name in xlsx.sheet_names(path):
        if needle.lower() in name.lower():
            return name
    return None


def process():
    d = cache.source_dir(META["id"])
    p = d / "2020_USRC_Summaries.xlsx"
    sheet = _find_sheet(p, "county") or 0
    rows = xlsx.read_rows(p, sheet)
    recs = xlsx.records(rows, must_have=("FIPS",))
    out = {}
    for r in recs:
        fips = r.get("FIPS")
        if fips is None:
            continue
        try:
            fips = f"{int(fips):05d}"
        except (TypeError, ValueError):
            continue
        keyed = {k.lower(): v for k, v in r.items()}
        rate = next((v for k, v in keyed.items() if "adherent" in k and "rate" in k), None)
        cong = next((v for k, v in keyed.items() if "congregation" in k and "rate" not in k), None)
        adh = next((v for k, v in keyed.items() if k.startswith("adherents") and "rate" not in k and "%" not in k), None)
        out[fips] = {"adherents_rate": util.num(rate), "congregations": util.num(cong), "adherents": util.num(adh)}
    # largest group per county from the group detail file
    g = d / "2020_USRC_Group_Detail.xlsx"
    gsheet = _find_sheet(g, "county") or 0
    grecs = xlsx.records(xlsx.read_rows(g, gsheet), must_have=("FIPS",))
    best = {}
    for r in grecs:
        try:
            fips = f"{int(r['FIPS']):05d}"
        except (TypeError, ValueError):
            continue
        keyed = {k.lower(): v for k, v in r.items()}
        name = next((v for k, v in keyed.items() if k in ("group name", "groupname", "group")), None)
        adh = util.num(next((v for k, v in keyed.items() if k.startswith("adherents") and "rate" not in k), None))
        if name is None or adh is None:
            continue
        if fips not in best or adh > best[fips][1]:
            best[fips] = (name, adh)
    for fips, (name, adh) in best.items():
        out.setdefault(fips, {"adherents_rate": None, "congregations": None, "adherents": None})
        out[fips]["largest_group"] = name
        out[fips]["largest_group_adherents"] = adh
    util.write_json(util.interim(META["id"]), {"year": 2020, "counties": out})
