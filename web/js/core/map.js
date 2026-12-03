// Map core: camera, cached tile rendering, layer registry, pointer/touch/keyboard input, hit testing.
// Map space: u = x (east), v = -y (south), metres on the equal-area plane. Screen = (u - cam.u) * s + W/2.
import { locate, key } from './hex.js';
import * as T from '../art/terrain.js';

const S0 = Math.pow(2, -14); // px per metre at tile level 0
const TILE = 256;
const MAX_TILES = 420;

export class MapView {
  constructor(canvas, D) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d');
    this.D = D;
    this.R = D.R;
    this.cam = { u: 0, v: 0, s: 1e-4 };
    this.layers = [];
    this.tileSets = { base: { ver: 0, cache: new Map() }, overlay: { ver: 0, cache: new Map() } };
    this.listeners = {};
    this.dirty = true;
    this.anim = null;
    this.continuous = new Set();
    this.minS = 2e-5; this.maxS = 0.02;
    this.dpr = Math.min(window.devicePixelRatio || 1, 2);
    this._buildIndex();
    this._resize();
    new ResizeObserver(() => { this._resize(); this.redraw(); }).observe(canvas);
    this._bindInput();
    const loop = (t) => { this._frame(t); requestAnimationFrame(loop); };
    requestAnimationFrame(loop);
  }

  on(ev, f) { (this.listeners[ev] ||= []).push(f); }
  emit(ev, a) { (this.listeners[ev] || []).forEach(f => f(a)); }

  _buildIndex() {
    // bucket hexes by 200 km cells for tile queries (U.S. hexes and the surrounding board separately)
    this.B = 200000;
    const bucket = list => {
      const m = new Map();
      for (const h of list) {
        const k = Math.floor(h.u / this.B) + ',' + Math.floor(h.v / this.B);
        if (!m.has(k)) m.set(k, []);
        m.get(k).push(h);
      }
      return m;
    };
    this.buckets = bucket(this.D.hexes);
    this.sbuckets = bucket(this.D.surround || []);
  }
  _query(buckets, u0, v0, u1, v1) {
    const out = [], pad = this.R * 1.4;
    for (let bx = Math.floor((u0 - pad) / this.B); bx <= Math.floor((u1 + pad) / this.B); bx++)
      for (let by = Math.floor((v0 - pad) / this.B); by <= Math.floor((v1 + pad) / this.B); by++) {
        const b = buckets.get(bx + ',' + by);
        if (b) for (const h of b) if (h.u > u0 - pad && h.u < u1 + pad && h.v > v0 - pad && h.v < v1 + pad) out.push(h);
      }
    return out;
  }
  hexesIn(u0, v0, u1, v1) { return this._query(this.buckets, u0, v0, u1, v1); }
  surroundIn(u0, v0, u1, v1) { return this._query(this.sbuckets, u0, v0, u1, v1); }
  boardAt(u, v) {
    const [q, r] = locate(u, -v, this.R);
    return this.D.surroundByKey?.get(key(q, r)) || null;
  }
  hexAt(u, v) {
    const [q, r] = locate(u, -v, this.R);
    return this.D.hexByKey.get(key(q, r)) || null;
  }

  // ---------- layers ----------
  addLayer(layer) {
    layer.on = layer.on !== false;
    this.layers.push(layer);
    this.layers.sort((a, b) => (a.order || 0) - (b.order || 0));
    if (layer.tile) this.invalidate(layer.tile); else this.redraw();
    return layer;
  }
  layer(id) { return this.layers.find(l => l.id === id); }
  setLayer(id, on) {
    const l = this.layer(id);
    if (!l || l.on === on) return;
    l.on = on;
    if (l.tile) this.invalidate(l.tile); else this.redraw();
    this.emit('layers');
  }
  invalidate(set = 'overlay') {
    const ts = this.tileSets[set];
    ts.ver++; ts.cache.clear();
    this.redraw();
  }
  redraw() { this.dirty = true; }
  animate(id, on) { on ? this.continuous.add(id) : this.continuous.delete(id); this.redraw(); }

  // ---------- camera ----------
  get W() { return this.canvas.clientWidth; }
  get H() { return this.canvas.clientHeight; }
  _resize() {
    this.dpr = Math.min(window.devicePixelRatio || 1, 2);
    this.canvas.width = Math.round(this.W * this.dpr);
    this.canvas.height = Math.round(this.H * this.dpr);
    this.dirty = true;
  }
  toScreen(u, v) { return [(u - this.cam.u) * this.cam.s + this.W / 2, (v - this.cam.v) * this.cam.s + this.H / 2]; }
  toWorld(x, y) { return [(x - this.W / 2) / this.cam.s + this.cam.u, (y - this.H / 2) / this.cam.s + this.cam.v]; }
  clampS(s) { return Math.max(this.minS, Math.min(this.maxS, s)); }
  setCam(u, v, s) { this.cam.u = u; this.cam.v = v; this.cam.s = this.clampS(s); this.dirty = true; this.emit('camera', this.cam); }
  fitBox(u0, v0, u1, v1, pad = 40, padLeft = 0) {
    const w = this.W - pad * 2 - padLeft, h = this.H - pad * 2;
    const s = Math.min(w / (u1 - u0), h / (v1 - v0));
    return { u: (u0 + u1) / 2 - padLeft / 2 / s, v: (v0 + v1) / 2, s: this.clampS(s) };
  }
  flyTo(u, v, s, ms = 900) {
    s = this.clampS(s);
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduce || ms <= 0) { this.setCam(u, v, s); return; }
    const from = { ...this.cam }, t0 = performance.now();
    this.anim = (t) => {
      let k = Math.min(1, (t - t0) / ms);
      const e = k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
      // zoom out-in on long flights
      const ls0 = Math.log(from.s), ls1 = Math.log(s);
      const dist = Math.hypot(u - from.u, v - from.v) * Math.min(from.s, s);
      const bump = Math.min(1.6, dist / Math.max(this.W, 1)) * Math.sin(Math.PI * e);
      const ls = ls0 + (ls1 - ls0) * e - bump;
      this.cam.u = from.u + (u - from.u) * e; this.cam.v = from.v + (v - from.v) * e; this.cam.s = Math.exp(ls);
      this.dirty = true;
      if (k >= 1) { this.anim = null; this.emit('camera', this.cam); }
    };
  }
  zoomAt(x, y, f) {
    const [u, v] = this.toWorld(x, y);
    const s = this.clampS(this.cam.s * f);
    this.cam.s = s;
    this.cam.u = u - (x - this.W / 2) / s;
    this.cam.v = v - (y - this.H / 2) / s;
    this.dirty = true; this.emit('camera', this.cam);
  }

  // Render an arbitrary camera into another canvas (share image, trailer frames).
  renderTo(ctx, W, H, cam, dpr = 1) {
    const s = cam.s;
    const V = { s, px: 1 / s, Rpx: this.R * s, u0: cam.u - W / 2 / s, v0: cam.v - H / 2 / s, u1: cam.u + W / 2 / s, v1: cam.v + H / 2 / s,
      dpr, W, H, time: cam.time ?? performance.now(), map: this, cam, offscreen: true };
    const saved = this.cam;
    this.cam = cam;
    try { this.render(ctx, V, { dpr, cam }); } finally { this.cam = saved; }
  }
  sync(u, v) { return this.toScreen(u, v); }

  view() {
    const [u0, v0] = this.toWorld(0, 0), [u1, v1] = this.toWorld(this.W, this.H);
    return { s: this.cam.s, px: 1 / this.cam.s, Rpx: this.R * this.cam.s, u0, v0, u1, v1, dpr: this.dpr, W: this.W, H: this.H, time: performance.now(), map: this };
  }

  // ---------- frame ----------
  _frame(t) {
    if (this.anim) this.anim(t);
    if (!this.dirty && !this.continuous.size) return;
    this.dirty = false;
    this.render(this.ctx, this.view());
  }

  render(ctx, V, opts = {}) {
    const dpr = opts.dpr || this.dpr;
    const cam = opts.cam || this.cam;
    V.cam = cam;
    V.S = (u, v) => [(u - cam.u) * cam.s + V.W / 2, (v - cam.v) * cam.s + V.H / 2];
    // world-space transform for Path2D drawing in dynamic layers
    V.worldTransform = (c) => c.setTransform(cam.s * dpr, 0, 0, cam.s * dpr, (V.W / 2 - cam.u * cam.s) * dpr, (V.H / 2 - cam.v * cam.s) * dpr);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.fillStyle = T.OCEAN_DEEP;
    ctx.fillRect(0, 0, ctx.canvas.width, ctx.canvas.height);
    for (const set of ['base', 'overlay']) this._drawTiles(ctx, V, set, dpr, opts.cam || this.cam);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    for (const l of this.layers) if (!l.tile && l.on && l.draw) { ctx.save(); try { l.draw(ctx, V); } catch (e) { console.error('[layer]', l.id, e); } ctx.restore(); }
  }

  _drawTiles(ctx, V, set, dpr, cam) {
    const target = cam.s * dpr;
    const L = Math.max(0, Math.min(11, Math.ceil(Math.log2(target / S0) - 0.15)));
    const sL = S0 * Math.pow(2, L);
    const Tm = TILE / sL;
    const tx0 = Math.floor(V.u0 / Tm), tx1 = Math.floor(V.u1 / Tm), ty0 = Math.floor(V.v0 / Tm), ty1 = Math.floor(V.v1 / Tm);
    const ts = this.tileSets[set];
    const k = target / sL;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.imageSmoothingEnabled = true;
    let budget = V.offscreen ? 1e9 : opts_budget(this);
    for (let tx = tx0; tx <= tx1; tx++) for (let ty = ty0; ty <= ty1; ty++) {
      const id = L + '/' + tx + '/' + ty;
      let tile = ts.cache.get(id);
      if (!tile) {
        if (budget-- <= 0) { this.dirty = true; tile = this._fallback(ts, L, tx, ty); if (!tile) continue; }
        else { tile = this._renderTile(set, L, tx, ty, sL, Tm); ts.cache.set(id, tile); this._trim(ts); }
      } else { ts.cache.delete(id); ts.cache.set(id, tile); }
      const x = ((tx * Tm - cam.u) * cam.s + V.W / 2) * dpr, y = ((ty * Tm - cam.v) * cam.s + V.H / 2) * dpr;
      if (tile.empty) continue;
      if (tile.sub) ctx.drawImage(tile.canvas, tile.sub[0], tile.sub[1], tile.sub[2], tile.sub[2], x, y, TILE * k + 0.5, TILE * k + 0.5);
      else ctx.drawImage(tile.canvas, x, y, TILE * k + 0.5, TILE * k + 0.5);
    }
  }
  _fallback(ts, L, tx, ty) {
    // use a parent tile while the exact one renders next frame
    for (let d = 1; d <= 3 && L - d >= 0; d++) {
      const f = 1 << d, p = ts.cache.get((L - d) + '/' + Math.floor(tx / f) + '/' + Math.floor(ty / f));
      if (p && !p.empty) {
        const sz = TILE / f, ox = ((tx % f) + f) % f * sz, oy = ((ty % f) + f) % f * sz;
        return { canvas: p.canvas, sub: [ox, oy, sz] };
      }
    }
    return null;
  }
  _trim(ts) {
    while (ts.cache.size > MAX_TILES) ts.cache.delete(ts.cache.keys().next().value);
  }

  _renderTile(set, L, tx, ty, sL, Tm) {
    const c = document.createElement('canvas');
    c.width = c.height = TILE;
    const ctx = c.getContext('2d');
    ctx.setTransform(sL, 0, 0, sL, -tx * Tm * sL, -ty * Tm * sL);
    const V = { s: sL, px: 1 / sL, Rpx: this.R * sL, u0: tx * Tm, v0: ty * Tm, u1: (tx + 1) * Tm, v1: (ty + 1) * Tm, L, map: this, tile: true };
    let drew = set === 'base';
    if (set === 'base') this._paintBase(ctx, V);
    for (const l of this.layers) if (l.tile === set && l.on) { ctx.save(); try { if (l.draw(ctx, V) !== false) drew = true; } catch (e) { console.error('[tile layer]', l.id, e); } ctx.restore(); }
    return drew ? { canvas: c } : { canvas: c, empty: true };
  }

  _paintBase(ctx, V) {
    const D = this.D, px = V.px, R = this.R;
    const box = [V.u0, V.v0, V.v1, V.v1];
    const hit = b => !(b[2] < V.u0 || b[0] > V.u1 || b[3] < V.v0 || b[1] > V.v1);
    // off the board
    ctx.fillStyle = T.VOID; ctx.fillRect(V.u0, V.v0, V.u1 - V.u0, V.v1 - V.v0);
    const board = this.surroundIn(V.u0, V.v0, V.u1, V.v1);
    const hexes = this.hexesIn(V.u0, V.v0, V.u1, V.v1);
    // 1. water tiles
    const water = board.filter(b => b.kind !== 'foreign'), foreign = board.filter(b => b.kind === 'foreign');
    for (const b of water) T.paintBase(ctx, b, R, px);
    for (const b of water) T.paintWater(ctx, b, R, px);
    // 2. surf along the coast (the land tiles drawn next cover its inner half)
    ctx.lineJoin = 'round'; ctx.lineCap = 'round';
    if (V.Rpx > 2) for (const [w, c] of [[Math.min(16, V.Rpx * 0.45), '#9fd2e21c'], [Math.min(7, V.Rpx * 0.2), '#d8f0f533']]) {
      ctx.strokeStyle = c; ctx.lineWidth = w * px; ctx.stroke(D.coastPath);
    }
    // 3. land tiles: neighbours (muted) and the U.S.
    for (const b of foreign) T.paintBase(ctx, b, R, px);
    for (const h of hexes) T.paintBase(ctx, h, R, px);
    for (const b of foreign) T.paintWash(ctx, b, R, px);
    for (const h of hexes) T.paintWash(ctx, h, R, px);
    // 4. small lakes and rivers, kept inside U.S. land tiles (lakes big enough to be hexes are already water tiles)
    const clip = new Path2D();
    for (const h of hexes) T.addHex(clip, h.u, h.v, R + px * 0.7);
    ctx.save(); ctx.clip(clip);
    ctx.fillStyle = T.LAKE;
    for (const l of D.lakes) if (hit(l.bbox) && Math.hypot(l.bbox[2] - l.bbox[0], l.bbox[3] - l.bbox[1]) < 250000) ctx.fill(l.path);
    ctx.strokeStyle = T.RIVER; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    const zoomK = Math.min(3, 1 + Math.max(0, V.Rpx - 10) / 30);
    for (const r of D.rivers) {
      ctx.lineWidth = (r.rank <= 3 ? 2.6 : r.rank <= 6 ? 1.7 : 1.15) * zoomK * px;
      ctx.stroke(r.path);
    }
    ctx.restore();
    // 5. glyphs, back to front
    const order = foreign.concat(hexes).sort((a, b) => a.v - b.v);
    for (const h of order) T.paintDetail(ctx, h, R, px);
    // 6. coastline ink and the national border
    ctx.strokeStyle = T.COAST_INK; ctx.lineWidth = Math.max(1.2, Math.min(2.6, V.Rpx * 0.08)) * px;
    ctx.stroke(D.coastPath);
    ctx.strokeStyle = '#efe4c8b0'; ctx.lineWidth = Math.max(1, Math.min(2.2, V.Rpx * 0.07)) * px;
    ctx.setLineDash([4 * px, 3 * px]); ctx.stroke(D.borderPath); ctx.setLineDash([]);
    // 7. inset frames (Hawaii, Puerto Rico)
    ctx.strokeStyle = '#efe4c899'; ctx.lineWidth = 1.5 * px;
    for (const [k, f] of Object.entries(D.boardRects || {})) if (k !== 'conus') {
      ctx.strokeRect(f[0], -f[3], f[2] - f[0], f[3] - f[1]);
    }
  }

  // ---------- input ----------
  _bindInput() {
    const c = this.canvas;
    const pts = new Map();
    let drag = null, moved = false, pinch = null, lastTap = 0;
    c.addEventListener('pointerdown', e => {
      c.setPointerCapture(e.pointerId);
      pts.set(e.pointerId, [e.offsetX, e.offsetY]);
      moved = false;
      if (pts.size === 1) drag = { x: e.offsetX, y: e.offsetY, u: this.cam.u, v: this.cam.v };
      if (pts.size === 2) {
        const [a, b] = [...pts.values()];
        pinch = { d: Math.hypot(a[0] - b[0], a[1] - b[1]), s: this.cam.s, mid: [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2] };
        pinch.world = this.toWorld(...pinch.mid);
      }
      this.anim = null;
    });
    c.addEventListener('pointermove', e => {
      if (!pts.has(e.pointerId)) { this.emit('hover', { x: e.offsetX, y: e.offsetY }); return; }
      pts.set(e.pointerId, [e.offsetX, e.offsetY]);
      if (pts.size === 2 && pinch) {
        const [a, b] = [...pts.values()];
        const d = Math.hypot(a[0] - b[0], a[1] - b[1]);
        const mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
        const s = this.clampS(pinch.s * d / pinch.d);
        this.cam.s = s;
        this.cam.u = pinch.world[0] - (mid[0] - this.W / 2) / s;
        this.cam.v = pinch.world[1] - (mid[1] - this.H / 2) / s;
        moved = true; this.dirty = true; return;
      }
      if (drag) {
        const dx = e.offsetX - drag.x, dy = e.offsetY - drag.y;
        if (Math.abs(dx) + Math.abs(dy) > 4) moved = true;
        if (moved) {
          c.classList.add('dragging');
          this.cam.u = drag.u - dx / this.cam.s; this.cam.v = drag.v - dy / this.cam.s; this.dirty = true;
          this.emit('hover', null);
        }
      }
    });
    const end = e => {
      if (!pts.has(e.pointerId)) return;
      pts.delete(e.pointerId);
      c.classList.remove('dragging');
      if (pts.size < 2) pinch = null;
      if (pts.size === 0) {
        if (!moved && e.type === 'pointerup') {
          const now = performance.now();
          if (now - lastTap < 300 && e.pointerType !== 'mouse') this.zoomAt(e.offsetX, e.offsetY, 2);
          lastTap = now;
          this.emit('click', { x: e.offsetX, y: e.offsetY });
        } else if (moved) this.emit('camera', this.cam);
        drag = null;
      } else if (pts.size === 1) {
        const [p] = [...pts.values()];
        drag = { x: p[0], y: p[1], u: this.cam.u, v: this.cam.v };
      }
    };
    c.addEventListener('pointerup', end);
    c.addEventListener('pointercancel', end);
    c.addEventListener('pointerleave', () => this.emit('hover', null));
    c.addEventListener('dblclick', e => this.zoomAt(e.offsetX, e.offsetY, 2));
    c.addEventListener('wheel', e => {
      e.preventDefault();
      const f = Math.exp(-e.deltaY * (e.ctrlKey ? 0.01 : 0.0022));
      this.zoomAt(e.offsetX, e.offsetY, f);
    }, { passive: false });
    window.addEventListener('keydown', e => {
      if (e.target.closest('input, select, textarea, [contenteditable]')) return;
      const step = 120 / this.cam.s;
      const k = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] }[e.key];
      if (k) { this.setCam(this.cam.u + k[0], this.cam.v + k[1], this.cam.s); e.preventDefault(); }
      if (e.key === '+' || e.key === '=') this.zoomAt(this.W / 2, this.H / 2, 1.5);
      if (e.key === '-' || e.key === '_') this.zoomAt(this.W / 2, this.H / 2, 1 / 1.5);
    });
  }
}

function opts_budget(m) { return m.anim || m._dragging ? 6 : 14; }
