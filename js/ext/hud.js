// Minimap (bottom left: the whole board, the current view as a box, click or drag to jump) and the quick-lens
// dock (bottom right: resources on/off, terrain, and the lenses people reach for most, plus "All lenses").
import { onLang } from '../core/i18n.js';

export function register(app) {
  const { map, D, t, esc } = app;
  const zh = () => app.getLang() === 'zh';

  // ---------- minimap ----------
  const wrap = document.createElement('div');
  wrap.id = 'minimap';
  wrap.innerHTML = '<canvas aria-label="" role="img"></canvas>';
  document.body.append(wrap);
  const cv = wrap.querySelector('canvas');
  const board = D.boardRects.conus;  // [x0, y0, x1, y1] in plane metres (y north)
  const MW = 180, MH = Math.round(MW * (board[3] - board[1]) / (board[2] - board[0]));
  const dpr = Math.min(2, devicePixelRatio || 1);
  cv.width = MW * dpr; cv.height = MH * dpr; cv.style.width = MW + 'px'; cv.style.height = MH + 'px';
  document.body.style.setProperty('--mini-h', MH + 'px');
  const ctx = cv.getContext('2d');
  const s = MW / (board[2] - board[0]);
  const toMini = (u, v) => [(u - board[0]) * s, (v + board[3]) * s];
  const fromMini = (x, y) => [x / s + board[0], y / s - board[3]];
  let base = null;
  function paintBase() {
    // flat colours per hex: quick to draw and reads like a strategic overview
    const c = document.createElement('canvas'); c.width = MW * dpr; c.height = MH * dpr;
    const g = c.getContext('2d'); g.scale(dpr, dpr);
    g.fillStyle = '#0b1620'; g.fillRect(0, 0, MW, MH);
    const r = D.R * s * 1.05;
    const dot = (h, col) => {
      const [x, y] = toMini(h.u, h.v); g.fillStyle = col;
      g.beginPath(); for (let i = 0; i < 6; i++) { const a = Math.PI / 180 * (60 * i - 30); i ? g.lineTo(x + r * Math.cos(a), y + r * Math.sin(a)) : g.moveTo(x + r * Math.cos(a), y + r * Math.sin(a)); } g.fill();
    };
    const SEA = { deep: '#10304a', ocean: '#174366', coast: '#2a6890', lake: '#3a81ad', foreign: '#5d5b4c' };
    for (const h of D.surround) dot(h, SEA[h.kind]);
    const TER = { grassland: '#6f9a3c', plains: '#b9a456', desert: '#d6b479', snow: '#e8eef0' };
    for (const h of D.hexes) dot(h, h.feature === 'forest' ? '#3e6c2c' : h.relief_class === 'mountains' ? '#958b7c' : TER[h.terrain] || '#b9a456');
    g.strokeStyle = '#0f1f2a'; g.lineWidth = 0.6 / s; g.save(); g.translate(-board[0] * s, board[3] * s); g.scale(s, s); g.stroke(D.coastPath); g.restore();
    base = c;
  }
  function draw() {
    if (!base) paintBase();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.drawImage(base, 0, 0);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const V = map.view();
    const [x0, y0] = toMini(V.u0, V.v0), [x1, y1] = toMini(V.u1, V.v1);
    ctx.strokeStyle = '#f3ead2'; ctx.lineWidth = 1.5;
    ctx.strokeRect(Math.max(1, x0), Math.max(1, y0), Math.min(MW - 2, x1) - Math.max(1, x0), Math.min(MH - 2, y1) - Math.max(1, y0));
  }
  let raf = 0;
  const schedule = () => { if (!raf) raf = requestAnimationFrame(() => { raf = 0; draw(); }); };
  map.on('camera', schedule);
  window.addEventListener('resize', schedule);
  const jump = e => {
    const r = cv.getBoundingClientRect();
    const [u, v] = fromMini(e.clientX - r.left, e.clientY - r.top);
    map.setCam(u, v, map.cam.s);
    app.replace();
  };
  let dragging = false;
  cv.addEventListener('pointerdown', e => { dragging = true; cv.setPointerCapture(e.pointerId); jump(e); });
  cv.addEventListener('pointermove', e => { if (dragging) jump(e); });
  cv.addEventListener('pointerup', () => { dragging = false; });
  const label = () => cv.setAttribute('aria-label', zh() ? '小地图：点击或拖动跳到该处' : 'Minimap: click or drag to jump');
  label(); onLang(label);
  draw();

  // ---------- quick-lens dock ----------
  const dock = document.createElement('div');
  dock.id = 'lens-dock';
  dock.setAttribute('role', 'toolbar');
  document.body.append(dock);
  const QUICK = [
    { id: null, zh: '地形', en: 'Terrain' },
    { id: 'pop', zh: '人口', en: 'Population' },
    { id: 'income', zh: '收入', en: 'Income' },
    { id: 'education', zh: '学历', en: 'Degrees' },
    { id: 'gold', zh: '金币', en: 'Gold' },
  ];
  function renderDock() {
    const resOn = map.layer('resources')?.on;
    dock.setAttribute('aria-label', zh() ? '常用透镜' : 'Quick lenses');
    dock.innerHTML = `<button class="dk dk-res" aria-pressed="${!!resOn}" title="${zh() ? '在格子上显示资源' : 'Show resources on tiles'}">${app.icon('res', 'coal', 'dkicon')}${zh() ? '资源' : 'Resources'}</button>
      <span class="dk-sep"></span>
      ${QUICK.map(q => `<button class="dk" data-q="${q.id ?? ''}" aria-pressed="${(app.state.lens || null) === q.id}">${esc(zh() ? q.zh : q.en)}</button>`).join('')}
      <button class="dk dk-more" aria-haspopup="dialog">${zh() ? '全部透镜' : 'All lenses'} ▾</button>`;
    dock.querySelector('.dk-res').onclick = () => { map.setLayer('resources', !map.layer('resources').on); app.replace(); renderDock(); };
    dock.querySelectorAll('[data-q]').forEach(b => b.onclick = () => app.setLens(b.dataset.q || null));
    dock.querySelector('.dk-more').onclick = () => app.go('lenses');
  }
  renderDock();
  app.on('lens', renderDock);
  map.on('layers', renderDock);
  onLang(renderDock);
  document.body.classList.add('has-dock');
}
