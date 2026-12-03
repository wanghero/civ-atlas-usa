// Explorer: any numeric column of states / cities / counties as a sortable table and a scatter plot.
// Selection (table clicks or a box on the scatter) is shared with the map.
export function register(app) {
  const { map, D, t, esc } = app;
  const zh = () => app.getLang() === 'zh';

  const cityCols = {
    pop: { label: 'Population', label_zh: '人口', format: 'int', source: ['census_pep'] },
    pop_growth_pct: { label: 'Population growth 2020–2025', label_zh: '人口增长', format: 'pct', source: ['census_pep'] },
    gold: { ...D.meta.yields.gold }, food: { ...D.meta.yields.food }, production: { ...D.meta.yields.production },
    science: { ...D.meta.yields.science }, culture: { ...D.meta.yields.culture },
    gdp_pc: { label: 'GDP per person', label_zh: '人均 GDP', format: 'usd', source: ['bea_gdp', 'census_pep'] },
    unemployment_pct: { label: 'Unemployment rate', label_zh: '失业率', format: 'pct', source: ['census_acs1', 'census_acs5'] },
    tier: { label: 'Tier', label_zh: '等级', format: 'int', source: ['census_pep'] },
    territory: { label: 'Territory (hexes)', label_zh: '领土（格）', format: 'int', source: ['census_cbsa'] },
  };
  const cityRows = D.cities.map(c => ({ id: c.id, name: `${c.short}, ${c.state}`, pop: c.pop, pop_growth_pct: c.pop_growth_pct, gold: c.yields.gold, food: c.yields.food,
    production: c.yields.production, science: c.yields.science, culture: c.yields.culture, gdp_pc: c.yields.gold && c.pop ? c.yields.gold / c.pop : null,
    unemployment_pct: c.workforce?.unemployment_pct ?? null, tier: c.tier, territory: c.territory, est: c.yields_est }));
  const num = (meta, rows) => Object.keys(meta).filter(k => rows.some(r => typeof r[k] === 'number'));
  const LEVELS = {
    states: { meta: D.stateMeta, rows: D.states.map(s => ({ ...s, id: s.abbr })), sel: 'states', label: ['州', 'States'] },
    cities: { meta: cityCols, rows: cityRows, sel: 'cities', label: ['城市', 'Cities'] },
    counties: { meta: D.countyMeta, rows: D.counties.filter(c => c.pop !== undefined).map(c => ({ ...c, id: c.fips, name: `${c.name}, ${c.state}`, path: undefined })), sel: 'counties', label: ['县', 'Counties'] },
  };
  for (const L of Object.values(LEVELS)) L.cols = num(L.meta, L.rows);

  let st = { level: 'cities', x: 'pop', y: 'gold', logx: true, logy: true, sort: 'pop', desc: true, q: '', limit: 200 };
  let sel = new Set();

  const svg = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M4 4v16h16"/><circle cx="9" cy="14" r="1.4"/><circle cx="13" cy="10" r="1.4"/><circle cx="17" cy="7" r="1.4"/><circle cx="15" cy="15" r="1.4"/></svg>';
  app.rail.add({ order: 30, id: 'explorer', label: 'explorer', svg, onClick: () => app.go('explorer') });

  app.route('explorer', (_, params) => {
    app.rail.press('explorer');
    if (params.level && LEVELS[params.level]) st.level = params.level;
    if (params.x) st.x = params.x; if (params.y) st.y = params.y;
    fixCols();
    const body = app.drawer.open({ title: t('explorer'), sub: t('explorer_hint'), wide: true, html: '<div data-ex></div>', onClose: () => { app.rail.press(null); app.select(null, null); } });
    render(body.querySelector('[data-ex]'));
  });
  app.on('selection', e => { if (e.origin !== 'explorer') sel = new Set(e.ids && e.level === LEVELS[st.level].sel ? e.ids : []); });

  function fixCols() {
    const L = LEVELS[st.level];
    if (!L.cols.includes(st.x)) st.x = L.cols[0];
    if (!L.cols.includes(st.y)) st.y = L.cols[Math.min(1, L.cols.length - 1)];
    if (!L.cols.includes(st.sort)) st.sort = st.y;
  }
  const lab = (L, k) => esc(app.L(L.meta[k]) || k);

  function render(root) {
    const L = LEVELS[st.level];
    const opts = k => L.cols.map(c => `<option value="${c}" ${c === k ? 'selected' : ''}>${lab(L, c)}</option>`).join('');
    root.innerHTML = `
      <div class="row" style="margin-bottom:10px">
        <div class="tabs" role="tablist" style="margin:0">${Object.entries(LEVELS).map(([k, v]) => `<button class="tab" role="tab" aria-selected="${k === st.level}" data-level="${k}">${v.label[zh() ? 0 : 1]}</button>`).join('')}</div>
        <span style="flex:1"></span><span class="muted" data-count></span><button class="btn small" data-clear>${t('clear_selection')}</button>
      </div>
      <div class="row" style="margin-bottom:10px">
        <label>${t('x_axis')} <select data-x>${opts(st.x)}</select></label><label class="chk"><input type="checkbox" data-logx ${st.logx ? 'checked' : ''}>${t('log_scale')}</label>
        <label>${t('y_axis')} <select data-y>${opts(st.y)}</select></label><label class="chk"><input type="checkbox" data-logy ${st.logy ? 'checked' : ''}>${t('log_scale')}</label>
      </div>
      <div class="ex-scatter"><canvas data-sc aria-label="scatter plot"></canvas></div>
      <div data-srcs></div>
      <div class="row" style="margin:12px 0 8px"><input type="search" data-q placeholder="${t('filter')}" value="${esc(st.q)}" style="flex:1"></div>
      <div class="tbl-wrap ex-tbl" data-tbl></div>`;
    root.querySelectorAll('[data-level]').forEach(b => b.onclick = () => { st.level = b.dataset.level; sel = new Set(); app.select(null, null, 'explorer'); fixCols(); render(root); });
    root.querySelector('[data-x]').onchange = e => { st.x = e.target.value; render(root); };
    root.querySelector('[data-y]').onchange = e => { st.y = e.target.value; st.sort = st.y; render(root); };
    root.querySelector('[data-logx]').onchange = e => { st.logx = e.target.checked; drawScatter(root); };
    root.querySelector('[data-logy]').onchange = e => { st.logy = e.target.checked; drawScatter(root); };
    root.querySelector('[data-clear]').onclick = () => { sel = new Set(); push(root); };
    root.querySelector('[data-q]').oninput = e => { st.q = e.target.value; st.limit = 200; table(root); };
    root.querySelector('[data-srcs]').innerHTML = app.cite([...new Set([...(L.meta[st.x].source || []), ...(L.meta[st.y].source || [])])]);
    drawScatter(root); table(root);
  }

  function push(root) {
    app.select(LEVELS[st.level].sel, new Set(sel), 'explorer');
    drawScatter(root); table(root);
    if (sel.size && sel.size <= 400) {
      const L = LEVELS[st.level];
      let b = [Infinity, Infinity, -Infinity, -Infinity];
      for (const id of sel) {
        const o = st.level === 'cities' ? D.cityById.get(id) : st.level === 'states' ? D.stateByAbbr.get(id) : D.countyByFips.get(id);
        const bb = o && (o.bbox || (o.u !== undefined && [o.u - 60000, o.v - 60000, o.u + 60000, o.v + 60000]));
        if (bb) b = [Math.min(b[0], bb[0]), Math.min(b[1], bb[1]), Math.max(b[2], bb[2]), Math.max(b[3], bb[3])];
      }
      if (b[0] < Infinity) app.flyToBox(b);
    }
  }

  let pts = [];
  function drawScatter(root) {
    const L = LEVELS[st.level];
    const cv = root.querySelector('[data-sc]');
    const dpr = Math.min(2, devicePixelRatio || 1);
    const W = cv.clientWidth, H = cv.clientHeight;
    cv.width = W * dpr; cv.height = H * dpr;
    const ctx = cv.getContext('2d'); ctx.scale(dpr, dpr);
    const rows = L.rows.filter(r => typeof r[st.x] === 'number' && typeof r[st.y] === 'number' && (!st.logx || r[st.x] > 0) && (!st.logy || r[st.y] > 0));
    const missing = L.rows.length - rows.length;
    const tx = st.logx ? Math.log10 : v => v, ty = st.logy ? Math.log10 : v => v;
    const xs = rows.map(r => tx(r[st.x])), ys = rows.map(r => ty(r[st.y]));
    const ext = a => { const s = a.slice().sort((p, q) => p - q); return [s[0], s[s.length - 1]]; };
    if (!rows.length) { ctx.fillStyle = '#93907f'; ctx.font = '14px sans-serif'; ctx.fillText(t('no_rows'), 20, 30); return; }
    let [x0, x1] = ext(xs), [y0, y1] = ext(ys);
    if (x0 === x1) { x0 -= 1; x1 += 1; } if (y0 === y1) { y0 -= 1; y1 += 1; }
    const m = { l: 62, r: 14, t: 12, b: 34 };
    const X = v => m.l + (v - x0) / (x1 - x0) * (W - m.l - m.r), Y = v => H - m.b - (v - y0) / (y1 - y0) * (H - m.t - m.b);
    // grid + ticks
    ctx.strokeStyle = '#2a4152'; ctx.fillStyle = '#93907f'; ctx.font = '11px "Avenir Next", system-ui, sans-serif'; ctx.lineWidth = 1;
    const ticks = (a, b, log) => { const out = []; if (log) { for (let e = Math.floor(a); e <= Math.ceil(b); e++) if (e >= a && e <= b) out.push(e); if (out.length < 2) out.push(a, b); } else { const st_ = niceStep((b - a) / 5); for (let v = Math.ceil(a / st_) * st_; v <= b; v += st_) out.push(v); } return out; };
    const f = (v, log, k) => app.fmt(log ? Math.pow(10, v) : v, L.meta[k].format);
    ctx.textAlign = 'center';
    for (const v of ticks(x0, x1, st.logx)) { const x = X(v); ctx.beginPath(); ctx.moveTo(x, m.t); ctx.lineTo(x, H - m.b); ctx.stroke(); ctx.fillText(f(v, st.logx, st.x), x, H - m.b + 15); }
    ctx.textAlign = 'right';
    for (const v of ticks(y0, y1, st.logy)) { const y = Y(v); ctx.beginPath(); ctx.moveTo(m.l, y); ctx.lineTo(W - m.r, y); ctx.stroke(); ctx.fillText(f(v, st.logy, st.y), m.l - 6, y + 4); }
    ctx.textAlign = 'center'; ctx.fillStyle = '#c9bea3'; ctx.fillText(app.L(L.meta[st.x]) + (st.logx ? ' (log)' : ''), m.l + (W - m.l - m.r) / 2, H - 4);
    ctx.save(); ctx.translate(12, m.t + (H - m.t - m.b) / 2); ctx.rotate(-Math.PI / 2); ctx.fillText(app.L(L.meta[st.y]) + (st.logy ? ' (log)' : ''), 0, 0); ctx.restore();
    pts = rows.map((r, i) => ({ r, x: X(xs[i]), y: Y(ys[i]) }));
    const rad = rows.length > 1500 ? 2.5 : 4;
    for (const p of pts) if (!sel.has(p.r.id)) { ctx.fillStyle = sel.size ? 'rgba(111,183,160,.25)' : 'rgba(111,183,160,.65)'; ctx.beginPath(); ctx.arc(p.x, p.y, rad, 0, 7); ctx.fill(); }
    for (const p of pts) if (sel.has(p.r.id)) { ctx.fillStyle = '#f2d27e'; ctx.strokeStyle = '#1f3240'; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.arc(p.x, p.y, rad + 1.5, 0, 7); ctx.fill(); ctx.stroke(); }
    // label selected (up to 12)
    ctx.fillStyle = '#efe4c8'; ctx.textAlign = 'left'; ctx.font = '11px "Avenir Next", system-ui, sans-serif';
    pts.filter(p => sel.has(p.r.id)).slice(0, 12).forEach(p => ctx.fillText(p.r.name, p.x + 7, p.y - 5));
    root.querySelector('[data-count]').textContent = (sel.size ? t('selected_n', { n: sel.size }) + ' · ' : '') + `${rows.length} / ${L.rows.length}` + (missing ? (zh() ? `（${missing} 个缺值或 ≤0 未画）` : ` (${missing} missing or ≤0 not plotted)`) : '');

    // interaction: hover + box select
    let start = null;
    const pos = e => { const r = cv.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
    cv.onpointerdown = e => { cv.setPointerCapture(e.pointerId); start = pos(e); };
    cv.onpointermove = e => {
      const [x, y] = pos(e);
      if (start) {
        drawBoxOverlay(ctx, start, [x, y]);
        return;
      }
      let best = null, bd = 64;
      for (const p of pts) { const d = (p.x - x) ** 2 + (p.y - y) ** 2; if (d < bd) { bd = d; best = p; } }
      if (best) app.tooltip(e.clientX, e.clientY, `<b>${esc(best.r.name)}</b><div class="tt-sub">${lab(L, st.x)}: ${app.fmt(best.r[st.x], L.meta[st.x].format)}<br>${lab(L, st.y)}: ${app.fmt(best.r[st.y], L.meta[st.y].format)}</div>`);
      else app.tooltip();
    };
    cv.onpointerleave = () => app.tooltip();
    cv.onpointerup = e => {
      if (!start) return;
      const [x, y] = pos(e);
      if (Math.abs(x - start[0]) + Math.abs(y - start[1]) < 5) {
        let best = null, bd = 100;
        for (const p of pts) { const d = (p.x - x) ** 2 + (p.y - y) ** 2; if (d < bd) { bd = d; best = p; } }
        sel = best ? new Set(sel.has(best.r.id) && sel.size === 1 ? [] : [best.r.id]) : new Set();
      } else {
        const [a, b] = [Math.min(x, start[0]), Math.max(x, start[0])], [c, d] = [Math.min(y, start[1]), Math.max(y, start[1])];
        sel = new Set(pts.filter(p => p.x >= a && p.x <= b && p.y >= c && p.y <= d).map(p => p.r.id));
      }
      start = null;
      push(root);
    };
    let snap = null;
    function drawBoxOverlay(c, a, b) {
      if (!snap) snap = c.getImageData(0, 0, cv.width, cv.height);
      c.putImageData(snap, 0, 0);
      c.strokeStyle = '#f2d27e'; c.setLineDash([4, 3]); c.strokeRect(a[0], a[1], b[0] - a[0], b[1] - a[1]); c.setLineDash([]);
    }
  }
  function niceStep(x) { const p = Math.pow(10, Math.floor(Math.log10(x))); const n = x / p; return (n < 1.5 ? 1 : n < 3.5 ? 2 : n < 7.5 ? 5 : 10) * p; }

  function table(root) {
    const L = LEVELS[st.level];
    const q = st.q.trim().toLowerCase();
    let rows = L.rows.filter(r => !q || (r.name || '').toLowerCase().includes(q));
    rows = rows.slice().sort((a, b) => { const va = a[st.sort], vb = b[st.sort]; if (va === null || va === undefined) return 1; if (vb === null || vb === undefined) return -1; return st.desc ? vb - va : va - vb; });
    if (sel.size) rows = rows.filter(r => sel.has(r.id)).concat(rows.filter(r => !sel.has(r.id)));
    const cols = [...new Set([st.x, st.y, ...L.cols.slice(0, 6)])];
    const box = root.querySelector('[data-tbl]');
    if (!rows.length) { box.innerHTML = `<div class="empty-state">${t('no_rows')}</div>`; return; }
    box.innerHTML = `<table class="data"><thead><tr><th>${t('name')}</th>${cols.map(c => `<th class="n"><button data-sort="${c}">${lab(L, c)}${st.sort === c ? (st.desc ? ' ↓' : ' ↑') : ''}</button></th>`).join('')}</tr></thead>
      <tbody>${rows.slice(0, st.limit).map(r => `<tr data-id="${esc(r.id)}" class="${sel.has(r.id) ? 'sel' : ''}" style="cursor:pointer"><td>${esc(r.name)}</td>${cols.map(c => `<td class="n">${app.fv(r[c], L.meta[c].format, (r.est || []).includes(c))}</td>`).join('')}</tr>`).join('')}</tbody></table>
      ${rows.length > st.limit ? `<div class="row" style="padding:8px"><button class="btn small" data-more>${zh() ? `再显示 200 行（共 ${rows.length}）` : `Show 200 more (${rows.length} total)`}</button></div>` : ''}`;
    box.querySelectorAll('[data-sort]').forEach(b => b.onclick = () => { if (st.sort === b.dataset.sort) st.desc = !st.desc; else { st.sort = b.dataset.sort; st.desc = true; } table(root); });
    box.querySelectorAll('tr[data-id]').forEach(tr => tr.onclick = e => {
      const id = tr.dataset.id;
      if (e.shiftKey || e.metaKey || e.ctrlKey) sel.has(id) ? sel.delete(id) : sel.add(id); else sel = new Set(sel.has(id) && sel.size === 1 ? [] : [id]);
      push(root);
    });
    box.querySelector('[data-more]')?.addEventListener('click', () => { st.limit += 200; table(root); });
  }
}
