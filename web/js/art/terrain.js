// Painterly terrain, drawn entirely in code. Coordinates are map metres (u = x, v = -y); `px` = metres per pixel.
import { rng } from '../core/hex.js';

export const TERRAIN = {
  grassland: '#7d9f4c', plains: '#b7a35c', desert: '#d9c088', tundra: '#97a08a', snow: '#e6ecee',
};
export const OCEAN = '#1e3a4d', OCEAN_DEEP = '#172f40', SHOAL = '#2f5a6b', COAST = '#d8cfae';
export const NEIGHBOR_LAND = '#5b6656';
export const LAKE = '#2d5a70', RIVER = '#3f7590';

const FEATURE_TINT = { forest: '#4c7038', wetland: '#6b876a', farm: '#b9ae62', suburb: '#a89f86' };

function mix(a, b, t) {
  const pa = parseInt(a.slice(1), 16), pb = parseInt(b.slice(1), 16);
  const r = ((pa >> 16) & 255) * (1 - t) + ((pb >> 16) & 255) * t;
  const g = ((pa >> 8) & 255) * (1 - t) + ((pb >> 8) & 255) * t;
  const bl = (pa & 255) * (1 - t) + (pb & 255) * t;
  return '#' + ((1 << 24) | (Math.round(r) << 16) | (Math.round(g) << 8) | Math.round(bl)).toString(16).slice(1);
}
export function shade(c, k) { return k < 0 ? mix(c, '#000000', -k) : mix(c, '#ffffff', k); }

export function hexColor(h) {
  let c = TERRAIN[h.terrain] || TERRAIN.plains;
  if (h.feature && FEATURE_TINT[h.feature]) c = mix(c, FEATURE_TINT[h.feature], h.feature === 'forest' ? 0.55 : 0.35);
  if (h.relief_class === 'hills') c = shade(c, -0.08);
  if (h.relief_class === 'mountains') c = mix(c, '#8b8174', 0.45);
  if (h.snowcap) c = mix(c, '#eef3f4', 0.35);
  return c;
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

// Pass 1: base wash (all hexes first so washes bleed into neighbours).
export function paintBase(ctx, h, R, px) {
  const c = hexColor(h);
  ctx.fillStyle = c;
  hexPath(ctx, h.u, h.v, R + px * 0.8);
  ctx.fill();
}
export function paintWash(ctx, h, R, px) {
  const Rpx = R / px;
  const rand = rng(h.q, h.r, 1);
  const c = hexColor(h);
  if (Rpx > 3) {
    const g = ctx.createRadialGradient(h.u, h.v, R * 0.2, h.u, h.v, R * 1.25);
    g.addColorStop(0, c + 'cc'); g.addColorStop(1, c + '00');
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(h.u, h.v, R * 1.25, 0, Math.PI * 2); ctx.fill();
  }
  if (Rpx > 6) {
    // painterly blotches: low-alpha light/dark dabs
    const n = Rpx > 40 ? 9 : 5;
    for (let i = 0; i < n; i++) {
      const a = rand() * Math.PI * 2, d = rand() * R * 0.8, rr = R * (0.18 + rand() * 0.3);
      ctx.fillStyle = shade(c, rand() < 0.5 ? -0.12 : 0.1) + '30';
      ctx.beginPath(); ctx.ellipse(h.u + Math.cos(a) * d, h.v + Math.sin(a) * d, rr, rr * (0.5 + rand() * 0.4), rand() * 3, 0, Math.PI * 2); ctx.fill();
    }
  }
}

// Pass 2: features and relief glyphs.
export function paintDetail(ctx, h, R, px) {
  const Rpx = R / px;
  if (Rpx < 5) return;
  const rand = rng(h.q, h.r, 2);
  const dens = Math.min(1, (Rpx - 5) / 40);
  const lw = px;
  const spots = (n, spread = 0.78) => {
    const out = [];
    for (let i = 0; i < n; i++) {
      const a = rand() * Math.PI * 2, d = Math.sqrt(rand()) * R * spread;
      out.push([h.u + Math.cos(a) * d, h.v + Math.sin(a) * d * 0.9]);
    }
    return out.sort((a, b) => a[1] - b[1]);
  };
  const base = hexColor(h);
  switch (h.feature) {
    case 'farm': {
      const n = 3 + Math.round(dens * 6);
      for (const [x, y] of spots(n, 0.7)) {
        const w = R * (0.22 + rand() * 0.15), ht = w * (0.45 + rand() * 0.3), ang = (rand() - 0.5) * 0.9;
        ctx.save(); ctx.translate(x, y); ctx.rotate(ang);
        ctx.fillStyle = rand() < 0.5 ? '#c9b25a' : '#93a64e';
        ctx.fillRect(-w / 2, -ht / 2, w, ht);
        if (Rpx > 18) {
          ctx.strokeStyle = '#00000022'; ctx.lineWidth = lw * 0.8; ctx.beginPath();
          for (let k = -w / 2 + w / 6; k < w / 2; k += w / 6) { ctx.moveTo(k, -ht / 2); ctx.lineTo(k, ht / 2); }
          ctx.stroke();
        }
        ctx.restore();
      }
      break;
    }
    case 'forest': {
      const n = 4 + Math.round(dens * 26);
      const conifer = h.terrain === 'tundra' || h.terrain === 'snow' || h.region === 'ak' || h.relief_class === 'mountains';
      for (const [x, y] of spots(n)) tree(ctx, x, y, R * (0.13 + rand() * 0.06), conifer || rand() < 0.3, rand, lw);
      break;
    }
    case 'wetland': {
      const n = 3 + Math.round(dens * 10);
      ctx.lineCap = 'round';
      for (const [x, y] of spots(n)) {
        const w = R * (0.1 + rand() * 0.1);
        ctx.strokeStyle = '#5f97ad'; ctx.lineWidth = Math.max(lw, R * 0.025);
        ctx.beginPath(); ctx.moveTo(x - w, y); ctx.lineTo(x + w, y); ctx.stroke();
        if (Rpx > 14) {
          ctx.strokeStyle = '#3f5f35'; ctx.lineWidth = Math.max(lw * 0.8, R * 0.012);
          ctx.beginPath();
          for (let k = -1; k <= 1; k++) { ctx.moveTo(x + k * w * 0.4, y - R * 0.01); ctx.lineTo(x + k * w * 0.55, y - R * 0.12); }
          ctx.stroke();
        }
      }
      break;
    }
    case 'suburb': {
      const n = 4 + Math.round(dens * 14);
      for (const [x, y] of spots(n, 0.7)) {
        const s = R * (0.05 + rand() * 0.035);
        ctx.fillStyle = '#e4d8c0'; ctx.fillRect(x - s, y - s * 0.6, s * 2, s * 1.4);
        ctx.fillStyle = rand() < 0.5 ? '#9d5a44' : '#6c6a70';
        ctx.beginPath(); ctx.moveTo(x - s * 1.2, y - s * 0.55); ctx.lineTo(x, y - s * 1.45); ctx.lineTo(x + s * 1.2, y - s * 0.55); ctx.fill();
      }
      break;
    }
  }
  if (h.terrain === 'desert' && !h.feature && h.relief_class !== 'mountains') {
    ctx.strokeStyle = shade(base, -0.16); ctx.lineWidth = Math.max(lw, R * 0.02);
    for (const [x, y] of spots(2 + Math.round(dens * 4), 0.6)) {
      const w = R * (0.16 + rand() * 0.12);
      ctx.beginPath(); ctx.moveTo(x - w, y); ctx.quadraticCurveTo(x, y - w * 0.55, x + w, y); ctx.stroke();
    }
  }
  if (h.terrain === 'tundra' && Rpx > 10) {
    ctx.fillStyle = '#ffffff40';
    for (const [x, y] of spots(6 + Math.round(dens * 14))) { ctx.beginPath(); ctx.arc(x, y, R * 0.02, 0, 7); ctx.fill(); }
  }
  if (h.relief_class === 'hills') {
    for (const [x, y] of spots(2 + Math.round(dens * 3), 0.6)) hill(ctx, x, y, R * (0.2 + rand() * 0.08), base, lw);
  } else if (h.relief_class === 'mountains') {
    const n = 2 + Math.round(dens * 4);
    for (const [x, y] of spots(n, 0.58)) mountain(ctx, x, y + R * 0.15, R * (0.28 + rand() * 0.16), !!h.snowcap || h.terrain === 'snow', rand, lw);
  }
}

export function tree(ctx, x, y, s, conifer, rand, lw) {
  ctx.fillStyle = '#00000030';
  ctx.beginPath(); ctx.ellipse(x + s * 0.25, y + s * 0.15, s * 0.6, s * 0.22, 0, 0, 7); ctx.fill();
  if (conifer) {
    ctx.fillStyle = rand() < 0.5 ? '#2f5a3a' : '#355f33';
    ctx.beginPath(); ctx.moveTo(x, y - s * 1.6); ctx.lineTo(x + s * 0.6, y); ctx.lineTo(x - s * 0.6, y); ctx.fill();
    ctx.fillStyle = '#ffffff18';
    ctx.beginPath(); ctx.moveTo(x, y - s * 1.6); ctx.lineTo(x - s * 0.6, y); ctx.lineTo(x - s * 0.1, y); ctx.fill();
  } else {
    ctx.fillStyle = '#5b4632'; ctx.fillRect(x - s * 0.08, y - s * 0.4, s * 0.16, s * 0.45);
    ctx.fillStyle = rand() < 0.5 ? '#4f7a36' : '#5f8a3c';
    ctx.beginPath(); ctx.arc(x, y - s * 0.75, s * 0.55, 0, 7); ctx.fill();
    ctx.fillStyle = '#ffffff20';
    ctx.beginPath(); ctx.arc(x - s * 0.18, y - s * 0.9, s * 0.25, 0, 7); ctx.fill();
  }
}

export function hill(ctx, x, y, w, base, lw) {
  ctx.fillStyle = shade(base, 0.08);
  ctx.beginPath(); ctx.moveTo(x - w, y); ctx.quadraticCurveTo(x - w * 0.2, y - w * 0.9, x + w, y); ctx.closePath(); ctx.fill();
  ctx.fillStyle = shade(base, -0.14);
  ctx.beginPath(); ctx.moveTo(x - w * 0.05, y - w * 0.43); ctx.quadraticCurveTo(x + w * 0.45, y - w * 0.3, x + w, y); ctx.lineTo(x, y); ctx.closePath(); ctx.fill();
}

export function mountain(ctx, x, y, s, snow, rand, lw) {
  const top = y - s * (1.0 + rand() * 0.25), lean = (rand() - 0.5) * s * 0.3;
  const L = x - s * 0.85, Rr = x + s * 0.85;
  ctx.fillStyle = '#00000030';
  ctx.beginPath(); ctx.ellipse(x + s * 0.2, y, s * 0.9, s * 0.16, 0, 0, 7); ctx.fill();
  ctx.fillStyle = '#9a8f80';
  ctx.beginPath(); ctx.moveTo(L, y); ctx.lineTo(x + lean, top); ctx.lineTo(Rr, y); ctx.closePath(); ctx.fill();
  ctx.fillStyle = '#6a6156';
  ctx.beginPath(); ctx.moveTo(x + lean, top); ctx.lineTo(Rr, y); ctx.lineTo(x + lean * 0.3 + s * 0.1, y); ctx.closePath(); ctx.fill();
  if (snow) {
    const k = 0.38;
    ctx.fillStyle = '#f4f7f8';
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
