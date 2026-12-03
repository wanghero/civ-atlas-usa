// Draws the shared selection (from explorer, advisors, search, county cards) on the map.
export function register(app) {
  const { map, D } = app;
  map.addLayer({ id: 'selection', order: 60,
    draw(ctx, V) {
      const sel = app.state.selection;
      if (!sel) return;
      const t = V.time / 1000;
      if (sel.level === 'counties' || sel.level === 'states') {
        V.worldTransform(ctx);
        const coll = sel.level === 'counties' ? D.countyByFips : D.stateByAbbr;
        ctx.fillStyle = 'rgba(212,166,74,.28)';
        ctx.strokeStyle = '#f2d27e'; ctx.lineWidth = 2 / V.s; ctx.lineJoin = 'round';
        for (const id of sel.ids) {
          const o = coll.get(id) || (sel.level === 'states' ? D.stateByFips.get(id) : null);
          if (!o || !o.path) continue;
          if (sel.level === 'counties') ctx.fill(o.path);
          ctx.stroke(o.path);
        }
      } else if (sel.level === 'cities') {
        ctx.lineWidth = 2;
        for (const id of sel.ids) {
          const c = D.cityById.get(id);
          if (!c) continue;
          const [x, y] = V.S(c.u, c.v);
          if (x < -40 || y < -40 || x > V.W + 40 || y > V.H + 40) continue;
          const r = Math.max(9, Math.min(40, V.Rpx * 1.2 * Math.sqrt(c.tier)));
          ctx.strokeStyle = '#f2d27e';
          ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.stroke();
          ctx.strokeStyle = 'rgba(242,210,126,.35)'; ctx.beginPath(); ctx.arc(x, y, r + 4, 0, Math.PI * 2); ctx.stroke();
        }
      }
    } });
}
