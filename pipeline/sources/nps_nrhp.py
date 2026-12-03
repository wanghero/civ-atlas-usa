"""National Register of Historic Places GIS: National Historic Landmark points."""
import json

from ..core import cache, net, util

META = {
    "id": "nps_nrhp", "order": 72,
    "title": "National Register of Historic Places — spatial points (National Historic Landmarks subset)",
    "publisher": "National Park Service, Cultural Resources GIS", "year": 2026,
    "use": "历史地标（国家历史地标 NHL）；手选奇观地标的坐标",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://www.nps.gov/subjects/nationalregister/data-downloads.htm",
}
LAYER = "https://mapservices.nps.gov/arcgis/rest/services/cultural_resources/nrhp_locations/MapServer/0"


def fetch():
    net.arcgis_query_all(META["id"], LAYER, "nhl", where="Is_NHL='X'",
                         out_fields="NRIS_Refnum,RESNAME,ResType,City,County,State,Is_NHL,CertDate", page=1000)


def process():
    out = []
    for p in sorted(cache.source_dir(META["id"]).glob("nhl_p*.json")):
        for f in json.loads(p.read_text())["features"]:
            g = f.get("geometry")
            a = f["properties"]
            if not g or g["type"] != "Point":
                continue
            lon, lat = g["coordinates"][:2]
            out.append({"ref": a.get("NRIS_Refnum"), "name": a.get("RESNAME"), "type": a.get("ResType"),
                        "city": a.get("City"), "county": a.get("County"), "state": a.get("State"),
                        "lon": round(lon, 5), "lat": round(lat, 5)})
    util.write_json(util.interim(META["id"]), {"landmarks": out})
