"""NOAA NCEI U.S. Billion-Dollar Weather and Climate Disasters: state frequency by type, 1980–2024."""
import csv
import io

from ..core import cache, util

META = {
    "id": "ncei_billions", "order": 91,
    "title": "U.S. Billion-Dollar Weather and Climate Disasters — state frequency data (1980–2024, CPI-adjusted)",
    "publisher": "NOAA National Centers for Environmental Information", "year": 2024,
    "use": "灾害顾问：分州十亿美元级灾害次数（按类型）。NOAA 已于 2025 年停止更新该数据库，数据止于 2024",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://www.ncei.noaa.gov/access/billions/",
}
URL = "https://www.ncei.noaa.gov/access/billions/state-freq-data.csv"


def fetch():
    cache.download(META["id"], URL, "state-freq-data.csv", validate=cache.not_html)


def process():
    text = (cache.source_dir(META["id"]) / "state-freq-data.csv").read_text(encoding="utf-8-sig")
    lines = text.splitlines()
    start = next(i for i, l in enumerate(lines) if l.lower().startswith("year,state"))
    rows = list(csv.DictReader(io.StringIO("\n".join(lines[start:]))))
    states = {}
    years = set()
    for r in rows:
        st = r["state"].strip()
        years.add(int(r["year"]))
        s = states.setdefault(st, {"total": 0, "types": {}})
        for k, v in r.items():
            if k in ("year", "state"):
                continue
            n = util.num(v) or 0
            s["types"][k] = s["types"].get(k, 0) + n
            s["total"] += n
    util.write_json(util.interim(META["id"]), {"years": [min(years), max(years)], "states": states,
                                               "note": "An event that affects several states is counted once in each state."})
