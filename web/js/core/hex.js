// Pointy-top axial hex math on the equal-area plane (mirrors pipeline/core/hexgrid.py).
export const SQRT3 = Math.sqrt(3);
export const NEIGHBORS = [[1, 0], [1, -1], [0, -1], [-1, 0], [-1, 1], [0, 1]];

export function center(q, r, R) {
  return [R * SQRT3 * (q + r / 2), R * 1.5 * r];
}

export function cubeRound(fq, fr) {
  const fs = -fq - fr;
  let q = Math.round(fq), r = Math.round(fr), s = Math.round(fs);
  const dq = Math.abs(q - fq), dr = Math.abs(r - fr), ds = Math.abs(s - fs);
  if (dq > dr && dq > ds) q = -r - s;
  else if (dr > ds) r = -q - s;
  return [q, r];
}

export function locate(x, y, R) {
  return cubeRound((SQRT3 / 3 * x - y / 3) / R, (2 / 3 * y) / R);
}

// Corner i sits at angle 60*i - 30 degrees (y north-up world space).
export function corners(cx, cy, R) {
  const out = [];
  for (let i = 0; i < 6; i++) {
    const a = (Math.PI / 180) * (60 * i - 30);
    out.push([cx + R * Math.cos(a), cy + R * Math.sin(a)]);
  }
  return out;
}

export const key = (q, r) => q + ',' + r;

export function distance(a, b) {
  const dq = a[0] - b[0], dr = a[1] - b[1];
  return (Math.abs(dq) + Math.abs(dr) + Math.abs(dq + dr)) / 2;
}

// Deterministic per-hex random generator (mulberry32 seeded by q, r, salt).
export function rng(q, r, salt = 0) {
  let s = (Math.imul(q | 0, 73856093) ^ Math.imul(r | 0, 19349663) ^ Math.imul(salt + 1, 83492791)) >>> 0;
  return function () {
    s = (s + 0x6D2B79F5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Edge i of a hex lies between corner i and corner i+1; its neighbour direction:
// corner angles -30, 30 => edge facing 0 deg => neighbour (1,0) ... see EDGE_NEIGHBOR.
export const EDGE_NEIGHBOR = [[1, 0], [0, 1], [-1, 1], [-1, 0], [0, -1], [1, -1]];
