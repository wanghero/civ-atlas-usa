"""FAF5 Freight Analysis Framework: domestic tonnage/value flows between FAF zones (2024), plus zone centroids."""
import csv
import io
import json
import zipfile

from ..core import cache, net, util

META = {
    "id": "faf5", "order": 55,
    "title": "Freight Analysis Framework 5.7.1, regional database 2018–2024; FAF5 zone boundaries (NTAD)",
    "publisher": "Bureau of Transportation Statistics and Federal Highway Administration (data hosted by ORNL)",
    "year": 2024,
    "use": "贸易路线：都会区之间最大的货运流（吨、美元）",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://faf.ornl.gov/faf5/",
}
URL = "https://faf.ornl.gov/faf5/Data/Download_Files/FAF5.7.1_2018-2024.zip"
ZONES = "https://services.arcgis.com/xOi1kZaI0eWDREZv/arcgis/rest/services/NTAD_Freight_Analysis_Framework_Regions/FeatureServer/0"
YEAR = "2024"


def fetch():
    cache.download(META["id"], URL, "FAF5.7.1_2018-2024.zip", validate=cache.not_html)
    net.arcgis_query_all(META["id"], ZONES, "zones", geometry=False, out_fields="*")


def process():
    d = cache.source_dir(META["id"])
    zones = {}
    for p in sorted(d.glob("zones_p*.json")):
        for f in json.loads(p.read_text())["features"]:
            a = f["properties"]
            z = a.get("FAF_Zone")
            zones[str(z)] = {"zone": str(z), "name": a.get("FAF_Zone_D") or a.get("CFS17_NAME"),
                             "lat": util.num(a.get("INTPTLAT")), "lon": util.num(a.get("INTPTLON"))}
    flows = {}
    with zipfile.ZipFile(d / "FAF5.7.1_2018-2024.zip") as z:
        name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        with z.open(name) as fb:
            rd = csv.DictReader(io.TextIOWrapper(fb, encoding="latin-1", newline=""))
            tcol, vcol = f"tons_{YEAR}", f"value_{YEAR}"
            for r in rd:
                if r.get("trade_type") != "1":  # domestic only
                    continue
                o, dz = r["dms_orig"], r["dms_dest"]
                if o == dz:
                    continue
                k = (o, dz)
                cur = flows.get(k)
                t = float(r[tcol] or 0)
                v = float(r[vcol] or 0)
                if cur is None:
                    flows[k] = [t, v]
                else:
                    cur[0] += t
                    cur[1] += v
    rows = [[o, dz, round(t, 2), round(v, 2)] for (o, dz), (t, v) in flows.items() if t > 0]
    rows.sort(key=lambda r: -r[2])
    util.write_json(util.interim(META["id"]), {
        "year": int(YEAR), "units": {"tons": "thousand short tons", "value": "million 2017 dollars"},
        "zones": zones, "fields": ["orig", "dest", "ktons", "musd"], "flows": rows[:3000]})
