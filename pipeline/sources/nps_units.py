"""NPS Land Resources Division park unit boundaries (simplified) and centroids."""
import json

from ..core import cache, net, util

META = {
    "id": "nps_units", "order": 70,
    "title": "NPS Land Resources Division Boundary and Tract Data Service — park unit boundaries",
    "publisher": "National Park Service", "year": 2026,
    "use": "国家公园边界与中心点（奇观定位）",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://public-nps.opendata.arcgis.com/",
}
LAYER = "https://services1.arcgis.com/fBc8EJBxQRMcHlei/arcgis/rest/services/NPS_Land_Resources_Division_Boundary_and_Tract_Data_Service/FeatureServer/2"


def fetch():
    net.arcgis_query_all(META["id"], LAYER, "units", out_fields="UNIT_CODE,UNIT_NAME,UNIT_TYPE,STATE,PARKNAME,REGION",
                         max_offset=0.01, precision=4)


def _area_centroid(polys):
    """Area-weighted centroid of the outer rings (planar lon/lat, fine at park scale)."""
    A = cx = cy = 0.0
    for poly in polys:
        ring = poly[0]
        for i in range(len(ring) - 1):
            x0, y0 = ring[i]
            x1, y1 = ring[i + 1]
            c = x0 * y1 - x1 * y0
            A += c
            cx += (x0 + x1) * c
            cy += (y0 + y1) * c
    if abs(A) < 1e-12:
        pts = [p for poly in polys for p in poly[0]]
        return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    return cx / (3 * A), cy / (3 * A)


def process():
    out = {}
    for p in sorted(cache.source_dir(META["id"]).glob("units_p*.json")):
        for f in json.loads(p.read_text())["features"]:
            a = f["properties"]
            g = f.get("geometry")
            if not g:
                continue
            polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
            code = a["UNIT_CODE"]
            rec = out.setdefault(code, {"code": code, "name": a.get("UNIT_NAME"), "type": a.get("UNIT_TYPE"),
                                        "state": a.get("STATE"), "polys": []})
            rec["polys"].extend(polys)
    for rec in out.values():
        lon, lat = _area_centroid(rec["polys"])
        rec["lon"], rec["lat"] = round(lon, 5), round(lat, 5)
    util.write_json(util.interim(META["id"]), {"units": list(out.values())})
