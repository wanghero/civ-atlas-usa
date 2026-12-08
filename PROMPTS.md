# Prompts

**English** · Original prompts are in Chinese; each is quoted verbatim, followed by an English translation.

This whole project — data discovery, downloads, cleaning, mapping rules, the pipeline, the front end, art, tests,
packaging and publishing — was built by **Claude Code (Claude Opus 5.5)** working autonomously from the prompts
below. Nothing else was asked of it. They are published in full and in order so anyone can see exactly what the
agent was told, and judge the result against it.

What is *not* here: the author's personal Claude Code settings, which apply to every project (for example "reply in
Chinese", "bump the version and add a changelog entry on every code change", "push after committing", port
bookkeeping). They are general working preferences rather than instructions about this map.

Timestamps are UTC.

---

## 1. The original brief · 2026-12-03 00:53

<details open>
<summary>Original (Chinese)</summary>

```text
# 任务
把【美国】做成一张文明（Civilization）风格的六边形策略地图网站，
全部内容来自真实公开数据。它是一个可浏览的数据可视化作品，不是可玩的游戏。
请自主完成全部工作：找数据、下载、清洗、设计映射规则、写前端、测试、打包，
中途不要提问。

# 自主决策
全程自主推进，不要停下来向我请示或等待确认。
遇到需要取舍的地方自己做最合理的决定，并记录在 DECISIONS.md：
- 数据源清单：每个来源的发布机构、年份、用途、许可。
- 覆盖范围：尽量覆盖全部地区；确实无法覆盖的，写明缺哪些和原因。
- 游戏概念与真实指标的映射表。

# 数据
- 只用官方公开数据，全部免 API key，目标 25–30 个来源：
  边界与地名、人口与就业、GDP、高程、土地覆盖、河流湖泊、电厂、矿山、
  油气、港口、机场、公路铁路、货运流、军事设施、国家公园及访问量、
  历史地标、大学及研发经费、健康、灾害。
- 每个来源一个模块：fetch() 下载原始文件，process() 输出整洁 JSON。
- 下载必须缓存，并记录 URL、sha256、大小、日期，作为出处清单。
- 所有数据对齐到同一张等积投影的六边形网格（半径约 25 km）。

# 游戏化映射
- 产出：金币 = GDP；粮食、生产、科技、文化 = 对应行业就业人数。
- 资源：真实的电厂、矿山、油气田。
- 地块设施：公路、铁路、港口（按吞吐量）、机场（按客流）。
- 城区：按行业区位商判定城市专长（学院、商业中心、工业区、港口、
  剧院广场、航空港等），并给城市一个类型称号，如"科技城""汽车城"。
- 市民：城市的真实劳动力，按职业、年龄、通勤、学历、出生地分组展示。
- 奇观：访问量最高的国家公园、研发经费最高的研究型大学、少量手选地标。
- 贸易路线：都会区之间最大的货运流，画成商队弧线。
- 军事：基地画成要塞，按军种区分。

# 诚实规则（硬性）
- 缺失数据写 null，绝不用 0 代替；估算值要标记。
- 所有入选规则写成明确阈值，存进数据文件并在界面显示。
- 每个图层写明局限和口径。
- 应用内设"年鉴"页，每个数字都能追到来源文件。
- 所有图标、纹理、美术全部用代码原创绘制，不使用任何游戏的素材或商标。

# 功能
- 主地图：绘制风格的地形（森林、农田、丘陵、雪山、荒漠、湿地、城郊），
  平滑海岸，河流，州界；城市随规模从村庄长成天际线；缩放、平移、搜索。
- 顶栏与城市横幅显示五种产出，点击出排行榜。
- 透镜：约 20 个县级着色图层（收入、学历、贫困、人口增长、宽带、
  住房自有率、土地覆盖、宗教、健康、灾害、退伍军人等），图例为可刷选的直方图。
- 城市视图：市民、城区、分行业 GDP、劳动力、资源点、同类城市。
- 顾问面板：能源资源、经济、人口、住房、知识、土地、军事、商业、文化，
  与地图双向联动。
- Explorer：把州、都会区、县的任意一列变成表格和散点图，选中项在地图高亮。
- 分享：每个视图有独立链接（URL hash），可生成分享图；手机可用。
- 开发页：美术画廊（所有素材在四个缩放级别下的样本）；
  预告片生成器（浏览器内逐帧渲染 30 秒 1080p MP4，配代码合成的原创配乐）。

# 架构约束
- 前端：纯 ES modules + Canvas 2D，无框架、无 npm、无构建步骤，纯静态站点。
- 管线：Python 只用标准库，用 uv 运行。
- 流程固定为 source → interim → builder → web/data。
  builder 声明依赖和产物，按依赖顺序运行，已是最新的跳过。
- 先写 docs/DATA_CONTRACTS.md，定义每个数据文件的结构，管线和前端都以它为准；
  改结构先改文档。
- 核心地图提供一套扩展 API；城市视图、顾问、图层都做成扩展，
  可并行开发，互不修改公共文件，缺少某个扩展不影响运行。

# 验收
- pipeline check：校验所有数据文件符合契约，并输出数据质量报告，
  逐行 PASS / NOTE / WARN / FAIL，有 FAIL 即退出码 1。
- 单元测试覆盖网格、下载缓存、各 builder 的规则。
- 命令齐全：list / fetch / process / build / check / all / serve / package。
- package 输出一个可直接上传到任意静态主机的 zip，内含源码包。
- README：功能说明、快速开始、架构、如何新增数据源、数据来源表、
  "如何诚实地读这张图"、许可与致谢。代码用 MIT 许可。

# 完成后汇报
覆盖范围、数据源数量、check 结果、DECISIONS.md 里的主要取舍、
已知问题和未完成项。
```

</details>

<details open>
<summary>English translation</summary>

```text
# Task
Turn [the United States] into a Civilization-style hex strategy map website,
with all content from real public data. It is a data visualization to browse, not a playable game.
Do all of the work on your own: find data, download, clean, design the mapping rules, write the front end,
test and package. Don't ask questions along the way.

# Autonomous decisions
Keep going on your own the whole way; don't stop to ask me or wait for confirmation.
Where there is a trade-off, make the most reasonable decision yourself and record it in DECISIONS.md:
- Source list: publisher, year, use and license of every source.
- Coverage: cover every region you can; where you really can't, say what is missing and why.
- A table mapping game concepts to real indicators.

# Data
- Official public data only, none needing an API key, aiming for 25–30 sources:
  boundaries and place names, population and employment, GDP, elevation, land cover, rivers and lakes,
  power plants, mines, oil and gas, ports, airports, roads and railways, freight flows, military
  installations, national parks and their visits, historic landmarks, universities and R&D spending,
  health, disasters.
- One module per source: fetch() downloads the raw files, process() writes tidy JSON.
- Downloads must be cached, recording URL, sha256, size and date as a provenance list.
- Align all data to one equal-area hex grid (radius about 25 km).

# Game mapping
- Yields: Gold = GDP; Food, Production, Science, Culture = jobs in the matching industries.
- Resources: real power plants, mines, oil and gas fields.
- Tile improvements: roads, railways, ports (by tonnage), airports (by passengers).
- Districts: decide each city's specialties from industry location quotients (Campus, Commercial Hub,
  Industrial Zone, Harbor, Theater Square, Aerodrome, etc.), and give each city a type title such as
  "Tech City" or "Motor City".
- Citizens: the city's real workforce, grouped by occupation, age, commute, education and birthplace.
- Wonders: the most-visited national parks, the research universities with the most R&D spending,
  and a few hand-picked landmarks.
- Trade routes: the largest freight flows between metro areas, drawn as caravan arcs.
- Military: bases drawn as forts, distinguished by service branch.

# Honesty rules (hard requirements)
- Missing data is null, never 0; estimates must be flagged.
- Every selection rule is an explicit threshold, stored in the data files and shown in the UI.
- Every layer states its limitations and definitions.
- An in-app "Almanac" page where every number can be traced to its source file.
- All icons, textures and art are drawn originally in code; no assets or trademarks from any game.

# Features
- Main map: painted terrain (forest, farmland, hills, snowy mountains, desert, wetland, suburbs),
  smooth coastline, rivers, state borders; cities grow from village to skyline with size;
  zoom, pan, search.
- Top bar and city banners show the five yields; click for leaderboards.
- Lenses: about 20 county choropleths (income, education, poverty, population growth, broadband,
  home ownership, land cover, religion, health, disasters, veterans, etc.), with brushable histogram
  legends.
- City view: citizens, districts, GDP by industry, workforce, resource sites, similar cities.
- Advisor panels: energy & resources, economy, population, housing, knowledge, land, military,
  commerce, culture — linked to the map in both directions.
- Explorer: turn any column for states, metros or counties into a table and scatter plot;
  selected items highlight on the map.
- Sharing: every view has its own link (URL hash) and can generate a share image; works on phones.
- Developer pages: an art gallery (every asset at four zoom levels);
  a trailer generator (renders a 30-second 1080p MP4 frame by frame in the browser, with an
  original soundtrack synthesized in code).

# Architecture constraints
- Front end: plain ES modules + Canvas 2D, no framework, no npm, no build step, a purely static site.
- Pipeline: Python standard library only, run with uv.
- The flow is fixed as source → interim → builder → web/data.
  Builders declare their dependencies and outputs, run in dependency order, and skip when up to date.
- Write docs/DATA_CONTRACTS.md first, defining the structure of every data file; pipeline and
  front end both follow it; change the document before changing a structure.
- The core map offers an extension API; city view, advisors and layers are all extensions that can be
  developed in parallel without touching shared files, and a missing extension doesn't break anything.

# Acceptance
- pipeline check: validate every data file against the contracts and output a data-quality report,
  line by line PASS / NOTE / WARN / FAIL, exiting with code 1 on any FAIL.
- Unit tests covering the grid, the download cache and each builder's rules.
- A full command set: list / fetch / process / build / check / all / serve / package.
- package outputs a zip that can be uploaded to any static host, containing a source bundle.
- README: features, quick start, architecture, how to add a source, a source table,
  "how to read this map honestly", license and credits. Code under the MIT license.

# Report when finished
Coverage, number of sources, check results, the main trade-offs in DECISIONS.md,
known issues and unfinished items.
```

</details>

## 2. An additional source list, sent while the agent was working · 2026-12-03 01:03

<details>
<summary>Original (Chinese)</summary>

```text
如果下面的数据你没发现，就追加进来  # 数据（31 个来源，全部免 API key，取各自最新一期）
人口与社会
1. Census ACS 1 年期：人口、分行业就业(C24030)、收入、房租、房价、失业；
   市民构成：职业(C24010)、年龄(B01001/B01002)、通勤(C08301)、
   学历(C15003)、出生地(B05002)。用于全国、州、都会区。
2. Census ACS 5 年期（县级）：收入、房价、学历、年龄、贫困、宽带、通勤、
   住房自有率、医保、退伍军人、现役军人。
3. Census 人口估计 PEP：州和都会区逐年人口，用于人口增长。
4. CDC PLACES 县级健康估计。
5. 2020 U.S. Religion Census 县级文件（ASARB/ARDA，需按其条款署名）。
边界与地名
6. Census 制图边界文件（州、县，1:20M）。
7. Census Gazetteer（都会区、县、城市的名称、面积、坐标）。
8. CBSA 都会区划分文件（成员县、主要城市）。
经济与产业
9. BEA CAGDP2：分县分行业 GDP；都会区 GDP = 成员县之和。
10. BLS QCEW 年度平均（县级，约 40 个行业）：用于城区和城市称号。
11. FAF5 货运分析框架：区域间货运流，用于贸易路线。
地形与底图
12. NOAA ETOPO1 高程与海深。
13. USGS/MRLC NLCD 土地覆盖。
14. Natural Earth 1:50m：邻国、湖泊、河流。
15. Natural Earth 1:10m：公路、铁路（仅作地图美术，不作统计）。
能源与矿产
16. EIA-860M 发电机组清单：电厂。
17. EIA 矿井级煤炭产量。
18. MSHA 矿山数据集：矿山位置、金属矿。
19. EIA 致密油与页岩气区带边界。
交通
20. USACE 主要港口吞吐量（经 BTS NTAD）。
21. FAA 旅客登机量与全货运数据，配 NASR 机场坐标。
军事
22. DoD MIRTA 军事设施、靶场与训练区（点和边界）。
23. DMDC 分州分军种人员数。
24. OLDCC 分州国防开支。
公园、地标、大学
25. NPS 园区边界与中心点。
26. NPS 游客统计：各园区年度游憩访问量。
27. NPS 国家历史地标（NRHP GIS）。
28. NCES IPEDS 院校目录与 12 个月注册人数。
29. NSF HERD 高校研发经费。
灾害
30. OpenFEMA 灾害声明汇总（2000 年至今，县级，剔除疫情类）。
31. NOAA NCEI 十亿美元级气象灾害（分州）。
```

</details>

<details>
<summary>English translation</summary>

```text
If you haven't found the data below, add it.  # Data (31 sources, none needing an API key, latest release of each)
Population and society
1. Census ACS 1-year: population, jobs by industry (C24030), income, rent, home value, unemployment;
   citizens: occupation (C24010), age (B01001/B01002), commute (C08301),
   education (C15003), birthplace (B05002). For the nation, states and metros.
2. Census ACS 5-year (counties): income, home value, education, age, poverty, broadband, commute,
   home ownership, health insurance, veterans, armed forces.
3. Census Population Estimates (PEP): yearly population of states and metros, for population growth.
4. CDC PLACES county health estimates.
5. 2020 U.S. Religion Census county file (ASARB/ARDA; attribute per its terms).
Boundaries and place names
6. Census cartographic boundary files (states, counties, 1:20M).
7. Census Gazetteer (names, areas and coordinates of metros, counties, places).
8. CBSA delineation files (member counties, principal cities).
Economy and industry
9. BEA CAGDP2: GDP by county and industry; metro GDP = sum of member counties.
10. BLS QCEW annual averages (counties, about 40 industries): for districts and city titles.
11. FAF5 Freight Analysis Framework: interregional freight flows, for trade routes.
Terrain and base map
12. NOAA ETOPO1 elevation and bathymetry.
13. USGS/MRLC NLCD land cover.
14. Natural Earth 1:50m: neighbouring countries, lakes, rivers.
15. Natural Earth 1:10m: roads, railways (map art only, not used for statistics).
Energy and minerals
16. EIA-860M generator inventory: power plants.
17. EIA mine-level coal production.
18. MSHA mines dataset: mine locations, metal mines.
19. EIA tight oil and shale gas play boundaries.
Transport
20. USACE principal port tonnage (via BTS NTAD).
21. FAA passenger enplanements and all-cargo data, with NASR airport coordinates.
Military
22. DoD MIRTA military installations, ranges and training areas (points and boundaries).
23. DMDC personnel by state and service.
24. OLDCC defense spending by state.
Parks, landmarks, universities
25. NPS park unit boundaries and centroids.
26. NPS visitor statistics: annual recreation visits per park unit.
27. NPS National Historic Landmarks (NRHP GIS).
28. NCES IPEDS institution directory and 12-month enrollment.
29. NSF HERD university R&D spending.
Disasters
30. OpenFEMA disaster declarations summaries (2000 to present, counties, pandemic excluded).
31. NOAA NCEI billion-dollar weather and climate disasters (by state).
```

</details>

The agent finished v1.0.0 from prompts 1 and 2 (32 sources: the 31 above, with ACS and Natural Earth split
into separate modules, plus 2020 Census tract population centres for spreading county values onto hexes).

## 3. Drop Alaska; compare with Karpathy's USA Civ · 2026-12-03 20:06

```text
去掉 阿拉斯加 ,只保留 大陆和岛 ,你查一下 https://karpathy.ai/usaciv/  跟当前项目对比,再给出修改方案
```

> Remove Alaska, keep only the mainland and the islands. Look at https://karpathy.ai/usaciv/, compare it with the
> current project, then propose a plan of changes.

The agent studied Andrej Karpathy's public USA Civ page side by side with this map, including the front-end code and data files the page serves, and proposed four phases
(summarized here; the agent's own text was in Chinese). Its proposal noted that the other project's source carries no
license, so only ideas would be borrowed and all code and art would be written independently.

1. **Drop Alaska** from the pipeline, data, front end and docs; recompute totals.
2. **Update every source to its latest release** (ACS 1-year 2025, QCEW 2025, HERD FY2025, latest DMDC, and so on).
3. **Make the whole board hexes**: sea in depth classes, lakes and neighbouring countries as hexes, coastlines along
   hex edges.
4. **Art and interaction**: bolder terrain with hill shading, large state names, city banners with a population pill
   and capital stars, a minimap, a quick-lens dock, a state panel with ranks, resources on by default.

## 4. Approve all four phases · 2026-12-03 20:16

```text
按本土 48 州 + DC，加夏威夷、波多黎各理解  . 建议 4 个阶段全做，顺序就是 1 → 2 → 3 → 4
```

> Read it as the contiguous 48 states + DC, plus Hawaii and Puerto Rico. Do all four phases as suggested, in the
> order 1 → 2 → 3 → 4.

This produced v1.0.1 – v1.1.0.

## 5. Private access on the author's own network · 2026-12-04 00:33

```text
变成 tailscale 访问 ,并启动
```

> Make it reachable over Tailscale, and start it.

(Local hosting only; nothing in the repository changed beyond documentation.)

## 6. Publish to GitHub · 2026-12-06 00:45

```text
把成品 发布到我的 github上
```

> Publish the finished product to my GitHub.

The agent asked one question — public or private, and whether to use GitHub Pages — and the author chose
**"Public + Pages (recommended)"**. Before going public the agent scanned the source, history and site bundle for
secrets and private details, and removed one commit that contained a private network hostname.

## 7. Where is the live site? · 2026-12-07 23:38

```text
线上可以看的地址在哪里？
```

> Where is the online address I can view?

## 8. This README and this file · 2026-12-08 01:14

```text
github 写英文的介绍，默认是英文的，都公布提示词，说是  Andrej Karpathy（卡帕西）相关项目的影响，但没有用 Andrej Karpathy的代码，对当前的项目描述越详细越好
```

> Write the GitHub introduction in English, English by default; publish all the prompts; say it was influenced by
> Andrej Karpathy's related project but uses none of Andrej Karpathy's code; describe the current project in as much
> detail as possible.
