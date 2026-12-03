# Data contracts

Every file under `web/data/` is described here. The pipeline (`pipeline/builders/*`) writes these
files, `pipeline/check.py` validates them against the machine-readable spec in
`pipeline/contracts.py` (which mirrors this document), and the front end reads them.
**To change a structure, change this document first, then `contracts.py`, then the builder and the
front end.**

Contract version: **1.0** (revised 2026-12-02: `feature` values, `snowcap`, neighbour `region`; ACS and Natural Earth split into one source id per product. Revised 2026-12-03 for app v1.1: Alaska removed (`region` is `conus`/`hi`/`pr`, no `tundra`), new `surround.json`, `national.scope`/`official_us`, `cities[].capital`, `states.sectors`)

## Conventions

| Topic | Rule |
|---|---|
| Missing data | `null`. Never `0` as a stand-in. A real zero is `0`. |
| Estimates | Any value that is modelled, allocated or filled is flagged: either a sibling field `<name>_est: true`, a per-row `est` list naming estimated fields, or (for whole layers) `"estimated": true` in the layer/field metadata. |
| Plane coordinates | Metres on a shared equal-area plane (Albers on GRS80; Hawaii and Puerto Rico translated into insets, never scaled; Alaska is out of scope). `y` grows **north**. |
| Geometry encoding | Integers in units of `meta.grid.geom_unit` metres (100 m). A ring/line is a flat array `[x0, y0, x1, y1, ...]`. A polygon is `[outerRing, hole, ...]`; a multipolygon is a list of polygons. |
| Hex grid | Pointy-top axial `(q, r)`; centre `x = R·√3·(q + r/2)`, `y = R·1.5·r`; `R = meta.grid.R` (25 000 m). |
| Tables | `{"fields": [names], "rows": [[values in field order], ...]}` plus optional `"meta": {field: FieldMeta}`. |
| FieldMeta | `{"label", "label_zh", "unit", "source": [source ids], "year", "desc", "caveat", "estimated"?: bool, "format"?: "int"\|"pct"\|"usd"\|"float"}` |
| Source ids | Keys of `provenance.json → sources[].id`. Every number in the UI points to one or more ids; the Almanac resolves them to files with URL, sha256, size and fetch date. |
| Rules | Every inclusion threshold lives in `meta.json → rules` as `{"value", "desc"}` and is shown in the UI next to the layer it governs. |

## `meta.json`

```json
{
  "contract": "1.0", "version": "1.0.0", "built_at": "ISO-8601",
  "grid": {"R": 25000, "orientation": "pointy", "area_km2": 1623.8, "geom_unit": 100, "hex_count": 0},
  "extent": [x0, y0, x1, y1],
  "regions": {"conus": {"label": "...", "albers": {...}, "frame": [x0, y0, x1, y1]}, "hi": {}, "pr": {}},
  "yields": {"gold": FieldMeta & {"icon": "gold", "total": number}, "food": {}, "production": {}, "science": {}, "culture": {}},
  "rules": {"rule_id": {"value": any, "desc": "..."}},
  "layers": {"layer_id": {"title", "title_zh", "sources": [ids], "caveat", "caveat_zh"}},
  "national": {"scope": "48 states + DC + Hawaii + Puerto Rico (Alaska excluded)", "pop": n, "pop_year": 2025, "gdp": n, "gdp_year": 2025,
               "counties": n, "cities": n, "metros": n,
               "official_us": {"scope": "50 states + DC", "pop": n, "gdp": n, "food": n, "production": n, "science": n, "culture": n}}
}
```

## `geo.json`

```json
{
  "states":    [{"fips": "06", "abbr": "CA", "name": "California", "region": "conus", "polys": MultiPolygon}],
  "counties":  [{"fips": "06037", "name": "Los Angeles", "state": "CA", "polys": MultiPolygon}],
  "neighbors": [{"iso": "CAN", "name": "Canada", "region": "conus", "polys": MultiPolygon}],  // region = which frame it is drawn in
  "lakes":     [{"name": "Lake Superior", "polys": MultiPolygon}],
  "rivers":    [{"name": "Mississippi", "rank": 1, "lines": [Line, ...]}],
  "roads":     [{"type": "Major Highway", "lines": [Line]}],
  "rail":      [{"lines": [Line]}]
}
```
Roads/rail are Natural Earth art lines only; statistics never use them.

## `hexes.json` (table)

One row per land hex. Fields (in order):

| field | type | meaning |
|---|---|---|
| `q`, `r` | int | axial coordinates |
| `region` | str | `conus` `ak` `hi` `pr` |
| `state` | str | 2-letter state of the dominant county |
| `county` | str\|null | FIPS of the county covering most of the hex |
| `land` | float 0–1 | land share of the hex (from county raster) |
| `coast` | 0/1 | touches the sea (a neighbour hex is not land) |
| `elev` | int\|null | mean elevation, m (ETOPO1) |
| `relief` | int\|null | max − min elevation inside the hex, m |
| `terrain` | str | base: `grassland` `plains` `desert` `snow` |
| `relief_class` | str | `flat` `hills` `mountains` |
| `feature` | str\|null | `forest` `wetland` `farm` `suburb` `null` (ice and snow fields are the `snow` terrain) |
| `snowcap` | 0/1 | mountains whose highest ETOPO sample is above `rules.snowcap_m[region]` |
| `lc` | obj | land-cover shares `{forest, crop, pasture, grass, shrub, wetland, developed, barren, water, ice}` (0–1, null if no NLCD) |
| `river` | 0/1 | a mapped river (NE 1:50m) crosses the hex |
| `lake` | 0/1 | a mapped lake covers part of the hex |
| `pop` | int\|null | estimated population (county PEP 2025 allocated by 2020 tract centres) |
| `gold`,`food`,`production`,`science`,`culture` | number\|null | yields allocated from county values by population share (always estimates) |
| `city` | str\|null | CBSA code that owns the hex (territory) |
| `center` | 0/1 | the city's centre hex |
| `road`, `rail` | 0/1 | NE art lines cross the hex |
| `resource` | str\|null | strongest resource on the hex (see resources) |
| `improvement` | str\|null | `port` `airport` `fort` `null` (strongest) |

Hex-level economic numbers are **always estimates** (`meta.layers.hex_yields.estimated = true`).

## `surround.json`

The hexes around U.S. land, so the whole map is a hex board. Scenery only: no statistics.

```json
{"fields": ["q", "r", "region", "kind", "iso", "depth", "elev", "relief_class", "snowcap"],
 "rows": [[q, r, "conus", "ocean", null, -1850, null, null, 0], ...],
 "rects": {"conus": [x0, y0, x1, y1], "hi": [...], "pr": [...]}}
```

| field | type | meaning |
|---|---|---|
| `region` | `conus` `hi` `pr` | which board the hex belongs to (insets have their own frame) |
| `kind` | `foreign` `lake` `coast` `ocean` `deep` | see `meta.rules.foreign_min_share`, `lake_rule`, `sea_depth_classes_m` |
| `iso` | str\|null | ISO-3 of the neighbouring country (foreign only) |
| `depth` | int\|null | mean ETOPO1 depth, m (water only) |
| `elev`, `relief_class`, `snowcap` | | foreign land relief, same rules as U.S. hexes |

`rects` are the drawn rectangles in plane metres. No surround hex shares `(q, r)` with a U.S. hex; the
check also requires the board to have no holes.

## `counties.json` (table + meta)

`fields` starts with `fips, name, state, x, y` (label point, plane metres), followed by every lens
metric. `meta[field]` is a FieldMeta. `est` (optional last field) lists the names of fields estimated
for that county.

## `lenses.json`

```json
[{"id": "income", "title": "Median household income", "title_zh": "家庭收入中位数", "field": "median_hh_income",
  "group": "economy", "scale": "seq" | "div" | "cat", "palette": "name" | null, "domain": [p2, p98] | null,
  "log": false, "unit": "USD", "format": "usd", "estimated": false, "desc": "...",
  "categories": ["value", ...]?, "other_label": "Other"?, "coverage": {"with_data": n, "null": n},
  "source": [ids], "year": "2020–2024", "caveat": "...", "caveat_zh": "..."}]
```

## `cities.json`

```json
{
  "district_types": {"campus": {"name", "name_zh", "naics": [codes], "desc"}},
  "title_rules": [{"id", "name", "name_zh", "naics": [codes], "min_lq", "min_jobs"}],
  "cities": [{
    "id": "12420", "name": "Austin-Round Rock-San Marcos, TX", "short": "Austin", "state": "TX",
    "kind": "metro" | "micro", "pop": 2550637, "pop_year": 2025, "pop_growth_pct": 9.1,
    "hex": [q, r], "x": m, "y": m, "tier": 1-6, "territory": hex_count, "counties": ["48453"],
    "yields": {"gold": n|null, "food": n|null, "production": n|null, "science": n|null, "culture": n|null},
    "yields_est": ["food"],
    "gdp_by_industry": {"manufacturing": usd, ...} | null,
    "districts": [{"type": "campus", "lq": 1.8, "jobs": 12000}],
    "title": {"id": "tech", "name": "Tech City", "name_zh": "科技城", "lq": 2.1, "basis": "NAICS 5132 …"} | null,
    "capital": "state" | "national" | null,
    "workforce": {"labor_force", "employed", "unemployment_pct", "industry": {label: n}} | null,
    "citizens": {"source": "acs1" | "acs5", "vintage": "2024", "groups": {"occupation": {}, "age": {}, "commute": {}, "education": {}, "birthplace": {}}} | null,
    "income": {"median_hh_income", "median_rent", "median_home_value"},
    "resources": {"plants_mw": n, "plants": n, "mines": n, "coal_tons": n},
    "infrastructure": {"port_tons": n|null, "enplanements": n|null},
    "military": {"bases": n},
    "wonders": ["id"], "similar": ["cbsa ids"]
  }]
}
```

## `resources.json`

```json
{
  "plants": {"fields": ["id","name","state","primary","mw","q","r","x","y"], "rows": [], "by_fuel": {"id": {...}}},
  "mines":  {"fields": ["id","name","state","kind","commodity","employees","q","r","x","y"], "rows": []},
  "coal":   {"fields": ["id","name","state","tons","employees","q","r","x","y"], "rows": []},
  "plays":  [{"name", "basin", "hexes": [[q, r]]}],
  "kinds":  {"coal": {"label", "label_zh"}, ...}
}
```

## `infrastructure.json`

```json
{
  "ports":    {"fields": ["code","name","tons","domestic","foreign","tier","q","r","x","y"], "rows": []},
  "airports": {"fields": ["locid","name","state","enplanements","cargo_lbs","tier","q","r","x","y"], "rows": []}
}
```

## `wonders.json`

```json
{"wonders": [{"id": "park:GRSM", "kind": "park" | "university" | "landmark", "name": "...", "value": n|null,
              "unit": "recreation visits (2025)", "rank": 1, "q": 0, "r": 0, "x": m, "y": m,
              "state": "TN", "source": ["nps_visits", "nps_units"], "note": "..."}]}
```

## `trade.json`

```json
{"year": 2024, "units": {"ktons": "thousand short tons", "musd": "million 2017 USD"},
 "routes": [{"from": {"zone", "name", "x", "y", "city"?}, "to": {...}, "ktons": n, "musd": n, "rank": 1}]}
```

## `military.json`

```json
{"bases": {"fields": ["name","branch","state","kind","q","r","x","y","area_km2"], "rows": []},
 "states": {"CA": {"dmdc": {...}, "oldcc": {...}}}}
```

## `states.json` (table + meta)

`fields` = `fips, abbr, name, region` + state metrics (population series, growth, GDP, ACS, DMDC,
OLDCC, NCEI billion-dollar counts). Same FieldMeta rules as counties.
`sectors` = `{"labels": {naics: [en, zh]}, "year", "source", "note", "states": {abbr: {"jobs": {naics: n|null}, "total", "est": [naics]}}}`
(QCEW state rows; `est` lists sectors carried forward from the prior year).

## `provenance.json`

```json
{"sources": [{"id", "title", "publisher", "year", "use", "license", "homepage", "official": true,
              "files": [{"file", "url", "sha256", "bytes", "fetched_at", "note"?}]}]}
```

## `quality.json`

```json
{"generated_at": "...", "summary": {"PASS": n, "NOTE": n, "WARN": n, "FAIL": n},
 "lines": [{"level": "PASS", "check": "hexes.schema", "msg": "..."}]}
```
