"""DoD MIRTA military installations, ranges and training areas (via BTS NTAD Military Bases)."""
import json

from ..core import cache, net, util

META = {
    "id": "dod_mirta", "order": 60,
    "title": "Military Installations, Ranges, and Training Areas (MIRTA) — NTAD Military Bases",
    "publisher": "U.S. Department of Defense, Office of the Assistant Secretary of Defense for Energy, Installations, and Environment (via BTS NTAD)",
    "year": 2024,
    "use": "军事：设施画成要塞（按军种区分）；边界多边形只用于定位和计算面积",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://www.acq.osd.mil/eie/imr/rpid/",
}
LAYER = "https://services.arcgis.com/xOi1kZaI0eWDREZv/arcgis/rest/services/NTAD_Military_Bases/FeatureServer/0"


def fetch():
    net.arcgis_query_all(META["id"], LAYER, "bases", max_offset=0.005, precision=4)


def process():
    out = []
    for p in sorted(cache.source_dir(META["id"]).glob("bases_p*.json")):
        for f in json.loads(p.read_text())["features"]:
            a = f["properties"]
            g = f.get("geometry")
            if not g:
                continue
            polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
            out.append({"name": a.get("featureName") or a.get("siteName"), "site": a.get("siteName"),
                        "component": a.get("siteReportingComponent"), "status": a.get("siteOperationalStatus"),
                        "state": a.get("stateNameCode"), "joint": a.get("isJointBase"),
                        "kind": a.get("featureDescription"), "polys": polys})
    util.write_json(util.interim(META["id"]), {"bases": out})
