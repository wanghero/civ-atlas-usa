// Every icon is drawn by code here (no image assets). draw*(ctx, x, y, size) work in pixel space.
import { rng } from '../core/hex.js';

export const YIELD_COLOR = { gold: '#e6c25a', food: '#9cc65a', production: '#d98b4a', science: '#6aa8e0', culture: '#c58ad6' };
export const RES_COLOR = {
  coal: '#4b4b4b', gas: '#e39a3b', nuclear: '#9fd36b', hydro: '#4f9ed6', wind: '#bfe3f0', solar: '#f3cf45', oil: '#2e2a26',
  geothermal: '#d36a4a', biomass: '#7aa34a', storage: '#8c7ad6', other: '#9a9a9a', oil_gas: '#2b2622', coal_mine: '#3a3a3a',
  metal_mine: '#b98d5a', stone: '#b7b0a3',
};

function disc(ctx, x, y, r, fill, ring = '#16242f') {
  ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2);
  ctx.fillStyle = fill; ctx.fill();
  ctx.lineWidth = Math.max(1, r * 0.14); ctx.strokeStyle = ring; ctx.stroke();
}

// ---------- yields ----------
export function drawYield(ctx, kind, x, y, s) {
  const r = s / 2;
  ctx.save(); ctx.translate(x, y);
  disc(ctx, 0, 0, r * 0.96, YIELD_COLOR[kind], '#16242f');
  ctx.fillStyle = '#16242f'; ctx.strokeStyle = '#16242f'; ctx.lineWidth = Math.max(1, s * 0.07); ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  const k = r * 0.55;
  ctx.beginPath();
  switch (kind) {
    case 'gold': // stacked coins
      for (let i = 0; i < 3; i++) { ctx.moveTo(-k, k * 0.5 - i * k * 0.45); ctx.lineTo(k, k * 0.5 - i * k * 0.45); }
      ctx.stroke(); ctx.beginPath(); ctx.ellipse(0, -k * 0.55, k, k * 0.35, 0, 0, 7); ctx.stroke();
      break;
    case 'food': // wheat ear
      ctx.moveTo(0, k * 1.1); ctx.lineTo(0, -k * 1.1); ctx.stroke();
      for (let i = 0; i < 3; i++) {
        const yy = -k * 0.6 + i * k * 0.5;
        ctx.beginPath(); ctx.ellipse(-k * 0.32, yy, k * 0.3, k * 0.16, -0.6, 0, 7); ctx.fill();
        ctx.beginPath(); ctx.ellipse(k * 0.32, yy, k * 0.3, k * 0.16, 0.6, 0, 7); ctx.fill();
      }
      break;
    case 'production': // gear
      for (let i = 0; i < 8; i++) {
        const a = i * Math.PI / 4;
        ctx.moveTo(Math.cos(a) * k * 0.7, Math.sin(a) * k * 0.7); ctx.lineTo(Math.cos(a) * k * 1.12, Math.sin(a) * k * 1.12);
      }
      ctx.stroke(); ctx.beginPath(); ctx.arc(0, 0, k * 0.72, 0, 7); ctx.stroke();
      ctx.beginPath(); ctx.arc(0, 0, k * 0.25, 0, 7); ctx.fill();
      break;
    case 'science': // flask
      ctx.moveTo(-k * 0.25, -k); ctx.lineTo(-k * 0.25, -k * 0.2); ctx.lineTo(-k * 0.85, k * 0.85); ctx.lineTo(k * 0.85, k * 0.85);
      ctx.lineTo(k * 0.25, -k * 0.2); ctx.lineTo(k * 0.25, -k); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(-k * 0.55, k * 0.35); ctx.lineTo(k * 0.55, k * 0.35); ctx.lineTo(k * 0.85, k * 0.85); ctx.lineTo(-k * 0.85, k * 0.85); ctx.fill();
      break;
    case 'culture': // theatre arch with note
      ctx.arc(0, k * 0.2, k * 0.85, Math.PI, 0); ctx.moveTo(-k * 0.85, k * 0.2); ctx.lineTo(-k * 0.85, k); ctx.moveTo(k * 0.85, k * 0.2); ctx.lineTo(k * 0.85, k); ctx.stroke();
      ctx.beginPath(); ctx.arc(-k * 0.1, k * 0.55, k * 0.22, 0, 7); ctx.fill();
      ctx.beginPath(); ctx.moveTo(k * 0.1, k * 0.55); ctx.lineTo(k * 0.1, -k * 0.3); ctx.lineTo(k * 0.45, -k * 0.15); ctx.stroke();
      break;
  }
  ctx.restore();
}

// ---------- resources ----------
export function drawResource(ctx, kind, x, y, s) {
  const r = s / 2;
  ctx.save(); ctx.translate(x, y);
  disc(ctx, 0, 0, r, '#efe4c8');
  const c = RES_COLOR[kind] || '#888';
  ctx.fillStyle = c; ctx.strokeStyle = c; ctx.lineWidth = Math.max(1, s * 0.09); ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  const k = r * 0.58;
  ctx.beginPath();
  switch (kind) {
    case 'coal': case 'coal_mine': // lumps
      for (const [a, b, rr] of [[-0.4, 0.3, 0.45], [0.42, 0.25, 0.4], [0, -0.35, 0.45]]) { ctx.moveTo(a * k + rr * k, b * k); ctx.arc(a * k, b * k, rr * k, 0, 7); }
      ctx.fill();
      if (kind === 'coal_mine') { ctx.strokeStyle = '#16242f'; ctx.beginPath(); ctx.moveTo(-k, k); ctx.lineTo(k, -k); ctx.stroke(); }
      break;
    case 'gas': case 'oil': // flame / drop
      ctx.moveTo(0, -k * 1.15); ctx.bezierCurveTo(k * 1.1, -k * 0.1, k * 0.9, k, 0, k); ctx.bezierCurveTo(-k * 0.9, k, -k * 1.1, -k * 0.1, 0, -k * 1.15); ctx.fill();
      break;
    case 'oil_gas': // derrick
      ctx.moveTo(-k * 0.7, k); ctx.lineTo(0, -k * 1.1); ctx.lineTo(k * 0.7, k); ctx.moveTo(-k * 0.45, k * 0.3); ctx.lineTo(k * 0.45, k * 0.3); ctx.moveTo(-k * 0.25, -k * 0.3); ctx.lineTo(k * 0.25, -k * 0.3); ctx.stroke();
      break;
    case 'nuclear': // three-lobed atom (original)
      for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.ellipse(0, 0, k, k * 0.36, i * Math.PI / 3, 0, 7); ctx.stroke(); }
      ctx.beginPath(); ctx.arc(0, 0, k * 0.22, 0, 7); ctx.fill();
      break;
    case 'hydro': // waves under a dam line
      ctx.moveTo(-k, -k * 0.6); ctx.lineTo(k, -k * 0.6); ctx.stroke();
      for (let i = 0; i < 2; i++) { const yy = i * k * 0.6; ctx.beginPath(); ctx.moveTo(-k, yy); ctx.quadraticCurveTo(-k / 2, yy - k * 0.35, 0, yy); ctx.quadraticCurveTo(k / 2, yy + k * 0.35, k, yy); ctx.stroke(); }
      break;
    case 'wind':
      ctx.strokeStyle = '#4c7c92'; ctx.moveTo(0, k * 1.1); ctx.lineTo(0, -k * 0.2); ctx.stroke();
      for (let i = 0; i < 3; i++) { const a = -Math.PI / 2 + i * 2 * Math.PI / 3; ctx.beginPath(); ctx.moveTo(0, -k * 0.2); ctx.lineTo(Math.cos(a) * k, -k * 0.2 + Math.sin(a) * k); ctx.stroke(); }
      break;
    case 'solar':
      ctx.fillStyle = '#d9a800'; ctx.arc(0, 0, k * 0.45, 0, 7); ctx.fill(); ctx.strokeStyle = '#d9a800';
      for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4; ctx.beginPath(); ctx.moveTo(Math.cos(a) * k * 0.7, Math.sin(a) * k * 0.7); ctx.lineTo(Math.cos(a) * k * 1.05, Math.sin(a) * k * 1.05); ctx.stroke(); }
      break;
    case 'geothermal': // steam over ground
      ctx.moveTo(-k, k * 0.7); ctx.lineTo(k, k * 0.7); ctx.stroke();
      for (const dx of [-0.4, 0.15]) { ctx.beginPath(); ctx.moveTo(dx * k, k * 0.5); ctx.bezierCurveTo((dx - 0.4) * k, 0, (dx + 0.4) * k, -k * 0.3, dx * k, -k); ctx.stroke(); }
      break;
    case 'biomass': // leaf
      ctx.moveTo(-k, k); ctx.bezierCurveTo(-k, -k * 0.6, k * 0.3, -k, k, -k); ctx.bezierCurveTo(k, k * 0.2, 0, k, -k, k); ctx.fill();
      break;
    case 'storage': // battery
      ctx.strokeRect(-k * 0.55, -k * 0.85, k * 1.1, k * 1.8); ctx.fillRect(-k * 0.2, -k * 1.1, k * 0.4, k * 0.25); ctx.fillRect(-k * 0.35, 0, k * 0.7, k * 0.75);
      break;
    case 'metal_mine': // pick and ore
      ctx.moveTo(-k, k); ctx.lineTo(k * 0.6, -k * 0.6); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(0, -k); ctx.quadraticCurveTo(k, -k * 0.9, k * 1.05, 0); ctx.stroke();
      break;
    case 'stone': // stacked blocks
      ctx.fillRect(-k, 0, k * 0.95, k * 0.8); ctx.fillRect(k * 0.05, 0, k * 0.95, k * 0.8); ctx.fillRect(-k * 0.5, -k * 0.9, k, k * 0.8);
      break;
    default:
      ctx.arc(0, 0, k * 0.6, 0, 7); ctx.fill();
  }
  ctx.restore();
}

// ---------- improvements ----------
export function drawImprovement(ctx, kind, x, y, s) {
  const r = s / 2, k = r * 0.6;
  ctx.save(); ctx.translate(x, y);
  ctx.fillStyle = '#16242f'; ctx.strokeStyle = '#efe4c8'; ctx.lineWidth = Math.max(1, s * 0.08); ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  ctx.beginPath();
  if (kind === 'fort') { // star-fort outline
    for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? r * 0.62 : r; ctx.lineTo(Math.cos(a) * rr, Math.sin(a) * rr); }
    ctx.closePath(); ctx.fillStyle = '#5b6b4a'; ctx.fill(); ctx.strokeStyle = '#16242f'; ctx.stroke();
    ctx.fillStyle = '#efe4c8'; ctx.fillRect(-k * 0.35, -k * 0.35, k * 0.7, k * 0.7);
  } else {
    ctx.arc(0, 0, r, 0, 7); ctx.fill();
    ctx.beginPath();
    if (kind === 'port') { // anchor
      ctx.arc(0, -k * 0.75, k * 0.22, 0, 7); ctx.moveTo(0, -k * 0.53); ctx.lineTo(0, k); ctx.moveTo(-k * 0.5, -k * 0.2); ctx.lineTo(k * 0.5, -k * 0.2);
      ctx.moveTo(-k * 0.9, k * 0.25); ctx.quadraticCurveTo(-k * 0.6, k, 0, k); ctx.quadraticCurveTo(k * 0.6, k, k * 0.9, k * 0.25);
    } else if (kind === 'airport') { // plane, top view
      ctx.moveTo(0, -k * 1.1); ctx.lineTo(0, k); ctx.moveTo(-k, k * 0.05); ctx.lineTo(0, -k * 0.35); ctx.lineTo(k, k * 0.05); ctx.moveTo(-k * 0.4, k * 0.95); ctx.lineTo(0, k * 0.7); ctx.lineTo(k * 0.4, k * 0.95);
    }
    ctx.stroke();
  }
  ctx.restore();
}

// ---------- wonders ----------
export function drawWonder(ctx, kind, x, y, s) {
  const r = s / 2, k = r * 0.62;
  ctx.save(); ctx.translate(x, y);
  // hexagonal brass medallion
  ctx.beginPath();
  for (let i = 0; i < 6; i++) { const a = Math.PI / 180 * (60 * i - 90); ctx.lineTo(Math.cos(a) * r, Math.sin(a) * r); }
  ctx.closePath(); ctx.fillStyle = '#d4a64a'; ctx.fill(); ctx.lineWidth = Math.max(1.2, s * 0.07); ctx.strokeStyle = '#16242f'; ctx.stroke();
  ctx.fillStyle = '#16242f'; ctx.strokeStyle = '#16242f'; ctx.lineWidth = Math.max(1, s * 0.06);
  ctx.beginPath();
  if (kind === 'park') { // peak + pine
    ctx.moveTo(-k, k * 0.7); ctx.lineTo(-k * 0.15, -k * 0.8); ctx.lineTo(k * 0.4, k * 0.1); ctx.lineTo(k, k * 0.7); ctx.closePath(); ctx.fill();
    ctx.fillStyle = '#d4a64a'; ctx.beginPath(); ctx.moveTo(-k * 0.15, -k * 0.8); ctx.lineTo(-k * 0.4, -k * 0.35); ctx.lineTo(k * 0.05, -k * 0.4); ctx.fill();
  } else if (kind === 'university') { // portico
    ctx.moveTo(-k, -k * 0.35); ctx.lineTo(0, -k); ctx.lineTo(k, -k * 0.35); ctx.closePath(); ctx.fill();
    for (let i = -2; i <= 2; i++) ctx.fillRect(i * k * 0.4 - k * 0.08, -k * 0.25, k * 0.16, k * 0.85);
    ctx.fillRect(-k, k * 0.65, k * 2, k * 0.22);
  } else { // landmark: obelisk with star
    ctx.moveTo(-k * 0.25, k * 0.9); ctx.lineTo(-k * 0.15, -k * 0.6); ctx.lineTo(0, -k * 0.95); ctx.lineTo(k * 0.15, -k * 0.6); ctx.lineTo(k * 0.25, k * 0.9); ctx.closePath(); ctx.fill();
    ctx.fillRect(-k * 0.6, k * 0.8, k * 1.2, k * 0.2);
  }
  ctx.restore();
}

// ---------- districts (small square tiles) ----------
export const DISTRICT_COLOR = {
  campus: '#6aa8e0', commercial_hub: '#e6c25a', industrial_zone: '#d98b4a', harbor: '#4f9ed6', theater_square: '#c58ad6',
  aerodrome: '#a7b4bd', entertainment: '#e57fa0', energy: '#9fd36b', medical: '#e8e3d8', encampment: '#7d8c5a',
};
export function drawDistrict(ctx, type, x, y, s) {
  const r = s / 2, k = r * 0.6;
  ctx.save(); ctx.translate(x, y);
  ctx.beginPath(); ctx.roundRect(-r, -r, s, s, s * 0.22); ctx.fillStyle = DISTRICT_COLOR[type] || '#aaa'; ctx.fill();
  ctx.lineWidth = Math.max(1, s * 0.07); ctx.strokeStyle = '#16242f'; ctx.stroke();
  ctx.fillStyle = '#16242f'; ctx.strokeStyle = '#16242f'; ctx.lineCap = 'round';
  ctx.beginPath();
  switch (type) {
    case 'campus': ctx.moveTo(-k, -k * 0.3); ctx.lineTo(0, -k * 0.8); ctx.lineTo(k, -k * 0.3); ctx.lineTo(0, k * 0.2); ctx.closePath(); ctx.fill(); ctx.beginPath(); ctx.moveTo(k * 0.7, -k * 0.2); ctx.lineTo(k * 0.7, k * 0.6); ctx.stroke(); break;
    case 'commercial_hub': ctx.arc(0, 0, k * 0.75, 0, 7); ctx.stroke(); ctx.font = `600 ${s * 0.5}px serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('$', 0, k * 0.08); break;
    case 'industrial_zone': ctx.moveTo(-k, k); ctx.lineTo(-k, -k * 0.2); ctx.lineTo(-k * 0.3, k * 0.2); ctx.lineTo(-k * 0.3, -k * 0.2); ctx.lineTo(k * 0.4, k * 0.2); ctx.lineTo(k * 0.4, -k); ctx.lineTo(k, -k); ctx.lineTo(k, k); ctx.closePath(); ctx.fill(); break;
    case 'harbor': ctx.moveTo(-k, k * 0.2); ctx.lineTo(k, k * 0.2); ctx.lineTo(k * 0.6, k * 0.8); ctx.lineTo(-k * 0.6, k * 0.8); ctx.closePath(); ctx.fill(); ctx.fillRect(-k * 0.05, -k, k * 0.1, k * 1.2); ctx.beginPath(); ctx.moveTo(k * 0.05, -k); ctx.lineTo(k * 0.7, 0); ctx.lineTo(k * 0.05, 0); ctx.fill(); break;
    case 'theater_square': ctx.arc(0, -k * 0.1, k * 0.7, 0, Math.PI); ctx.closePath(); ctx.fill(); ctx.fillRect(-k * 0.7, -k * 0.75, k * 1.4, k * 0.25); break;
    case 'aerodrome': ctx.lineWidth = s * 0.09; ctx.moveTo(-k, k * 0.6); ctx.lineTo(k, -k * 0.6); ctx.stroke(); ctx.beginPath(); ctx.moveTo(-k * 0.6, -k * 0.6); ctx.lineTo(k * 0.6, k * 0.6); ctx.stroke(); break;
    case 'entertainment': for (let i = 0; i < 5; i++) { const a = -Math.PI / 2 + i * 4 * Math.PI / 5; ctx.lineTo(Math.cos(a) * k, Math.sin(a) * k); } ctx.closePath(); ctx.fill(); break;
    case 'energy': ctx.moveTo(k * 0.15, -k); ctx.lineTo(-k * 0.55, k * 0.1); ctx.lineTo(0, k * 0.1); ctx.lineTo(-k * 0.15, k); ctx.lineTo(k * 0.55, -k * 0.1); ctx.lineTo(0, -k * 0.1); ctx.closePath(); ctx.fill(); break;
    case 'medical': ctx.fillStyle = '#c0453a'; ctx.fillRect(-k * 0.25, -k * 0.8, k * 0.5, k * 1.6); ctx.fillRect(-k * 0.8, -k * 0.25, k * 1.6, k * 0.5); break;
    case 'encampment': ctx.moveTo(-k, k * 0.7); ctx.lineTo(0, -k * 0.8); ctx.lineTo(k, k * 0.7); ctx.closePath(); ctx.fill(); ctx.fillStyle = DISTRICT_COLOR.encampment; ctx.beginPath(); ctx.moveTo(-k * 0.25, k * 0.7); ctx.lineTo(0, k * 0.05); ctx.lineTo(k * 0.25, k * 0.7); ctx.fill(); break;
  }
  ctx.restore();
}

// ---------- city glyph: village -> skyline (tier 1..6) ----------
export function drawCity(ctx, tier, x, y, s, hue, seed = 0) {
  const rand = rng(seed, tier, 7);
  const wall = `hsl(${hue} 18% 86%)`, roof = `hsl(${hue} 45% 42%)`, glass = `hsl(${(hue + 190) % 360} 30% 62%)`;
  ctx.save(); ctx.translate(x, y);
  ctx.fillStyle = '#00000038'; ctx.beginPath(); ctx.ellipse(0, s * 0.06, s * 0.62, s * 0.14, 0, 0, 7); ctx.fill();
  const house = (hx, w, h) => {
    ctx.fillStyle = wall; ctx.fillRect(hx - w / 2, -h, w, h);
    ctx.fillStyle = roof; ctx.beginPath(); ctx.moveTo(hx - w * 0.62, -h); ctx.lineTo(hx, -h - w * 0.55); ctx.lineTo(hx + w * 0.62, -h); ctx.fill();
  };
  const tower = (hx, w, h, top) => {
    ctx.fillStyle = glass; ctx.fillRect(hx - w / 2, -h, w, h);
    ctx.fillStyle = '#ffffff40'; ctx.fillRect(hx - w / 2, -h, w * 0.35, h);
    ctx.fillStyle = '#16242f60';
    for (let yy = -h + w * 0.4; yy < -w * 0.3; yy += w * 0.45) ctx.fillRect(hx - w * 0.3, yy, w * 0.6, Math.max(0.6, w * 0.08));
    if (top === 1) { ctx.fillStyle = glass; ctx.beginPath(); ctx.moveTo(hx - w / 2, -h); ctx.lineTo(hx, -h - w * 0.9); ctx.lineTo(hx + w / 2, -h); ctx.fill(); }
    if (top === 2) { ctx.strokeStyle = glass; ctx.lineWidth = Math.max(1, w * 0.12); ctx.beginPath(); ctx.moveTo(hx, -h); ctx.lineTo(hx, -h - w * 1.2); ctx.stroke(); }
  };
  const outline = () => { ctx.lineWidth = Math.max(1, s * 0.025); ctx.strokeStyle = '#16242f'; };
  if (tier <= 1) {
    house(-s * 0.22, s * 0.22, s * 0.16); house(s * 0.18, s * 0.24, s * 0.2); house(-s * 0.02, s * 0.2, s * 0.12);
  } else if (tier === 2) {
    house(-s * 0.32, s * 0.2, s * 0.18); house(s * 0.3, s * 0.22, s * 0.2);
    ctx.fillStyle = wall; ctx.fillRect(-s * 0.06, -s * 0.42, s * 0.12, s * 0.42);
    ctx.fillStyle = roof; ctx.beginPath(); ctx.moveTo(-s * 0.08, -s * 0.42); ctx.lineTo(0, -s * 0.62); ctx.lineTo(s * 0.08, -s * 0.42); ctx.fill();
    house(-s * 0.15, s * 0.2, s * 0.14); house(s * 0.13, s * 0.18, s * 0.13);
  } else if (tier === 3) {
    for (let i = -2; i <= 2; i++) if (i) house(i * s * 0.2, s * 0.19, s * (0.18 + rand() * 0.12));
    tower(0, s * 0.16, s * 0.52, 1);
    house(-s * 0.1, s * 0.18, s * 0.12); house(s * 0.12, s * 0.18, s * 0.14);
  } else {
    const n = tier === 4 ? 5 : tier === 5 ? 7 : 9;
    const maxH = tier === 4 ? 0.6 : tier === 5 ? 0.82 : 1.05;
    const bs = [];
    for (let i = 0; i < n; i++) {
      const t = (i - (n - 1) / 2) / ((n - 1) / 2);
      bs.push([t * s * 0.52, s * (0.1 + rand() * 0.05), s * maxH * (1 - Math.abs(t) * 0.6) * (0.65 + rand() * 0.35), Math.floor(rand() * 3)]);
    }
    bs.sort((a, b) => a[2] - b[2]);
    for (const [bx, w, h, top] of bs) tower(bx, w, h, top);
    for (let i = -3; i <= 3; i++) house(i * s * 0.16, s * 0.14, s * 0.08);
  }
  outline();
  ctx.restore();
}

// Cache an icon as an image URL for DOM use.
const urlCache = new Map();
export function iconURL(kind, sub, size = 40) {
  const k = kind + ':' + sub + ':' + size;
  if (urlCache.has(k)) return urlCache.get(k);
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const ctx = c.getContext('2d');
  const m = size / 2;
  if (kind === 'yield') drawYield(ctx, sub, m, m, size * 0.92);
  else if (kind === 'res') drawResource(ctx, sub, m, m, size * 0.92);
  else if (kind === 'imp') drawImprovement(ctx, sub, m, m, size * 0.9);
  else if (kind === 'wonder') drawWonder(ctx, sub, m, m, size * 0.92);
  else if (kind === 'district') drawDistrict(ctx, sub, m, m, size * 0.86);
  else if (kind === 'city') drawCity(ctx, +sub, m, size * 0.82, size * 0.8, 210, 3);
  const u = c.toDataURL();
  urlCache.set(k, u);
  return u;
}
export const icon = (kind, sub, cls = 'yicon', alt = '') => `<img class="${cls}" src="${iconURL(kind, sub)}" alt="${alt}" width="20" height="20">`;
