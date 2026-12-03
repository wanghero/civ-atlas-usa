// 更新记录数据（新版本加在最前面）。页面：#/changelog
export const CHANGELOG = [
  {
    version: '1.0.2',
    date: '2026-12-03',
    zh: [
      '数据更新到最新一期：就业（QCEW）2025、ACS 1 年 2025、州县边界与地名 2025、本土土地覆盖 2024（年度 NLCD）',
      '2025 年就业数据保密的格子更多：沿用 2024 年公开值按当地总就业变化推算，并标为估算',
      '2025 年就业数据不再公布都会区分行业明细，城区和城市称号改用成员县之和计算；Houston 现为石油城、Detroit 为汽车城',
    ],
    en: [
      'Data moved to the latest releases: jobs (QCEW) 2025, ACS 1-year 2025, 2025 boundaries and gazetteer, Annual NLCD 2024 land cover',
      'Job cells suppressed in 2025 but published in 2024 are carried forward by the local change in total jobs and flagged as estimates',
      'The 2025 jobs file has no metro industry detail, so districts and city titles use member-county sums; Houston is now an Oil City and Detroit a Motor City',
    ],
  },
  {
    version: '1.0.1',
    date: '2026-12-03',
    zh: [
      '地图不再包含阿拉斯加，只保留本土 48 州 + 华盛顿特区、夏威夷和波多黎各，首页视野更紧凑',
      '顶栏的五项产出和人口改为“地图范围合计”，与地图上画出的县逐一相加一致；顾问里同时列出全美官方数字作对照',
    ],
    en: [
      'Alaska is no longer on the map: the Lower 48 + DC, Hawaii and Puerto Rico remain, and the home view is tighter',
      'Top-bar yields and population are now totals of the mapped area, matching the counties drawn; advisors also show the official U.S. figures',
    ],
  },
  {
    version: '1.0.0',
    date: '2026-12-02',
    zh: [
      '首个版本：用 32 个官方开放数据源，把美国画成 6,264 个 25 公里六边形组成的地图',
      '地形、森林、农田、湿地、郊区、丘陵、雪山均由代码绘制；海岸线按真实边界平滑裁切',
      '853 个城市（都会/微都会区）按人口从村庄长成天际线，旗帜上显示五项产出，可点开城市视图',
      '五项产出、28 个县级透镜 + 6 个六边形透镜，图例直方图可拖动筛选',
      '九位顾问、数据探索（表格 + 散点图，选中的地方在地图上高亮）、贸易路线、军事基地、奇观',
      '年鉴页：每个来源的下载地址、sha256、选取规则、图层局限和数据检查结果',
      '分享链接记录视角与透镜；可生成分享图；手机可用',
    ],
    en: [
      'First release: the United States as 6,264 hexes of 25 km, built from 32 official open data sources',
      'Terrain, forests, farmland, wetlands, suburbs, hills and snowy peaks are drawn in code; coastlines follow true boundaries',
      '853 cities (metro and micro areas) grow from village to skyline by population, with five-yield banners and a city view',
      'Five yields, 28 county lenses and 6 hex lenses, with a brushable histogram legend',
      'Nine advisors, an Explorer (table + scatter, selection lights up on the map), trade routes, military bases and wonders',
      'Almanac: every source with URLs, sha256 hashes, selection rules, layer limitations and the data check',
      'Share links keep the view and lens; share images; works on phones',
    ],
  },
];
