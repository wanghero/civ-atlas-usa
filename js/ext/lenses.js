// Lenses: county choropleths and hex yield maps, with a brushable histogram legend.
import { hexPath, addHex } from '../art/terrain.js';

// Sequential ramps: one hue, light -> dark. Diverging: two hues around a neutral grey.
const RAMPS = {
  gold: ['#f7efd2', '#ecd38a', '#d4a64a', '#9c7424', '#5e430c'],
  ember: ['#fbe6d6', '#f2b58c', '#de7c47', '#a84a1d', '#64250a'],
  iron: ['#eceff1', '#bcc5cc', '#8795a1', '#55636f', '#283540'],
  dusk: ['#efe7f6', '#cdb6e3', '#a283c8', '#704f9e', '#3e2563'],
  teal: ['#ddf1ec', '#a7dacd', '#68b8a5', '#2f8573', '#0f4c40'],
  science: ['#e1ecf8', '#a9c9ec', '#6aa2db', '#3270b4', '#143f73'],
  faith: ['#f5e6ec', '#e0b1c4', '#c27597', '#8f3f63', '#561a36'],
  forest: ['#e6f0dc', '#b7d39b', '#7fae5d', '#477a31', '#1f4719'],
  growth: ['#a3402a', '#d99a7f', '#dcd8d0', '#7fb8c4', '#21667a'],
};
// Fixed categorical order (validated default categorical palette, dark-surface steps); 9th+ fold to Other.
const CAT = ['#338ced', '#e76624', '#00a888', '#d28e05', '#e24d8b', '#0aac23', '#9887ef', '#eb6263'];
const OTHER = '#8a8a84';
const LANDCOVER = { Forest: '#3f7a35', Cropland: '#d6b84a', Shrubland: '#b49a6a', Grassland: '#9cbf62', Wetland: '#5f9a9a', 'Pasture/hay': '#c9d37a', Developed: '#c25a4a', Tundra: '#a7b0a0', 'Ice/snow': '#e8eef0', Barren: '#b9b2a6' };
const HEX_LENSES = ['pop', 'gold', 'food', 'production', 'science', 'culture'];
const HEX_RAMP = { pop: 'iron', gold: 'gold', food: 'forest', production: 'ember', science: 'science', culture: 'dusk' };
const GROUPS = { economy: ['经济', 'Economy'], people: ['人口', 'People'], housing: ['住房', 'Housing'], knowledge: ['知识', 'Knowledge'], health: ['健康', 'Health'], military: ['军事', 'Military'], culture: ['文化', 'Culture'], hazard: ['灾害', 'Hazards'], land: ['土地', 'Land'] };

function hex2rgb(h) { const n = parseInt(h.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
function rampColor(name, k) {
  const r = RAMPS[name] || RAMPS.iron;
  k = Math.max(0, Math.min(1, k)) * (r.length - 1);
  const i = Math.min(r.length - 2, Math.floor(k)), f = k - i;
  const a = hex2rgb(r[i]), b = hex2rgb(r[i + 1]);
  return `rgb(${Math.round(a[0] + (b[0] - a[0]) * f)},${Math.round(a[1] + (b[1] - a[1]) * f)},${Math.round(a[2] + (b[2] - a[2]) * f)})`;
}

export function register(app) {
  const { map, D, t, esc } = app;
  const zh = () => app.getLang() === 'zh';

  // hex lenses are built here from meta.yields + population
  const hexLens = id => {
    const m = id === 'pop' ? { label: 'Population per hex', label_zh: '每格人口', format: 'int', source: ['census_pep', 'census_cenpop'], year: String(D.meta.national.pop_year) } : D.meta.yields[id];
    const vals = D.hexes.map(h => h[id]).filter(v => v > 0).sort((a, b) => a - b);
    return { id: 'hex:' + id, hex: true, field: id, title: m.label, title_zh: m.label_zh, scale: 'seq', palette: HEX_RAMP[id], log: true, format: m.format,
      source: m.source, year: m.year, unit: m.unit, estimated: true, domain: [vals[Math.floor(vals.length * 0.05)] || 1, vals[Math.floor(vals.length * 0.995)] || 1],
      caveat: D.meta.layers.hex_yields.caveat, caveat_zh: D.meta.layers.hex_yields.caveat_zh, group: 'hex' };
  };
  const lensFor = id => !id ? null : id.startsWith('hex:') ? hexLens(id.slice(4)) : D.lensById.get(id);

  function scaleOf(L) {
    if (L.scale === 'cat') {
      const cats = L.categories || [];
      const col = new Map();
      cats.forEach((c, i) => col.set(c, L.id === 'landcover' ? (LANDCOVER[c] || OTHER) : (i < CAT.length ? CAT[i] : OTHER)));
      return { cat: true, color: v => v === null || v === undefined ? null : (col.get(v) || OTHER), cats: cats.map(c => [c, col.get(c)]) };
    }
    let [d0, d1] = L.domain;
    const tf = L.log ? v => Math.log10(Math.max(v, 1e-9)) : v => v;
    const a = tf(d0), b = tf(d1);
    const norm = v => (tf(v) - a) / (b - a || 1);
    return { norm, tf, a, b, color: v => v === null || v === undefined ? null : rampColor(L.palette, norm(v)) };
  }

  let cur = null, sc = null, values = null;
  const hitCtx = document.createElement('canvas').getContext('2d');
  const inBrush = v => {
    if (cur.scale === 'cat') return !app.state.catsOff.has(v);
    const b = app.state.brush; if (!b) return true;
    return v >= b[0] && v <= b[1];
  };

  map.addLayer({ id: 'lens', tile: 'overlay', order: 10, draw(ctx, V) {
    if (!cur) return false;
    const box = [V.u0, V.v0, V.u1, V.v1];
    ctx.globalAlpha = 0.9;
    if (cur.hex) {
      const R = D.R;
      for (const h of map.hexesIn(...box)) {
        const v = h[cur.field];
        ctx.fillStyle = !v ? 'rgba(40,52,60,.55)' : inBrush(v) ? sc.color(v) : 'rgba(60,66,70,.6)';
        hexPath(ctx, h.u, h.v, R + V.px * 0.5); ctx.fill();
      }
      return true;
    }
    // county lenses on a hex board: every land hex takes its dominant county's colour; from close zoom the true
    // county shapes are painted on top, clipped to the land hexes, so counties smaller than a hex stay visible
    const R = D.R, hexes = map.hexesIn(...box);
    if (!hexes.length) return false;
    const fillFor = c => {
      const v = c ? c[cur.field] : null, col = c ? sc.color(v) : null;
      return col === null ? 'rgba(50,56,60,.85)' : inBrush(v) ? col : 'rgba(70,74,76,.75)';
    };
    for (const h of hexes) {
      ctx.fillStyle = fillFor(D.countyByFips.get(h.county));
      hexPath(ctx, h.u, h.v, R + V.px * 0.6); ctx.fill();
    }
    const any = true;
    if (V.Rpx >= 14) {
      const clip = new Path2D();
      for (const h of hexes) addHex(clip, h.u, h.v, R + V.px * 0.6);
      ctx.save(); ctx.clip(clip);
      for (const c of D.counties) {
        const b = c.bbox; if (!b || b[2] < box[0] || b[0] > box[2] || b[3] < box[1] || b[1] > box[3]) continue;
        ctx.fillStyle = fillFor(c); ctx.fill(c.path);
        if (sc.color(c[cur.field]) === null) { // hatch "no data"
          ctx.save(); ctx.clip(c.path); ctx.strokeStyle = 'rgba(239,228,200,.25)'; ctx.lineWidth = V.px;
          ctx.beginPath(); for (let d = b[0] - (b[3] - b[1]); d < b[2]; d += 6 * V.px) { ctx.moveTo(d, b[3]); ctx.lineTo(d + (b[3] - b[1]), b[1]); } ctx.stroke(); ctx.restore();
        }
      }
      ctx.globalAlpha = 1; ctx.strokeStyle = 'rgba(22,36,47,.35)'; ctx.lineWidth = V.px * 0.6;
      for (const c of D.counties) { const b = c.bbox; if (b && !(b[2] < box[0] || b[0] > box[2] || b[3] < box[1] || b[1] > box[3])) ctx.stroke(c.path); }
      ctx.restore();
    }
    return any;
  } });

  // ---------- legend with histogram ----------
  const legend = document.getElementById('legend');
  function renderLegend() {
    if (!cur) { legend.hidden = true; return; }
    legend.hidden = false;
    const L = cur;
    const cov = L.coverage ? `<span class="muted">${t('coverage', { a: L.coverage.with_data, b: L.coverage.null })}</span>` : '';
    legend.innerHTML = `<div class="lg-title"><b>${esc(app.L(L, 'title'))}</b><button class="btn small" data-off>${t('lens_off')}</button></div>
      <div class="cap">${esc(L.year || '')}${L.estimated ? ' · ' + t('estimate') : ''} ${cov}</div>
      ${L.scale === 'cat' ? `<div class="lg-cats">${sc.cats.map(([c, col]) => `<button data-cat="${esc(c)}" class="${app.state.catsOff.has(c) ? 'off' : ''}"><i style="background:${col}"></i>${esc(c)}</button>`).join('')}</div><div class="lg-foot">${t('cat_hint')}</div>`
      : `<canvas aria-label="histogram"></canvas><div class="lg-axis"><span></span><span></span></div><div class="lg-foot">${t('brush_hint')}</div>`}
      ${app.L(L, 'caveat') ? `<div class="lg-foot">${t('limitations')}：${esc(app.L(L, 'caveat'))}</div>` : ''}
      ${app.cite(L.source, L.year)}`;
    legend.querySelector('[data-off]').onclick = () => setLens(null);
    legend.querySelectorAll('[data-cat]').forEach(b => b.onclick = () => {
      const c = b.dataset.cat;
      app.state.catsOff.has(c) ? app.state.catsOff.delete(c) : app.state.catsOff.add(c);
      b.classList.toggle('off'); map.invalidate('overlay');
    });
    if (L.scale !== 'cat') drawHist();
  }

  function drawHist() {
    const cv = legend.querySelector('canvas');
    const dpr = Math.min(2, devicePixelRatio || 1);
    const W = cv.clientWidth, H = cv.clientHeight;
    cv.width = W * dpr; cv.height = H * dpr;
    const ctx = cv.getContext('2d'); ctx.scale(dpr, dpr);
    const N = 36, bins = new Array(N).fill(0);
    let lo = 0, hi = 0;
    for (const v of values) {
      const k = sc.norm(v);
      if (k < 0) { lo++; continue; } if (k > 1) { hi++; continue; }
      bins[Math.min(N - 1, Math.floor(k * N))]++;
    }
    bins[0] += lo; bins[N - 1] += hi;
    const max = Math.max(...bins, 1);
    const bw = W / N, base = H - 14;
    const b = app.state.brush;
    for (let i = 0; i < N; i++) {
      const v0 = inv((i + 0.5) / N);
      const inside = !b || (v0 >= b[0] && v0 <= b[1]);
      ctx.fillStyle = inside ? rampColor(cur.palette, (i + 0.5) / N) : '#3b4a55';
      const h = Math.max(bins[i] ? 1.5 : 0, (bins[i] / max) * (base - 4));
      ctx.beginPath(); ctx.roundRect(i * bw + 1, base - h, bw - 2, h, [2, 2, 0, 0]); ctx.fill();
    }
    // colour ramp strip
    for (let i = 0; i < W; i++) { ctx.fillStyle = rampColor(cur.palette, i / W); ctx.fillRect(i, H - 9, 1.2, 7); }
    if (cur.scale === 'div') { ctx.fillStyle = '#efe4c8'; const z = sc.norm(0) * W; ctx.fillRect(z - 0.5, 0, 1, H - 9); }
    if (b) {
      ctx.strokeStyle = '#f2d27e'; ctx.lineWidth = 1.5;
      const x0 = sc.norm(b[0]) * W, x1 = sc.norm(b[1]) * W;
      ctx.strokeRect(Math.max(0, x0), 1, Math.min(W, x1) - Math.max(0, x0), base - 1);
    }
    const ax = legend.querySelectorAll('.lg-axis span');
    ax[0].textContent = (lo ? '≤ ' : '') + app.fmt(inv(0), cur.format);
    ax[1].textContent = (hi ? '≥ ' : '') + app.fmt(inv(1), cur.format);
    // brushing
    let start = null;
    const xv = e => { const r = cv.getBoundingClientRect(); return inv(Math.max(0, Math.min(1, (e.clientX - r.left) / r.width))); };
    cv.onpointerdown = e => { cv.setPointerCapture(e.pointerId); start = xv(e); };
    cv.onpointermove = e => {
      if (start === null) return;
      const v = xv(e); app.state.brush = [Math.min(start, v), Math.max(start, v)];
      drawHist(); scheduleOverlay();
    };
    cv.onpointerup = () => { start = null; };
    cv.ondblclick = () => { app.state.brush = null; drawHist(); map.invalidate('overlay'); };
  }
  function inv(k) { const x = sc.a + k * (sc.b - sc.a); return cur.log ? Math.pow(10, x) : x; }
  let pend = 0;
  function scheduleOverlay() { cancelAnimationFrame(pend); pend = requestAnimationFrame(() => map.invalidate('overlay')); }

  function setLens(id, fromRoute = false) {
    const L = lensFor(id);
    cur = L || null;
    app.state.lens = cur ? cur.id : null;
    app.state.brush = null; app.state.catsOff = new Set();
    if (cur) {
      sc = scaleOf(cur);
      values = cur.hex ? D.hexes.map(h => h[cur.field]).filter(v => v > 0) : D.counties.map(c => c[cur.field]).filter(v => typeof v === 'number');
    }
    map.invalidate('overlay');
    renderLegend();
    if (!fromRoute) app.replace();
    app.emit('lens', cur);
    document.querySelectorAll('.lens-btn').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.lens === app.state.lens)));
  }
  app.setLens = setLens;
  app.lensFor = lensFor;
  app.on('lens:set', id => setLens(id, true));
  app.on('lang', () => renderLegend());

  // hover / click on the lens
  app.addHit({ priority: 10, test(x, y) {
    if (!cur) return null;
    const [u, v] = map.toWorld(x, y);
    if (cur.hex) {
      const h = map.hexAt(u, v); if (!h) return null;
      return { tip: () => `<b>${app.fmt(h[cur.field], cur.format)}</b><div class="tt-sub">${esc(app.L(cur, 'title'))} · ${t('estimate')}</div>`, activate: () => app.openHex(h) };
    }
    const h = map.hexAt(u, v);
    if (!h) return null;  // only land hexes carry county colours
    let c = D.countyByFips.get(h.county) || null;
    if (map.cam.s * D.R >= 14 && c && !hitCtx.isPointInPath(c.path, u, v)) {  // close zoom: the county under the pointer
      for (const cc of D.counties) { const b = cc.bbox; if (b && u >= b[0] && u <= b[2] && v >= b[1] && v <= b[3] && hitCtx.isPointInPath(cc.path, u, v)) { c = cc; break; } }
    }
    if (!c) return null;
    return { tip: () => `<b>${esc(c.name)}, ${esc(c.state)}</b><div>${typeof c[cur.field] === 'number' ? app.fmt(c[cur.field], cur.format) : esc(c[cur.field] ?? t('no_data'))}${(c.est || []).includes(cur.field) ? ' *' + t('estimate') : ''}</div>`,
      activate: () => app.go('county', c.fips) };
  } });

  // lens picker
  const svg = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><circle cx="10" cy="10" r="6.5"/><path d="m15 15 6 6"/><path d="M6.5 10a3.5 3.5 0 0 1 3.5-3.5"/></svg>';
  app.rail.add({ order: 10, id: 'lenses', label: 'lenses', svg, onClick: () => app.go('lenses') });
  app.route('lenses', () => {
    app.rail.press('lenses');
    const groups = {};
    for (const L of D.lenses) (groups[L.group] ||= []).push(L);
    const sw = L => L.scale === 'cat' ? `linear-gradient(90deg, ${CAT.slice(0, 4).join(',')})` : `linear-gradient(90deg, ${RAMPS[L.palette].join(',')})`;
    let html = `<p class="cap">${zh() ? '县级着色图，数据全部来自官方统计；灰色斜线 = 无数据（不是 0）。' : 'County maps from official statistics. Grey hatching means no data (not zero).'}</p>`;
    html += `<div class="lens-groups"><h4>${t('hex_lenses')}</h4><div class="lens-list">${HEX_LENSES.map(id => { const L = hexLens(id); return `<button class="lens-btn" data-lens="${L.id}" aria-pressed="${app.state.lens === L.id}"><span class="ramp" style="background:${sw(L)}"></span>${esc(app.L(L, 'title'))}</button>`; }).join('')}</div>`;
    for (const [g, ls] of Object.entries(groups)) html += `<h4>${GROUPS[g] ? GROUPS[g][zh() ? 0 : 1] : esc(g)}</h4><div class="lens-list">${ls.map(L => `<button class="lens-btn" data-lens="${L.id}" aria-pressed="${app.state.lens === L.id}"><span class="ramp" style="background:${sw(L)}"></span>${esc(app.L(L, 'title'))}</button>`).join('')}</div>`;
    html += '</div>';
    const body = app.drawer.open({ title: t('lenses'), sub: `${D.lenses.length + HEX_LENSES.length} ${zh() ? '个' : 'lenses'}`, html, onClose: () => app.rail.press(null) });
    body.querySelectorAll('[data-lens]').forEach(b => b.onclick = () => setLens(app.state.lens === b.dataset.lens ? null : b.dataset.lens));
  });
}
