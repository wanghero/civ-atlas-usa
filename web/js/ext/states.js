// State panel (#/state/<abbr>): population, the five yields with their rank among the mapped states, everyday
// numbers against the national (mapped-area) median of states, and where people work. Clicking land at overview
// zoom opens the state under the pointer; the state is outlined on the map along its hex edges.
import { STATE_ZH } from './basemap.js';

const YK = ['gold', 'food', 'production', 'science', 'culture'];

export function register(app) {
  const { map, D, t, esc } = app;
  const zh = () => app.getLang() === 'zh';
  const S = D.states.filter(s => s.region);
  const SEC = D.raw.states.sectors;
  const val = (s, k) => s[k === 'gold' ? 'gdp' : k];
  const rank = (s, k) => {
    const v = val(s, k);
    if (v == null) return null;
    return 1 + S.filter(o => val(o, k) != null && val(o, k) > v).length;
  };
  const median = k => {
    const vs = S.map(s => s[k]).filter(v => v != null).sort((a, b) => a - b);
    return vs.length ? vs[Math.floor(vs.length / 2)] : null;
  };
  const AMEN = [
    ['unemployment_pct', '失业率', 'Unemployment', 'pct', -1],
    ['median_hh_income', '家庭收入中位数', 'Median household income', 'usd', 1],
    ['median_home_value', '房价中位数', 'Median home value', 'usd', 0],
    ['median_rent', '房租中位数（月）', 'Median gross rent / month', 'usd', 0],
    ['bachelors_pct', '本科及以上', "Bachelor's or higher", 'pct', 1],
    ['poverty_pct', '贫困率', 'Poverty rate', 'pct', -1],
    ['gdp_per_capita', '人均 GDP', 'GDP per person', 'usd', 1],
  ];

  app.route('state', abbr => {
    const s = D.stateByAbbr.get(String(abbr || '').toUpperCase());
    if (!s) { app.toast(zh() ? '没有这个州' : 'No such state'); return; }
    app.select('states', new Set([s.abbr]), 'state');
    const name = zh() ? `${STATE_ZH[s.abbr] || s.name}` : s.name;
    app.drawer.open({ title: esc(name), sub: `${esc(s.abbr)} · FIPS ${esc(s.fips)}${zh() ? ` · ${esc(s.name)}` : ''}`, html: html(s), onClose: () => app.select(null, null) });
    const b = app.drawer.body();
    b.querySelectorAll('[data-leaders]').forEach(el => el.onclick = () => app.go('leaders', el.dataset.leaders));
    b.querySelectorAll('[data-city]').forEach(el => el.onclick = () => app.go('city', el.dataset.city));
    if (s.bbox && app._stateFly !== s.abbr) app.flyToBox(s.bbox);
    app._stateFly = s.abbr;
  });

  function html(s) {
    const n = S.length;
    const yc = YK.map(k => {
      const m = D.meta.yields[k], r = rank(s, k);
      return `<button class="ycell st-y" data-leaders="${k}" title="${esc(app.L(m))}">${app.icon('yield', k, 'yicon', '')}<b>${app.fv(val(s, k), m.format)}</b><small>${r ? (zh() ? `第 ${r} / ${n}` : `#${r} of ${n}`) : t('no_data')}</small></button>`;
    }).join('');
    const growth = s.pop_growth_pct;
    let h = `<div class="st-head"><b class="serif">${app.fmt(s.pop, 'int')}</b> ${zh() ? '人' : 'people'}
      ${growth != null ? `<span class="${growth >= 0 ? 'up' : 'down'}">${growth >= 0 ? '▲' : '▼'} ${app.fmt(Math.abs(growth), 'float')}% ${zh() ? '（2020 年以来）' : 'since 2020'}</span>` : ''}</div>
      ${app.cite(['census_pep'], D.meta.national.pop_year)}
      <h3>${zh() ? '产出 · 在地图范围各州中的排名' : 'Yields · rank among mapped states'}</h3>
      <div class="yrow">${yc}</div>${app.cite(['bea_gdp', 'bls_qcew'], `GDP ${D.meta.yields.gold.year} · ${zh() ? '就业' : 'jobs'} ${D.meta.yields.food.year}`)}
      <h3>${zh() ? '日常生活 · 与各州中位数比较' : 'Everyday numbers · against the median state'}</h3><div class="kv st-amen">`;
    for (const [k, z, e, f, good] of AMEN) {
      const v = s[k], m = median(k);
      let cmp = '';
      if (v != null && m != null && m !== 0) {
        const d = (v - m) / Math.abs(m);
        const better = good === 0 ? null : (d * good > 0);
        const arrow = Math.abs(d) < 0.01 ? '≈' : d > 0 ? '▲' : '▼';
        cmp = `<span class="cmp ${better === null ? '' : better ? 'good' : 'bad'}">${arrow} ${zh() ? '中位' : 'median'} ${app.fmt(m, f)}</span>`;
      }
      h += `<div class="kv-row"><span>${esc(zh() ? z : e)}</span><b>${app.fv(v, f)}</b>${cmp}</div>`;
    }
    h += `</div>${app.cite(['census_acs1', 'census_acs5', 'bea_gdp'], `ACS ${D.stateMeta.median_hh_income?.year || ''}`)}`;
    const sec = SEC?.states?.[s.abbr];
    if (sec && sec.total) {
      const rows = Object.entries(sec.jobs).filter(([, v]) => v != null).sort((a, b) => b[1] - a[1]).slice(0, 10);
      const max = rows[0]?.[1] || 1;
      h += `<h3>${zh() ? '主要行业 · 就业岗位' : 'Top industries · where people work'}</h3><div class="bars">${rows.map(([k, v]) => {
        const lab = SEC.labels[k][zh() ? 1 : 0];
        return `<div class="bar"><span class="lbl">${esc(lab)}</span><span class="track"><span class="fill" style="width:${v / max * 100}%;background:var(--brass)"></span></span><span class="v">${app.fv(v, 'int', sec.est.includes(k))} · ${Math.round(v / sec.total * 100)}%</span></div>`;
      }).join('')}</div>${app.cite(SEC.source, SEC.year)}<p class="cap">${esc(zh() ? '私营部门按 NAICS 大类（公用事业含公有）；政府、公立学校和医院不在这些行业里，所以占比加起来不到 100%。' : SEC.note)}</p>`;
    }
    const cities = D.cities.filter(c => c.state === s.abbr).sort((a, b) => b.pop - a.pop).slice(0, 8);
    if (cities.length) {
      h += `<h3>${zh() ? '最大的城市' : 'Largest cities'}</h3><div class="chips">${cities.map(c => `<button class="chip" data-city="${c.id}">${c.capital ? '★ ' : ''}${esc(c.short)} <small>${app.fmt(c.pop, 'int')}</small></button>`).join('')}</div>`;
    }
    return h;
  }

  // overview zoom: clicking land opens its state (closer in, the hex inspector takes over)
  app.addHit({ priority: 1, test(x, y) {
    if (map.cam.s * D.R >= 9) return null;
    const h = map.hexAt(...map.toWorld(x, y));
    const s = h && D.stateByAbbr.get(h.state);
    if (!s) return null;
    return { tip: () => `<b>${esc(zh() ? STATE_ZH[s.abbr] || s.name : s.name)}</b><div class="tt-sub">${t('population')} ${app.fmt(s.pop, 'int')} · ${zh() ? '点击查看州概况' : 'Click for the state panel'}</div>`,
      activate: () => app.go('state', s.abbr) };
  } });
}
