"""EIA tight oil and shale gas play boundaries (Lower 48)."""
from ..core import cache, net, util

META = {
    "id": "eia_shale", "order": 43,
    "title": "Tight Oil and Shale Gas Plays, Lower 48 States (EIA ArcGIS service)",
    "publisher": "U.S. Energy Information Administration", "year": 2016,
    "use": "资源：油气区带（与区带相交的格子标为油气资源）",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://atlas.eia.gov/",
}
LAYER = "https://services7.arcgis.com/FGr1D95XCGALKXqM/arcgis/rest/services/TightOil_ShaleGas_Plays_Lower48_EIA/FeatureServer/0"


def fetch():
    net.arcgis_query_all(META["id"], LAYER, "plays", max_offset=0.01, precision=4)


def process():
    import json
    d = cache.source_dir(META["id"])
    out = []
    for p in sorted(d.glob("plays_p*.json")):
        for f in json.loads(p.read_text())["features"]:
            g = f.get("geometry")
            if not g:
                continue
            props = f["properties"]
            polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
            out.append({"name": props.get("Shale_play") or props.get("SHALE_PLAY") or props.get("Name"),
                        "basin": props.get("Basin") or props.get("BASIN"),
                        "props": {k: v for k, v in props.items() if isinstance(v, (str, int, float))},
                        "polys": polys})
    util.write_json(util.interim(META["id"]), {"plays": out})
