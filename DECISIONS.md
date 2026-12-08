# DECISIONS — 取舍记录

本文件记录做这张地图时所有需要取舍的地方：用了哪些数据、缺了什么、游戏概念怎么对应到真实指标、以及为什么这样定。
数字和门槛以 `web/data/meta.json → rules` 为准（年鉴页同步展示），这里解释理由。

## 1. 数据源（32 个，全部免 API key，取各自最新一期）

首次下载 2026-12-02；v1.1 于 2026-12-03 把人口普查边界/地名录、ACS 1 年、QCEW、NLCD 更新到最新一期。每个文件的 URL、sha256、大小、下载时间记录在
`data/source/<id>/_manifest.json`，汇总进 `web/data/provenance.json`，年鉴页可逐个追溯。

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

29 个来自美国政府机构；3 个非政府：ASARB 宗教普查（按其条款署名）、Natural Earth 1:50m / 1:10m（公有领域制图数据，只用于邻国轮廓、湖泊、河流和公路铁路美术，不参与任何统计）。

### 用户追加清单的对照

用户在任务中途给了 31 项清单，要求“没发现的就追加”。处理方式：
- 清单 31 项全部覆盖。其中 ACS 1 年和 5 年、Natural Earth 1:50m 和 1:10m 原先各合在一个模块里，为了“一个来源一个模块”拆成 `census_acs1`/`census_acs5`、`ne_50m`/`ne_10m`。
- 清单之外额外保留 1 个：`census_cenpop`（2020 普查区人口中心），用来把县级数字按人口分布摊到六边形，没有它格子级数值只能平均分。
- DoD MIRTA：清单要求“设施、靶场、训练区（点和边界）”。NTAD 发布的 MIRTA 图层本身同时含点与边界，我们取点作为位置，边界只用来算面积（`area_km2`），没有把靶场边界画成面——25 公里格子里画不出来，而且会和城市领土抢视觉。

### 换掉的原计划来源（端点失效或要 key）

| 原计划 | 问题 | 替代 |
|---|---|---|
| Census Data API | 2026 年起无 key 返回 302 `missing_key` | ACS 官方 table-based summary files，用 HTTP Range + 按 GEO_ID 二分查找只取州/县/CBSA 行（`pipeline/core/net.py`），不下载整份 250 MB 文件 |
| CDC PLACES rows.csv | 410 Gone | 同一数据集的 SODA `/resource/swc5-untb.csv` 端点 |
| FEMA National Risk Index 下载 | 403 跳转 | OpenFEMA 灾害声明 + NOAA NCEI 十亿美元灾害 |
| HIFLD Open | 已下线 | BTS NTAD（同源数据：军事设施、机场、港口、FAF 分区） |
| oldcc.gov | 证书链不完整导致 Python 校验失败 | `cache.http_get` 遇证书错误时改用系统 curl（仍校验证书，用系统根证书） |

## 2. 覆盖范围：有什么、缺什么、为什么

- **地理**：本土 48 州 + DC + 夏威夷 + 波多黎各。**阿拉斯加不在地图范围内**（v1.1 起，按用户要求只保留本土和两个岛屿插图）。阿拉斯加的县在构建时直接跳过（`proj.OUT_OF_SCOPE_STATES`），全国合计改为“地图范围合计”，官方 50 州 + DC 合计另存在 `meta.national.official_us` 并在顾问页并列显示。关岛、美属维尔京群岛、美属萨摩亚、北马里亚纳不在 1:20M 边界文件和大多数来源里，不画。
- **六边形**：美国陆地 4,929 个（本土 4,907、夏威夷 13、波多黎各 9）。陆地占比 < 30% 的格子不算美国陆地（v1.0 是 5%，海岸会向海里膨胀），但每个县至少保留它面积最大的一格，所以小县不会消失；比格子小的离岛和窄半岛没有格子。
- **棋盘**：陆地之外另有 6,155 个“周边格”（`surround.json`）：邻国陆地、湖泊、近海、海洋、深海，本土四周留 200 km，夏威夷和波多黎各插图各留 60 km。周边格只是背景，不带任何统计。
- **人口**：PEP 2025 年版县级；地图范围合计 3.44 亿（含波多黎各、不含阿拉斯加），与官方 50 州 + DC 的 3.42 亿不同，check 里 `national.pop_matches_map` 校验两者口径。波多黎各没有 PEP 县级数，用 ACS 5 年值代替并标为估算（check 里 NOTE `pop.puerto_rico`）。
- **GDP**：BEA CAGDP2 2025。波多黎各无县级 GDP → `null`（6 个 PR 城市金币显示“无数据”）。弗吉尼亚独立市、康涅狄格旧县、卡拉瓦奥县在 BEA 里是合并区，按 QCEW 总工资把州残差分给这些县，标估算（53 个县）。
- **就业（四项产出）**：QCEW 2025 年平均。2025 年的保密抑制比 2024 多得多：凡 2025 年被保密而 2024 年公开的格，用 2024 年值 × 该地区总就业 2025/2024 变化顺延，列入 `carried` 并标估算；其余保密格再用“州合计 − 已公开县”按县总就业分摊。结果：估算县数 生产 2,132、科技 2,022、粮食 1,867、文化 1,764。2025 单文件不再发布都会区分行业数（只有 agglvl 30/40/80），都会区行业就业改用成员县之和（`lq_source = msa_total+county_sum`）。QCEW 只覆盖参加失业保险的雇员，**大部分自雇农场主不在内**，所以“粮食”全国只有 125 万，远小于实际农业人口——这是已知低估，透镜说明里写明。
- **ACS**：县级用 2020–2024 5 年；城市和州优先 2025 1 年（6.5 万人以上的地区才有：517 个城市），其余 405 个城市用 5 年。
- **健康（PLACES）**：缺康涅狄格新规划区（PLACES 仍用旧县）和波多黎各，共 266 个县 `null`。
- **土地覆盖**：本土用 Annual NLCD 2024（Collection 1.1，MRLC WMS 图层名带 `-wmstest` 后缀，是 MRLC 目前唯一公开的 2024 年 WMS 图层；调色板解码后与标准 NLCD 图例一致）；夏威夷与波多黎各仍是 2001（MRLC 没有更新）。通过 WMS 取 1 张 2,350×1,475 的分类图，像元约 2 km，再统计到 25 km 格子，精度对“这一格以什么为主”足够，对县级百分比是近似（标估算）。
- **NCEI 十亿美元灾害**：NOAA 2025 年起停止更新，数据止于 2024 年；在透镜/顾问里写明。
- **国家历史地标**：NRHP 公开 GIS 点图层只有约 1,208 个 NHL 有坐标（全美约 2,600 个）。奇观里的地标是手选 15 个，全部在这 1,208 个之中。
- **宗教**：2020 U.S. Religion Census 不是政府数据；87 个县没有信众率（汇总表缺值），不补。

## 3. 游戏概念 ↔ 真实指标

| 游戏概念 | 真实指标 | 来源 | 规则 / 门槛 |
|---|---|---|---|
| 金币 | GDP（现价美元） | BEA CAGDP2 2025 | 县值 → 城市 = 成员县之和 → 格子按人口摊分（估算） |
| 粮食 | 农林渔猎就业 NAICS 11 | QCEW 2025 | 同上；自雇农民不在 QCEW 内 |
| 生产 | 采矿 21 + 建筑 23 + 制造 31–33 就业 | QCEW 2025 | 同上 |
| 科技 | 专业科技服务 54 + 大学与专科 6112/6113 就业 | QCEW 2025 | 同上；6113 多为州立大学，常被保密 |
| 文化 | 艺术娱乐 71 + 信息 51 就业 | QCEW 2025 | 同上 |
| 资源 | 真实电厂、煤矿、金属/非金属矿、致密油/页岩气区带 | EIA-860M、EIA 煤矿、MSHA、EIA 区带 | 电厂 ≥ 50 MW；煤矿 ≥ 10 万短吨/年；MSHA 在产且 ≥ 10 名员工；区带按“格子中心落在区带内” |
| 道路/铁路改良 | Natural Earth 1:10m 线 | NE | 只作美术 |
| 港口 | USACE 主要港口 2023 吞吐量 | USACE via BTS | 三档：1,000 万 / 3,000 万 / 1 亿短吨 |
| 机场 | FAA 2025 登机人次 + 全货运 | FAA | ≥ 10 万登机人次；三档 100 万 / 1,000 万 / 3,000 万 |
| 城市 | 都会/微都会统计区（CBSA，2023 年 7 月划分） | OMB/Census | 922 个（都会 390、微都会 532）；等级按 2025 人口 5 万 / 15 万 / 50 万 / 200 万 / 600 万 分 6 级（村庄 → 天际线） |
| 城市领土 | CBSA 成员县覆盖的格子 | 同上 | 一格归属于占它面积最多的县所属的城市；成员县在任何格子里都不占多数的小 CBSA（如 Trenton、Carson City）分到它占比最大的那一格 |
| 首府星标 | 州首府（50 州去掉阿拉斯加 + 波多黎各）和首都华盛顿 | Census Gazetteer 地点坐标 | 首府坐标落在哪个县，就标在该县所属的城市上 |
| 城区 | 行业区位商 LQ | QCEW 2025 | LQ ≥ 1.25 且就业 ≥ 500；格子数 = 等级 + 1；港口城区需有主要港口，航空港需有 ≥ 10 万登机机场，军营需有军事设施且军人 LQ ≥ 2 |
| 城市称号（科技城、汽车城……） | 指定行业 LQ 与就业 | QCEW 2025 | 每个称号有自己的 `min_lq` / `min_jobs`（如汽车城 3361–3363 LQ ≥ 3 且 ≥ 3,000 人）；多个达标取“LQ/门槛”最高者；都不达标 = 综合城市 |
| 市民 | 劳动力按职业/年龄/通勤/学历/出生地分组 | ACS 1 年（否则 5 年） | C24010、B01001、B08301、B15003、B05002 |
| 相似城市 | 各行业 LQ 取对数后的余弦相似度 | QCEW | 同等级 ±1 内取前 5 |
| 奇观 | 游憩访问量最高的国家公园 12 个；研发经费最高的大学 12 个；手选地标 15 个 | NPS Stats 2025、NSF HERD FY2024 + IPEDS、NRHP | 公园只限 “National Park” 类型（否则被公园大道刷榜） |
| 贸易路线 | FAF5 都会区之间双向货运吨位最大的 40 对 | FAF5.7.1 2024 | 只取国内运输；同一城市内部的分区对剔除；分区按名称或 150 km 内最近城市对应 |
| 军事要塞 | MIRTA 全部设施，按军种 | DoD MIRTA | 不按规模筛选（MIRTA 不给规模）；州级人数用 DMDC，支出用 OLDCC |
| 地形 | 高程、起伏、土地覆盖 | ETOPO1、NLCD | 起伏 ≥ 900 m 山地、≥ 300 m 丘陵；山顶高于雪线（本土 3,000 m、夏威夷 3,500 m）画雪顶；荒漠 = 灌丛+裸地 ≥ 50%；森林 ≥ 40%；农田 ≥ 35%；郊区 = 建成区 ≥ 18%；湿地 ≥ 25% |

## 4. 主要取舍

1. **等面积投影 + 25 km 六边形**。用 Albers（GRS80）保证每格面积相同（1,623.8 km²），格子里的人口和产出可以直接比较密度。夏威夷、波多黎各各用自己的 Albers 参数投影后**平移**进插图，不缩放。
2. **城市 = 整个 CBSA**，不是建制市。原因：GDP、就业、ACS 都按都会区发布，建制市边界和统计口径对不上。代价是领土包含郊区和乡村县，城市旗帜上的产出是整个都会区的。
3. **格子级数值是摊分估算**。所有统计最细到县，格子数值按 2020 普查区人口中心分摊；就业和 GDP 本来按工作地统计，按居住人口摊会把市中心的值摊到郊区。所以格子数值一律标估算，透镜面板里写明；排行榜和城市视图都用县或都会区原值。
4. **缺失是 null，不是 0**。QCEW 的“缺行”（真 0）和“保密”（null）严格区分；保密格先用州残差估算，估不出来就留 null。所有估算值在数据里有 `est` 标记，界面用斜体加星号。
5. **城区 LQ 的保密处理**。都会区层面被保密的行业用成员县已公开数之和代替（下限，标 partial），并且在算 LQ 时把被保密的行业同时从分子和全国基数里去掉，避免“保密 = 0”拉低 LQ。代价：部分城市因此拿不到称号（如 Midland 不是石油城、Ann Arbor/State College 不是大学城，因为州立大学 6113 被保密）。宁可漏，不编。
6. **国家公园排名只算 “National Park” 类型**。NPS 统计里公园大道（Blue Ridge Parkway 等）访问量最高，但它们不是游客心中的“奇观”；规则写进 rules。
7. **地标手选**。“全部 NHL”有约 2,600 个，画不下；按访问量又没有统一数据。选了 15 个覆盖不同主题（航天、建筑、音乐、工业、民权、原住民）的地标，名单在 `pipeline/builders/assets.py`，界面标明“手选”。
8. **贸易路线用 FAF5 模型估算**。FAF 是融合多项调查的模型，不是实测；分区只近似都会区。界面和年鉴都写了。
9. **公路铁路只作美术**。Natural Earth 1:10m 线条不完整，不能用于任何统计；城市“道路改良”不计分。
10. **NLCD 用 WMS 图片而非原始 GeoTIFF**。原始 L48 文件 20+ GB；WMS 返回的分类调色板图统计到 25 km 格子后误差远小于格子分辨率，且全部过程仍是标准库。各地区调色板略有不同，用最近颜色（阈值 2,500）匹配。
11. **前端无框架、无构建**。纯 ES modules + Canvas 2D；地图按 256 px 瓦片缓存渲染（地形一层、透镜/领土一层），城市、图标、贸易路线每帧绘制。扩展通过 `app.route / map.addLayer / app.addHit / app.rail.add` 接入，任何一个扩展加载失败只弹提示，其余照常。
12. **美术全部由代码绘制**。地形笔触、树、山、雪顶、城市从村庄到天际线、资源/改良/奇观/城区图标都是 Canvas 路径，没有任何图片素材或游戏商标；“文明”式只是题材，不复刻任何具体游戏的造型。
13. **配色**。透镜顺序色阶单色相由浅到深；人口增长用两色相发散色阶、中点灰；类别透镜最多 8 类按固定顺序，其余并入“其他”（土地覆盖用约定俗成的语义色）。“无数据”县用灰色斜线，不和最小值混淆。
14. **预告片**。浏览器里用 WebCodecs 编 H.264 + AAC，手写 MP4 封装（`web/js/dev/mp4.js`），配乐由 Web Audio 离线合成（原创和弦进行、拨弦琶音、合成鼓），30 秒 1080p 约 44 MB，Chrome 上约 20 秒生成。浏览器不支持 AAC 编码时输出无声视频并单独提供 WAV。

## 5. 已知问题 / 未完成

- QCEW 保密导致约一半县的至少一项产出是估算；城市称号会因此偏保守。
- PLACES 缺康涅狄格 9 个规划区和波多黎各；宗教普查缺 87 县。
- 陆地不到 30% 的格子不算美国陆地：佛罗里达礁岛群、外滩群岛等窄长地形大多没有格子（所在县仍保留最大的一格）。
- 阿拉斯加不在地图范围内（见第 2 节）。
- NHL 坐标只覆盖约一半地标；NCEI 数据止于 2024。
- 自雇农民不在 QCEW 中，“粮食”系统性偏低。
- 透镜在移动端可用，但探索器散点图在窄屏上较挤。

## 6. v1.1 修订（2026-12-03）

参考了 Andrej Karpathy 的同题材公开作品 [USA Civ](https://karpathy.ai/usaciv/) 的界面思路（大号州名、带人口的城市旗帜、小地图、底部透镜栏、州面板），只借鉴想法，代码和美术全部自己写。

1. **去掉阿拉斯加**（见第 2 节）。代价：全国合计不再是官方口径，所以统一叫“地图范围合计”，官方数字并列给出。
2. **数据更新到最新一期**：边界与地名录 2025、ACS 1 年 2025、QCEW 2025、NLCD 本土 2024。QCEW 2025 的保密顺延和都会区成员县加总见第 2 节；年份字符串全部从数据读取，不再写死。
3. **全六边形棋盘**：海岸沿六边形边走、海按深浅分三档、邻国画成暗色陆地格。美国陆地门槛从 5% 提到 30%，避免海岸格一半是海却画成陆地；每县最大一块仍保留。
4. **默认显示资源**，但按缩放分层：远景只显示稀有类（核电、水电、煤、地热、石油等），放大后加风电、光伏、气电、金属矿，最近才显示油气区带和石料。否则德州几乎每格都有图标。
5. **城市领土在远景隐藏**（格宽 < 4 px），先让地形和州名可读；城市旗帜改为“人口胶囊 + 首府星 + 名字 + 称号图标”。
6. **州面板**：五项产出在地图范围 51 个州级单位（48 州 + DC + 夏威夷 + 波多黎各）中的排名；日常数字和“各州中位数”比较（用中位数而不是全国均值，避免大州拉偏；房价、房租不判好坏）；行业就业来自 QCEW 州级私营部门，政府雇员不在其中，所以占比加起来不到 100%，面板里写明。
