// Terrain tiles, drawn entirely in code. Coordinates are map metres (u = x, v = -y); `px` = metres per pixel.
// Every hex is one crisp tile: a base colour from its terrain and feature, hill shading from neighbour
// elevations (light from the north-west), then glyphs (trees, fields, hills, peaks, houses, reeds, dunes).
import { rng } from '../core/hex.js';

export const TERRAIN = { grassland: '#6f9a3c', plains: '#b9a456', desert: '#d6b479', snow: '#e8eef0' };
const FEATURE_TINT = { forest: ['#3e6c2c', 0.62], wetland: ['#55806a', 0.5], farm: ['#c2ad4b', 0.42], suburb: ['#aa9f86', 0.45] };
// sea and lakes, deepest to shallowest; neighbouring land is muted so the U.S. reads first
export const SEA = { deep: '#10304a', ocean: '#174366', coast: '#2a6890', lake: '#3a81ad' };
export const VOID = '#0b1620';
export const FOREIGN = '#7d7a63', FOREIGN_MTN = '#8b857a';
export const OCEAN = SEA.ocean, OCEAN_DEEP = SEA.deep, LAKE = SEA.lake, RIVER = '#3f86b0';
export const COAST_INK = '#0f1f2a';

function mix(a, b, t) {
  const pa = parseInt(a.slice(1, 7), 16), pb = parseInt(b.slice(1, 7), 16);
  const r = ((pa >> 16) & 255) * (1 - t) + ((pb >> 16) & 255) * t;
  const g = ((pa >> 8) & 255) * (1 - t) + ((pb >> 8) & 255) * t;
  const bl = (pa & 255) * (1 - t) + (pb & 255) * t;
  return '#' + ((1 << 24) | (Math.round(r) << 16) | (Math.round(g) << 8) | Math.round(bl)).toString(16).slice(1);
}
export function shade(c, k) { return k < 0 ? mix(c, '#000000', -k) : mix(c, '#ffffff', k); }
export { mix };

export function hexColor(h) {
  if (h.board) {
    if (h.kind !== 'foreign') return SEA[h.kind] || SEA.ocean;
    let c = h.relief_class === 'mountains' ? FOREIGN_MTN : FOREIGN;
    if (h.snowcap) c = mix(c, '#dfe4e4', 0.35);
    return shade(c, (h.shade || 0) * 0.45);
  }
  let c = TERRAIN[h.terrain] || TERRAIN.plains;
  const ft = h.feature && FEATURE_TINT[h.feature];
  if (ft) c = mix(c, ft[0], ft[1]);
  if (h.relief_class === 'hills') c = mix(c, '#7d6f4e', 0.12);
  if (h.relief_class === 'mountains') c = mix(c, '#8f877a', 0.5);
  if (h.snowcap) c = mix(c, '#eef3f4', 0.3);
  return shade(c, h.shade || 0);
}

function hexPath(ctx, x, y, R) {
  ctx.beginPath();
  for (let i = 0; i < 6; i++) {
    const a = Math.PI / 180 * (60 * i - 30);
    const px = x + R * Math.cos(a), py = y + R * Math.sin(a);
    i ? ctx.lineTo(px, py) : ctx.moveTo(px, py);
  }
  ctx.closePath();
}
export function addHex(p, x, y, R) {
  for (let i = 0; i < 6; i++) {
    const a = Math.PI / 180 * (60 * i - 30);
    i ? p.lineTo(x + R * Math.cos(a), y + R * Math.sin(a)) : p.moveTo(x + R * Math.cos(a), y + R * Math.sin(a));
  }
  p.closePath();
}

// Pass 1: the tile itself (slightly oversized so neighbouring tiles leave no seams).
export function paintBase(ctx, h, R, px) {
  ctx.fillStyle = hexColor(h);
  hexPath(ctx, h.u, h.v, R + px * 0.7);
  ctx.fill();
}

// Pass 2: texture inside the tile: a soft bevel (lit north-west rim, shaded south-east rim) and a few dabs.
export function paintWash(ctx, h, R, px) {
  const Rpx = R / px;
  if (Rpx < 6) return;
  const c = hexColor(h);
  const g = ctx.createLinearGradient(h.u - R * 0.6, h.v - R * 0.8, h.u + R * 0.6, h.v + R * 0.8);
  g.addColorStop(0, shade(c, 0.1) + '80'); g.addColorStop(0.45, c + '00'); g.addColorStop(1, shade(c, -0.14) + '70');
  ctx.fillStyle = g;
  hexPath(ctx, h.u, h.v, R); ctx.fill();
  if (Rpx > 14 && !h.board) {
    const rand = rng(h.q, h.r, 1);
    for (let i = 0; i < 6; i++) {
      const a = rand() * Math.PI * 2, d = rand() * R * 0.7, rr = R * (0.12 + rand() * 0.22);
      ctx.fillStyle = shade(c, rand() < 0.5 ? -0.08 : 0.07) + '40';
      ctx.beginPath(); ctx.ellipse(h.u + Math.cos(a) * d, h.v + Math.sin(a) * d, rr, rr * (0.45 + rand() * 0.4), rand() * 3, 0, Math.PI * 2); ctx.fill();
    }
  }
}

// Sea texture: small swell marks on open water, nothing on shallow coast so coastlines stay clean.
export function paintWater(ctx, h, R, px) {
  const Rpx = R / px;
  if (Rpx < 9 || h.kind === 'coast' || h.kind === 'lake') return;
  const rand = rng(h.q, h.r, 7);
  ctx.strokeStyle = h.kind === 'deep' ? '#ffffff12' : '#ffffff18';
  ctx.lineWidth = Math.max(px, R * 0.018); ctx.lineCap = 'round';
  ctx.beginPath();
  for (let i = 0; i < 2; i++) {
    const x = h.u + (rand() - 0.5) * R * 1.0, y = h.v + (rand() - 0.5) * R * 0.9, w = R * (0.14 + rand() * 0.1);
    ctx.moveTo(x - w, y); ctx.quadraticCurveTo(x - w / 2, y - w * 0.35, x, y); ctx.quadraticCurveTo(x + w / 2, y - w * 0.35, x + w, y);
  }
  ctx.stroke();
}

// Pass 3: glyphs. Neighbouring land only gets relief, drawn faintly.
export function paintDetail(ctx, h, R, px) {
  const Rpx = R / px;
  if (Rpx < 5) return;
  const rand = rng(h.q, h.r, 2);
  const dens = Math.min(1, (Rpx - 5) / 40);
  const lw = px;
  const spots = (n, spread = 0.72) => {
    const out = [];
    for (let i = 0; i < n; i++) {
      const a = rand() * Math.PI * 2, d = Math.sqrt(rand()) * R * spread;
      out.push([h.u + Math.cos(a) * d, h.v + Math.sin(a) * d * 0.88]);
    }
    return out.sort((a, b) => a[1] - b[1]);
  };
  const base = hexColor(h);
  if (h.board) {
    if (h.kind !== 'foreign') return;
    ctx.globalAlpha = 0.55;
    if (h.relief_class === 'hills') for (const [x, y] of spots(2 + Math.round(dens * 2), 0.55)) hill(ctx, x, y, R * 0.22, base, lw);
    if (h.relief_class === 'mountains') for (const [x, y] of spots(2 + Math.round(dens * 3), 0.55)) mountain(ctx, x, y + R * 0.15, R * (0.26 + rand() * 0.12), !!h.snowcap, rand, lw);
    ctx.globalAlpha = 1;
    return;
  }
  switch (h.feature) {
    case 'farm': {
      // a patchwork of fields, aligned to one tilt per hex
      const ang = (rand() - 0.5) * 0.5, cell = R * (Rpx > 30 ? 0.22 : 0.3);
      ctx.save(); ctx.translate(h.u, h.v); ctx.rotate(ang);
      for (let gx = -R; gx < R; gx += cell) for (let gy = -R; gy < R; gy += cell) {
        if (Math.hypot(gx + cell / 2, gy + cell / 2) > R * 0.8 || rand() < 0.25) continue;
        const pick = rand();
        ctx.fillStyle = pick < 0.4 ? '#cdb556' : pick < 0.7 ? '#9aac4c' : pick < 0.85 ? '#b08a48' : '#d9c66c';
        ctx.fillRect(gx + cell * 0.06, gy + cell * 0.06, cell * 0.88, cell * 0.88);
        if (Rpx > 22) {
          ctx.strokeStyle = '#00000020'; ctx.lineWidth = lw * 0.8; ctx.beginPath();
          for (let k = gx + cell * 0.25; k < gx + cell * 0.9; k += cell * 0.22) { ctx.moveTo(k, gy + cell * 0.1); ctx.lineTo(k, gy + cell * 0.9); }
          ctx.stroke();
        }
      }
      ctx.restore();
      break;
    }
    case 'forest': {
      const n = 6 + Math.round(dens * 26);
      const conifer = h.terrain === 'snow' || h.relief_class === 'mountains' || (h.elev || 0) > 1500;
      for (const [x, y] of spots(n, 0.74)) tree(ctx, x, y, R * (0.12 + rand() * 0.05), conifer || rand() < 0.25, rand, lw);
      break;
    }
    case 'wetland': {
      const n = 3 + Math.round(dens * 9);
      ctx.lineCap = 'round';
      for (const [x, y] of spots(n)) {
        const w = R * (0.1 + rand() * 0.1);
        ctx.fillStyle = '#5f9cb5aa';
        ctx.beginPath(); ctx.ellipse(x, y, w, w * 0.32, 0, 0, Math.PI * 2); ctx.fill();
        if (Rpx > 14) {
          ctx.strokeStyle = '#3a5a32'; ctx.lineWidth = Math.max(lw * 0.8, R * 0.012);
          ctx.beginPath();
          for (let k = -1; k <= 1; k++) { ctx.moveTo(x + k * w * 0.45, y - R * 0.01); ctx.lineTo(x + k * w * 0.6, y - R * 0.13); }
          ctx.stroke();
        }
      }
      break;
    }
    case 'suburb': {
      const n = 5 + Math.round(dens * 16);
      for (const [x, y] of spots(n, 0.7)) {
        const s = R * (0.045 + rand() * 0.03);
        ctx.fillStyle = '#ebe0c8'; ctx.fillRect(x - s, y - s * 0.6, s * 2, s * 1.4);
        ctx.fillStyle = rand() < 0.5 ? '#a4553e' : '#5f6470';
        ctx.beginPath(); ctx.moveTo(x - s * 1.2, y - s * 0.55); ctx.lineTo(x, y - s * 1.45); ctx.lineTo(x + s * 1.2, y - s * 0.55); ctx.fill();
      }
      break;
    }
  }
  if (h.terrain === 'desert' && !h.feature && h.relief_class !== 'mountains') {
    ctx.strokeStyle = shade(base, -0.18); ctx.lineWidth = Math.max(lw, R * 0.022); ctx.lineCap = 'round';
    for (const [x, y] of spots(3 + Math.round(dens * 4), 0.6)) {
      const w = R * (0.16 + rand() * 0.12);
      ctx.beginPath(); ctx.moveTo(x - w, y); ctx.quadraticCurveTo(x, y - w * 0.55, x + w, y); ctx.stroke();
    }
    if (Rpx > 16) {
      ctx.fillStyle = '#6f8a4a';
      for (const [x, y] of spots(3, 0.65)) { ctx.beginPath(); ctx.arc(x, y, R * 0.025, 0, 7); ctx.fill(); }
    }
  }
  if (h.terrain === 'plains' && !h.feature && h.relief_class === 'flat' && Rpx > 12) {
    ctx.strokeStyle = shade(base, -0.2) + '99'; ctx.lineWidth = lw; ctx.beginPath();
    for (const [x, y] of spots(6 + Math.round(dens * 8), 0.72)) { ctx.moveTo(x - R * 0.03, y); ctx.lineTo(x, y - R * 0.07); ctx.lineTo(x + R * 0.03, y); }
    ctx.stroke();
  }
  if (h.relief_class === 'hills') {
    for (const [x, y] of spots(2 + Math.round(dens * 3), 0.58)) hill(ctx, x, y, R * (0.2 + rand() * 0.08), base, lw);
  } else if (h.relief_class === 'mountains') {
    const n = 2 + Math.round(dens * 4);
    for (const [x, y] of spots(n, 0.56)) mountain(ctx, x, y + R * 0.15, R * (0.28 + rand() * 0.16), !!h.snowcap || h.terrain === 'snow', rand, lw);
  }
}

export function tree(ctx, x, y, s, conifer, rand, lw) {
  ctx.fillStyle = '#00000038';
  ctx.beginPath(); ctx.ellipse(x + s * 0.25, y + s * 0.12, s * 0.6, s * 0.2, 0, 0, 7); ctx.fill();
  if (conifer) {
    ctx.fillStyle = rand() < 0.5 ? '#244a2e' : '#2c5530';
    ctx.beginPath(); ctx.moveTo(x, y - s * 1.7); ctx.lineTo(x + s * 0.62, y); ctx.lineTo(x - s * 0.62, y); ctx.fill();
    ctx.fillStyle = '#ffffff1c';
    ctx.beginPath(); ctx.moveTo(x, y - s * 1.7); ctx.lineTo(x - s * 0.62, y); ctx.lineTo(x - s * 0.1, y); ctx.fill();
  } else {
    ctx.fillStyle = '#4a3a2a'; ctx.fillRect(x - s * 0.08, y - s * 0.4, s * 0.16, s * 0.45);
    ctx.fillStyle = rand() < 0.5 ? '#3f6e2c' : '#4f7f34';
    ctx.beginPath(); ctx.arc(x, y - s * 0.78, s * 0.58, 0, 7); ctx.fill();
    ctx.fillStyle = '#ffffff22';
    ctx.beginPath(); ctx.arc(x - s * 0.2, y - s * 0.95, s * 0.24, 0, 7); ctx.fill();
  }
}

export function hill(ctx, x, y, w, base, lw) {
  ctx.fillStyle = shade(base, 0.1);
  ctx.beginPath(); ctx.moveTo(x - w, y); ctx.quadraticCurveTo(x - w * 0.2, y - w * 0.95, x + w, y); ctx.closePath(); ctx.fill();
  ctx.fillStyle = shade(base, -0.18);
  ctx.beginPath(); ctx.moveTo(x - w * 0.05, y - w * 0.45); ctx.quadraticCurveTo(x + w * 0.45, y - w * 0.3, x + w, y); ctx.lineTo(x, y); ctx.closePath(); ctx.fill();
}

export function mountain(ctx, x, y, s, snow, rand, lw) {
  const top = y - s * (1.05 + rand() * 0.25), lean = (rand() - 0.5) * s * 0.3;
  const L = x - s * 0.85, Rr = x + s * 0.85;
  ctx.fillStyle = '#00000038';
  ctx.beginPath(); ctx.ellipse(x + s * 0.2, y, s * 0.9, s * 0.16, 0, 0, 7); ctx.fill();
  ctx.fillStyle = '#a2978a';
  ctx.beginPath(); ctx.moveTo(L, y); ctx.lineTo(x + lean, top); ctx.lineTo(Rr, y); ctx.closePath(); ctx.fill();
  ctx.fillStyle = '#665d53';
  ctx.beginPath(); ctx.moveTo(x + lean, top); ctx.lineTo(Rr, y); ctx.lineTo(x + lean * 0.3 + s * 0.1, y); ctx.closePath(); ctx.fill();
  if (snow) {
    const k = 0.4;
    ctx.fillStyle = '#f6f9fa';
    ctx.beginPath();
    ctx.moveTo(x + lean, top);
    ctx.lineTo(x + lean + (L - x - lean) * k, top + (y - top) * k);
    ctx.lineTo(x + lean - s * 0.05, top + (y - top) * k * 0.75);
    ctx.lineTo(x + lean + s * 0.08, top + (y - top) * k * 1.05);
    ctx.lineTo(x + lean + (Rr - x - lean) * k, top + (y - top) * k);
    ctx.closePath(); ctx.fill();
  }
}

export function paintGridLine(ctx, h, R, px) {
  hexPath(ctx, h.u, h.v, R);
  ctx.stroke();
}

export { hexPath };
