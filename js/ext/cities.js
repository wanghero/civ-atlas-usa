// Cities on the map (village -> skyline glyphs, banners with five yields) and the city view.
import { drawCity, drawDistrict, iconURL, YIELD_COLOR } from '../art/icons.js';
import { compact } from '../core/format.js';

const YK = ['gold', 'food', 'production', 'science', 'culture'];
const GROUP_LABEL = { occupation: ['职业', 'Occupation'], age: ['年龄', 'Age'], commute: ['通勤方式', 'Commute'], education: ['学历（25 岁以上）', 'Education (25+)'], birthplace: ['出生地', 'Birthplace'] };
const SEG = ['#6aa8e0', '#e39a5a', '#6fb7a0', '#d9b44a', '#c58ad6', '#8fae5a', '#e07a8f'];

export function register(app) {
  const { map, D, t, esc, L } = app;
  const zh = () => app.getLang() === 'zh';
  const imgs = {};
  const img = (kind, sub) => {
    const k = kind + ':' + sub;
    if (!imgs[k]) { const im = new Image(); im.onload = () => map.redraw(); im.src = iconURL(kind, sub, 32); imgs[k] = im; }
    return imgs[k];
  };
  // a city's title shown as a small icon on its banner
  const TITLE_ICON = {
    casino: ['district', 'entertainment'], resort: ['district', 'entertainment'], motor: ['district', 'industrial_zone'],
    chemical: ['district', 'industrial_zone'], steel: ['district', 'industrial_zone'], mining: ['district', 'industrial_zone'],
    aerospace: ['district', 'aerodrome'], logistics: ['district', 'aerodrome'], oil: ['district', 'energy'],
    film: ['district', 'theater_square'], tech: ['district', 'campus'], college: ['district', 'campus'],
    finance: ['district', 'commercial_hub'], port: ['district', 'harbor'], medical: ['district', 'medical'],
    garrison: ['district', 'encampment'], food: ['yield', 'food'], farm: ['yield', 'food'],
  };
  const sorted = D.cities.slice().sort((a, b) => b.tier - a.tier || b.pop - a.pop);
  let drawn = [];

  const minTier = Rpx => Rpx > 48 ? 1 : Rpx > 30 ? 2 : Rpx > 15 ? 3 : Rpx > 6 ? 4 : Rpx > 2.2 ? 5 : 6;
  const popLabel = p => p >= 1e6 ? (p / 1e6).toFixed(p >= 1e7 ? 0 : 1) + 'M' : Math.round(p / 1e3) + 'K';

  // Banner: [population pill][capital star][name][title icon]; at close zoom a row of the five yields below.
  map.addLayer({ id: 'cities', order: 50,
    draw(ctx, V) {
      const out = [];
      const mt = minTier(V.Rpx);
      const placed = [];
      const overlaps = (r) => placed.some(p => r[0] < p[2] && r[2] > p[0] && r[1] < p[3] && r[3] > p[1]);
      const big = V.Rpx > 12;
      const vis = [];
      for (const c of sorted) {
        if (c.tier < mt && !(c.capital && c.tier >= mt - 1)) continue;
        const [x, y] = V.S(c.u, c.v);
        if (x < -80 || y < -80 || x > V.W + 80 || y > V.H + 80) continue;
        const gs = Math.max(12, Math.min(100, V.Rpx * (0.7 + c.tier * 0.22)));
        vis.push({ c, x, y, gs });
      }
      for (const o of vis.slice().sort((a, b) => a.y - b.y)) drawCity(ctx, o.c.tier, o.x, o.y + o.gs * 0.18, o.gs, o.c.hue, +o.c.id);
      for (const { c, x, y, gs } of vis) {
        const name = c.short;
        const fs = c.tier >= 5 ? 13 : c.tier >= 3 ? 12 : 11, h = fs + 9;
        ctx.font = `600 ${fs}px Iowan Old Style, Palatino, "Songti SC", serif`;
        const tw = ctx.measureText(name).width;
        ctx.font = `700 ${fs - 2}px "Avenir Next", system-ui, sans-serif`;
        const pop = popLabel(c.pop), pw = ctx.measureText(pop).width + 12;
        const star = c.capital ? fs : 0;
        const ti = c.title && TITLE_ICON[c.title.id];
        const iw = ti ? h - 4 : 0;
        const showY = big && c.tier >= mt + (V.Rpx > 40 ? 0 : 1);
        const w = Math.max(pw + 6 + star + tw + 8 + (iw ? iw + 4 : 0), showY ? 5 * 46 + 8 : 0);
        const bx = x - w / 2, by = y - gs * 0.92 - h;
        const yh = showY ? 17 : 0;
        const rect = [bx - 2, by - 2, bx + w + 2, by + h + yh + 2];
        const glyph = [x - gs / 2, y - gs * 0.7, x + gs / 2, y + gs * 0.3];
        if (overlaps(rect)) { out.push({ c, rect: glyph }); continue; }
        placed.push(rect);
        // body
        ctx.fillStyle = '#16242fef'; ctx.strokeStyle = `hsl(${c.hue} 55% 58%)`; ctx.lineWidth = 1.2;
        ctx.beginPath(); ctx.roundRect(bx, by, w, h + yh, 5); ctx.fill(); ctx.stroke();
        // population pill in the city's colour
        ctx.fillStyle = `hsl(${c.hue} 48% 42%)`;
        ctx.beginPath(); ctx.roundRect(bx + 2, by + 2, pw, h - 4, [4, 2, 2, 4]); ctx.fill();
        ctx.fillStyle = '#fff8e6'; ctx.textBaseline = 'middle'; ctx.textAlign = 'center';
        ctx.fillText(pop, bx + 2 + pw / 2, by + h / 2 + 0.5);
        let xx = bx + 2 + pw + 6;
        if (star) {
          ctx.fillStyle = c.capital === 'national' ? '#f0c95a' : '#d4a64a';
          drawStar(ctx, xx + star / 2 - 1, by + h / 2, star * (c.capital === 'national' ? 0.5 : 0.42));
          xx += star;
        }
        ctx.font = `600 ${fs}px Iowan Old Style, Palatino, "Songti SC", serif`;
        ctx.fillStyle = '#efe4c8'; ctx.textAlign = 'left';
        ctx.fillText(name, xx, by + h / 2 + 0.5);
        if (ti) { const im = img(ti[0], ti[1]); if (im.complete) ctx.drawImage(im, bx + w - iw - 4, by + 2, iw, iw); }
        if (showY) {
          ctx.font = '600 10px "Avenir Next", system-ui, sans-serif';
          let yx = bx + 6;
          for (const k of YK) {
            const im = img('yield', k);
            if (im.complete) ctx.drawImage(im, yx, by + h + 1, 13, 13);
            const v = c.yields[k];
            ctx.fillStyle = v === null ? '#93907f' : '#efe4c8';
            ctx.fillText(v === null ? '–' : compactShort(v, k === 'gold'), yx + 15, by + h + 8);
            yx += 46;
          }
        }
        out.push({ c, rect: [Math.min(bx, glyph[0]), by, Math.max(bx + w, glyph[2]), glyph[3]] });
      }
      if (!V.offscreen) drawn = out;
    } });

  function drawStar(ctx, x, y, r) {
    ctx.beginPath();
    for (let i = 0; i < 10; i++) {
      const a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? r * 0.45 : r;
      i ? ctx.lineTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr) : ctx.moveTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr);
    }
    ctx.closePath(); ctx.fill();
  }

  function compactShort(v, usd) {
    const a = Math.abs(v);
    const s = a >= 1e12 ? (v / 1e12).toFixed(1) + 'T' : a >= 1e9 ? (v / 1e9).toFixed(a >= 1e11 ? 0 : 1) + 'B' : a >= 1e6 ? (v / 1e6).toFixed(1) + 'M' : a >= 1e3 ? (v / 1e3).toFixed(0) + 'K' : String(Math.round(v));
    return (usd ? '$' : '') + s;
  }

  app.addHit({ priority: 50, test(x, y) {
    for (let i = drawn.length - 1; i >= 0; i--) {
      const d = drawn[i], r = d.rect;
      if (x >= r[0] && x <= r[2] && y >= r[1] && y <= r[3]) {
        const c = d.c;
        return { tip: () => `<b>${esc(c.short)}</b>${c.capital ? ` <span class="tt-sub">${c.capital === 'national' ? (zh() ? '首都' : 'National capital') : (zh() ? '州首府' : 'State capital')}</span>` : ''} <span class="tt-sub">${esc(L(c.title, 'name'))}</span><div class="tt-sub">${t('population')} ${app.fmt(c.pop, 'int')} · GDP ${app.fmt(c.yields.gold, 'usd')}</div>`,
          activate: () => app.go('city', c.id) };
      }
    }
    return null;
  } });

  // ---------- city view ----------
  app.route('city', (id) => {
    const c = D.cityById.get(id);
    if (!c) { app.toast(zh() ? '没有这个城市编号' : 'No city with that code'); return; }
    app.select('cities', new Set([id]), 'city');
    app.drawer.open({ title: esc(c.short), sub: esc(c.name) + ` · CBSA ${c.id}`, html: cityHTML(c), onClose: () => app.select(null, null) });
    const b = app.drawer.body();
    b.querySelectorAll('[data-city]').forEach(el => el.onclick = () => app.go('city', el.dataset.city));
    b.querySelector('[data-members]')?.addEventListener('click', () => { app.select('counties', new Set(c.counties), 'city'); });
    b.querySelectorAll('[data-wonder]').forEach(el => el.onclick = () => { const w = D.wonders.find(w => w.id === el.dataset.wonder); if (w) map.flyTo(w.u, w.v, 0.004); });
    const pi = app.state.route.params;
    if (!pi.c || app._cityFly !== id) app.flyToCity(c);
    app._cityFly = id;
  });

  function bars(entries, fmtf = v => app.fmt(v, 'int'), color = 'var(--verd)') {
    const max = Math.max(...entries.map(e => e[1] || 0), 1);
    return `<div class="bars">${entries.map(([k, v, extra = '']) => `<div class="bar"><span class="lbl" title="${esc(k)}">${esc(k)}</span><span class="track"><span class="fill" style="width:${v === null ? 0 : Math.max(0.5, v / max * 100)}%;background:${color}"></span></span><span class="v">${v === null ? `<span class="null">${t('no_data')}</span>` : fmtf(v)}${extra}</span></div>`).join('')}</div>`;
  }

  function segBar(obj) {
    const ent = Object.entries(obj).filter(e => e[1] !== null);
    const tot = ent.reduce((a, e) => a + e[1], 0) || 1;
    return `<div class="seg" role="img" aria-label="${esc(ent.map(e => `${e[0]} ${Math.round(e[1] / tot * 100)}%`).join(', '))}">${ent.map((e, i) => `<span style="flex:${e[1]};background:${SEG[i % SEG.length]}" title="${esc(e[0])}: ${Math.round(e[1] / tot * 100)}%"></span>`).join('')}</div>
      <div class="seg-legend">${ent.map((e, i) => `<span><i style="background:${SEG[i % SEG.length]}"></i>${esc(e[0])} <b class="num">${Math.round(e[1] / tot * 100)}%</b></span>`).join('')}</div>`;
  }

  function cityHTML(c) {
    const rules = D.meta.rules;
    const DT = D.cityDoc.district_types;
    const titled = c.title.id !== 'diversified';
    const pips = '◆'.repeat(c.tier) + '◇'.repeat(6 - c.tier);
    const tierCuts = rules.city_tiers.value;
    let h = `<div class="row"><span class="title-badge">${esc(L(c.title, 'name'))}</span><span class="tier-pips" title="${t('tier')} ${c.tier}">${pips}</span></div>
      <p class="cap">${titled ? `${t('title_basis')}：${esc(c.title.basis || '')}${c.title.lq ? `（${t('lq')} ${c.title.lq}，${app.fmt(c.title.jobs, 'int')} ${t('jobs')}）` : ''}` : t('diversified')}</p>
      ${app.yieldsHTML(c.yields, c.yields_est)}
      ${app.cite(['bea_gdp', 'bls_qcew'], `GDP ${D.meta.yields.gold.year}, ${t('jobs')} ${D.meta.yields.food.year}`)}
      <dl class="kv" style="margin-top:12px">
        <dt>${t('population')} (${c.pop_year})</dt><dd>${app.fv(c.pop, 'int', false, { full: true })}</dd>
        <dt>${t('pop_growth')} 2020–${c.pop_year}</dt><dd>${app.fv(c.pop_growth_pct, 'pct')}</dd>
        <dt>${t('tier')}</dt><dd>${c.tier} / 6</dd>
        <dt>${t('territory')}</dt><dd>${t('hexes_n', { n: c.territory })}</dd>
        <dt>${t('county_members')}</dt><dd><button class="btn small" data-members>${c.counties.length} · ${t('show_on_map')}</button></dd>
      </dl>
      <p class="cap">${zh() ? '城市 = 都会/微都会统计区（CBSA）。' : 'A city is a whole metro/micro statistical area (CBSA).'}${zh() ? '等级按人口门槛：' : 'Tier cut-offs: '}${tierCuts.map(v => app.fmt(v, 'int')).join(' / ')}</p>`;

    h += `<h3>${t('districts')}</h3>`;
    if (c.districts.length) {
      h += `<div class="bars">${c.districts.map(d => `<div class="bar" style="grid-template-columns:28px minmax(80px,40%) 1fr auto"><img src="${iconURL('district', d.type, 40)}" width="24" height="24" alt=""><span class="lbl">${esc(L(DT[d.type], 'name'))}</span><span class="cap">${esc(DT[d.type].desc)}</span><span class="v">${t('lq')} ${d.lq.toFixed(2)}${d.partial ? '*' : ''}<br><span class="muted">${app.fmt(d.jobs, 'int')}</span></span></div>`).join('')}</div>`;
      if (c.districts.some(d => d.partial)) h += `<p class="cap">* ${t('partial_lq')}</p>`;
    } else h += `<p class="empty-state" style="padding:10px 0;text-align:left">${t('no_districts', { lq: rules.district_min_lq.value, jobs: rules.district_min_jobs.value })}</p>`;
    h += `<p class="cap">${esc(rules.district_min_lq.desc)}</p>`;

    if (c.citizens) {
      h += `<h3>${t('citizens')}</h3>`;
      for (const [g, obj] of Object.entries(c.citizens.groups)) {
        if (!obj) continue;
        h += `<h4>${GROUP_LABEL[g] ? GROUP_LABEL[g][zh() ? 0 : 1] : esc(g)}</h4>${segBar(obj)}`;
      }
      h += app.cite(c.citizens.source === 'acs1' ? 'census_acs1' : 'census_acs5', `${c.citizens.vintage} ACS ${c.citizens.source === 'acs1' ? '1' : '5'}-yr`);
    }
    const wf = c.workforce;
    if (wf) {
      h += `<h3>${t('workforce')}</h3><dl class="kv"><dt>${t('labor_force')}</dt><dd>${app.fv(wf.labor_force, 'int')}</dd><dt>${t('employed')}</dt><dd>${app.fv(wf.employed, 'int')}</dd><dt>${t('unemployment')}</dt><dd>${app.fv(wf.unemployment_pct, 'pct')}</dd></dl>`;
      if (wf.industry) h += bars(Object.entries(wf.industry).sort((a, b) => (b[1] || 0) - (a[1] || 0)).slice(0, 12));
      h += app.cite(c.citizens?.source === 'acs1' ? 'census_acs1' : 'census_acs5', 'C24030');
    }
    if (c.gdp_by_industry) {
      const IND = { agriculture: ['农业', 'Agriculture'], mining: ['采矿', 'Mining'], utilities: ['公用事业', 'Utilities'], construction: ['建筑', 'Construction'], manufacturing: ['制造', 'Manufacturing'], wholesale: ['批发', 'Wholesale'], retail: ['零售', 'Retail'], transportation: ['运输仓储', 'Transportation'], information: ['信息', 'Information'], finance_real_estate: ['金融地产', 'Finance & real estate'], professional_business: ['专业商务服务', 'Professional & business'], education_health: ['教育医疗', 'Education & health'], arts_food: ['文娱餐饮', 'Arts & food'], other_services: ['其他服务', 'Other services'], government: ['政府', 'Government'] };
      const ent = Object.entries(c.gdp_by_industry).filter(([k]) => IND[k]).map(([k, v]) => [IND[k][zh() ? 0 : 1], v]).sort((a, b) => (b[1] ?? -1) - (a[1] ?? -1));
      h += `<h3>${t('gdp_by_industry')}</h3>${bars(ent, v => app.fmt(v, 'usd'), 'var(--gold)')}<p class="cap">${zh() ? '“无数据”= BEA 为保密未公布该县的该行业，不是 0。' : '“no data” means BEA withheld the cell for confidentiality; it is not zero.'}</p>${app.cite('bea_gdp', D.meta.yields.gold.year)}`;
    }
    const r = c.resources || {}, inf = c.infrastructure || {}, mil = c.military || {};
    h += `<h3>${t('resources')} · ${t('improvements')} · ${t('military')}</h3><div class="chips">
      <span class="chip"><img src="${iconURL('res', 'gas', 36)}" width="18" alt="">${zh() ? '电厂' : 'Plants'} ${r.plants ?? 0}（${app.fmt(r.plants_mw, 'int')} MW）</span>
      <span class="chip"><img src="${iconURL('res', 'metal_mine', 36)}" width="18" alt="">${zh() ? '矿山' : 'Mines'} ${r.mines ?? 0}</span>
      <span class="chip"><img src="${iconURL('res', 'coal_mine', 36)}" width="18" alt="">${zh() ? '煤矿' : 'Coal mines'} ${r.coal_mines ?? 0}</span>
      <span class="chip"><img src="${iconURL('imp', 'port', 36)}" width="18" alt="">${zh() ? '港口' : 'Ports'} ${inf.ports ?? 0}${inf.port_tons ? `（${app.fmt(inf.port_tons, 'int')} ${zh() ? '短吨' : 'short tons'}）` : ''}</span>
      <span class="chip"><img src="${iconURL('imp', 'airport', 36)}" width="18" alt="">${zh() ? '机场' : 'Airports'} ${inf.airports ?? 0}${inf.enplanements ? `（${app.fmt(inf.enplanements, 'int')} ${zh() ? '登机人次' : 'enplanements'}）` : ''}</span>
      <span class="chip"><img src="${iconURL('imp', 'fort', 36)}" width="18" alt="">${zh() ? '军事设施' : 'Military sites'} ${mil.bases ?? 0}</span></div>
      <p class="cap">${zh() ? '只计入达到门槛的设施（见年鉴“选取规则”）。' : 'Only sites above the thresholds are counted (see Almanac rules).'}</p>`;
    if (c.wonders && c.wonders.length) {
      h += `<h3>${t('wonders')}</h3><div class="chips">${c.wonders.map(wid => { const w = D.wonders.find(x => x.id === wid); return w ? `<button class="chip" data-wonder="${esc(w.id)}"><img src="${iconURL('wonder', w.kind, 36)}" width="18" alt="">${esc(w.name)}</button>` : ''; }).join('')}</div>`;
    }
    if (c.similar && c.similar.length) {
      h += `<h3>${t('similar_cities')}</h3><div class="chips">${c.similar.map(sid => { const s = D.cityById.get(sid); return s ? `<button class="chip" data-city="${s.id}"><img src="${iconURL('city', s.tier, 36)}" width="18" alt="">${esc(s.short)} · ${esc(L(s.title, 'name'))}</button>` : ''; }).join('')}</div><p class="cap">${t('similar_note')}</p>`;
    }
    return h;
  }
}
