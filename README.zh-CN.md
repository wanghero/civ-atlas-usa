# 美利坚 · 开放数据六边形地图 / Civ Atlas USA

[English](README.md) · **中文**

一张“文明”式的美国六边形地图：地形、城市、资源、奇观、贸易路线和军事要塞都画在 4,929 个 25 公里美国陆地六边形上（本土 48 州 + DC，加夏威夷、波多黎各插图；不含阿拉斯加），四周是海洋和邻国格子组成的完整棋盘——
但它不是游戏，而是一张可浏览的数据可视化。地图上的每个数字都来自 32 个官方开放数据源，并能在“年鉴”页追溯到具体文件、URL 和 sha256。

**在线访问 / Live site:** https://wanghero.github.io/civ-atlas-usa/

A Civilization-style hex map of the United States built only from official open data. It is a data
visualization to browse, not a game. Every number traces back to a source file in the in-app Almanac.

## 功能 / Features

- **地图**：整张图都是六边形：代码绘制的地形格（森林、农田、丘陵、雪山、荒漠、湿地、郊区，带山体阴影），三档深浅的海、五大湖、暗色的邻国陆地；海岸和州界沿六边形边走；大号间隔字体州名；夏威夷/波多黎各插图。缩放、拖动、双指缩放、键盘（方向键、+/-、`/` 搜索、Esc）。
- **城市**：922 个都会/微都会区按人口从村庄长成天际线；旗帜是“人口胶囊 + 首府星 + 名字 + 称号图标”，放大后加五项产出；点开看城市视图：称号、城区（区位商）、市民构成、劳动力、分行业 GDP、资源与设施、相似城市。
- **州面板**：远景点击陆地打开州：人口与增长、五项产出在 51 个州级单位中的排名、日常数字与各州中位数对比、主要行业就业、最大城市；州沿六边形边描出轮廓。
- **小地图与透镜栏**：底部小地图（点击或拖动跳转）；右下角常用透镜（资源开关、地形、人口、收入、学历、金币、全部透镜）。
- **五项产出**：顶栏显示地图范围的金币（GDP）、粮食、生产、科技、文化，点开是城市与州排行榜。
- **透镜**：28 个县级着色 + 6 个六边形产出透镜；图例是可拖动筛选的直方图，类别透镜可逐项开关。
- **顾问**：能源与资源、经济、人口、住房、知识、土地、军事、商贸、文化。点列表行在地图定位；点地图上的城市/州/县会在列表中标出。
- **数据探索**：州 / 城市 / 县任意两列做散点图和可排序表格，框选的地方在地图上高亮。
- **年鉴**：每个来源的文件、URL、sha256、大小、下载日期；全部选取规则；各图层局限；最近一次数据检查结果。
- **分享**：URL hash 记录视角、透镜、图层、打开的面板；一键生成 1200×630 分享图。
- **手机可用**：底部导航、底部抽屉、触摸缩放。
- **开发页**：`/dev/gallery.html` 美术画廊（全部素材 × 4 个缩放级别）；`/dev/trailer.html` 预告片生成器（浏览器内逐帧渲染 30 秒 1080p MP4，代码合成原创配乐）。
- **更新记录**：`#/changelog`（侧栏底部版本号进入），数据在 `web/js/changelog-data.js`。

## 快速开始 / Quick start

需要 [uv](https://docs.astral.sh/uv/) 和 Python 3.11+（只用标准库，无第三方依赖）。

```bash
uv run civ.py all        # fetch → process → build → check（首次下载约 490 MB，之后走缓存）
uv run civ.py serve      # http://127.0.0.1:8060
```

| 命令 | 作用 |
|---|---|
| `uv run civ.py list` | 列出全部来源与 builder，以及缓存/新鲜度状态 |
| `uv run civ.py fetch [ids]` | 下载（已缓存的跳过），记录 URL/sha256/大小/日期 |
| `uv run civ.py process [ids] [--force]` | 原始文件 → `data/interim/<id>.json` |
| `uv run civ.py build [names] [--force]` | 按依赖顺序运行 builder，输出 `web/data/*.json`；未变化的跳过 |
| `uv run civ.py check` | 按契约校验全部数据 + 质量报告（PASS/NOTE/WARN/FAIL），有 FAIL 时退出码 1 |
| `uv run civ.py all` | 以上四步 |
| `uv run civ.py serve` | 本地静态服务（端口 8060） |
| `uv run civ.py package` | 打包到 `dist/`：站点 zip（可上传任意静态托管，内含源码包）+ 源码 zip |
| `uv run python -m unittest discover -s tests -t .` | 单元测试（网格/投影、下载缓存、builder 规则） |

全局参数 `-v` 放在子命令前：`uv run civ.py -v build`。

## 架构 / Architecture

```
来源 source ──fetch──▶ data/source/<id>/  (原始文件 + _manifest.json)
          └─process─▶ data/interim/<id>.json  (整洁 JSON)
builders ────build──▶ data/interim/_*.json, web/data/*.json  (契约见 docs/DATA_CONTRACTS.md)
check ──────────────▶ web/data/quality.json, data/quality_report.txt
web/ (纯 ES modules + Canvas 2D，无框架、无 npm、无构建)
```

- `pipeline/sources/*.py`：每个来源一个模块，`META` + `fetch()` + `process()`。
- `pipeline/builders/*.py`：声明 `INPUTS`/`OUTPUTS`，按依赖拓扑排序，输出比输入新就跳过：
  grid → terrain / economy / assets → counties / cities → hexes / trade / states → meta。
- `pipeline/contracts.py` 是 `docs/DATA_CONTRACTS.md` 的机器可读版本；**改结构先改文档**。
- 前端核心 `web/js/core/`：`map.js`（相机、瓦片缓存、图层、输入）、`app.js`（路由、抽屉、选择、事件）、`data.js`（载入与索引）。
- 扩展 `web/js/ext/*.js` 各自 `register(app)`：basemap、selection、cities、assets、trade、lenses、yields、search、advisors、explorer、almanac、share、changelog。逐个动态导入，失败只提示，不影响其他。
  扩展 API：`app.route(name, fn)`、`app.map.addLayer({id, order, tile, draw})`、`app.addHit({priority, test})`、`app.rail.add({...})`、`app.drawer.open({...})`、`app.select(level, ids)`、`app.on/emit`。
- 美术 `web/js/art/`：`terrain.js`（地形笔触与地貌）、`icons.js`（产出、资源、改良、奇观、城区、城市）。

## 添加一个数据源 / Adding a source

1. 新建 `pipeline/sources/<id>.py`，写 `META`（id、order、title、publisher、year、use、license、homepage，非政府加 `"official": False`）。
2. `fetch()` 只用 `cache.download(...)` / `net.arcgis_query_all(...)` / `cache.save_bytes(...)`，这样 URL、sha256、大小、日期自动进 manifest。
3. `process()` 读缓存文件，写 `util.interim(META["id"])`。缺失值用 `util.num()` 转成 `None`，不要写 0。
4. 在需要它的 builder 的 `INPUTS` 里加 `"interim:<id>"`；字段 FieldMeta 的 `source` 写上这个 id。
5. 若改变了 `web/data` 结构：先改 `docs/DATA_CONTRACTS.md`，再改 `pipeline/contracts.py`，再改 builder 和前端。
6. `uv run civ.py all`，确认 `check` 没有 FAIL；在 DECISIONS.md 记一笔。

## 数据来源 / Sources

| # | id | 数据集 | 发布方 | 期次 | 用途 | 许可 |
|---|---|---|---|---|---|---|
| 1 | `census_boundaries` | Cartographic Boundary Files 2025 — States and Counties, 1:20,000,000 | U.S. Census Bureau | 2025 | 州界、县界、海岸线（陆地掩膜）、县级透镜的多边形 | Public domain (U.S. Government work, 17 U.S.C. §105) |
| 2 | `census_gazetteer` | 2025 Gazetteer Files — CBSAs, Counties, Places | U.S. Census Bureau | 2025 | 都会区/县/城市的名称、陆地面积和内点坐标（城市定位、搜索） | Public domain (U.S. Government work) |
| 3 | `census_cbsa` | Core Based Statistical Area Delineation Files (July 2023, Lists 1 and 2) | U.S. Census Bureau / Office of Management and Budget | 2023 | 都会区成员县（城市领土）与主要城市 | Public domain (U.S. Government work) |
| 4 | `census_cenpop` | 2020 Centers of Population by Census Tract | U.S. Census Bureau | 2020 | 把县级人口、就业、GDP 按人口分布分配到六边形（约 8.5 万个普查区） | Public domain (U.S. Government work) |
| 5 | `census_pep` | Population Estimates, Vintage 2025 (April 2020 – July 2025): counties, states, CBSAs | U.S. Census Bureau, Population Estimates Program | 2025 | 最新人口、2020→2025 人口增长（县、州、都会区） | Public domain (U.S. Government work) |
| 6 | `census_acs1` | American Community Survey 2025 1-year estimates, table-based summary files | U.S. Census Bureau | 2025 | 全国/州/都会区：市民构成（职业 C24010、年龄 B01001/B01002、通勤 B08301、学历 B15003、出生地 B05002）、分行业就业 C24030、收入、房租、房价、失业 | Public domain (U.S. Government work) |
| 7 | `census_acs5` | American Community Survey 2020–2024 5-year estimates, table-based summary files (state, county and CBSA rows) | U.S. Census Bureau | 2024 | 县级透镜：收入、房价、房租、学历、年龄、贫困、宽带、通勤、住房自有率、医保、退伍军人、现役军人、外国出生；小都会区的市民构成 | Public domain (U.S. Government work) |
| 8 | `bea_gdp` | CAGDP2 — Gross Domestic Product by County and Metropolitan Area, by industry (current dollars) | U.S. Bureau of Economic Analysis | 2025 | 金币 = GDP；城市分行业 GDP（都会区 = 成员县之和） | Public domain (U.S. Government work) |
| 9 | `bls_qcew` | QCEW 2025 Annual Averages (single file, all areas); 2024 used only to carry forward cells suppressed in 2025 | U.S. Bureau of Labor Statistics | 2025 | 粮食/生产/科技/文化 = 对应行业就业人数；城区区位商与城市称号（约 40 个行业） | Public domain (U.S. Government work) |
| 10 | `cdc_places` | PLACES: Local Data for Better Health, County Data (2025 release) | Centers for Disease Control and Prevention | 2025 | 健康透镜：肥胖、糖尿病、吸烟、抑郁、缺乏运动、无医保（年龄调整患病率，模型估算） | Public domain (U.S. Government work) |
| 11 | `asarb_religion` | 2020 U.S. Religion Census — Religious Congregations & Adherents Study, county summaries | Association of Statisticians of American Religious Bodies (ASARB), via usreligioncensus.org / ARDA | 2020 | 宗教透镜：县内信众占人口比例、最大宗教团体（非政府来源，按条款署名） | Free use with attribution: Grammich et al., 2020 U.S. Religion Census, ASARB (2023)（非政府） |
| 12 | `noaa_etopo` | ETOPO1 1 Arc-Minute Global Relief Model (bedrock), served by NOAA ERDDAP dataset etopo180 | NOAA National Centers for Environmental Information | 2009 | 高程与海深：丘陵、山地、雪山判定；近海/海洋/深海分级；邻国陆地起伏 | Public domain (U.S. Government work) |
| 13 | `mrlc_nlcd` | National Land Cover Database (NLCD): Annual NLCD 2024 Lower 48 (Collection 1.1), 2001 Hawaii and Puerto Rico | U.S. Geological Survey / Multi-Resolution Land Characteristics Consortium | 2024 | 土地覆盖：森林、农田、草地、荒漠灌丛、湿地、城郊（每格各类占比） | Public domain (U.S. Government work) |
| 14 | `ne_50m` | Natural Earth 1:50m — admin-0 countries, lakes, rivers & lake centerlines | Natural Earth (public domain map data, NACIS) | 2023 | 邻国轮廓、湖泊、河流 | Public domain (Natural Earth terms of use)（非政府） |
| 15 | `ne_10m` | Natural Earth 1:10m — roads and railroads | Natural Earth (public domain map data, NACIS) | 2023 | 公路与铁路线条（仅作地图美术，不参与统计） | Public domain (Natural Earth terms of use)（非政府） |
| 16 | `eia_860m` | Form EIA-860M Monthly Generator Inventory (October 2026), Operating sheets | U.S. Energy Information Administration | 2026 | 资源：电厂（按厂合并机组，按主要能源归类：煤、天然气、核、水、风、光、石油、地热、生物质、储能） | Public domain (U.S. Government work) |
| 17 | `eia_coal` | Historical Coal Production Data: 2025 (mine level) | U.S. Energy Information Administration | 2025 | 资源：煤矿（产量，按 MSHA ID 关联 MSHA 坐标） | Public domain (U.S. Government work) |
| 18 | `msha_mines` | MSHA Open Government Data — Mines | U.S. Department of Labor, Mine Safety and Health Administration | 2026 | 资源：矿山位置、金属矿/非金属矿分类；煤矿坐标 | Public domain (U.S. Government work) |
| 19 | `eia_shale` | Tight Oil and Shale Gas Plays, Lower 48 States (EIA ArcGIS service) | U.S. Energy Information Administration | 2016 | 资源：油气区带（与区带相交的格子标为油气资源） | Public domain (U.S. Government work) |
| 20 | `usace_ports` | Principal Ports of the United States, CY2023 tonnage | U.S. Army Corps of Engineers, Waterborne Commerce Statistics Center (via BTS NTAD) | 2023 | 地块设施：港口（按总吞吐量分级）；港口城区 | Public domain (U.S. Government work) |
| 21 | `faa_airports` | CY2025 Commercial Service Enplanements and All-Cargo Data; NASR airport locations (NTAD Aviation Facilities) | Federal Aviation Administration (via BTS NTAD for coordinates) | 2025 | 地块设施：机场（按旅客登机量分级）、航空港城区 | Public domain (U.S. Government work) |
| 22 | `faf5` | Freight Analysis Framework 5.7.1, regional database 2018–2024; FAF5 zone boundaries (NTAD) | Bureau of Transportation Statistics and Federal Highway Administration (data hosted by ORNL) | 2024 | 贸易路线：都会区之间最大的货运流（吨、美元） | Public domain (U.S. Government work) |
| 23 | `dod_mirta` | Military Installations, Ranges, and Training Areas (MIRTA) — NTAD Military Bases | U.S. Department of Defense, Office of the Assistant Secretary of Defense for Energy, Installations, and Environment (via BTS NTAD) | 2024 | 军事：设施画成要塞（按军种区分）；边界多边形只用于定位和计算面积 | Public domain (U.S. Government work) |
| 24 | `dmdc_personnel` | Number of Military and DoD Appropriated Fund Civilian Personnel by Duty Location and Service (Sep 2026) | Defense Manpower Data Center (DMDC) | 2026 | 军事顾问：分州分军种现役、国民警卫队/预备役、文职人数 | Public domain (U.S. Government work) |
| 25 | `oldcc_spending` | Defense Spending by State, Fiscal Year 2024 (online data workbook) | DoD Office of Local Defense Community Cooperation (OLDCC) | 2024 | 军事顾问：分州国防合同、工资、总支出、占州 GDP 比例 | Public domain (U.S. Government work) |
| 26 | `nps_units` | NPS Land Resources Division Boundary and Tract Data Service — park unit boundaries | National Park Service | 2026 | 国家公园边界与中心点（奇观定位） | Public domain (U.S. Government work) |
| 27 | `nps_visits` | NPS Visitor Use Statistics — monthly recreation visits, calendar year 2025 | National Park Service, Visitor Use Statistics Office (IRMA) | 2025 | 奇观：访问量最高的国家公园 | Public domain (U.S. Government work) |
| 28 | `nps_nrhp` | National Register of Historic Places — spatial points (National Historic Landmarks subset) | National Park Service, Cultural Resources GIS | 2026 | 历史地标（国家历史地标 NHL）；手选奇观地标的坐标 | Public domain (U.S. Government work) |
| 29 | `nces_ipeds` | IPEDS Institutional Characteristics HD2024 and 12-Month Enrollment EFFY2024 | U.S. Department of Education, National Center for Education Statistics | 2024 | 大学位置、类型（Carnegie）、12 个月注册人数；与 HERD 关联 | Public domain (U.S. Government work) |
| 30 | `nsf_herd` | Higher Education Research and Development Survey, FY2025 (public microdata, standard form) | National Science Foundation, National Center for Science and Engineering Statistics | 2025 | 奇观：研发经费最高的研究型大学；城市科技指标 | Public domain (U.S. Government work) |
| 31 | `fema_declarations` | OpenFEMA Disaster Declarations Summaries v2 (2000-01-01 to present) | Federal Emergency Management Agency | 2026 | 灾害透镜：县级联邦灾害声明次数（按事件去重，剔除 COVID-19 / Biological） | Public domain (U.S. Government work); FEMA asks users not to imply endorsement |
| 32 | `ncei_billions` | U.S. Billion-Dollar Weather and Climate Disasters — state frequency data (1980–2024, CPI-adjusted) | NOAA National Centers for Environmental Information | 2024 | 灾害顾问：分州十亿美元级灾害次数（按类型）。NOAA 已于 2025 年停止更新该数据库，数据止于 2024 | Public domain (U.S. Government work) |

取舍、覆盖范围、游戏概念与真实指标的对应见 [DECISIONS.md](DECISIONS.md)。

## 如何诚实地读这张地图 / How to read this map honestly

1. **六边形里的人口和产出是估算**：县级数字按 2020 年人口分布摊开，不是那一格的实测值；就业和 GDP 本来按工作地统计。
2. **城市 = 整个都会/微都会区**，领土包括郊区和乡村县，产出是整个区域的。
3. **斜体加星号 = 估算；“无数据” ≠ 0**。保密抑制、未发布的格子保持空值。
4. **看不到的设施可能只是没到门槛**：电厂 ≥ 50 MW、矿山 ≥ 10 人、港口按吨位、机场 ≥ 10 万登机人次……全部门槛在年鉴“选取规则”。
5. **县级着色图会被大县主导视觉**，配合六边形人口透镜看。
6. **年份不完全一致**：GDP 2025、人口 2025、就业 2025（部分保密格由 2024 顺延，标估算）、ACS 1 年 2025 / 5 年 2020–2024、土地覆盖本土 2024 / 岛屿 2001、贸易 2024、灾害止于 2024/2026。
7. **全国合计 = 地图范围合计**：含波多黎各、不含阿拉斯加，所以和官方“全美”数字不同；顾问页并列给出官方 50 州 + DC 合计。
8. **海洋和邻国格子只是背景**，不带任何统计。
9. **游戏化只是隐喻**：“科技”= 专业科技服务 + 高校就业，不代表创新产出；“粮食”= 受雇农业就业，自雇农民不在内。

## 许可与署名 / License & credits

- 代码：MIT（见 [LICENSE](LICENSE)）。
- 数据归各发布方。美国政府作品属公有领域；宗教数据：*2020 U.S. Religion Census: Religious Congregations & Adherents Study*, Association of Statisticians of American Religious Bodies (ASARB)；Natural Earth 为公有领域。
- 所有图标、纹理、城市造型均由代码绘制，不含任何游戏素材或商标。“Civilization”式仅指题材类型，本项目与任何游戏发行商无关。
- **灵感来源**：这个项目受 Andrej Karpathy（卡帕西）的 [USA Civ](https://karpathy.ai/usaciv/) 启发：“用真实公开数据把一个国家画成文明式六边形地图”这个想法，以及 v1.1 的部分界面思路（大号州名、带人口的城市旗帜、小地图、底部透镜栏、州面板），都来自对它的观察和对比（v1.1 之前对照过它公开页面加载的前端代码和数据文件；那份代码没有标注许可，所以只借鉴想法）。**本项目没有使用 Karpathy 的任何代码、美术或数据文件**，管线、前端、图标和映射规则都是重新写的。本项目与 Karpathy 本人没有关联，也没有得到他的认可。
- **提示词公开**：整个项目由 Claude Code（Claude Opus 5.5）按提示词自主完成，用到的全部提示词原文见 [PROMPTS.md](PROMPTS.md)。
