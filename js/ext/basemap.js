// Basemap overlays: state & county lines, hex grid, roads/rail, city territory; hex inspector; layer panel.
import { locate, key } from '../core/hex.js';
import { hexPath } from '../art/terrain.js';

const STATE_ZH = { AL: '亚拉巴马', AZ: '亚利桑那', AR: '阿肯色', CA: '加利福尼亚', CO: '科罗拉多', CT: '康涅狄格', DE: '特拉华', DC: '华盛顿特区',
  FL: '佛罗里达', GA: '佐治亚', HI: '夏威夷', ID: '爱达荷', IL: '伊利诺伊', IN: '印第安纳', IA: '艾奥瓦', KS: '堪萨斯', KY: '肯塔基',
  LA: '路易斯安那', ME: '缅因', MD: '马里兰', MA: '马萨诸塞', MI: '密歇根', MN: '明尼苏达', MS: '密西西比', MO: '密苏里', MT: '蒙大拿',
  NE: '内布拉斯加', NV: '内华达', NH: '新罕布什尔', NJ: '新泽西', NM: '新墨西哥', NY: '纽约', NC: '北卡罗来纳', ND: '北达科他', OH: '俄亥俄',
  OK: '俄克拉何马', OR: '俄勒冈', PA: '宾夕法尼亚', RI: '罗得岛', SC: '南卡罗来纳', SD: '南达科他', TN: '田纳西', TX: '得克萨斯', UT: '犹他',
  VT: '佛蒙特', VA: '弗吉尼亚', WA: '华盛顿', WV: '西弗吉尼亚', WI: '威斯康星', WY: '怀俄明', PR: '波多黎各' };
export { STATE_ZH };

export function register(app) {
  const { map, D, t, esc, fmt } = app;
  const R = D.R;

  // territory edges per hex, computed once
  const edges = [];
  for (const h of D.hexes) {
    if (!h.city) continue;
    for (let i = 0; i < 6; i++) {
      const a = Math.PI / 3 * i, d = R * Math.sqrt(3);
      const [q, r] = locate(h.u + Math.cos(a) * d, -(h.v + Math.sin(a) * d), R);
      const n = D.hexByKey.get(key(q, r));
      if (n && n.city === h.city) continue;
      const a0 = Math.PI / 180 * (60 * i - 30), a1 = Math.PI / 180 * (60 * i + 30);
      edges.push({ h, c: h.city, x0: h.u + R * Math.cos(a0), y0: h.v + R * Math.sin(a0), x1: h.u + R * Math.cos(a1), y1: h.v + R * Math.sin(a1) });
    }
  }
  const inBox = (V, u, v, pad) => u > V.u0 - pad && u < V.u1 + pad && v > V.v0 - pad && v < V.v1 + pad;

  map.addLayer({ id: 'territory', toggle: true, defaultOn: true, label: 'layer_territory', tile: 'overlay', order: 20,
    draw(ctx, V) {
      if (V.Rpx < 4) return false;  // overview: terrain and state names read first; territories appear as you zoom in
      const px = V.px;
      ctx.lineCap = 'round';
      const byCity = new Map();
      for (const e of edges) if (inBox(V, e.h.u, e.h.v, R * 2)) { if (!byCity.has(e.c)) byCity.set(e.c, []); byCity.get(e.c).push(e); }
      if (!byCity.size) return false;
      for (const [cid, es] of byCity) {
        const c = D.cityById.get(cid); if (!c) continue;
        if (c.tier < 2 && V.Rpx < 5) continue;
        // inner tint
        const hs = D.cityHexes.get(cid) || [];
        ctx.fillStyle = `hsla(${c.hue} 60% 55% / 0.08)`;
        for (const h of hs) if (inBox(V, h.u, h.v, R * 2)) { hexPath(ctx, h.u, h.v, R); ctx.fill(); }
        ctx.strokeStyle = `hsl(${c.hue} 70% 62%)`;
        ctx.lineWidth = Math.max(1.4 * px, Math.min(3.2 * px, R * 0.06));
        ctx.beginPath();
        for (const e of es) { ctx.moveTo(e.x0, e.y0); ctx.lineTo(e.x1, e.y1); }
        ctx.stroke();
      }
    } });

  map.addLayer({ id: 'grid', toggle: true, defaultOn: true, label: 'layer_grid', tile: 'overlay', order: 5,
    draw(ctx, V) {
      if (V.Rpx < 6) return false;
      const a = Math.min(0.2, (V.Rpx - 6) / 60);
      const outline = list => {
        ctx.beginPath();
        for (const h of list) for (let i = 0; i < 6; i++) { const ang = Math.PI / 180 * (60 * i - 30), x = h.u + R * Math.cos(ang), y = h.v + R * Math.sin(ang); i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); if (i === 5) ctx.closePath(); }
        ctx.stroke();
      };
      ctx.lineWidth = V.px;
      ctx.strokeStyle = `rgba(22,36,47,${a})`; outline(map.hexesIn(V.u0, V.v0, V.u1, V.v1));
      ctx.strokeStyle = `rgba(200,225,235,${a * 0.45})`; outline(map.surroundIn(V.u0, V.v0, V.u1, V.v1));
    } });

  map.addLayer({ id: 'counties', toggle: true, defaultOn: false, label: 'layer_borders', tile: 'overlay', order: 8,
    draw(ctx, V) {
      if (V.Rpx < 3) return false;
      ctx.strokeStyle = 'rgba(30,24,16,.28)'; ctx.lineWidth = V.px * 0.8;
      for (const c of D.counties) if (c.bbox && !(c.bbox[2] < V.u0 || c.bbox[0] > V.u1 || c.bbox[3] < V.v0 || c.bbox[1] > V.v1)) ctx.stroke(c.path);
    } });

  map.addLayer({ id: 'roads', toggle: true, defaultOn: false, label: 'layer_roads', tile: 'overlay', order: 4,
    draw(ctx, V) {
      if (V.Rpx < 4) return false;
      ctx.lineCap = 'round'; ctx.lineJoin = 'round';
      ctx.strokeStyle = 'rgba(60,40,30,.42)'; ctx.lineWidth = V.px * 1.6; ctx.setLineDash([V.px * 5, V.px * 3]); ctx.stroke(D.rail);
      ctx.setLineDash([]);
      ctx.strokeStyle = 'rgba(240,226,190,.55)'; ctx.lineWidth = V.px * 1.6; ctx.stroke(D.roads.major);
      if (V.Rpx > 10) { ctx.lineWidth = V.px; ctx.strokeStyle = 'rgba(240,226,190,.35)'; ctx.stroke(D.roads.minor); }
    } });

  // state borders always drawn, above lens fills
  // state borders follow hex edges (the same edges the data uses), drawn as a dark line with a light halo
  map.addLayer({ id: 'states', tile: 'overlay', order: 30,
    draw(ctx, V) {
      ctx.lineJoin = 'round'; ctx.lineCap = 'round';
      const w = Math.max(1.2, Math.min(3, V.Rpx / 6));
      ctx.strokeStyle = 'rgba(239,228,200,.22)'; ctx.lineWidth = (w + 2) * V.px; ctx.stroke(D.statePath);
      ctx.strokeStyle = 'rgba(58,34,64,.72)'; ctx.lineWidth = w * V.px; ctx.stroke(D.statePath);
    } });

  // State names: placed on the hex furthest from the state's border (ties: nearest the hexes' centroid), sized to
  // the width of the state along that hex row, drawn as widely spaced serif capitals.
  const stateLabels = [];
  {
    const SQ3 = Math.sqrt(3), W = R * SQ3;
    const DIRS = [0, 1, 2, 3, 4, 5].map(i => locate(W * Math.cos(Math.PI / 3 * i), W * Math.sin(Math.PI / 3 * i), R));
    const byState = new Map();
    for (const h of D.hexes) { if (!byState.has(h.state)) byState.set(h.state, []); byState.get(h.state).push(h); }
    for (const [abbr, hs] of byState) {
      const st = D.stateByAbbr.get(abbr);
      if (!st) continue;
      const dist = new Map(), queue = [];
      for (const h of hs) {
        const edge = DIRS.some(([dq, dr]) => { const n = D.hexByKey.get(key(h.q + dq, h.r + dr)); return !n || n.state !== abbr; });
        if (edge) { dist.set(h, 0); queue.push(h); }
      }
      for (let i = 0; i < queue.length; i++) {
        const h = queue[i];
        for (const [dq, dr] of DIRS) {
          const n = D.hexByKey.get(key(h.q + dq, h.r + dr));
          if (n && n.state === abbr && !dist.has(n)) { dist.set(n, dist.get(h) + 1); queue.push(n); }
        }
      }
      const cu = hs.reduce((a, h) => a + h.u, 0) / hs.length, cv = hs.reduce((a, h) => a + h.v, 0) / hs.length;
      const best = hs.reduce((b, h) => {
        const d = dist.get(h) || 0, bd = dist.get(b) || 0;
        return d > bd || (d === bd && Math.hypot(h.u - cu, h.v - cv) < Math.hypot(b.u - cu, b.v - cv)) ? h : b;
      });
      let q0 = best.q, q1 = best.q;  // run of the state's hexes along the label's row
      while (D.hexByKey.get(key(q0 - 1, best.r))?.state === abbr) q0--;
      while (D.hexByKey.get(key(q1 + 1, best.r))?.state === abbr) q1++;
      const mid = (q0 + q1) / 2;
      stateLabels.push({ st, u: R * SQ3 * (mid + best.r / 2), v: best.v, width: (q1 - q0 + 1) * W, n: hs.length });
    }
  }
  map.addLayer({ id: 'state_names', toggle: true, defaultOn: true, label: 'layer_state_names', order: 45,
    draw(ctx, V) {
      if (V.Rpx < 1.2 || V.Rpx > 30) return;
      const fade = V.Rpx > 18 ? (30 - V.Rpx) / 12 : 1;
      ctx.save();
      ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
      for (const L of stateLabels) {
        const name = (app.getLang() === 'zh' ? STATE_ZH[L.st.abbr] || L.st.name : L.st.name).toUpperCase();
        const zh = app.getLang() === 'zh';
        const chars = [...name].length, spacing = zh ? 0.5 : 0.28;
        const avail = L.width * V.s * 0.92;
        let fs = Math.min(zh ? 24 : 32, avail / (chars * (zh ? 1 + spacing : 0.72 + spacing)));
        if (fs < 9) {
          if (L.width * V.s < 30) continue;
          fs = 9; // small states keep their abbreviation
        }
        const [x, y] = V.S(L.u, L.v);
        if (x < -200 || y < -50 || x > V.W + 200 || y > V.H + 50) continue;
        const text = fs === 9 && avail / chars < 9 ? L.st.abbr : name;
        ctx.font = `600 ${fs}px Iowan Old Style, Palatino, "Songti SC", serif`;
        ctx.letterSpacing = `${(fs * spacing).toFixed(1)}px`;
        ctx.globalAlpha = 0.62 * fade;
        ctx.strokeStyle = 'rgba(30,24,16,.55)'; ctx.lineWidth = Math.max(2, fs / 7); ctx.strokeText(text, x, y);
        ctx.fillStyle = '#f3ead2'; ctx.fillText(text, x, y);
      }
      ctx.restore();
    } });
  app.stateLabels = stateLabels;

  // hovered hex outline
  let hoverHex = null;
  map.on('hover', p => {
    const h = p ? map.hexAt(...map.toWorld(p.x, p.y)) : null;
    if (h !== hoverHex) { hoverHex = h; map.redraw(); }
  });
  map.addLayer({ id: 'hover', order: 90,
    draw(ctx, V) {
      if (!hoverHex || V.offscreen || V.Rpx < 4) return;
      const [x, y] = V.S(hoverHex.u, hoverHex.v);
      ctx.strokeStyle = '#efe4c8cc'; ctx.lineWidth = 1.5;
      hexPath(ctx, x, y, V.Rpx); ctx.stroke();
    } });

  // hex inspector: lowest-priority click target
  const TERR = { grassland: ['草原', 'Grassland'], plains: ['平原', 'Plains'], desert: ['荒漠', 'Desert'], snow: ['雪原', 'Snow'] };
  const REL = { flat: ['', ''], hills: ['丘陵', 'Hills'], mountains: ['山地', 'Mountains'] };
  const FEAT = { forest: ['森林', 'Forest'], wetland: ['湿地', 'Wetland'], farm: ['农田', 'Farmland'], suburb: ['郊区', 'Suburbs'] };
  const z = (m, k) => (m[k] || ['', ''])[app.getLang() === 'zh' ? 0 : 1];
  app.terrainName = h => [z(REL, h.relief_class), z(TERR, h.terrain), h.feature ? z(FEAT, h.feature) : '', h.snowcap ? (app.getLang() === 'zh' ? '雪顶' : 'snowcap') : ''].filter(Boolean).join(app.getLang() === 'zh' ? '·' : ', ');
  // the board around the U.S.: scenery only, the tooltip says so
  const COUNTRY = { CAN: ['加拿大', 'Canada'], MEX: ['墨西哥', 'Mexico'], CUB: ['古巴', 'Cuba'], BHS: ['巴哈马', 'The Bahamas'],
    GTM: ['危地马拉', 'Guatemala'], BLZ: ['伯利兹', 'Belize'], HTI: ['海地', 'Haiti'], DOM: ['多米尼加', 'Dominican Republic'], JAM: ['牙买加', 'Jamaica'] };
  const WATER = { lake: ['湖泊', 'Lake'], coast: ['近海（大陆架）', 'Coastal sea (shelf)'], ocean: ['海洋', 'Ocean'], deep: ['深海', 'Deep ocean'] };
  app.addHit({ priority: -1, test(x, y) {
    const b = map.boardAt(...map.toWorld(x, y));
    if (!b) return null;
    const zh = app.getLang() === 'zh';
    const name = b.kind === 'foreign' ? z(COUNTRY, b.iso) || b.iso : z(WATER, b.kind);
    const sub = b.kind === 'foreign'
      ? (zh ? '邻国陆地，只作背景，不带统计' : 'Neighbouring land: scenery only, no statistics') + (b.elev != null ? ` · ${Math.round(b.elev)} m` : '')
      : b.depth != null && b.kind !== 'lake' ? (zh ? `平均水深 ${fmt(-b.depth, 'int')} m` : `Mean depth ${fmt(-b.depth, 'int')} m`) : '';
    return { tip: () => `<b>${esc(name)}</b>${sub ? `<div class="tt-sub">${esc(sub)}</div>` : ''}` };
  } });
  app.addHit({ priority: 0, test(x, y, hover) {
    const h = map.hexAt(...map.toWorld(x, y));
    if (!h) return null;
    return {
      tip: () => {
        const c = D.countyByFips.get(h.county);
        return `<b>${esc(c ? c.name : '')}${c ? ', ' + esc(c.state) : ''}</b><div class="tt-sub">${esc(app.terrainName(h))}${h.elev !== null ? ' · ' + Math.round(h.elev) + ' m' : ''}</div>`;
      },
      activate: () => openHex(h),
    };
  } });

  function openHex(h) {
    const c = D.countyByFips.get(h.county);
    const city = h.city ? D.cityById.get(h.city) : null;
    const yl = { gold: h.gold, food: h.food, production: h.production, science: h.science, culture: h.culture };
    const LCN = { forest: '森林', crop: '耕地', pasture: '牧草地', grass: '草地', tundra: '苔原', shrub: '灌丛', wetland: '湿地', developed: '建成区', barren: '裸地', water: '水体', ice: '冰雪' };
    const lc = h.lc ? Object.entries(h.lc).filter(e => e[1] > 0.02).sort((a, b) => b[1] - a[1]).slice(0, 4) : [];
    app.drawer.open({
      title: esc(app.terrainName(h)),
      sub: `${t('hex_info')} ${h.q},${h.r} · ${c ? esc(c.name) + ', ' + esc(c.state) : ''}`,
      html: `
        ${app.yieldsHTML(yl, ['gold', 'food', 'production', 'science', 'culture'])}
        <p class="cap">${t('hex_alloc_note')}</p>
        <dl class="kv">
          <dt>${t('population')}</dt><dd>${app.fv(h.pop, 'int', true)}</dd>
          <dt>${t('elevation')}</dt><dd>${h.elev === null ? t('no_data') : Math.round(h.elev).toLocaleString() + ' m'}${h.relief !== null ? ` (±${Math.round(h.relief)} m)` : ''}</dd>
          <dt>${t('land_share')}</dt><dd>${Math.round(h.land * 100)}%</dd>
          ${lc.map(([k, v]) => `<dt>${esc(app.getLang() === 'zh' ? (LCN[k] || k) : k)} (NLCD)</dt><dd>${Math.round(v * 100)}%</dd>`).join('')}
        </dl>
        ${app.cite(['noaa_etopo', 'mrlc_nlcd', 'census_cenpop'])}
        <div class="row" style="margin-top:12px">
          ${c ? `<button class="btn" data-county="${c.fips}">${t('county')}：${esc(c.name)}</button>` : ''}
          ${city ? `<button class="btn primary" data-city="${city.id}">${t('open_city')}：${esc(city.short)}</button>` : ''}
        </div>`,
    });
    const b = app.drawer.body();
    b.querySelector('[data-city]')?.addEventListener('click', () => app.go('city', city.id));
    b.querySelector('[data-county]')?.addEventListener('click', () => app.go('county', c.fips));
  }
  app.openHex = openHex;

  // county card
  app.route('county', (fips) => {
    const c = D.countyByFips.get(fips);
    if (!c) return;
    app.select('counties', new Set([fips]), 'route');
    const M = D.countyMeta;
    const rows = Object.entries(M).filter(([k]) => c[k] !== undefined).map(([k, m]) =>
      `<dt>${esc(app.L(m))}</dt><dd>${typeof c[k] === 'number' ? app.fv(c[k], m.format, (c.est || []).includes(k)) : esc(c[k] ?? t('no_data'))}</dd>`).join('');
    app.drawer.open({ title: esc(c.name) + ', ' + esc(c.state), sub: `${t('county')} · FIPS ${fips}`,
      html: `${app.yieldsHTML({ gold: c.gdp, food: c.food, production: c.production, science: c.science, culture: c.culture }, c.est || [])}
        <dl class="kv">${rows}</dl><p class="cap">${t('estimated_note')}</p>
        ${c.cbsa && D.cityById.get(c.cbsa) ? `<button class="btn primary" data-city>${t('open_city')}：${esc(D.cityById.get(c.cbsa).short)}</button>` : ''}`,
      onClose: () => app.select(null, null) });
    app.drawer.body().querySelector('[data-city]')?.addEventListener('click', () => app.go('city', c.cbsa));
    if (c.bbox) app.flyToBox(c.bbox, 120);
  });

  // layers panel
  const svg = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="m12 3 9 5-9 5-9-5z"/><path d="m3 12 9 5 9-5M3 16l9 5 9-5"/></svg>';
  app.rail.add({ order: 40, id: 'layers', label: 'layers', svg, onClick: () => app.go('layers') });
  app.route('layers', () => {
    app.rail.press('layers');
    const list = map.layers.filter(l => l.toggle);
    const body = app.drawer.open({ title: t('layers'), html: `<div class="chips" style="flex-direction:column;align-items:stretch">${list.map(l =>
      `<label class="chk"><input type="checkbox" data-l="${l.id}" ${l.on ? 'checked' : ''}> ${t(l.label)}</label>`).join('')}</div>
      <div class="row" style="margin-top:14px"><button class="btn" data-home>${t('reset_view')}</button></div>`, onClose: () => app.rail.press(null) });
    body.querySelectorAll('input[data-l]').forEach(i => i.onchange = () => { map.setLayer(i.dataset.l, i.checked); app.replace(); });
    body.querySelector('[data-home]').onclick = () => app.home();
  });
}
