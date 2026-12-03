// Trade routes: the largest FAF5 metro-to-metro freight flows as caravan arcs.
export function register(app) {
  const { map, D, t, esc } = app;
  const zh = () => app.getLang() === 'zh';
  const routes = D.trade.routes.map(r => ({ ...r, a: [r.from.x, -r.from.y], b: [r.to.x, -r.to.y] }));
  const maxK = Math.max(...routes.map(r => r.ktons));
  let focus = null, drawn = [];
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

  function ctrl(a, b) {
    const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2, dx = b[0] - a[0], dy = b[1] - a[1];
    const L = Math.hypot(dx, dy) || 1;
    let px = -dy / L, py = dx / L;
    if (py > 0) { px = -px; py = -py; }
    const bend = L * 0.2 + 25000;
    return [mx + px * bend, my + py * bend];
  }
  const qpt = (a, c, b, k) => [(1 - k) * (1 - k) * a[0] + 2 * (1 - k) * k * c[0] + k * k * b[0], (1 - k) * (1 - k) * a[1] + 2 * (1 - k) * k * c[1] + k * k * b[1]];

  const layer = map.addLayer({ id: 'trade', toggle: true, defaultOn: false, label: 'layer_trade', order: 45, draw(ctx, V) {
    const time = V.time / 1000;
    const out = [];
    for (const r of routes) {
      const A = V.S(...r.a), B = V.S(...r.b), C = V.S(...ctrl(r.a, r.b));
      const w = 2 + 7 * Math.sqrt(r.ktons / maxK);
      const hi = focus === r.rank;
      ctx.strokeStyle = '#16242f99'; ctx.lineWidth = w + 3; ctx.beginPath(); ctx.moveTo(...A); ctx.quadraticCurveTo(...C, ...B); ctx.stroke();
      ctx.strokeStyle = hi ? 'rgba(242,210,126,.98)' : 'rgba(239,228,200,.85)';
      ctx.lineWidth = w + (hi ? 1.5 : 0); ctx.lineCap = 'round';
      ctx.setLineDash([w * 1.6, w * 1.4]);
      ctx.beginPath(); ctx.moveTo(...A); ctx.quadraticCurveTo(...C, ...B); ctx.stroke();
      ctx.setLineDash([]);
      // caravans: direction weighted by flow each way
      const n = Math.max(1, Math.round(4 * r.ktons / maxK + 1));
      for (let i = 0; i < n; i++) {
        const back = i % 2 === 1 && r.ktons_ba > r.ktons_ab * 0.3;
        let k = reduce ? (i + 0.5) / n : ((time * 0.08 * (1 + 0.2 * (r.rank % 3)) + i / n) % 1);
        if (back) k = 1 - k;
        const [x, y] = qpt(A, C, B, k);
        ctx.fillStyle = '#16242f'; ctx.beginPath(); ctx.arc(x, y, w * 0.55 + 2.5, 0, 7); ctx.fill();
        ctx.fillStyle = back ? '#6fb7a0' : '#d4a64a'; ctx.beginPath(); ctx.arc(x, y, w * 0.55 + 1.2, 0, 7); ctx.fill();
      }
      out.push({ r, A, B, C, w });
    }
    if (!V.offscreen) drawn = out;
  } });
  map.on('layers', () => map.animate('trade', layer.on && !reduce));

  app.addHit({ priority: 60, test(x, y) {
    if (!layer.on) return null;
    for (const d of drawn) {
      for (let k = 0; k <= 1; k += 0.04) {
        const [px, py] = qpt(d.A, d.C, d.B, k);
        if (Math.hypot(px - x, py - y) < d.w / 2 + 5) return {
          tip: () => `<b>${esc(d.r.from.city_name)} ↔ ${esc(d.r.to.city_name)}</b><div class="tt-sub">${app.fmt(d.r.ktons, 'int')} ${t('trade_unit', { y: D.trade.year })}</div>`,
          activate: () => app.go('trade', String(d.r.rank)),
        };
      }
    }
    return null;
  } });

  app.tradeListHTML = (sel) => `<div class="tbl-wrap"><table class="data"><thead><tr><th>#</th><th>${zh() ? '路线' : 'Route'}</th><th class="n">${zh() ? '千短吨' : 'kt'}</th><th class="n">${zh() ? '百万美元(2017)' : '$M (2017)'}</th></tr></thead><tbody>${
    routes.map(r => `<tr data-rank="${r.rank}" class="${sel == r.rank ? 'sel' : ''}" style="cursor:pointer"><td>${r.rank}</td><td>${esc(r.from.city_name)} ↔ ${esc(r.to.city_name)}</td><td class="n">${app.fmt(r.ktons, 'int', { full: true })}</td><td class="n">${app.fmt(r.musd, 'int', { full: true })}</td></tr>`).join('')}</tbody></table></div>`;

  app.route('trade', (rank) => {
    map.setLayer('trade', true); app.replace();
    const r = routes.find(x => String(x.rank) === rank) || routes[0];
    focus = r.rank;
    const rule = D.meta.rules.trade_routes;
    app.drawer.open({ title: `${esc(r.from.city_name)} ↔ ${esc(r.to.city_name)}`, sub: `${t('layer_trade')} #${r.rank} · ${D.trade.year}`, html: `
      <dl class="kv"><dt>${zh() ? '双向货运量' : 'Freight both ways'}</dt><dd>${app.fmt(r.ktons, 'int', { full: true })} ${zh() ? '千短吨' : 'thousand short tons'}</dd>
      <dt>${esc(r.from.city_name)} → ${esc(r.to.city_name)}</dt><dd>${app.fmt(r.ktons_ab, 'int', { full: true })}</dd>
      <dt>${esc(r.to.city_name)} → ${esc(r.from.city_name)}</dt><dd>${app.fmt(r.ktons_ba, 'int', { full: true })}</dd>
      <dt>${zh() ? '货值' : 'Value'}</dt><dd>$${app.fmt(r.musd, 'int', { full: true })}M (2017 USD)</dd></dl>
      <p class="cap">${esc(rule.desc)}</p><p class="cap">${esc(app.L(D.meta.layers.trade, 'caveat'))}</p>${app.cite('faf5', String(D.trade.year))}
      <h3>${zh() ? '全部路线' : 'All routes'}</h3>${app.tradeListHTML(r.rank)}`, onClose: () => { focus = null; map.redraw(); } });
    app.drawer.body().querySelectorAll('tr[data-rank]').forEach(tr => tr.onclick = () => app.go('trade', tr.dataset.rank));
    const pad = 200000;
    app.flyToBox([Math.min(r.a[0], r.b[0]) - pad, Math.min(r.a[1], r.b[1]) - pad * 1.5, Math.max(r.a[0], r.b[0]) + pad, Math.max(r.a[1], r.b[1]) + pad]);
  });
}
