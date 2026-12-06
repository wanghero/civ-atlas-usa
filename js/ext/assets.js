// Resources, ports & airports, military forts, wonders: icon layers + detail cards.
import { drawResource, drawImprovement, drawWonder, iconURL } from '../art/icons.js';
import { hexPath } from '../art/terrain.js';
import { key } from '../core/hex.js';

export function register(app) {
  const { map, D, t, esc } = app;
  const zh = () => app.getLang() === 'zh';
  const KL = k => { const m = D.resources.kinds[k]; return m ? app.L(m) : k; };

  // facilities per hex
  const byHex = new Map();
  const add = (k, type, o) => { if (!byHex.has(k)) byHex.set(k, []); byHex.get(k).push({ type, o }); };
  for (const p of D.resources.plants) add(key(p.q, p.r), 'plant', p);
  for (const m of D.resources.mines) add(key(m.q, m.r), 'mine', m);
  for (const m of D.resources.coal) add(key(m.q, m.r), 'coal', m);
  for (const p of D.ports) add(key(p.q, p.r), 'port', p);
  for (const a of D.airports) add(key(a.q, a.r), 'airport', a);
  for (const b of D.bases) add(key(b.q, b.r), 'base', b);
  const playHex = new Map();
  for (const pl of D.resources.plays) for (const [q, r] of pl.hexes) { const k = key(q, r); if (!playHex.has(k)) playHex.set(k, []); playHex.get(k).push(pl); }

  const resHexes = D.hexes.filter(h => h.resource);
  const impHexes = D.hexes.filter(h => h.improvement === 'port' || h.improvement === 'airport');
  const tierOf = (h) => {
    const l = byHex.get(key(h.q, h.r)) || [];
    return Math.max(0, ...l.filter(x => x.type === h.improvement).map(x => x.o.tier || 0));
  };
  let drawn = [];

  map.addLayer({ id: 'plays', tile: 'overlay', order: 12, draw(ctx, V) {
    if (!map.layer('resources')?.on) return false;
    ctx.strokeStyle = 'rgba(30,24,20,.35)'; ctx.lineWidth = V.px * 1.2;
    const R = D.R; let any = false;
    for (const [k, pls] of playHex) {
      const h = D.hexByKey.get(k); if (!h || h.u < V.u0 - R || h.u > V.u1 + R || h.v < V.v0 - R || h.v > V.v1 + R) continue;
      any = true;
      ctx.save(); hexPath(ctx, h.u, h.v, R); ctx.clip();
      ctx.beginPath();
      for (let d = -R * 2; d < R * 2; d += R / 4) { ctx.moveTo(h.u + d - R, h.v + R); ctx.lineTo(h.u + d + R, h.v - R); }
      ctx.stroke(); ctx.restore();
    }
    return any;
  } });

  function iconLayer(id, defaultOn, label, order, minRpx, items, drawFn, size) {
    map.addLayer({ id, toggle: true, defaultOn, label, order, draw(ctx, V) {
      if (V.Rpx < minRpx(V)) return;
      for (const it of items(V)) {
        const [x, y] = V.S(it.u, it.v);
        if (x < -30 || y < -30 || x > V.W + 30 || y > V.H + 30) continue;
        const s = size(V, it);
        drawFn(ctx, it, x, y, s);
        if (!V.offscreen) drawn.push({ id, it, x, y, r: s / 2 + 2 });
      }
    } });
  }
  // clear hit list at the start of each frame
  map.addLayer({ id: '_assets_reset', order: 39, draw(ctx, V) { if (!V.offscreen) drawn = []; } });
  map.on('layers', () => map.invalidate('overlay'));

  // resources are on by default, so they thin out by zoom: rare kinds first, common ones only up close
  const COMMON = new Set(['wind', 'solar', 'gas', 'metal_mine']), BULK = new Set(['oil_gas', 'stone']);
  const resTier = h => BULK.has(h.resource) ? 2 : COMMON.has(h.resource) ? 1 : 0;
  iconLayer('resources', true, 'layer_resources', 41, () => 6, V => resHexes.filter(h => resTier(h) <= (V.Rpx > 60 ? 2 : V.Rpx > 24 ? 1 : 0)),
    (ctx, h, x, y, s) => drawResource(ctx, h.resource, x + s * 0.55, y + s * 0.35, s), V => Math.min(26, 8 + V.Rpx * 0.3));
  iconLayer('improvements', true, 'improvements', 42, () => 2.4, V => impHexes.filter(h => V.Rpx > 9 || tierOf(h) >= (V.Rpx > 5 ? 2 : 3)),
    (ctx, h, x, y, s) => drawImprovement(ctx, h.improvement, x - s * 0.6, y + s * 0.45, s), V => Math.min(24, 9 + V.Rpx * 0.25));
  iconLayer('military', false, 'layer_military', 43, () => 3, () => D.bases,
    (ctx, b, x, y, s) => drawImprovement(ctx, 'fort', x, y, s), V => Math.min(22, 8 + V.Rpx * 0.25));
  iconLayer('wonders', true, 'layer_wonders', 48, () => 0, V => V.Rpx > 3 ? D.wonders : D.wonders.filter(w => w.rank <= 5),
    (ctx, w, x, y, s) => drawWonder(ctx, w.kind, x, y, s), V => Math.max(16, Math.min(34, 12 + V.Rpx * 0.5)));

  app.addHit({ priority: 70, test(x, y) {
    for (let i = drawn.length - 1; i >= 0; i--) {
      const d = drawn[i];
      if (Math.hypot(x - d.x, y - d.y) > d.r) continue;
      if (d.id === 'wonders') return { tip: () => `<b>${esc(d.it.name)}</b><div class="tt-sub">${wonderValue(d.it)}</div>`, activate: () => app.go('wonder', d.it.id) };
      if (d.id === 'military') return { tip: () => `<b>${esc(d.it.name)}</b><div class="tt-sub">${esc(d.it.branch || '')}</div>`, activate: () => openHexAssets(d.it.q, d.it.r) };
      const h = d.it;
      return { tip: () => tipFor(h), activate: () => openHexAssets(h.q, h.r) };
    }
    return null;
  } });

  function wonderValue(w) {
    if (w.kind === 'park') return `${app.fmt(w.value, 'int')} ${zh() ? '游憩访问人次（' + w.unit.replace(/\D+/g, '') + '）' : w.unit}`;
    if (w.kind === 'university') return `${zh() ? '研发经费' : 'R&D'} ${app.fmt(w.value, 'usd')}`;
    return esc(w.subtype || (zh() ? '国家历史地标' : 'National Historic Landmark'));
  }
  function tipFor(h) {
    const l = byHex.get(key(h.q, h.r)) || [];
    const top = l.slice(0, 3).map(x => esc(x.o.name)).join('<br>');
    return `<b>${top || esc(KL(h.resource))}</b>${l.length > 3 ? `<div class="tt-sub">+${l.length - 3}</div>` : ''}`;
  }

  function openHexAssets(q, r) {
    const l = byHex.get(key(q, r)) || [];
    const pls = playHex.get(key(q, r)) || [];
    const sec = (type, title, cols, src) => {
      const rows = l.filter(x => x.type === type).map(x => x.o);
      if (!rows.length) return '';
      return `<h3>${title}</h3><div class="tbl-wrap"><table class="data"><tbody>${rows.map(o => `<tr>${cols.map(([f, fm]) => `<td class="${fm ? 'n' : ''}">${fm ? app.fv(o[f], fm) : esc(typeof f === 'function' ? f(o) : o[f])}</td>`).join('')}</tr>`).join('')}</tbody></table></div>${app.cite(src)}`;
    };
    const h = D.hexByKey.get(key(q, r));
    const c = h && D.countyByFips.get(h.county);
    app.drawer.open({ title: zh() ? '这一格的设施' : 'Sites in this hex', sub: c ? `${esc(c.name)}, ${esc(c.state)}` : '',
      html: sec('plant', zh() ? '电厂（≥' + D.meta.rules.plant_min_mw.value + ' MW）' : 'Power plants (≥' + D.meta.rules.plant_min_mw.value + ' MW)', [['name'], [o => KL(o.primary)], ['mw', 'int']], 'eia_860m')
        + sec('coal', zh() ? '煤矿（年产短吨）' : 'Coal mines (short tons)', [['name'], ['tons', 'int'], ['employees', 'int']], 'eia_coal')
        + sec('mine', zh() ? '在产矿山（员工数）' : 'Active mines (employees)', [['name'], ['commodity'], ['employees', 'int']], 'msha_mines')
        + sec('port', zh() ? '港口（2023 年吞吐短吨）' : 'Ports (short tons, 2023)', [['name'], ['tons', 'int']], 'usace_ports')
        + sec('airport', zh() ? '机场（2025 年登机人次）' : 'Airports (2025 enplanements)', [['locid'], ['name'], ['enplanements', 'int']], 'faa_airports')
        + sec('base', zh() ? '军事设施' : 'Military sites', [['name'], ['branch']], 'dod_mirta')
        + (pls.length ? `<h3>${zh() ? '致密油/页岩气区带' : 'Tight oil / shale gas plays'}</h3><p>${pls.map(p => esc(p.name) + (p.basin ? ` (${esc(p.basin)})` : '')).join('，')}</p>${app.cite('eia_shale')}` : '')
        || `<p class="empty-state">${zh() ? '这一格没有达到门槛的设施。' : 'No sites above the thresholds in this hex.'}</p>` });
  }
  app.openHexAssets = openHexAssets;

  app.route('wonder', (id) => {
    const w = D.wonders.find(x => x.id === id);
    if (!w) return;
    const kindName = { park: zh() ? '国家公园' : 'National park', university: zh() ? '研究型大学' : 'Research university', landmark: zh() ? '国家历史地标' : 'National Historic Landmark' }[w.kind];
    const rule = D.meta.rules['wonder_' + (w.kind === 'park' ? 'parks' : w.kind === 'university' ? 'universities' : 'landmarks')];
    const city = D.cities.find(c => (c.wonders || []).includes(w.id));
    app.drawer.open({ title: esc(w.name), sub: `${kindName} · ${esc(w.state || '')}`, html: `
      <div class="row"><img src="${iconURL('wonder', w.kind, 64)}" width="48" height="48" alt=""><div><b class="serif" style="font-size:20px">${wonderValue(w)}</b><div class="cap">${w.kind !== 'landmark' ? (zh() ? `全国第 ${w.rank} 名` : `Rank ${w.rank} nationally`) : ''}</div></div></div>
      <p class="cap" style="margin-top:12px">${esc(rule ? rule.desc : '')}</p>
      ${app.cite(w.source)}
      ${city ? `<button class="btn primary" style="margin-top:10px" data-city="${city.id}">${t('open_city')}：${esc(city.short)}</button>` : ''}` });
    app.drawer.body().querySelector('[data-city]')?.addEventListener('click', () => app.go('city', city.id));
    map.flyTo(w.u + (innerWidth > 760 ? 200 / 0.004 : 0), w.v, 0.004);
  });
}
