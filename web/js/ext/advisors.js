// Nine advisors. Each sets a lens/layers, shows ranked lists, and is linked both ways with the map:
// clicking a row selects it on the map; clicking a city/state/county on the map highlights its row.
const IDS = ['energy', 'economy', 'population', 'housing', 'knowledge', 'land', 'military', 'commerce', 'culture'];
const ICON = { energy: ['district', 'energy'], economy: ['district', 'commercial_hub'], population: ['city', 4], housing: ['city', 2], knowledge: ['district', 'campus'], land: ['wonder', 'park'], military: ['district', 'encampment'], commerce: ['district', 'harbor'], culture: ['district', 'theater_square'] };

export function register(app) {
  const { map, D, t, esc } = app;
  const zh = () => app.getLang() === 'zh';
  const Z = (a, b) => zh() ? a : b;
  const sum = (arr, f) => arr.reduce((a, x) => a + (f(x) || 0), 0);
  const top = (arr, f, n = 12, asc = false) => arr.filter(x => typeof f(x) === 'number').sort((a, b) => asc ? f(a) - f(b) : f(b) - f(a)).slice(0, n);
  const cityItem = (c, v, fmt, est = false) => ({ label: `${c.short}, ${c.state}`, v, fmt, est, sel: { level: 'cities', id: c.id } });
  const stateItem = (s, v, fmt) => ({ label: s.name, v, fmt, sel: { level: 'states', id: s.abbr } });
  const countyItem = (c, v, fmt) => ({ label: `${c.name}, ${c.state}`, v, fmt, sel: { level: 'counties', id: c.fips } });
  const pointItem = (label, v, fmt, o) => ({ label, v, fmt, sel: { level: 'point', u: o.u, v: o.v } });
  const metros = D.cities.filter(c => c.kind === 'metro');
  const S = D.states.filter(s => s.region !== 'pr' || true);

  const DEF = {
    energy: () => {
      const byFuel = {};
      for (const p of D.resources.plants) byFuel[p.primary] = (byFuel[p.primary] || 0) + p.mw;
      const byState = {};
      for (const p of D.resources.plants) byState[p.state] = (byState[p.state] || 0) + p.mw;
      return { layers: ['resources'], lens: null,
        facts: [[Z('统计电厂（≥' + D.meta.rules.plant_min_mw.value + ' MW）', 'Plants counted (≥' + D.meta.rules.plant_min_mw.value + ' MW)'), app.fmt(D.resources.plants.length, 'int')],
          [Z('铭牌容量合计', 'Nameplate capacity'), app.fmt(sum(D.resources.plants, p => p.mw) / 1000, 'int') + ' GW'],
          [Z('在产煤矿', 'Coal mines'), app.fmt(D.resources.coal.length, 'int')], [Z('在产矿山', 'Active mines'), app.fmt(D.resources.mines.length, 'int')]],
        lists: [
          { title: Z('按燃料的容量（MW）', 'Capacity by fuel (MW)'), items: Object.entries(byFuel).sort((a, b) => b[1] - a[1]).map(([k, v]) => ({ label: app.L(D.resources.kinds[k]) || k, v, fmt: 'int' })) },
          { title: Z('最大电厂', 'Largest plants'), items: top(D.resources.plants, p => p.mw, 12).map(p => pointItem(`${p.name}, ${p.state}`, p.mw, 'int', p)) },
          { title: Z('容量最多的州（MW）', 'States by capacity (MW)'), items: Object.entries(byState).sort((a, b) => b[1] - a[1]).slice(0, 10).map(([k, v]) => stateItem(D.stateByAbbr.get(k) || { name: k, abbr: k }, v, 'int')) },
          { title: Z('产量最大的煤矿（短吨）', 'Largest coal mines (short tons)'), items: top(D.resources.coal, m => m.tons, 8).map(m => pointItem(`${m.name}, ${m.state}`, m.tons, 'int', m)) },
        ], src: ['eia_860m', 'eia_coal', 'msha_mines', 'eia_shale'], note: app.L(D.meta.layers.resources, 'caveat') };
    },
    economy: () => ({ layers: [], lens: 'gdp_pc',
      facts: [[Z('地图范围 GDP', 'Mapped GDP'), app.fmt(D.meta.national.gdp, 'usd')], [Z('全美官方（含阿拉斯加）', 'Official U.S. (incl. Alaska)'), app.fmt(D.meta.national.official_us?.gdp, 'usd')], [Z('年份', 'Year'), D.meta.national.gdp_year]],
      lists: [
        { title: Z('GDP 最大的城市', 'Largest city economies'), items: top(D.cities, c => c.yields.gold, 12).map(c => cityItem(c, c.yields.gold, 'usd')) },
        { title: Z('人均 GDP 最高的州', 'States by GDP per person'), items: top(S, s => s.gdp_per_capita, 10).map(s => stateItem(s, s.gdp_per_capita, 'usd')) },
        { title: Z('名义 GDP 增长最快的州', 'Fastest nominal GDP growth'), items: top(S, s => s.gdp_growth_pct, 8).map(s => stateItem(s, s.gdp_growth_pct, 'pct')) },
        { title: Z('失业率最高的州', 'Highest unemployment'), items: top(S, s => s.unemployment_pct, 8).map(s => stateItem(s, s.unemployment_pct, 'pct')) },
      ], src: ['bea_gdp', 'census_acs1'], note: Z('GDP 按工作地统计，按人口算的人均值会高估通勤目的地。', 'GDP is counted where work happens; per-person values overstate commuter destinations.') }),
    population: () => ({ layers: [], lens: 'growth',
      facts: [[Z('地图范围人口', 'Mapped population'), app.fmt(D.meta.national.pop, 'int')], [Z('全美官方（50 州 + DC）', 'Official U.S. (50 states + DC)'), app.fmt(D.meta.national.official_us?.pop, 'int')], [Z('年份', 'Year'), D.meta.national.pop_year]],
      lists: [
        { title: Z('人口增长最快的都会区', 'Fastest-growing metros'), items: top(metros, c => c.pop_growth_pct, 12).map(c => cityItem(c, c.pop_growth_pct, 'pct')) },
        { title: Z('人口减少最多的都会区', 'Shrinking metros'), items: top(metros, c => c.pop_growth_pct, 8, true).map(c => cityItem(c, c.pop_growth_pct, 'pct')) },
        { title: Z('国内净迁入最多的州', 'Net domestic migration, top'), items: top(S, s => s.net_domestic_migration, 8).map(s => stateItem(s, s.net_domestic_migration, 'int')) },
        { title: Z('国内净迁出最多的州', 'Net domestic migration, bottom'), items: top(S, s => s.net_domestic_migration, 8, true).map(s => stateItem(s, s.net_domestic_migration, 'int')) },
      ], src: ['census_pep'] }),
    housing: () => ({ layers: [], lens: 'home_value',
      facts: [],
      lists: [
        { title: Z('房价中位数最高的州', 'States by median home value'), items: top(S, s => s.median_home_value, 10).map(s => stateItem(s, s.median_home_value, 'usd')) },
        { title: Z('房租中位数最高的州（月）', 'States by median rent (monthly)'), items: top(S, s => s.median_rent, 10).map(s => stateItem(s, s.median_rent, 'usd')) },
        { title: Z('房价最高的县', 'Counties by median home value'), items: top(D.counties, c => c.median_home_value, 10).map(c => countyItem(c, c.median_home_value, 'usd')) },
        { title: Z('住房自有率最低的州', 'Lowest homeownership'), items: top(S, s => s.homeowner_pct, 8, true).map(s => stateItem(s, s.homeowner_pct, 'pct')) },
      ], src: ['census_acs1', 'census_acs5'], note: Z('ACS 房价上限为 200 万美元以上编码，最贵的县会被截顶。', 'ACS top-codes home values, so the priciest counties are capped.') }),
    knowledge: () => ({ layers: ['wonders'], lens: 'education',
      facts: [[Z('地图范围科技就业', 'Mapped science jobs'), app.fmt(D.meta.yields.science.total, 'int')]],
      lists: [
        { title: Z('研发经费最高的大学', 'Universities by R&D'), items: D.wonders.filter(w => w.kind === 'university').map(w => pointItem(w.name, w.value, 'usd', w)) },
        { title: Z('科技就业最多的城市', 'Cities by science jobs'), items: top(D.cities, c => c.yields.science, 10).map(c => cityItem(c, c.yields.science, 'int', c.yields_est.includes('science'))) },
        { title: Z('本科及以上比例最高的州', 'States by bachelor’s degree share'), items: top(S, s => s.bachelors_pct, 10).map(s => stateItem(s, s.bachelors_pct, 'pct')) },
      ], src: ['nsf_herd', 'nces_ipeds', 'bls_qcew', 'census_acs5'] }),
    land: () => {
      const tot = {}; let all = 0;
      for (const h of D.hexes) if (h.lc) for (const [k, v] of Object.entries(h.lc)) { tot[k] = (tot[k] || 0) + v * h.land; all += v * h.land; }
      const LCN = { forest: ['森林', 'Forest'], crop: ['耕地', 'Cropland'], pasture: ['牧草地', 'Pasture'], grass: ['草地', 'Grassland'], tundra: ['苔原', 'Tundra'], shrub: ['灌丛', 'Shrubland'], wetland: ['湿地', 'Wetland'], developed: ['建成区', 'Developed'], barren: ['裸地', 'Barren'], water: ['水体', 'Water'], ice: ['冰雪', 'Ice & snow'] };
      return { layers: ['wonders'], lens: 'landcover', facts: [],
        lists: [
          { title: Z('全国土地覆盖（按六边形加权）', 'National land cover (hex-weighted)'), items: Object.entries(tot).sort((a, b) => b[1] - a[1]).map(([k, v]) => ({ label: (LCN[k] || [k, k])[zh() ? 0 : 1], v: v / all * 100, fmt: 'pct' })) },
          { title: Z('访问量最大的国家公园', 'Most visited national parks'), items: D.wonders.filter(w => w.kind === 'park').map(w => pointItem(w.name, w.value, 'int', w)) },
          { title: Z('森林覆盖最高的县', 'Most forested counties'), items: top(D.counties, c => c.forest_pct, 8).map(c => countyItem(c, c.forest_pct, 'pct')) },
        ], src: ['mrlc_nlcd', 'nps_visits', 'nps_units'], note: app.L(D.meta.layers.terrain, 'caveat') };
    },
    military: () => {
      const byBranch = {};
      for (const b of D.bases) byBranch[b.branch || '—'] = (byBranch[b.branch || '—'] || 0) + 1;
      return { layers: ['military'], lens: 'armed_forces',
        facts: [[Z('军事设施（MIRTA）', 'Sites (MIRTA)'), app.fmt(D.bases.length, 'int')], [Z('现役（DMDC，驻地）', 'Active duty (DMDC)'), app.fmt(sum(S, s => s.active_duty), 'int')]],
        lists: [
          { title: Z('现役军人最多的州', 'States by active-duty personnel'), items: top(S, s => s.active_duty, 10).map(s => stateItem(s, s.active_duty, 'int')) },
          { title: Z('国防支出占州 GDP', 'Defense spending, % of state GDP'), items: top(S, s => s.defense_pct_gdp, 10).map(s => stateItem(s, s.defense_pct_gdp, 'pct')) },
          { title: Z('按军种的设施数', 'Sites by branch'), items: Object.entries(byBranch).sort((a, b) => b[1] - a[1]).map(([k, v]) => ({ label: k, v, fmt: 'int' })) },
        ], src: ['dod_mirta', 'dmdc_personnel', 'oldcc_spending', 'census_acs5'], note: app.L(D.meta.layers.military, 'caveat') };
    },
    commerce: () => ({ layers: ['trade', 'improvements'], lens: null,
      facts: [[Z('FAF5 年份', 'FAF5 year'), D.trade.year]],
      lists: [
        { title: Z('最大贸易路线（千短吨）', 'Largest trade routes (kt)'), items: D.trade.routes.slice(0, 12).map(r => ({ label: `${r.from.city_name} ↔ ${r.to.city_name}`, v: r.ktons, fmt: 'int', sel: { level: 'trade', id: r.rank } })) },
        { title: Z('吞吐量最大的港口（短吨，2023）', 'Busiest ports (short tons, 2023)'), items: top(D.ports, p => p.tons, 10).map(p => pointItem(p.name, p.tons, 'int', p)) },
        { title: Z('最繁忙的机场（登机人次，2025）', 'Busiest airports (2025 enplanements)'), items: top(D.airports, a => a.enplanements, 10).map(a => pointItem(`${a.locid} · ${a.name}`, a.enplanements, 'int', a)) },
      ], src: ['faf5', 'usace_ports', 'faa_airports'], note: app.L(D.meta.layers.trade, 'caveat') }),
    culture: () => ({ layers: ['wonders'], lens: 'religion',
      facts: [[Z('地图范围文化就业', 'Mapped culture jobs'), app.fmt(D.meta.yields.culture.total, 'int')]],
      lists: [
        { title: Z('文化就业最多的城市', 'Cities by culture jobs'), items: top(D.cities, c => c.yields.culture, 10).map(c => cityItem(c, c.yields.culture, 'int', c.yields_est.includes('culture'))) },
        { title: Z('文化就业占比最高的城市', 'Highest culture share of jobs'), items: top(D.cities.filter(c => c.tier >= 3), c => c.yields.culture && c.workforce?.employed ? c.yields.culture / c.workforce.employed * 100 : null, 10).map(c => cityItem(c, c.yields.culture / c.workforce.employed * 100, 'pct', true)) },
        { title: Z('手选历史地标', 'Hand-picked landmarks'), items: D.wonders.filter(w => w.kind === 'landmark').map(w => pointItem(w.name, null, 'int', w)) },
      ], src: ['bls_qcew', 'asarb_religion', 'nps_nrhp'], note: Z('文化占比 = QCEW 文化就业 ÷ ACS 就业人数（工作地 vs 居住地，粗略）。', 'Culture share = QCEW culture jobs ÷ ACS employed residents (workplace vs residence; rough).') }),
  };

  let active = null, cur = null;
  const svg = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><circle cx="12" cy="8" r="3.5"/><path d="M5 20c.8-4 3.6-6 7-6s6.2 2 7 6"/></svg>';
  app.rail.add({ order: 20, id: 'advisors', label: 'advisors', svg, onClick: () => app.go('advisor', active || '') });

  app.route('advisor', (id) => {
    app.rail.press('advisors');
    if (!IDS.includes(id)) {
      const body = app.drawer.open({ title: t('advisors'), sub: t('pick_advisor'), html: `<div class="bars">${IDS.map(k => `<button class="bar" style="grid-template-columns:36px 1fr" data-a="${k}"><img src="${app.iconURL(ICON[k][0], ICON[k][1], 48)}" width="30" height="30" alt=""><span class="lbl" style="font:600 15px var(--serif);color:var(--paper)">${t('advisor_' + k)}</span></button>`).join('')}</div>`, onClose: () => app.rail.press(null) });
      body.querySelectorAll('[data-a]').forEach(b => b.onclick = () => app.go('advisor', b.dataset.a));
      return;
    }
    active = id; cur = DEF[id]();
    for (const l of map.layers) if (l.toggle && cur.layers.includes(l.id)) map.setLayer(l.id, true);
    if (cur.lens !== undefined && app.setLens && app.state.lens !== cur.lens && !app.state.route.params.lens) app.setLens(cur.lens);
    const lists = cur.lists.map((L, li) => {
      const max = Math.max(...L.items.map(i => Math.abs(i.v || 0)), 1);
      return `<h3>${esc(L.title)}</h3><div class="bars">${L.items.map((it, ii) => `<button class="bar" data-li="${li}" data-ii="${ii}"${it.sel ? '' : ' disabled style="cursor:default"'}><span class="lbl" title="${esc(it.label)}">${esc(it.label)}</span><span class="track"><span class="fill" style="width:${it.v === null ? 0 : Math.abs(it.v) / max * 100}%;background:${it.v < 0 ? 'var(--danger)' : 'var(--verd)'}"></span></span><span class="v">${it.v === null ? '' : app.fv(it.v, it.fmt, it.est)}</span></button>`).join('')}</div>`;
    }).join('');
    const body = app.drawer.open({
      title: `<span class="row" style="gap:10px"><img src="${app.iconURL(ICON[id][0], ICON[id][1], 48)}" width="32" height="32" alt="">${t('advisor_' + id)}</span>`,
      sub: `<a href="#/advisor/">${t('advisors')}</a>`,
      html: `${cur.facts.length ? `<dl class="kv">${cur.facts.map(([a, b]) => `<dt>${esc(a)}</dt><dd>${esc(String(b))}</dd>`).join('')}</dl>` : ''}
        ${cur.lens ? `<p class="cap">${Z('地图已切换到透镜：', 'Map lens: ')}<b>${esc(app.L(app.lensFor(cur.lens), 'title'))}</b>。${Z('点地图上的城市、州或县，会在下面的列表里标出。', 'Click a city, state or county on the map to find it in these lists.')}</p>` : `<p class="cap">${Z('点列表行在地图上定位；点地图上的城市或州会在列表中标出。', 'Click a row to find it on the map; click a city or state on the map to mark it here.')}</p>`}
        ${lists}${cur.note ? `<div class="note">${esc(cur.note)}</div>` : ''}${app.cite(cur.src)}<p class="cap">${t('estimated_note')}</p>`,
      onClose: () => { active = null; cur = null; app.rail.press(null); app.select(null, null); },
    });
    body.querySelectorAll('button.bar[data-li]').forEach(b => b.onclick = () => {
      const it = cur.lists[+b.dataset.li].items[+b.dataset.ii];
      if (!it.sel) return;
      mark(b);
      const s = it.sel;
      if (s.level === 'cities') { const c = D.cityById.get(s.id); app.select('cities', new Set([s.id]), 'advisor'); app.flyToCity(c, 0.6); }
      else if (s.level === 'states') { const st = D.stateByAbbr.get(s.id); app.select('states', new Set([s.id]), 'advisor'); st && st.bbox && app.flyToBox(st.bbox); }
      else if (s.level === 'counties') { const c = D.countyByFips.get(s.id); app.select('counties', new Set([s.id]), 'advisor'); c.bbox && app.flyToBox(c.bbox, 160); }
      else if (s.level === 'point') { app.select(null, null); map.flyTo(s.u + (innerWidth > 760 ? 230 / 0.003 : 0), s.v, 0.003); }
      else if (s.level === 'trade') app.go('trade', String(s.id));
    });
  });

  function mark(btn) {
    const body = app.drawer.body();
    body.querySelectorAll('button.bar.sel').forEach(x => x.classList.remove('sel'));
    if (btn) { btn.classList.add('sel'); btn.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); }
  }

  // map -> advisor: while an advisor is open, a click on a listed place highlights its row
  const hitCtx = document.createElement('canvas').getContext('2d');
  app.addHit({ priority: 100, test(x, y) {
    if (!cur || !app.drawer.isOpen) return null;
    const [u, v] = map.toWorld(x, y);
    const h = map.hexAt(u, v);
    const cands = [];
    if (h && h.city) cands.push(['cities', h.city]);
    if (h) { cands.push(['counties', h.county]); cands.push(['states', h.state]); }
    for (const [level, id] of cands) {
      for (let li = 0; li < cur.lists.length; li++) {
        const ii = cur.lists[li].items.findIndex(it => it.sel && it.sel.level === level && it.sel.id === id);
        if (ii >= 0) return { activate: () => { mark(app.drawer.body().querySelector(`button.bar[data-li="${li}"][data-ii="${ii}"]`)); app.select(level, new Set([id]), 'map'); } };
      }
    }
    return null;
  } });
}
