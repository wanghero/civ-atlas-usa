"""USACE Principal Ports (calendar year 2023 tonnage), as distributed through BTS NTAD / ArcGIS."""
import json

from ..core import cache, net, util

META = {
    "id": "usace_ports", "order": 50,
    "title": "Principal Ports of the United States, CY2023 tonnage",
    "publisher": "U.S. Army Corps of Engineers, Waterborne Commerce Statistics Center (via BTS NTAD)", "year": 2023,
    "use": "地块设施：港口（按总吞吐量分级）；港口城区",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://www.bts.gov/geospatial/national-transportation-atlas-database",
}
LAYER = "https://services7.arcgis.com/n1YM8pTrFmm7L4hs/arcgis/rest/services/Principal_Ports/FeatureServer/0"


def fetch():
    net.arcgis_query_all(META["id"], LAYER, "ports", max_offset=0.001, precision=5)


def _centroid(geom):
    pts = []
    if geom["type"] == "Point":
        return geom["coordinates"]
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    for poly in polys:
        pts.extend(poly[0])
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return [sum(xs) / len(xs), sum(ys) / len(ys)]


def process():
    out = []
    for p in sorted(cache.source_dir(META["id"]).glob("ports_p*.json")):
        for f in json.loads(p.read_text())["features"]:
            a = f["properties"]
            if not f.get("geometry"):
                continue
            lon, lat = _centroid(f["geometry"])
            out.append({"code": a.get("PORT"), "name": a.get("PORTNAME"), "rank": a.get("RANK"),
                        "total_tons": util.num(a.get("TOTAL")), "domestic_tons": util.num(a.get("DOMESTIC")),
                        "foreign_tons": util.num(a.get("FOREIGN_")), "imports_tons": util.num(a.get("IMPORTS")),
                        "exports_tons": util.num(a.get("EXPORTS")), "lon": round(lon, 5), "lat": round(lat, 5)})
    util.write_json(util.interim(META["id"]), {"year": 2023, "ports": out})
