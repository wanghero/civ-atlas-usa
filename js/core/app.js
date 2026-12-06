// The shell every extension plugs into: state, events, router, drawer, page, rail, tooltip, toast.
import { t, L, getLang, setLang, onLang } from './i18n.js';
import { fmt, fv, esc } from './format.js';
import { icon, iconURL } from '../art/icons.js';

export function createApp(D, map) {
  const handlers = {};
  const routes = new Map();
  const app = {
    D, map, t, L, fmt, fv, esc, icon, iconURL, getLang,
    version: D.meta.version,
    state: { lens: null, brush: null, catsOff: new Set(), selection: null, route: { name: 'map', arg: null, params: {} } },
    on(ev, f) { (handlers[ev] ||= []).push(f); },
    emit(ev, a) { (handlers[ev] || []).forEach(f => { try { f(a); } catch (e) { console.error('[event]', ev, e); } }); },
  };

  // ---------- selection shared by explorer, advisors and the map ----------
  app.select = (level, ids, origin) => {
    app.state.selection = ids && ids.size ? { level, ids } : null;
    map.redraw();
    app.emit('selection', { level, ids, origin });
  };

  // ---------- source citation ----------
  app.cite = (sources, year) => {
    const ids = Array.isArray(sources) ? sources : [sources];
    const links = ids.filter(Boolean).map(id => {
      const s = D.sourceById.get(id);
      return `<a href="#/almanac/${esc(id)}" title="${esc(s ? s.title : id)}">${esc(s ? s.publisher.replace(/\s*\(.*$/, '') : id)}</a>`;
    });
    return `<div class="src">${t('source')}：${links.join('，')}${year ? `（${esc(year)}）` : ''}</div>`;
  };

  // ---------- router: #/name/arg?k=v&c=u,v,s ----------
  app.route = (name, handler) => routes.set(name, handler);
  app.parseHash = () => {
    const h = location.hash.replace(/^#\/?/, '');
    const [path, qs] = h.split('?');
    const parts = (path || 'map').split('/');
    const params = Object.fromEntries(new URLSearchParams(qs || ''));
    return { name: parts[0] || 'map', arg: parts.slice(1).join('/') || null, params };
  };
  app.hashFor = (name, arg, extra = {}) => {
    const p = new URLSearchParams();
    const c = map.cam;
    p.set('c', `${Math.round(c.u / 100)},${Math.round(c.v / 100)},${(Math.log2(c.s / 1e-4)).toFixed(2)}`);
    if (app.state.lens) p.set('lens', app.state.lens);
    const on = map.layers.filter(l => l.toggle && l.on).map(l => l.id);
    if (on.length) p.set('layers', on.join(','));
    for (const [k, v] of Object.entries(extra)) if (v !== null && v !== undefined) p.set(k, v);
    return '#/' + name + (arg ? '/' + arg : '') + '?' + p.toString().replaceAll('%2C', ',');
  };
  let suppress = false;
  app.go = (name, arg = null, extra) => { location.hash = app.hashFor(name, arg, extra); };
  app.replace = () => {
    const r = app.state.route;
    suppress = true;
    history.replaceState(null, '', app.hashFor(r.name, r.arg, r.extraParams));
    suppress = false;
  };
  app.applyHash = (first = false) => {
    if (suppress) return;
    const r = app.parseHash();
    if (r.params.c) {
      const [u, v, z] = r.params.c.split(',').map(Number);
      if ([u, v, z].every(Number.isFinite)) {
        const s = 1e-4 * Math.pow(2, z);
        first ? map.setCam(u * 100, v * 100, s) : (Math.abs(map.cam.u - u * 100) > 1000 || Math.abs(map.cam.v - v * 100) > 1000) && map.flyTo(u * 100, v * 100, s, 600);
      }
    }
    const wanted = new Set((r.params.layers || '').split(',').filter(Boolean));
    if (first || r.params.layers !== undefined) for (const l of map.layers) if (l.toggle) map.setLayer(l.id, wanted.has(l.id) || (first && !r.params.layers && l.defaultOn));
    if ((r.params.lens || null) !== app.state.lens) app.emit('lens:set', r.params.lens || null);
    app.state.route = r;
    const h = routes.get(r.name);
    closePage();
    if (r.name !== 'map' && h) h(r.arg, r.params);
    else if (r.name === 'map') { if (app.drawer.isOpen) app.drawer.close(); app.rail.press(null); app.emit('route:map'); }
    app.emit('route', r);
  };
  window.addEventListener('hashchange', () => app.applyHash(false));
  let camTimer = null;
  map.on('camera', () => { clearTimeout(camTimer); camTimer = setTimeout(app.replace, 400); });

  // ---------- drawer ----------
  const drawer = document.getElementById('drawer');
  let drawerClose = null;
  app.drawer = {
    open({ title, sub = '', html = '', node = null, wide = false, onClose = null, route = null }) {
      if (drawerClose) { const f = drawerClose; drawerClose = null; f(); }
      drawer.className = (wide ? 'wide ' : '') + 'drawer-anim';
      drawer.innerHTML = `<header><h2>${title}${sub ? `<span class="sub">${sub}</span>` : ''}</h2><button class="close" aria-label="${t('close')}">×</button></header><div class="body"></div>`;
      const body = drawer.querySelector('.body');
      if (node) body.appendChild(node); else body.innerHTML = html;
      drawer.hidden = false;
      drawer.querySelector('.close').onclick = () => app.drawer.close(true);
      drawerClose = onClose;
      drawer.scrollTop = 0;
      return body;
    },
    close(user = false) {
      drawer.hidden = true; drawer.innerHTML = '';
      if (drawerClose) { const f = drawerClose; drawerClose = null; f(); }
      if (user && app.state.route.name !== 'map') app.go('map');
    },
    get isOpen() { return !drawer.hidden; },
    body: () => drawer.querySelector('.body'),
  };

  // ---------- full page ----------
  const page = document.getElementById('page');
  function closePage() { page.hidden = true; page.innerHTML = ''; }
  app.page = {
    open(html) {
      app.drawer.close();
      page.hidden = false;
      page.innerHTML = `<button class="btn page-close" aria-label="${t('back_to_map')}">${t('back_to_map')}</button><div class="page-inner">${html}</div>`;
      page.querySelector('.page-close').onclick = () => app.go('map');
      page.scrollTop = 0;
      return page.querySelector('.page-inner');
    },
    close: closePage,
  };

  // ---------- rail ----------
  const rail = document.getElementById('rail');
  rail.innerHTML = '<div class="slot-main"></div><div class="spacer"></div><div class="slot-foot"></div>';
  rail.style.display = 'flex';
  const main = rail.querySelector('.slot-main'), foot = rail.querySelector('.slot-foot');
  main.style.cssText = foot.style.cssText = 'display:contents';
  app.rail = {
    add({ id, label, svg, onClick, foot: inFoot = false, order = 50 }) {
      const b = document.createElement('button');
      b.className = 'rbtn'; b.dataset.id = id; b.setAttribute('aria-pressed', 'false');
      const paint = () => { const lb = typeof label === 'function' ? label() : t(label); b.innerHTML = `${svg}<span>${lb}</span>`; b.setAttribute('aria-label', lb); };
      paint(); onLang(paint);
      b.onclick = onClick;
      b.dataset.order = order;
      const host = inFoot ? foot : main;
      const after = [...host.children].find(x => +x.dataset.order > order);
      host.insertBefore(b, after || null);
      return b;
    },
    press(id) { rail.querySelectorAll('.rbtn').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.id === id))); },
    foot,
  };

  // ---------- tooltip & toast ----------
  const tip = document.getElementById('tooltip');
  app.tooltip = (x, y, html) => {
    if (!html) { tip.hidden = true; return; }
    tip.innerHTML = html; tip.hidden = false;
    const w = tip.offsetWidth, h = tip.offsetHeight;
    tip.style.left = Math.min(innerWidth - w - 8, x + 14) + 'px';
    tip.style.top = (y + h + 20 > innerHeight ? y - h - 12 : y + 16) + 'px';
  };
  const toastEl = document.getElementById('toast');
  let toastT;
  app.toast = (msg, ms = 2600) => { toastEl.textContent = msg; toastEl.hidden = false; clearTimeout(toastT); toastT = setTimeout(() => toastEl.hidden = true, ms); };

  // ---------- language ----------
  app.setLang = (l) => { setLang(l); };
  onLang(() => { map.invalidate('overlay'); map.redraw(); app.emit('lang'); app.applyHash(false); });

  // ---------- misc helpers for extensions ----------
  app.flyToCity = (c, zoom = 1) => {
    const n = (D.cityHexes.get(c.id) || []).length || 1;
    const s = Math.min(0.006, 0.0025 / Math.sqrt(n) * 3 * zoom);
    map.flyTo(c.u + (app.drawer.isOpen && innerWidth > 760 ? 220 / s : 0), c.v + (innerWidth <= 760 ? 0.25 * innerHeight / s : 0), s);
  };
  app.flyToBox = (b, pad = 60) => {
    const right = app.drawer.isOpen && innerWidth > 760 ? 470 : 0;
    const f = map.fitBox(b[0], b[1], b[2], b[3], pad, 0);
    const s = Math.min(f.s, map.clampS(f.s * (map.W - right) / map.W));
    map.flyTo(f.u + right / 2 / s, f.v, s);
  };
  app.yieldsHTML = (y, est = []) => `<div class="yrow">${['gold', 'food', 'production', 'science', 'culture'].map(k => {
    const m = D.meta.yields[k];
    return `<div class="ycell" title="${esc(L(m))}">${icon('yield', k, 'yicon', '')}<b>${fv(y[k], m.format, est.includes(k))}</b><small>${esc(L(m)).replace(/（.*|\(.*/, '')}</small></div>`;
  }).join('')}</div>`;
  return app;
}
