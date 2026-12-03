"""Machine-readable mirror of docs/DATA_CONTRACTS.md (contract 1.0). check.py validates web/data against it."""

TERRAINS = {"grassland", "plains", "desert", "snow"}
RELIEF = {"flat", "hills", "mountains"}
FEATURES = {None, "forest", "wetland", "farm", "suburb"}
REGIONS = {"conus", "hi", "pr"}
SURROUND_KINDS = {"foreign", "lake", "coast", "ocean", "deep"}
IMPROVEMENTS = {None, "port", "airport", "fort"}

HEX_FIELDS = ["q", "r", "region", "state", "county", "land", "coast", "elev", "relief", "terrain", "relief_class", "feature",
              "snowcap", "lc", "river", "lake", "pop", "gold", "food", "production", "science", "culture", "city", "center",
              "road", "rail", "resource", "improvement"]

FILES = {
    "meta": {"type": dict, "keys": ["contract", "version", "built_at", "grid", "extent", "regions", "yields", "rules", "layers", "national"]},
    "geo": {"type": dict, "keys": ["states", "counties", "neighbors", "lakes", "rivers", "roads", "rail"]},
    "hexes": {"type": dict, "table": HEX_FIELDS},
    "surround": {"type": dict, "table": ["q", "r", "region", "kind", "iso", "depth", "elev", "relief_class", "snowcap"], "keys": ["rects"]},
    "counties": {"type": dict, "table_prefix": ["fips", "name", "state", "x", "y"], "keys": ["meta"]},
    "lenses": {"type": list},
    "cities": {"type": dict, "keys": ["district_types", "title_rules", "cities"]},
    "resources": {"type": dict, "keys": ["plants", "mines", "coal", "plays", "kinds"]},
    "infrastructure": {"type": dict, "keys": ["ports", "airports"]},
    "wonders": {"type": dict, "keys": ["wonders"]},
    "trade": {"type": dict, "keys": ["year", "units", "routes"]},
    "military": {"type": dict, "keys": ["bases", "states"]},
    "states": {"type": dict, "table_prefix": ["fips", "abbr", "name", "region"], "keys": ["meta", "sectors"]},
    "provenance": {"type": dict, "keys": ["sources"]},
}
SUBTABLES = {
    ("resources", "plants"): ["id", "name", "state", "primary", "mw", "q", "r", "x", "y"],
    ("resources", "mines"): ["id", "name", "state", "kind", "commodity", "employees", "q", "r", "x", "y"],
    ("resources", "coal"): ["id", "name", "state", "tons", "employees", "q", "r", "x", "y"],
    ("infrastructure", "ports"): ["code", "name", "tons", "domestic", "foreign", "tier", "q", "r", "x", "y"],
    ("infrastructure", "airports"): ["locid", "name", "state", "enplanements", "cargo_lbs", "tier", "q", "r", "x", "y"],
    ("military", "bases"): ["name", "branch", "state", "kind", "q", "r", "x", "y", "area_km2"],
}
CITY_KEYS = ["id", "name", "short", "kind", "pop", "hex", "x", "y", "tier", "territory", "counties", "yields", "yields_est",
             "districts", "title", "capital", "citizens", "workforce", "resources", "infrastructure", "military", "wonders", "similar"]
FIELDMETA_KEYS = ["label", "label_zh", "unit", "source", "year", "format"]
LENS_KEYS = ["id", "title", "title_zh", "field", "group", "scale", "unit", "format", "source", "year", "caveat", "caveat_zh"]
WONDER_KEYS = ["id", "kind", "name", "value", "unit", "rank", "q", "r", "x", "y", "source"]
ROUTE_KEYS = ["rank", "from", "to", "ktons", "musd"]
PROV_KEYS = ["id", "title", "publisher", "year", "use", "license", "homepage", "official", "files"]
FILE_KEYS = ["file", "url", "sha256", "bytes", "fetched_at"]
