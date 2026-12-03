// Draws the shared selection (from explorer, advisors, search, county cards) on the map.
import { locate, key } from '../core/hex.js';

export function register(app) {
  const { map, D } = app;
  // a state's outline along hex edges (cached), so selection matches the board
  const R = D.R, W = R * Math.sqrt(3);
  const DIRS = [0, 1, 2, 3, 4, 5].map(i => locate(W * Math.cos(Math.PI / 3 * i), W * Math.sin(Math.PI / 3 * i), R));
  const outlines = new Map();
  app.stateOutline = abbr => {
    if (outlines.has(abbr)) return outlines.get(abbr);
    const edge = new Path2D(), fill = new Path2D();
    for (const h of D.hexes) {
      if (h.state !== abbr) continue;
      for (let i = 0; i < 6; i++) {
        const a = Math.PI / 180 * (60 * i - 30);
        const x = h.u + R * Math.cos(a), y = h.v + R * Math.sin(a);
        i ? fill.lineTo(x, y) : fill.moveTo(x, y);
      }
      fill.closePath();
      for (let i = 0; i < 6; i++) {
        const n = D.hexByKey.get(key(h.q + DIRS[i][0], h.r + DIRS[i][1]));
        if (n && n.state === abbr) continue;
        // edge i faces neighbour direction i (60*i degrees, y up); corners i and i+1 in y-up become -angles in v-down
        const a0 = Math.PI / 180 * (60 * i - 30), a1 = Math.PI / 180 * (60 * i + 30);
        edge.moveTo(h.u + R * Math.cos(a0), h.v - R * Math.sin(a0));
        edge.lineTo(h.u + R * Math.cos(a1), h.v - R * Math.sin(a1));
      }
    }
    const o = { edge, fill };
    outlines.set(abbr, o);
    return o;
  };
  map.addLayer({ id: 'selection', order: 49,
    draw(ctx, V) {
      const sel = app.state.selection;
      if (!sel) return;
      const t = V.time / 1000;
      if (sel.level === 'states') {
        V.worldTransform(ctx);
        for (const id of sel.ids) {
          const st = D.stateByAbbr.get(id) || D.stateByFips.get(id);
          if (!st) continue;
          const o = app.stateOutline(st.abbr);
          ctx.fillStyle = 'rgba(242,210,126,.16)'; ctx.fill(o.fill);
          ctx.lineJoin = 'round'; ctx.lineCap = 'round';
          ctx.strokeStyle = 'rgba(16,24,30,.7)'; ctx.lineWidth = 6 / V.s; ctx.stroke(o.edge);
          ctx.strokeStyle = '#f6da8a'; ctx.lineWidth = 3 / V.s; ctx.setLineDash([9 / V.s, 5 / V.s]);
          ctx.stroke(o.edge); ctx.setLineDash([]);
        }
      } else if (sel.level === 'counties') {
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
