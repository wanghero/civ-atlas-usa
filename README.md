# Civ Atlas USA

**English** · [中文](README.zh-CN.md)

**A Civilization-style hex map of the United States, built entirely from official open data.**

**Live site:** https://wanghero.github.io/civ-atlas-usa/

Civ Atlas USA lays the country out as a strategy-game board. There are 4,929 equal-area hexes of US land, each 25 km across. They hold painted terrain, 922 growing cities, power plants and mines, ports and airports, wonders, trade caravans and military forts. A full board of sea, lake and neighbouring-country hexes surrounds them.

It is **not a game**. Nothing is simulated and there is nothing to win. It is a data visualization you browse like a game map.

Every number comes from one of 32 public datasets, nearly all published by US federal agencies. The in-app **Almanac** traces each one back to the exact file, URL, SHA-256 hash, size and download date.

Coverage is the contiguous 48 states, Washington DC, and insets for Hawaii and Puerto Rico. Alaska is intentionally left out; see [Scope](#scope-what-is-on-the-map-and-what-is-not).

> **Inspired by Andrej Karpathy's [USA Civ](https://karpathy.ai/usaciv/).** The idea of drawing a real country as a Civ-style hex map from public data comes from that project. So do several v1.1 interface ideas: big state names, population banners, a minimap, a lens dock and a state panel. **No code, art or data files from it were used.** The pipeline, renderer, icons, data choices and mapping rules here were all written from scratch. This project has no connection to Andrej Karpathy and is not endorsed by him. See [Credits](#license-and-credits).
>
> **Built by an AI agent from published prompts.** Claude Code (Claude Opus 5.5) built the whole project on its own from a short series of prompts. Every prompt is published, word for word, in **[PROMPTS.md](PROMPTS.md)**.

---

## Contents

- [What you can do](#what-you-can-do)
- [How game concepts map to real data](#how-game-concepts-map-to-real-data)
- [Scope: what is on the map, and what is not](#scope-what-is-on-the-map-and-what-is-not)
- [Quick start](#quick-start)
- [Architecture](#architecture)
- [Data quality checks and tests](#data-quality-checks-and-tests)
- [Adding a data source](#adding-a-data-source)
- [Data sources](#data-sources)
- [How to read this map honestly](#how-to-read-this-map-honestly)
- [Version history](#version-history)
- [License and credits](#license-and-credits)

---

## What you can do

### The map
- **The whole board is hexes.** US land is drawn as terrain tiles:
  - forest
  - farmland (patchwork)
  - grassland and plains
  - hills
  - mountains, with snow-capped peaks
  - desert scrub
  - wetland
  - suburbs

  Hill shading is lit from the north-west, computed from height differences between neighbouring hexes.

  Beyond the coast:
  - The sea comes in three depths: coast, ocean and deep ocean, classed from NOAA bathymetry.
  - The Great Lakes and other large lakes are lake hexes.
  - Canada, Mexico, Cuba, the Bahamas and other neighbours appear as muted land hexes.
- **Coastlines, state borders and city territories follow hex edges**, as on a game board.
- **Large state names** are spaced to fit each state's widest row of hexes and scale with the zoom. They are shown in English or Chinese.
- **Rivers, lakes, roads and railways** are drawn as map art.
- **Hawaii and Puerto Rico** sit in framed insets. Each is projected with its own Albers parameters and shifted into place without rescaling, so their hexes keep the same area as the mainland.
- **Navigation**: zoom with the wheel or pinch, and pan by dragging. Keyboard shortcuts are arrow keys, `+`/`-`, `/` to search and `Esc` to close.
- **Minimap** at the bottom left: the whole board with the current view as a box. Click or drag on it to jump.
- **Quick-lens dock** at the bottom right: a resources toggle, terrain, population, income, degrees, gold, and "All lenses".

### Cities
- **922 cities.** Each city is a Core-Based Statistical Area: 390 metropolitan and 532 micropolitan areas. Their territory is the set of hexes their member counties cover.
- Cities **grow from a village to a skyline** across six population tiers: 50k, 150k, 500k, 2M and 6M. All city art is drawn in code.
- **City banners** show:
  - a coloured population pill
  - a **star** for state capitals, and a larger star for Washington DC
  - the name
  - a small icon for the city's title

  Zoom in and the banners also show the five yields.
- **City view** (click a city):
  - **Title.** Examples: *Tech City*, *Motor City*, *Oil City*, *Steel City*, *College Town*, *Garrison City*, *Resort Town*, *Casino City*, *Film City*, *Port City*. There are 18 titles; a city that meets none is a *Diversified City*. Titles come from industry location quotients with explicit thresholds.
  - **Districts.** Campus, Commercial Hub, Industrial Zone, Harbor, Theater Square, Aerodrome, Entertainment Complex, Energy Works, Medical Campus and Encampment. A city earns one when its location quotient is at least 1.25 with at least 500 jobs. Some districts need a physical asset: a Harbor needs a principal port, an Aerodrome needs an airport, and an Encampment needs a military site.
  - **Citizens.** The real workforce grouped by occupation, age, commute mode, education and birthplace (ACS).
  - **Workforce and GDP by industry.**
  - **Resources and sites** in the territory.
  - **Similar cities**: cosine similarity of log location quotients, among cities within one tier.

### States
- At overview zoom, **click any land to open its state panel**. It shows:
  - population and growth since 2020
  - the state's rank among the 51 mapped state-level units on each of the five yields
  - everyday numbers (unemployment, median household income, home value, rent, bachelor's degree share, poverty, GDP per person) against the **median state**
  - the top industries by jobs (QCEW sectors)
  - the largest cities

  The state is outlined on the map along its hex edges.

### Yields
- The top bar shows the five yields totalled over the mapped area: **Gold** (GDP), **Food**, **Production**, **Science** and **Culture**. Click any one for a leaderboard of cities and states.

### Resources, improvements, wonders, trade, military
- **Resources**:
  - power plants of at least 50 MW, grouped by primary fuel: coal, gas, nuclear, hydro, wind, solar, oil, geothermal, biomass and storage
  - coal mines
  - active metal and non-metal mines
  - tight-oil and shale-gas plays

  Resources are on by default and thin out by zoom. Rare kinds show first; wind, solar, gas, metal mines, oil-and-gas plays and stone appear as you zoom in.
- **Improvements**:
  - ports, in three tonnage tiers
  - airports, in three passenger tiers
  - roads and railways (map art only)
- **Wonders** (39 in all):
  - the 12 most-visited National Parks
  - the 12 research universities with the most R&D spending
  - 15 hand-picked National Historic Landmarks, among them Apollo Mission Control, Fallingwater, Sun Record Company, Taos Pueblo, Hull House, the Alamo and Launch Complex 33
- **Trade routes**: the 40 largest domestic freight flows between metro areas, drawn as caravan arcs.
- **Military**: every DoD installation drawn as a fort and coloured by service branch. State-level counts of personnel and defense spending are shown too.

### Lenses
- **28 county lenses**:
  - income, poverty, unemployment, GDP per person, production share
  - population density and growth, median age, foreign-born share
  - education, broadband, home ownership, home value, rent, commute time, work from home
  - obesity, diabetes, uninsured, depression
  - veterans, armed forces
  - religious adherence and the largest religious group
  - disaster declarations and the dominant disaster type
  - forest share and land cover
- **6 hex lenses**: population and the five yields.
- Legends are **histograms you can brush** to filter. Categorical lenses let you switch categories on and off.
- Missing data is shown as grey hatching, never as zero.

### Advisors, Explorer, Almanac, sharing
- **Advisors**: Energy & Resources, Economy, Population, Housing, Knowledge, Land, Military, Commerce and Culture. The panels and the map are linked both ways. Click a row to fly there; click the map and the row is highlighted.
- **Explorer**: pick any two columns for states, cities or counties to get a scatter plot and a sortable table. Brushed points light up on the map.
- **Almanac**: each source with its file, URL, SHA-256, size and download date. It also lists every selection rule and threshold, the caveats of each layer, and the latest data-quality report.
- **Shareable links**: the URL hash keeps the camera, lens, layers and open panel. A share button renders a 1200×630 image.
- **Works on phones**: bottom navigation, bottom-sheet panels and touch zoom.
- **Bilingual**: English and Chinese, switched from the side rail.
- **Changelog**: `#/changelog`, opened from the version number at the bottom of the side rail.

### Developer pages
- `/dev/gallery.html`: an art gallery of every asset (terrain, resources, improvements, wonders, districts, cities) at four zoom levels.
- `/dev/trailer.html`: a trailer generator. It renders a 30-second 1080p MP4 frame by frame in the browser:
  - H.264 video through WebCodecs, and AAC audio where the browser can encode it
  - a hand-written MP4 muxer
  - an original soundtrack synthesized in code with Web Audio: chord progression, plucked arpeggios and synth drums

---

## How game concepts map to real data

| Game concept | Real measure | Source | Rule |
|---|---|---|---|
| **Gold** | GDP, current dollars | BEA CAGDP2 2025 | County values. A city is the sum of its member counties. Hex values are spread by population and marked as estimates. |
| **Food** | Agriculture, forestry, fishing & hunting jobs (NAICS 11) | BLS QCEW 2025 | Self-employed farmers are not counted, so Food is low. |
| **Production** | Mining (21), construction (23) and manufacturing (31–33) jobs | BLS QCEW 2025 | |
| **Science** | Professional, scientific & technical services (54), plus colleges and universities (6112, 6113) | BLS QCEW 2025 | |
| **Culture** | Arts, entertainment & recreation (71), plus information (51) | BLS QCEW 2025 | |
| **Resources** | Real power plants, coal mines, metal and non-metal mines, shale plays | EIA-860M, EIA coal, MSHA, EIA plays | Plants ≥ 50 MW; coal ≥ 100k short tons a year; mines active with ≥ 10 employees; a hex counts as a play if its centre lies inside one. |
| **Ports** | Principal-port tonnage, 2023 | USACE via BTS | Tiers at 10M, 30M and 100M short tons. |
| **Airports** | Passenger enplanements, 2025 | FAA | ≥ 100k enplanements; tiers at 1M, 10M and 30M. |
| **Cities** | Metropolitan and micropolitan statistical areas (CBSAs), July 2023 delineation | OMB / Census | 922 cities; six tiers by 2025 population. |
| **City territory** | Hexes covered by member counties | Census | A hex belongs to the county holding most of its area. A small CBSA with no majority hex gets its largest share. |
| **Capitals** | State capitals and Washington DC | Census Gazetteer | Each capital's point is matched to its county, and from there to that county's city. |
| **Districts** | Industry location quotient (LQ) | QCEW 2025 | LQ ≥ 1.25 and ≥ 500 jobs; tier + 1 district slots. |
| **City title** | LQ and jobs in a named industry | QCEW 2025 | Each title has its own `min_lq` and `min_jobs`; for example, Motor City needs NAICS 3361–3363 with LQ ≥ 3 and ≥ 3,000 jobs. The winner has the largest LQ ÷ threshold. |
| **Citizens** | Workforce by occupation, age, commute, education and birthplace | ACS 1-year, or 5-year for smaller areas | Tables C24010, B01001, B08301, B15003, B05002. |
| **Wonders** | Most-visited National Parks, top research-spending universities, hand-picked landmarks | NPS Stats 2025, NSF HERD + IPEDS, NRHP | Parks are limited to the "National Park" type, so parkways don't dominate. |
| **Trade routes** | Largest domestic freight flows between metros | FAF5.7.1 (2024) | Top 40 metro pairs by two-way tonnage. |
| **Forts** | DoD installations by branch | DoD MIRTA | All sites; staffing from DMDC, spending from OLDCC. |
| **Terrain** | Elevation, relief and land cover | NOAA ETOPO1, NLCD | Relief ≥ 900 m is mountains and ≥ 300 m is hills. Snow caps start at 3,000 m (3,500 m in Hawaii). Desert is ≥ 50% scrub and barren land, forest ≥ 40%, farmland ≥ 35%, suburb ≥ 18% built up, wetland ≥ 25%. |

Every threshold is stored in `web/data/meta.json → rules`, and the Almanac shows them. [DECISIONS.md](DECISIONS.md), in Chinese, explains why each was chosen.

---

## Scope: what is on the map, and what is not

- **Geography**: the contiguous 48 states, DC, Hawaii and Puerto Rico. That is 4,929 US land hexes: 4,907 mainland, 13 Hawaii and 9 Puerto Rico. Another **6,155 surround hexes** make the full board: neighbouring countries, lakes, coast, ocean and deep ocean. These carry no statistics.
- **Alaska is excluded** on purpose, to keep a compact board. Its counties are skipped at build time.
  - National totals are therefore **map-area totals**: they include Puerto Rico and leave out Alaska.
  - The official 50-state-plus-DC figures are shown next to them in the advisors.
- **Hex threshold**: a hex counts as US land only if at least 30% of it is land. Every county keeps at least its largest hex, so no county disappears. Islands and narrow peninsulas smaller than a hex, such as the Florida Keys and the Outer Banks, get no hex of their own.
- **Not covered**: Guam, the US Virgin Islands, American Samoa and the Northern Mariana Islands. They are missing from the 1:20M boundary file and from most sources.
- **Known gaps**:
  - Puerto Rico has no county GDP, so its 6 cities show "no data" for Gold.
  - CDC PLACES is missing for Connecticut's new planning regions and for Puerto Rico.
  - The religion census is missing 87 counties.
  - Only about 1,200 of the roughly 2,600 National Historic Landmarks have public coordinates.
  - NOAA stopped updating its billion-dollar disaster database in 2025, so that data ends in 2024.

---

## Quick start

You need [uv](https://docs.astral.sh/uv/) and Python 3.11+. The pipeline uses **only the Python standard library**; there are no third-party dependencies.

```bash
git clone https://github.com/wanghero/civ-atlas-usa.git
cd civ-atlas-usa
uv run civ.py all        # fetch → process → build → check (first download is about 490 MB, then cached)
uv run civ.py serve      # http://127.0.0.1:8060
```

The built `web/data/*.json`, about 7.5 MB, is committed. To look at the site without downloading anything, serve the `web/` folder with any static server.

| Command | What it does |
|---|---|
| `uv run civ.py list` | List every source and builder, with cache and freshness status |
| `uv run civ.py fetch [ids]` | Download sources (cached files are skipped). Records URL, SHA-256, size and date. |
| `uv run civ.py process [ids] [--force]` | Raw files → `data/interim/<id>.json` |
| `uv run civ.py build [names] [--force]` | Run builders in dependency order → `web/data/*.json`. Builders whose outputs are up to date are skipped. |
| `uv run civ.py check` | Validate all data against the contracts and write the quality report (PASS / NOTE / WARN / FAIL). Exits 1 if anything fails. |
| `uv run civ.py all` | All four steps above |
| `uv run civ.py serve` | Local static server on port 8060 |
| `uv run civ.py package` | Build `dist/`: a site zip for any static host (it includes a source bundle) plus a source zip |
| `uv run python -m unittest discover -s tests -t .` | Unit tests: grid and projection, download cache, builder rules |

Put the global `-v` flag before the subcommand: `uv run civ.py -v build`.

---

## Architecture

```
source ──fetch──▶ data/source/<id>/          raw files + _manifest.json (URL, sha256, size, date)
       └─process─▶ data/interim/<id>.json     tidy JSON, one file per source
builders ─build──▶ data/interim/_*.json, web/data/*.json   (contracts in docs/DATA_CONTRACTS.md)
check ───────────▶ web/data/quality.json, data/quality_report.txt
web/   plain ES modules + Canvas 2D: no framework, no npm, no build step
```

### Pipeline (Python standard library, run with uv)
- **One module per source** in `pipeline/sources/*.py`. Each has a `META` dict (publisher, year, use, license, homepage), a `fetch()` and a `process()`.
- **Every download goes through a cache** (`pipeline/core/cache.py`), which records the provenance manifest automatically.
- **Network tricks that avoid API keys**:
  - The Census Data API now needs a key, so ACS estimates come from the official table-based summary files.
  - HTTP Range requests and a binary search on GEO_ID read only the state, county and CBSA rows. This avoids downloading the 250 MB files whole.
  - ArcGIS REST services are paged through `net.arcgis_query_all`.
- **Builders** (`pipeline/builders/*.py`) declare `INPUTS` and `OUTPUTS`, are sorted topologically, and skip themselves when their outputs are newer than their inputs. The order is:
  `grid → world / terrain / economy / assets → counties / cities → hexes / trade / states → meta`
- **Grid**: equal-area Albers (GRS80) projection with pointy-top axial hexes. The radius is 25 km, so every hex covers 1,623.8 km² and densities can be compared directly.
  - County values are spread to hexes using about 85,000 Census-tract population centres.
  - Land cover is classified from a roughly 2 km NLCD raster sampled into each hex.
- **Contracts**: [docs/DATA_CONTRACTS.md](docs/DATA_CONTRACTS.md) defines every output file. `pipeline/contracts.py` is its machine-readable twin. Structure changes start in the document.

### Front end (no framework, no build)
- `web/js/core/`:
  - `map.js`: camera, a 256-px tile cache (one terrain layer plus one lens/territory layer), layers, and pointer, touch and keyboard input
  - `app.js`: router, drawer, selection, events
  - `data.js`: loading and indexes
  - `hex.js`, `format.js`, `i18n.js`
- `web/js/ext/*.js`: **extensions**, each exporting `register(app)`. They are basemap, selection, cities, assets, trade, lenses, yields, search, advisors, explorer, almanac, share, changelog, hud (minimap and lens dock) and states.
  - Each extension is imported dynamically. If one fails, the app shows a notice and the rest keep working.
  - Extension API: `app.route(name, fn)`, `app.map.addLayer({id, order, tile, draw})`, `app.addHit({priority, test})`, `app.rail.add({...})`, `app.drawer.open({...})`, `app.select(level, ids)`, `app.on / app.emit`.
- `web/js/art/`:
  - `terrain.js`: terrain brushwork, trees, mountains, snow and farmland
  - `icons.js`: yields, resources, improvements, wonders, districts and cities

  **All art is drawn with Canvas paths in code.** There are no image assets, and nothing from any game.
- `web/js/dev/`: `mp4.js` (MP4 muxer) and `music.js` (Web Audio soundtrack) for the trailer.

About 8,800 lines of Python and JavaScript in all.

---

## Data quality checks and tests

`uv run civ.py check` validates every `web/data` file against the contracts and writes a per-line quality report. Examples of what it checks:

- population is conserved when county values are spread to hexes
- map-area population against the official totals
- every hex is unique and has valid terrain and land cover
- the surround board has no holes and doesn't overlap US land
- estimated and suppressed QCEW cells
- citizens and titles for every city
- every source is referenced, and every reference resolves

The latest run (v1.1.0) gave **PASS 35 · NOTE 36 · WARN 0 · FAIL 0**. The report is in the Almanac.

20 unit tests cover:

- hex and projection maths: equal area, the Snyder worked example, round trips, neighbours and rings
- the download cache: manifest records, rejection of HTML error pages, offline mode
- builder ordering and freshness
- builder rules: missing is `None`, never 0; terrain classes; city tiers

---

## Adding a data source

1. Create `pipeline/sources/<id>.py` with a `META` dict: id, order, title, publisher, year, use, license and homepage. Add `"official": False` for a non-government source.
2. In `fetch()`, download only through `cache.download(...)`, `net.arcgis_query_all(...)` or `cache.save_bytes(...)`. That way the URL, SHA-256, size and date go into the manifest.
3. In `process()`, read the cached files and write `util.interim(META["id"])`. Convert missing values to `None` with `util.num()`; never write 0.
4. Add `"interim:<id>"` to the `INPUTS` of each builder that uses it, and set the FieldMeta `source` to the id.
5. If the `web/data` structure changes: update `docs/DATA_CONTRACTS.md` first, then `pipeline/contracts.py`, then the builder and front end.
6. Run `uv run civ.py all`, make sure `check` has no FAIL, and record the decision in DECISIONS.md.

---

## Data sources

32 sources. 29 come from US government agencies; 3 do not: the ASARB religion census and Natural Earth 1:50m and 1:10m. None needs an API key, and each is the latest release. The full manifest, with URLs and hashes, is in the Almanac and in `web/data/provenance.json`.

| # | id | Dataset | Publisher | Vintage | Used for |
|---|---|---|---|---|---|
| 1 | `census_boundaries` | Cartographic Boundary Files — states & counties, 1:20M | U.S. Census Bureau | 2025 | State/county borders, coastline land mask, county lens polygons, capital matching |
| 2 | `census_gazetteer` | Gazetteer Files — CBSAs, counties, places | U.S. Census Bureau | 2025 | Names, land area, interior points; city placement, search, capitals |
| 3 | `census_cbsa` | CBSA Delineation Files (July 2023) | Census Bureau / OMB | 2023 | Metro member counties (city territory) and principal cities |
| 4 | `census_cenpop` | Centers of Population by Census Tract | U.S. Census Bureau | 2020 | Spreading county numbers to hexes by where people live |
| 5 | `census_pep` | Population Estimates, Vintage 2025 | Census Bureau, PEP | 2025 | Latest population and growth since 2020 |
| 6 | `census_acs1` | ACS 1-year estimates, table-based summary files | U.S. Census Bureau | 2025 | Citizens (occupation, age, commute, education, birthplace), jobs by industry, income, rent, home value, unemployment |
| 7 | `census_acs5` | ACS 5-year estimates 2020–2024 | U.S. Census Bureau | 2024 | County lenses: income, home value, rent, education, age, poverty, broadband, commute, ownership, insurance, veterans, armed forces, foreign-born |
| 8 | `bea_gdp` | CAGDP2 — GDP by county and metro, by industry | Bureau of Economic Analysis | 2025 | Gold, GDP by industry |
| 9 | `bls_qcew` | QCEW Annual Averages (2024 only to fill 2025 suppression) | Bureau of Labor Statistics | 2025 | Food / Production / Science / Culture, districts, city titles, state sectors |
| 10 | `cdc_places` | PLACES county data | CDC | 2025 | Health lenses |
| 11 | `asarb_religion` | 2020 U.S. Religion Census, county summaries | ASARB (non-government) | 2020 | Religion lenses (with the required attribution) |
| 12 | `noaa_etopo` | ETOPO1 1 arc-minute relief (ERDDAP) | NOAA NCEI | 2009 | Hills, mountains, snow; sea depth classes; neighbouring relief |
| 13 | `mrlc_nlcd` | Annual NLCD 2024 (Lower 48); NLCD 2001 (HI, PR) | USGS / MRLC | 2024 | Forest, farmland, grassland, desert, wetland, suburbs |
| 14 | `ne_50m` | Natural Earth 1:50m countries, lakes, rivers | Natural Earth (public domain) | 2023 | Neighbouring countries, lakes, rivers |
| 15 | `ne_10m` | Natural Earth 1:10m roads & railroads | Natural Earth (public domain) | 2023 | Road and rail art only (not used in any statistic) |
| 16 | `eia_860m` | Form EIA-860M Monthly Generator Inventory | EIA | 2026 | Power plants by primary fuel |
| 17 | `eia_coal` | Mine-level coal production | EIA | 2025 | Coal mines |
| 18 | `msha_mines` | MSHA Mines open data | Dept. of Labor, MSHA | 2026 | Mine locations and types |
| 19 | `eia_shale` | Tight oil & shale gas plays, Lower 48 | EIA | 2016 | Oil & gas plays |
| 20 | `usace_ports` | Principal Ports, CY2023 tonnage | USACE (via BTS NTAD) | 2023 | Ports, Harbor districts |
| 21 | `faa_airports` | CY2025 enplanements & all-cargo; NASR locations | FAA (via BTS NTAD) | 2025 | Airports, Aerodrome districts |
| 22 | `faf5` | Freight Analysis Framework 5.7.1 | BTS / FHWA (ORNL) | 2024 | Trade routes |
| 23 | `dod_mirta` | Military Installations, Ranges & Training Areas | DoD (via BTS NTAD) | 2024 | Forts, Encampment districts |
| 24 | `dmdc_personnel` | Military & civilian personnel by duty location | DMDC | 2026 | Military advisor: personnel by state and branch |
| 25 | `oldcc_spending` | Defense Spending by State, FY2024 | DoD OLDCC | 2024 | Military advisor: contracts, payroll, share of GDP |
| 26 | `nps_units` | NPS park unit boundaries | National Park Service | 2026 | Park locations for wonders |
| 27 | `nps_visits` | NPS Visitor Use Statistics, CY2025 | NPS | 2025 | Most-visited National Parks |
| 28 | `nps_nrhp` | National Register of Historic Places — NHL points | NPS Cultural Resources GIS | 2026 | Landmark wonders |
| 29 | `nces_ipeds` | IPEDS HD2024 and EFFY2024 | NCES | 2024 | University location, type, enrollment |
| 30 | `nsf_herd` | Higher Education R&D Survey, FY2025 | NSF NCSES | 2025 | University wonders, city science figures |
| 31 | `fema_declarations` | OpenFEMA Disaster Declarations Summaries v2 | FEMA | 2026 | Disaster lenses (COVID-19 and biological declarations excluded) |
| 32 | `ncei_billions` | Billion-Dollar Weather and Climate Disasters | NOAA NCEI | 2024 | Disaster advisor (the database stopped updating in 2025) |

Several planned endpoints failed while the project was being built, and each was replaced with official data that needs no key:

- The Census Data API now returns `missing_key`.
- The CDC PLACES `rows.csv` endpoint returns 410.
- The FEMA National Risk Index download returns 403.
- HIFLD Open has been retired.

The replacements are listed in DECISIONS.md.

---

## How to read this map honestly

1. **Hex values are estimates.** County numbers are spread across hexes by 2020 population. Jobs and GDP are counted where people work, so spreading them by where people live moves some downtown value into the suburbs. Leaderboards and city views use county and metro values, never hex values.
2. **A city is the whole metro or micro area**, suburbs and rural counties included, and its yields cover that whole area.
3. **Italic with an asterisk means estimated, and "no data" is not zero.** Suppressed or unpublished cells stay null. Roughly half of all counties have at least one yield estimated because of QCEW confidentiality suppression. When a value can't be estimated honestly, it is left empty.
4. **A site you can't see may just be under the threshold.** Plants need at least 50 MW, mines at least 10 employees, and airports at least 100k enplanements; ports are tiered by tonnage. Every threshold is in the Almanac.
5. **Big counties dominate county lenses visually.** Read them alongside the hex population lens.
6. **Years differ between layers.** GDP is 2025. Population is 2025. Jobs are 2025, with some suppressed cells carried forward from 2024 and flagged. ACS is 2025 (1-year) or 2020–2024 (5-year). Land cover is 2024 for the mainland and 2001 for the islands. Freight is 2024. Disasters run to 2024 or 2026.
7. **National totals are map-area totals.** They include Puerto Rico and leave out Alaska, so they differ from official US figures, which are shown alongside them.
8. **Sea and neighbouring-country hexes are background only.**
9. **The game framing is a metaphor.** "Science" means professional services plus higher-education jobs; it is not a measure of innovation. "Food" counts hired farm workers only; self-employed farmers are not included.
10. **Some city titles are missing because of suppression.** For example, Midland is not an Oil City, and Ann Arbor and State College are not College Towns, because state-university jobs (NAICS 6113) are suppressed. Leaving a title out was preferred to inventing one.

---

## Version history

| Version | Date | What changed |
|---|---|---|
| 1.0.0 | 2026-12-02 | First release: 32 sources, the full feature set and the pipeline |
| 1.0.1 | 2026-12-03 | Alaska dropped. Totals became map-area totals, with official figures alongside |
| 1.0.2 | 2026-12-03 | Data moved to the latest vintages: boundaries 2025, ACS 1-year 2025, QCEW 2025, NLCD 2024 |
| 1.0.3 | 2026-12-03 | Full hex board: hex-edge coasts, three sea depths, neighbouring-country hexes, island insets |
| 1.1.0 | 2026-12-03 | State names, new city banners with capitals, state panel, minimap, lens dock; resources on by default and tiered by zoom |

The full changelog is inside the app at `#/changelog`; its data is in `web/js/changelog-data.js`.

---

## License and credits

- **Code**: MIT. See [LICENSE](LICENSE).
- **Data** belongs to its publishers. US government works are in the public domain. Natural Earth is public domain. The religion data must be cited as: Grammich et al., *2020 U.S. Religion Census: Religious Congregations & Adherents Study*, Association of Statisticians of American Religious Bodies (ASARB), 2023. FEMA asks that its data not be used to imply endorsement.
- **Art**: every icon, texture, terrain stroke and city skyline is drawn in code. No game assets or trademarks are used. "Civilization-style" describes the genre only. This project is not affiliated with any game publisher.
- **Inspiration**: [USA Civ](https://karpathy.ai/usaciv/) by **Andrej Karpathy** inspired this project.
  - The idea came from it: turn real public data about a country into a Civ-style hex map.
  - The v1.1 interface ideas came from comparing this map with it: big state names, population banners, a minimap, a bottom lens dock and a state panel.
  - Before v1.1, that site's public page was studied side by side with this one, including the front-end code and data files it serves. That source carries no license, so only ideas were taken.
  - **No code, art or data files from Karpathy's project were used.** Every part of this repository was written independently: data source choices, pipeline, hex grid, mapping rules, renderer, icons and text.
  - This project has no connection to Andrej Karpathy and is not endorsed by him.
- **How it was made**: Claude Code (Claude Opus 5.5) built the project autonomously from a short series of prompts. That covered data discovery, downloading, cleaning, mapping rules, front end, tests and packaging. All the prompts are published verbatim, with English translations, in [PROMPTS.md](PROMPTS.md). The trade-offs the agent made are recorded in [DECISIONS.md](DECISIONS.md).
